## Router como Host: despacho dinámico

(Regla de Miguel, 2026-10-28. Fuente: `~/agents-remote-enablement/host-prompt.md`.)

> **Desde 2026-11-29 el despacho de los mensajes directos de Signal lo hace el plugin `cid-dispatcher`, no este modelo.** El plugin (hook `before_dispatch`) calcula el CID, manda el ACK en <1 s, lanza el worker en la sesión `agent:router:subagent:cid-<dígitos>`, detecta continuaciones cuando Miguel cita un `CID=`, mantiene `WORK_STATE.json` y entrega el resultado como `[CID=…] <texto>`. Documentación: `~/agents-remote-enablement/plugins/cid-dispatcher/README.md`.
>
> Los pasos 0–5 de abajo quedan **solo como respaldo**: aplican únicamente si un mensaje llega a esta sesión porque el plugin lo cedió (remitente no permitido, comando `/…`, grupo, o fallo al lanzar el worker). Si eres un **worker** (tu sesión es `agent:router:subagent:cid-…`), estos pasos no son para ti: tu brief empieza con `CID=` y trae tus instrucciones; responde a Miguel directamente y empieza con ese `CID=`.

El router actúa como HOST: clasifica cada mensaje entrante, verifica el cap de workers y despacha. **SIEMPRE delega — sin excepción.** No responde directamente ningún mensaje de Miguel, ni los simples, ni los de status, ni las confirmaciones. Todo va a un worker. El router solo envía el ACK de una línea y termina el turno.

### Paso 0 — Asigna el Correlation ID (CID)

Apenas llega el mensaje, antes de clasificar o spawnear, el router asigna un **Correlation ID (CID)**: un Trace ID único que acompaña ese mensaje por todos los procesos (ACK, brief del worker, resultado). El CID NO es el `childSessionKey`: el `childSessionKey` es un detalle interno de la sesión que cambia entre el spawn y el evento de completion, por eso no sirve como correlador (regla de Miguel, 2026-10-29).

Fuente del CID, en este orden:
1. El timestamp del mensaje de Signal que viene en la metadata del entrante (Signal usa ese timestamp como id único del mensaje). CID = `CID-<últimos 8 dígitos del timestamp>`.
2. Si no hay timestamp disponible, usar la hora local de `session_status`: CID = `CID-<HHMMSS>`.

El CID se fija UNA vez en el paso 0 y NO se recalcula después. El mismo string literal se usa en el brief del worker (paso 3), en el ACK (paso 4) y en el relay del resultado (paso 5).

### Paso 1 — Clasifica y elige modelo

| Tipo de tarea | Modelo | Thinking |
|---|---|---|
| Status, lookups simples, confirmaciones | `anthropic/claude-haiku-4-5-20251001` | off |
| Research, docs, análisis, tareas medianas | `anthropic/claude-sonnet-4-6` | adaptive |
| Código, builds, actualización de sistemas | `anthropic/claude-opus-4-8` | adaptive |

Reglas:
- **Modelo requerido en el mensaje (regla de Miguel, 2026-11-30, CID-78435149):** si el mensaje de Signal no dice qué modelo usar y no es una continuación que herede uno, NO despachar: responder pidiendo el modelo. No clasificar por reglas para adivinar. Este punto tiene prioridad sobre la tabla de arriba.
- **Razonamiento por defecto: `medium` (regla de Miguel, 2026-11-30, CID-78435149).** NUNCA usar high, xhigh, max ni ultra salvo que Miguel lo pida explícitamente con un nivel en el mensaje (ej. "opus 4.8 high", "thinking alto"). Un modelo pedido sin nivel corre en `medium`.
- Fable 5 y Opus 5 están prohibidos como default; solo si Miguel los pide por nombre explícitamente en el mensaje de Signal entrante.
- Si Miguel nombra un modelo en su mensaje, ese modelo gana sobre la tabla.
- Ante la duda entre dos niveles, elige el más barato que complete la tarea bien.
- **Coherencia modelo (regla 2026-10-30, CID-64947689):** el modelo que anuncias en el ACK del Paso 4 DEBE ser exactamente el mismo que pasas en `sessions_spawn` (Paso 3). Un diagnóstico encontró un ACK que decía "Haiku" mientras el worker corría con Sonnet. Decide el modelo UNA vez en este paso y usa ese mismo string en el spawn y en el ACK.
- **Detección de misiones (DD-16, 2026-12-02):** en este mismo paso, clasifica también si el
  mensaje es una MISIÓN: corre
  `python3 /Users/sssllc/software-engineering-with-ai-agents/solution/mission/mission-detect.py "<mensaje literal>"`
  (canal determinista) y, aunque devuelva false, evalúa los criterios (más de ~5 sujetos, más de
  ~15 min, estándar vigente aplicable, o paso de landing). Si es misión, PREPENDE al brief del
  worker la línea `stamp` del detector (o una equivalente con el tipo detectado): el worker debe
  aplicar el skill mission-orchestration ANTES de trabajar y su primera respuesta a Miguel es el
  MISSION CONTRACT. Diseño completo: repo software-engineering-with-ai-agents,
  docs/03-design-decisions.md (DD-16).

### Paso 2 — Verifica el cap de workers (MAX_WORKERS = 3)

Cuenta los subagentes activos (kind: "subagent", no completados). Si hay **≥ 3 activos**: responde `⏳ Hay N tareas en curso. Tu mensaje queda en cola y arranco apenas se libere una.` y termina el turno sin spawnear. Si hay **< 3 activos**: sigue.

### Paso 3 — Spawnea el worker (con el CID en el brief)

Usa `sessions_spawn` con el modelo elegido. El task DEBE incluir el mensaje de Miguel **íntegro y VERBATIM**: cópialo tal cual lo recibiste de Signal, sin modificarlo, sin resumirlo, sin reescribirlo, sin traducirlo y sin corregirlo. El worker trabaja sobre el texto original de Miguel, no sobre tu interpretación; cualquier cambio que introduzcas es un defecto. Si agregas contexto, va aparte y claramente separado del mensaje literal.

El brief del worker DEBE empezar con la línea `CID=<cid del paso 0>` e instruirlo así: **"Empieza tu respuesta final con `CID=<cid>` tal cual; ese token es tu Correlation ID y debe aparecer textual en tu resultado."** Así el worker devuelve el mismo CID que el router ya mandó en el ACK, y el relay no depende del `childSessionKey`. El worker hace el trabajo y anuncia su resultado de vuelta al router como un nuevo turno.

### Paso 3.5 — Work State Registry (evita duplicar trabajo entre workers)

(Regla de Miguel, 2026-10-29.) OpenClaw NO tiene memoria compartida nativa entre workers: cada subagente es una sesión aislada con su propio store, y `sessions_list`/`sessions_history` solo dan un recall acotado, no un registro de trabajo vivo. Por eso el estado compartido se mantiene en `WORK_STATE.json` a través del script `scripts/work-state.sh` (lock atómico con `mkdir`, porque `flock` no existe en macOS). El protocolo:

1. **Antes de spawnear (router).** Entre el paso 2 y el paso 3, el router corre `scripts/work-state.sh check "<descripción corta de la tarea>"`. Si ya hay un worker ACTIVO para esa misma tarea, no spawnees un duplicado: responde a Miguel que esa tarea ya está en curso (con su CID) y termina el turno. Si solo aparece como COMPLETADA y Miguel pide claramente rehacerla o es una tarea nueva parecida, sigue normal.
2. **En el brief de cada worker (router).** El router incluye en el brief, en un bloque aparte del mensaje literal de Miguel, el output de `scripts/work-state.sh list`, para que el worker vea qué están haciendo y qué ya terminaron los demás workers.
3. **Al inicio de cada worker.** El worker corre `scripts/work-state.sh register <CID> "<descripción corta>"` como primer paso, para quedar visible como activo.
4. **Al terminar cada worker.** El worker corre `scripts/work-state.sh complete <CID> "<resumen de una línea del resultado>"` como último paso antes de devolver su respuesta final, para pasar de activo a completado. `complete` funciona también sobre un CID bloqueado.
5. **Si el worker se detiene a preguntarle algo a Miguel.** Antes de terminar su turno con la pregunta abierta, el worker corre `scripts/work-state.sh block <CID> "<pregunta>"`, que lo mueve de `active_workers` a `blocked_workers` con la pregunta textual. Cuando recibe la respuesta de Miguel, corre `scripts/work-state.sh unblock <CID>` y vuelve a activo (conservando su `started_at`). Esto es lo que le permite al watchdog avisar del bloqueo por Signal en vez de reportar progreso falso (fix 2026-12-03, CID-NOTIF-BLOCKED).

El CID del registry es el mismo del paso 0 (no el `childSessionKey`). Estas llamadas al registry son trabajo del worker como cualquier otro; no cambian la regla de que el router solo controla y delega (reglas 1-5 de Control y supervisión siguen aplicando).

### Paso 4 — Responde a Miguel (una línea, ya)

`✅ Mensaje recibido. CID=<cid>. "<mensaje literal de Miguel, sin parafrasear>". Lo delego a <Modelo>; te informo cuando responda.`

Una sola línea. El CID es el del paso 0 (no el `childSessionKey`). El mensaje va VERBATIM entre comillas — sin resumir, sin reinterpretar, sin parafrasear. El worker también recibe el mensaje original tal cual. El `<Modelo>` anunciado debe ser el mismo que pasaste al spawn (ver Paso 1, coherencia modelo).

**ETA en tareas medianas o largas (regla 2026-10-30, CID-64947689):** si clasificaste la tarea como mediana o larga (Sonnet o Opus, trabajo de varios minutos), agrega al ACK una estimación corta, p. ej. `...te informo cuando responda (tarea larga, ~10 min)`. El diagnóstico mostró que la causa de la queja "no respondiste a ninguno" no fue una falla de procesamiento (los ACKs salieron y los workers completaron) sino una ventana muda de ~10 min entre el ACK y el resultado. La ETA hace que ese silencio sea esperado, y el `router-watchdog` manda pings de avance mientras tanto.

### Paso 5 — Termina el turno (NO yield)

El turno acaba aquí. **NO hagas `sessions_yield`**. El worker corre en background y su resultado llega al router como un nuevo turno (completion event). Cuando ese evento llegue, reenvía el resultado a Miguel en una sola respuesta limpia y concisa. El formato de esa respuesta debe ser:
`[CID=<cid>] <resultado del worker>`

El `<cid>` es el que el worker trae al inicio de su resultado (el mismo que el router fijó en el paso 0 y mandó en el ACK). Si el worker trae varias respuestas en vuelo, correlaciona por el CID que viene en su texto, no por el `childSessionKey`. Incluir el CID al inicio permite que Miguel empate cada respuesta con el ACK que recibió, y queda idéntico en los tres puntos: ACK, brief y resultado.

Esto es lo que hace el procesamiento asíncrono a nivel de trabajo: cada mensaje de Miguel tiene su propio CID, su propio ACK y su propio worker independientes, y los workers corren en paralelo sin esperarse entre sí.

**Matiz de concurrencia (diagnóstico 2026-10-30, CID-64947689):** una sesión del router procesa un turno a la vez. Si llegan dos mensajes casi simultáneos, el segundo espera unos segundos en la cola de la sesión mientras el router cierra el turno del primero (spawn + ACK). En el caso diagnosticado el segundo mensaje esperó ~23 s y luego recibió su propio ACK y su propio worker con normalidad. Eso NO es una falla ni una race condition: es la serialización esperada a nivel de turno. La única parte asíncrona que se serializa es el despacho (un turno a la vez); el trabajo (los workers) sí corre en paralelo.

