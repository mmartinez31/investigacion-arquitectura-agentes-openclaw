#!/bin/bash
# context-watchdog.sh — Monitorea el uso de contexto de TODAS las sesiones OpenClaw.
# Corre desde el crontab del sistema cada 5 min (sin tokens de modelo en sí mismo).
#
# v2 (2026-06-12): además de alertar, ACTÚA — al cruzar el umbral inyecta una
# directiva de checkpoint a la sesión en riesgo vía `openclaw agent --session-key`,
# para que la propia sesión guarde su estado en memory/sessions/ y lo registre en
# memory/sessions/ACTIVE.md ANTES de quedarse sin contexto. Una sesión nueva puede
# así retomar el long-running job leyendo ACTIVE.md → checkpoint.
#
# Historia: creado 2026-06-11 tras perder una sesión que llegó al 100% sin poder
# compactarse; endurecido 2026-06-12 porque alertar no bastó (los modelos corren
# en runtime claude-cli con ownsNativeCompaction, así que la compactación de
# openclaw.json NO aplica y un turno pesado puede saltar de <80% al tope).
#
# Uso: context-watchdog.sh [--local-notify]
#   --local-notify: además, notificación macOS con sonido (para el crontab).

set -u
LOCAL_NOTIFY=0
[ "${1:-}" = "--local-notify" ] && LOCAL_NOTIFY=1
THRESHOLD_PCT=75       # umbral de checkpoint: nudge automático + alerta
CRITICAL_PCT=90        # crítico: cerrar turno ya, retomará una sesión nueva
ACTIVE_WINDOW_MIN=30   # solo sesiones con actividad en los últimos N minutos
STATE_FILE="$HOME/.openclaw/workspace/memory/context-watchdog-state.json"
ALERT_COOLDOWN_MIN=15  # no repetir alerta de la misma sesión antes de N min (salvo +5 pts)
NUDGE_COOLDOWN_MIN=20  # no re-inyectar directiva antes de N min (salvo +7 pts o cruce a crítico)
OPENCLAW_BIN="/opt/homebrew/bin/openclaw"

OUTPUT=$(python3 - "$THRESHOLD_PCT" "$CRITICAL_PCT" "$ACTIVE_WINDOW_MIN" "$STATE_FILE" "$ALERT_COOLDOWN_MIN" "$NUDGE_COOLDOWN_MIN" <<'PYEOF'
import glob, json, os, sys, time

thr, crit, window_min, state_file, alert_cd_min, nudge_cd_min = (
    int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4],
    int(sys.argv[5]), int(sys.argv[6]))
now_ms = time.time() * 1000

state = {}
if os.path.exists(state_file):
    try:
        state = json.load(open(state_file))
    except Exception:
        state = {}

alerts, nudges = [], []
for path in glob.glob(os.path.expanduser("~/.openclaw/agents/*/sessions/sessions.json")):
    agent = path.split("/agents/")[1].split("/")[0]
    try:
        data = json.load(open(path))
    except Exception:
        continue
    items = data.items() if isinstance(data, dict) else ((s.get("sessionId", "?"), s) for s in data)
    for key, s in items:
        if not isinstance(s, dict):
            continue
        total = s.get("totalTokens") or 0
        ctx = s.get("contextTokens") or 0
        upd = s.get("updatedAt") or 0
        sid = s.get("sessionId", "?")
        if not ctx or not total:
            continue
        if now_ms - upd > window_min * 60 * 1000:
            continue  # sesión sin actividad reciente
        pct = round(100.0 * total / ctx)
        if pct < thr:
            state.pop(sid, None)
            continue
        prev = state.get(sid, {})
        crossed_crit = pct >= crit and prev.get("pct", 0) < crit

        # OJO: contextTokens viene de OpenClaw y asume 200k para todo modelo.
        # >115% = denominador equivocado (p.ej. Fable 5 con ventana mayor) o
        # sesión ya desbordada: en ambos casos el nudge no aporta.
        metric_unreliable = pct > 115

        # --- nudge: directiva de checkpoint inyectada a la sesión ---
        if not metric_unreliable:
            nudge_ts = prev.get("nudge_ts", 0)
            nudge_pct = prev.get("nudge_pct", 0)
            nudge_cooldown = (now_ms - nudge_ts) < nudge_cd_min * 60 * 1000
            if not nudge_cooldown or pct >= nudge_pct + 7 or crossed_crit:
                nudges.append((key, pct))
                prev["nudge_ts"], prev["nudge_pct"] = now_ms, pct

        # --- alerta (notificación local / log) ---
        alert_ts = prev.get("ts", 0)
        alert_pct = prev.get("pct", 0)
        alert_cooldown = (now_ms - alert_ts) < alert_cd_min * 60 * 1000
        already_flagged_unreliable = metric_unreliable and alert_pct > 115
        if not already_flagged_unreliable and (not alert_cooldown or pct >= alert_pct + 5):
            prev["pct"], prev["ts"] = pct, now_ms
            if metric_unreliable:
                detail = "Metrica no confiable (ventana real mayor o sesion ya desbordada); sin nudge."
            else:
                detail = "Directiva de checkpoint inyectada."
            level = "CRITICO" if pct >= crit else "ALERTA"
            alerts.append(
                f"{level}: la sesion {sid[:8]} (agente {agent}, key {key}) va en {pct}% "
                f"de contexto ({total:,}/{ctx:,} tokens). {detail}"
            )
        state[sid] = prev

os.makedirs(os.path.dirname(state_file), exist_ok=True)
json.dump(state, open(state_file, "w"))

for key, pct in nudges:
    print(f"NUDGE\t{pct}\t{key}")
for a in alerts:
    print(f"ALERT\t{a}")
if not nudges and not alerts:
    print("NO_REPLY")
PYEOF
)

if [ "$OUTPUT" = "NO_REPLY" ]; then
    echo "NO_REPLY"
    exit 0
fi

TODAY=$(date +%Y-%m-%d)
echo "$OUTPUT" | while IFS=$'\t' read -r kind a b; do
    if [ "$kind" = "NUDGE" ]; then
        PCT="$a"; KEY="$b"
        MSG="🧠 WATCHDOG DE CONTEXTO (mensaje automático): esta sesión va en ${PCT}% de uso de contexto. Haz esto AHORA, antes de cualquier otra cosa: (1) crea o actualiza tu checkpoint en memory/sessions/${TODAY}-<tema>.md con objetivo, decisiones, estado verificado, pendientes con su siguiente paso concreto, y rutas/IDs (archivos, Drive, PRs); (2) registra o actualiza la entrada de este job en memory/sessions/ACTIVE.md (formato descrito dentro del archivo); (3) NO inicies trabajo pesado nuevo (QA visual, browser, lectura de archivos grandes). Si vas en ${CRITICAL_PCT}% o más: cierra el turno YA tras guardar el checkpoint — el trabajo lo retomará una sesión nueva leyendo ACTIVE.md. Confirma en UNA sola línea qué checkpoint escribiste."
        # macOS no trae `timeout`; el run queda acotado por --timeout de openclaw.
        nohup "$OPENCLAW_BIN" agent --session-key "$KEY" --message "$MSG" --timeout 240 >/dev/null 2>&1 &
        echo "[watchdog] nudge inyectado a $KEY ($PCT%)"
    elif [ "$kind" = "ALERT" ]; then
        ALERT_TEXT="$a"
        [ -n "${b:-}" ] && ALERT_TEXT="$a	$b"
        echo "[watchdog] $ALERT_TEXT"
        if [ "$LOCAL_NOTIFY" = "1" ]; then
            /usr/bin/osascript -e "display notification \"${ALERT_TEXT//\"/}\" with title \"⚠️ OpenClaw: sesión cerca del límite de contexto\" sound name \"Sosumi\"" 2>/dev/null
        fi
    fi
done
