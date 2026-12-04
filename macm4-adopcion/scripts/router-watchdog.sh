#!/bin/bash
# router-watchdog.sh — Visibilidad de workers de larga duración para el router de Signal.
#
# Problema que resuelve (diagnóstico 2026-10-30, CID-64947689): cuando Miguel
# manda mensajes y el router delega a un worker, hay una ventana muda entre el
# ACK ("lo delego") y el resultado final. Con tareas de Sonnet/Opus esa ventana
# llega a ~10 min. Los subagentes NO tienen `sessions_send` en su tool policy, así
# que no pueden mandar avances; y el router es event-driven, solo actúa cuando le
# llega un mensaje o un completion event. Resultado: Miguel percibe silencio y cree
# que el router "no respondió", aunque los ACKs salieron y los workers completaron.
#
# Este watchdog corre FUERA del router (como cron job de comando del Gateway), lee
# WORK_STATE.json y, para cada worker activo que lleva más de THRESHOLD_MIN minutos
# corriendo, manda a Signal una línea de avance directa (sin pasar por la sesión
# router, así que funciona aunque el router esté ocupado). Dedupe por CID para no
# repetir: notifica al cruzar el umbral y luego, como mucho, cada REMIND_MIN min.
# Zombie-detection (fix 2026-11-03, CID-56217040): si un worker supera ZOMBIE_MIN
# minutos activo, se asume que murió sin llamar a work-state.sh complete; se manda
# UN aviso especial pidiendo marcarlo como completo y luego no se notifica más.
# Workers bloqueados (fix 2026-12-03, CID-NOTIF-BLOCKED): los CIDs en
# blocked_workers (estado creado con work-state.sh block) NO reciben el ping de
# "sigue en curso": están detenidos esperando respuesta de Miguel y ese ping sería
# falso progreso. En su lugar reciben un aviso 🛑 distinto: inmediato al detectar
# el bloqueo (sin umbral, porque una pregunta sin responder es acción pendiente de
# Miguel, no trabajo en curso) y luego recordatorio cada BLOCKED_REMIND_MIN min.
# La detección de zombies NO aplica a los bloqueados: un bloqueo puede durar horas
# legítimamente porque depende de que Miguel conteste.
#
# Registro como cron del Gateway (ver scripts/README o PENDIENTES del repo
# agents-remote-enablement):
#   openclaw cron add --name router-watchdog --every 2m \
#     --command '/Users/sssllc/.openclaw/workspace/scripts/router-watchdog.sh' \
#     --best-effort-deliver --description 'Visibilidad de workers >3min a Signal'
#
# Uso manual / prueba:
#   scripts/router-watchdog.sh            # envía si corresponde
#   scripts/router-watchdog.sh --dry-run  # imprime lo que enviaría, sin enviar

set -u

DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

THRESHOLD_MIN=3          # avisar cuando un worker lleva más de N minutos corriendo
REMIND_MIN=5             # no repetir el aviso del mismo worker antes de N minutos
ZOMBIE_MIN=90            # pasados N minutos el worker se trata como posible zombie:
                         # un aviso especial único y luego silencio (fix 2026-11-03,
                         # CID-56217040: CID-46021030 murió sin llamar a
                         # work-state.sh complete y el watchdog notificó 2.5+ horas)
BLOCKED_REMIND_MIN=15    # cadencia del recordatorio para workers bloqueados
                         # (primer aviso inmediato, sin umbral)
WORK_STATE="$HOME/.openclaw/workspace/WORK_STATE.json"
STATE_FILE="$HOME/.openclaw/workspace/memory/router-watchdog-state.json"
LOG_FILE="$HOME/.openclaw/workspace/memory/router-watchdog.log"
# El Gateway corre este cron con delivery=announce, que entregaría el stdout al
# canal. Por eso los logs operativos van al LOG_FILE y stdout se mantiene vacío:
# así "announce" no tiene texto final que mandar y el único mensaje a Signal es el
# que el script envía explícitamente con `openclaw message send`.
log() { echo "$(date '+%Y-%m-%dT%H:%M:%S%z') $*" >>"$LOG_FILE"; }
SIGNAL_TARGET="${SIGNAL_TARGET:-+1XXXXXXXXXX}"   # ADAPTAR MacM4: numero E.164 de Miguel que recibe los avisos
SIGNAL_CHANNEL="signal"
OPENCLAW_BIN="$(command -v openclaw || echo "$HOME/.npm-global/bin/openclaw")"

[ -f "$WORK_STATE" ] || { log "no WORK_STATE.json"; exit 0; }

# Python decide a quién avisar y actualiza el estado de dedupe. Imprime una línea
# por aviso pendiente, con formato: MIN<TAB>CID<TAB>texto a enviar.
OUTPUT=$(/usr/bin/python3 - "$WORK_STATE" "$STATE_FILE" "$THRESHOLD_MIN" "$REMIND_MIN" "$ZOMBIE_MIN" "$BLOCKED_REMIND_MIN" <<'PYEOF'
import json, os, sys
from datetime import datetime, timezone

work_state, state_file, thr_min, remind_min, zombie_min, blocked_remind_min = (
    sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]),
    int(sys.argv[6]))

def parse_ts(s):
    # started_at/blocked_at traen offset tipo -0500. strptime con %z lo maneja en
    # 3.7+; fromisoformat solo acepta -05:00 antes de 3.11.
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            ts = datetime.strptime(s, fmt)
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            return ts
        except Exception:
            pass
    return None

try:
    ws = json.load(open(work_state))
except Exception:
    sys.exit(0)

active = ws.get("active_workers") or []
blocked = ws.get("blocked_workers") or []
now = datetime.now(timezone.utc)

state = {}
if os.path.exists(state_file):
    try:
        state = json.load(open(state_file))
    except Exception:
        state = {}

active_cids = set()
out = []
for w in active:
    cid = w.get("cid")
    task = (w.get("task") or "").strip()
    started = w.get("started_at")
    if not cid or not started:
        continue
    active_cids.add(cid)
    st = parse_ts(started)
    if st is None:
        continue
    elapsed_min = (now - st).total_seconds() / 60.0
    if elapsed_min < thr_min:
        continue
    prev = state.get(cid, {})
    last_notified = prev.get("last_notified_min", -1)
    mins = int(round(elapsed_min))
    # Detección de zombies: pasado zombie_min, el worker probablemente murió sin
    # llamar a work-state.sh complete. Un solo aviso especial y después silencio
    # total para ese CID (el flag zombie_notified lo silencia en corridas futuras).
    if elapsed_min >= zombie_min:
        if prev.get("zombie_notified"):
            continue
        out.append(
            f"{mins}\t{cid}\t⚠️ {cid} lleva {mins}m — posible zombie: {task}. "
            f"Si ya terminó o murió, márcalo con: scripts/work-state.sh complete {cid} \"zombie\". "
            f"No volveré a avisar de este CID.")
        state[cid] = {"last_notified_min": elapsed_min, "zombie_notified": True}
        continue
    # avisar al cruzar el umbral, y luego no más seguido que cada remind_min min.
    if last_notified >= 0 and (elapsed_min - last_notified) < remind_min:
        continue
    out.append(f"{mins}\t{cid}\t⏳ {cid} sigue en curso ({mins}m): {task}")
    state[cid] = {"last_notified_min": elapsed_min}

# Workers BLOQUEADOS: aviso 🛑 inmediato (sin umbral) y recordatorio cada
# blocked_remind_min. Sin ping ⏳ (sería falso progreso) y sin zombie-detection
# (el bloqueo puede durar horas legítimamente). El dedupe usa la clave propia
# blocked_last_min, distinta de last_notified_min: al pasar de activo a bloqueado
# (o al revés) el dict de estado del CID se reemplaza entero, así que el aviso del
# estado nuevo se dispara en vez de quedar suprimido por el dedupe del anterior.
for w in blocked:
    cid = w.get("cid")
    task = (w.get("task") or "").strip()
    question = (w.get("question") or "").strip() or task
    blocked_at = w.get("blocked_at") or w.get("started_at")
    if not cid or not blocked_at:
        continue
    active_cids.add(cid)  # conserva su estado de dedupe en la limpieza de abajo
    bt = parse_ts(blocked_at)
    if bt is None:
        continue
    elapsed_min = (now - bt).total_seconds() / 60.0
    mins = int(round(elapsed_min))
    prev = state.get(cid, {})
    last_blocked = prev.get("blocked_last_min", -1)
    if last_blocked >= 0 and (elapsed_min - last_blocked) < blocked_remind_min:
        continue
    out.append(
        f"{mins}\t{cid}\t🛑 {cid} está DETENIDO esperando tu respuesta ({mins}m): {question}")
    state[cid] = {"blocked_last_min": elapsed_min}

# limpiar estado de CIDs que ya no están activos ni bloqueados
for cid in list(state.keys()):
    if cid not in active_cids:
        del state[cid]

os.makedirs(os.path.dirname(state_file), exist_ok=True)
json.dump(state, open(state_file, "w"))

for line in out:
    print(line)
PYEOF
)

[ -z "$OUTPUT" ] && exit 0

echo "$OUTPUT" | while IFS=$'\t' read -r mins cid msg; do
    [ -z "$cid" ] && continue
    if [ "$DRY_RUN" = "1" ]; then
        echo "[dry-run] -> $SIGNAL_CHANNEL $SIGNAL_TARGET :: $msg"
    else
        "$OPENCLAW_BIN" message send --channel "$SIGNAL_CHANNEL" --target "$SIGNAL_TARGET" --message "$msg" >/dev/null 2>&1 \
            && log "avisado $cid (${mins}m)" \
            || log "FALLO al enviar aviso de $cid"
    fi
done
