## Visibilidad de workers de larga duración (router-watchdog, 2026-10-30)

Fuente: diagnóstico CID-64947689. El `scripts/router-watchdog.sh` corre como cron del Gateway (`openclaw cron`, job `router-watchdog`, cada 2 min) FUERA de la sesión router. Lee `WORK_STATE.json` y, por cada worker activo que lleva más de 3 min corriendo, manda a Signal una línea de avance directa (`openclaw message send --channel signal`), sin pasar por la sesión router, así que funciona aunque el router esté ocupado o entre turnos. Dedupe por CID (`memory/router-watchdog-state.json`): avisa al cruzar el umbral y luego, como mucho, cada 5 min. Esto convierte la regla de visibilidad en un mecanismo real en lugar de una aspiración (reemplaza el self-report por minuto de los subagentes, que es inimplementable porque no tienen `sessions_send`).

Workers bloqueados (fix 2026-12-03, CID-NOTIF-BLOCKED): los CIDs en `blocked_workers` (estado creado con `scripts/work-state.sh block`) NO reciben el ping de "⏳ sigue en curso", porque están detenidos esperando respuesta de Miguel y ese ping sería progreso falso. En su lugar el watchdog manda `🛑 <CID> está DETENIDO esperando tu respuesta (Nm): <pregunta>`: el primer aviso sale inmediato al detectar el bloqueo (sin esperar el umbral de 3 min, porque una pregunta sin responder es acción pendiente de Miguel, no trabajo en curso) y el recordatorio se repite cada 15 min (`BLOCKED_REMIND_MIN=15`). La detección de zombies a los 90 min NO aplica a los bloqueados: un bloqueo puede durar horas legítimamente porque depende de que Miguel conteste. El dedupe distingue el aviso de progreso del de bloqueo, así que pasar de activo a bloqueado (o al revés) dispara el aviso del estado nuevo en vez de quedar suprimido. Registro del cron:

```
openclaw cron add --name router-watchdog --every 2m \
  --command '/Users/sssllc/.openclaw/workspace/scripts/router-watchdog.sh' \
  --best-effort-deliver
```

