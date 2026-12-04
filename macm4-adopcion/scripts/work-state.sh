#!/usr/bin/env bash
# work-state.sh — Registro de estado compartido entre workers del router.
#
# Da a cada worker conciencia de lo que otros workers están haciendo o ya
# terminaron, para evitar duplicar trabajo. El estado vive en WORK_STATE.json
# (al lado del workspace). Todas las escrituras serializan con un lock atómico
# basado en mkdir (flock NO existe en macOS por defecto).
#
# Operaciones:
#   register <cid> <task_description>   registra un worker activo al inicio
#   complete <cid> <result_summary>     mueve el worker (activo o bloqueado) a completado
#   block    <cid> <pregunta_o_razon>    mueve el worker de activo a bloqueado (espera respuesta de Miguel)
#   unblock  <cid>                      devuelve el worker bloqueado a activo (Miguel ya respondió)
#   check    <task_pattern>             lista activos/completados que casan (regex, case-insensitive)
#   list                                imprime el estado actual legible
#   bind     <cid> <sessionKey> [modelo]  asocia el CID con la sesión del worker (childSessionKey)
#   lookup   <cid>                      imprime sessionKey/modelo/tarea/resumen del CID (exit 3 si no hay)
#
# Convenciones:
#   - El CID es la clave de correlación (p. ej. CID-00641131). Un register con un
#     CID ya activo actualiza su descripción en vez de duplicarlo.
#   - complete sobre un CID desconocido igual crea la entrada completada (no falla),
#     para no perder el registro si el register se saltó. block hace lo mismo: sobre
#     un CID desconocido crea la entrada bloqueada igual.
#   - Un WORK_STATE.json sin la clave blocked_workers es válido: todos los comandos
#     la tratan como arreglo vacío (retrocompatibilidad).
#   - completed_tasks se poda a las 50 entradas más recientes.
#   - Todas las fechas en ISO-8601 local.

set -euo pipefail

WORKSPACE="/Users/sssllc/.openclaw/workspace"
STATE_FILE="$WORKSPACE/WORK_STATE.json"
LOCK_DIR="$WORKSPACE/.work-state.lock"
MAX_COMPLETED=50
LOCK_TIMEOUT=30   # segundos máximos esperando el lock

die() { echo "work-state: $*" >&2; exit 1; }

now_iso() { date +"%Y-%m-%dT%H:%M:%S%z"; }

ensure_state() {
  if [ ! -f "$STATE_FILE" ]; then
    printf '{\n  "version": 1,\n  "active_workers": [],\n  "completed_tasks": [],\n  "last_updated": ""\n}\n' > "$STATE_FILE"
  fi
}

acquire_lock() {
  local waited=0
  until mkdir "$LOCK_DIR" 2>/dev/null; do
    # Roba locks huérfanos (>2 min) para no quedar bloqueado si un worker murió.
    if [ -d "$LOCK_DIR" ]; then
      local age
      age=$(( $(date +%s) - $(stat -f %m "$LOCK_DIR" 2>/dev/null || echo 0) ))
      if [ "$age" -gt 120 ]; then
        rmdir "$LOCK_DIR" 2>/dev/null || true
        continue
      fi
    fi
    waited=$((waited + 1))
    [ "$waited" -ge "$LOCK_TIMEOUT" ] && die "timeout esperando el lock ($LOCK_DIR)"
    sleep 1
  done
}

release_lock() { rmdir "$LOCK_DIR" 2>/dev/null || true; }

# Escribe el JSON pasado por stdin de forma atómica al STATE_FILE.
write_state() {
  local tmp="$STATE_FILE.tmp.$$"
  cat > "$tmp"
  mv -f "$tmp" "$STATE_FILE"
}

cmd_register() {
  local cid="$1" desc="$2"
  [ -n "$cid" ] || die "register requiere <cid>"
  [ -n "$desc" ] || die "register requiere <task_description>"
  ensure_state
  acquire_lock
  trap release_lock EXIT
  jq \
    --arg cid "$cid" \
    --arg desc "$desc" \
    --arg ts "$(now_iso)" '
      .active_workers = ((.active_workers // []) | map(select(.cid != $cid)))
        + [{cid: $cid, task: $desc, started_at: $ts}]
      | .last_updated = $ts
    ' "$STATE_FILE" | write_state
  release_lock; trap - EXIT
  echo "registrado: $cid -> $desc"
}

cmd_complete() {
  local cid="$1" summary="$2"
  [ -n "$cid" ] || die "complete requiere <cid>"
  [ -n "$summary" ] || die "complete requiere <result_summary>"
  ensure_state
  acquire_lock
  trap release_lock EXIT
  jq \
    --arg cid "$cid" \
    --arg summary "$summary" \
    --arg ts "$(now_iso)" '
      ( ((.active_workers // []) + (.blocked_workers // [])) | map(select(.cid == $cid)) | .[0] ) as $w
      | .active_workers = ((.active_workers // []) | map(select(.cid != $cid)))
      | .blocked_workers = ((.blocked_workers // []) | map(select(.cid != $cid)))
      | .completed_tasks = ( [{
            cid: $cid,
            task: ($w.task // "(sin registro previo)"),
            summary: $summary,
            started_at: ($w.started_at // null),
            completed_at: $ts
          }] + (.completed_tasks // []) )[0:'"$MAX_COMPLETED"']
      | .last_updated = $ts
    ' "$STATE_FILE" | write_state
  release_lock; trap - EXIT
  echo "completado: $cid -> $summary"
}

cmd_block() {
  local cid="$1" question="$2"
  [ -n "$cid" ] || die "block requiere <cid>"
  [ -n "$question" ] || die "block requiere <pregunta o razón del bloqueo>"
  ensure_state
  acquire_lock
  trap release_lock EXIT
  jq \
    --arg cid "$cid" \
    --arg q "$question" \
    --arg ts "$(now_iso)" '
      ( (.active_workers // []) | map(select(.cid == $cid)) | .[0] ) as $w
      | .active_workers = ((.active_workers // []) | map(select(.cid != $cid)))
      | .blocked_workers = ((.blocked_workers // []) | map(select(.cid != $cid)))
        + [{
            cid: $cid,
            task: ($w.task // "(sin registro previo)"),
            started_at: ($w.started_at // $ts),
            blocked_at: $ts,
            question: $q
          }]
      | .last_updated = $ts
    ' "$STATE_FILE" | write_state
  release_lock; trap - EXIT
  echo "bloqueado: $cid -> $question"
}

cmd_unblock() {
  local cid="$1"
  [ -n "$cid" ] || die "unblock requiere <cid>"
  ensure_state
  acquire_lock
  trap release_lock EXIT
  jq \
    --arg cid "$cid" \
    --arg ts "$(now_iso)" '
      ( (.blocked_workers // []) | map(select(.cid == $cid)) | .[0] ) as $w
      | .blocked_workers = ((.blocked_workers // []) | map(select(.cid != $cid)))
      | .active_workers = ((.active_workers // []) | map(select(.cid != $cid)))
        + [{
            cid: $cid,
            task: ($w.task // "(sin registro previo)"),
            started_at: ($w.started_at // $ts)
          }]
      | .last_updated = $ts
    ' "$STATE_FILE" | write_state
  release_lock; trap - EXIT
  echo "desbloqueado: $cid -> activo de nuevo"
}

cmd_check() {
  local pattern="$1"
  [ -n "$pattern" ] || die "check requiere <task_pattern>"
  ensure_state
  echo "== Workers ACTIVOS que casan con: /$pattern/i =="
  jq -r --arg p "$pattern" '
    (.active_workers // [])
    | map(select((.task | test($p; "i")) or (.cid | test($p; "i"))))
    | if length == 0 then "  (ninguno)"
      else .[] | "  [\(.cid)] \(.task)  (desde \(.started_at))" end
  ' "$STATE_FILE"
  echo "== Workers BLOQUEADOS (esperando respuesta de Miguel) que casan con: /$pattern/i =="
  jq -r --arg p "$pattern" '
    (.blocked_workers // [])
    | map(select((.task | test($p; "i")) or (.cid | test($p; "i")) or (.question | test($p; "i"))))
    | if length == 0 then "  (ninguno)"
      else .[] | "  [\(.cid)] \(.task)  (bloqueado desde \(.blocked_at)) — pregunta: \(.question)" end
  ' "$STATE_FILE"
  echo "== Tareas COMPLETADAS que casan con: /$pattern/i =="
  jq -r --arg p "$pattern" '
    (.completed_tasks // [])
    | map(select((.task | test($p; "i")) or (.summary | test($p; "i")) or (.cid | test($p; "i"))))
    | if length == 0 then "  (ninguna)"
      else .[] | "  [\(.cid)] \(.task) -> \(.summary)  (\(.completed_at))" end
  ' "$STATE_FILE"
}

cmd_list() {
  ensure_state
  echo "== WORK STATE ($STATE_FILE) =="
  echo "last_updated: $(jq -r '.last_updated // "(nunca)"' "$STATE_FILE")"
  echo "-- Activos --"
  jq -r '
    (.active_workers // [])
    | if length == 0 then "  (ninguno)"
      else .[] | "  [\(.cid)] \(.task)  (desde \(.started_at))" end
  ' "$STATE_FILE"
  echo "-- Bloqueados (esperando respuesta de Miguel) --"
  jq -r '
    (.blocked_workers // [])
    | if length == 0 then "  (ninguno)"
      else .[] | "  [\(.cid)] \(.task)  (bloqueado desde \(.blocked_at)) — pregunta: \(.question)" end
  ' "$STATE_FILE"
  echo "-- Completados (más recientes primero) --"
  jq -r '
    (.completed_tasks // [])
    | if length == 0 then "  (ninguno)"
      else .[0:15][] | "  [\(.cid)] \(.task) -> \(.summary)  (\(.completed_at))" end
  ' "$STATE_FILE"
}

# Mapa CID -> sesión del worker. Vive en .sessions (aparte de completed_tasks,
# así no se pierde con la poda). Se poda a las MAX_SESSIONS más recientes.
MAX_SESSIONS=200
cmd_bind() {
  local cid="$1" key="$2" model="${3:-}" thinking="${4:-}"
  [ -n "$cid" ] || die "bind requiere <cid>"
  [ -n "$key" ] || die "bind requiere <sessionKey>"
  ensure_state
  acquire_lock
  trap release_lock EXIT
  jq --arg cid "$cid" --arg key "$key" --arg model "$model" --arg thinking "$thinking" --arg ts "$(now_iso)" '
      .sessions = ((.sessions // {}) + {($cid): {session_key: $key, model: $model, thinking: $thinking, bound_at: $ts}})
      | .sessions = (.sessions | to_entries | sort_by(.value.bound_at) | reverse | .[0:'"$MAX_SESSIONS"'] | from_entries)
      | .last_updated = $ts
    ' "$STATE_FILE" | write_state
  release_lock; trap - EXIT
  echo "vinculado: $cid -> $key ${model:+($model)}"
}

cmd_lookup() {
  local cid="$1"
  [ -n "$cid" ] || die "lookup requiere <cid>"
  ensure_state
  jq -r --arg cid "$cid" '
    (.sessions // {})[$cid] as $s
    | ((.active_workers // []) | map(select(.cid == $cid)) | .[0]) as $a
    | ((.completed_tasks // []) | map(select(.cid == $cid)) | .[0]) as $c
    | if $s == null and $a == null and $c == null then empty else
      "cid: \($cid)",
      "session_key: \($s.session_key // "(sin vincular)")",
      "model: \(($s.model // "") | if . == "" then "(desconocido)" else . end)",
      "thinking: \(($s.thinking // "") | if . == "" then "(default)" else . end)",
      "estado: \(if $a then "activo" elif $c then "completado" else "desconocido" end)",
      "task: \(($a // $c).task // "(sin registro)")",
      "summary: \($c.summary // "")"
      end
  ' "$STATE_FILE" | grep . || { echo "work-state: CID $cid no encontrado" >&2; exit 3; }
}

main() {
  local op="${1:-}"; shift || true
  case "$op" in
    register) cmd_register "${1:-}" "${2:-}" ;;
    complete) cmd_complete "${1:-}" "${2:-}" ;;
    block)    cmd_block "${1:-}" "${2:-}" ;;
    unblock)  cmd_unblock "${1:-}" ;;
    check)    cmd_check "${1:-}" ;;
    list)     cmd_list ;;
    bind)     cmd_bind "${1:-}" "${2:-}" "${3:-}" "${4:-}" ;;
    lookup)   cmd_lookup "${1:-}" ;;
    *) die "uso: work-state.sh {register <cid> <desc>|complete <cid> <resumen>|block <cid> <pregunta>|unblock <cid>|check <patrón>|list|bind <cid> <sessionKey> [modelo] [thinking]|lookup <cid>}" ;;
  esac
}

main "$@"
