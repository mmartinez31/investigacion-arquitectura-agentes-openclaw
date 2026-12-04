# cid-dispatcher — despacho determinista por CID para OpenClaw

Plugin externo de OpenClaw que saca al "router LLM" de la ruta de entrada de
Signal. Todo lo que antes dependía de que un modelo
siguiera `AGENTS.md` (asignar el CID, mandar el ACK, elegir worker y modelo, recordar qué
sesión es de qué CID, reenviar el resultado) ahora es código.

Probado en OpenClaw **2026.11.12** (Node 26.13.1, macOS, runtime `claude-cli`
con login nativo de Claude Code). v1.0.0: 2026-11-29. v1.1.0: 2026-11-30
(selección de modelo y nivel de razonamiento por mensaje; workers lanzados con el CLI).
**v1.2.0: 2026-11-30** (regla de Miguel, CID-78435149): el modelo lo especifica
siempre Miguel en el mensaje; sin modelo el plugin lo pide en vez de adivinar
(`requireExplicitModel`). Razonamiento por defecto `medium`; nunca high salvo
petición explícita (`defaultThinking`).

---

## 1. Problema que resuelve

Antes (router LLM, sesión `agent:router:signal:direct:<tel>`):

| Síntoma | Causa |
|---|---|
| ACK tardaba 8–22 s (hasta 60–280 s en días malos) | El ACK lo escribía Sonnet tras 3–5 llamadas a herramientas (`ToolSearch`, `work-state check`, `sessions_list`, `sessions_spawn`). |
| Mensajes en fila: el segundo esperaba al primero | La sesión del router procesa un turno a la vez. |
| El resultado salía con el CID de otro mensaje | El router quitaba el `CID=` al reescribir el resultado y el estampador anterior rellenaba con el *último CID entrante*. |
| Responder citando un CID viejo abría una tarea nueva | No existía ningún mapeo CID → sesión. |
| Formato de ACK/relay variable, `sessions_yield` pese a la regla "NO yield" | Dependía de que el modelo obedeciera `AGENTS.md`. |
| (v1.0) Todo corría en Sonnet 4.6 salvo prefijo `opus:` al inicio | El plugin solo reconocía un prefijo fijo; no había criterio por tarea ni nivel de razonamiento. |

Ahora (plugin):

| Medición en vivo | Valor |
|---|---|
| Latencia del ACK | **0.3–0.9 s** (2026-11-29 y 2026-11-30) |
| Mensajes seguidos | Se despachan en paralelo, cada uno con su worker |
| CID del relay | Siempre el del run que terminó |
| Cita a un CID | Continúa la **misma sesión** del worker (contexto intacto) y hereda su modelo |
| Modelo / razonamiento | Directiva en cualquier parte del mensaje, o clasificación por reglas (ver §2.1) |

---

## 2. Arquitectura

```
Signal (Miguel) ──► signal-cli ──► Gateway OpenClaw
                                      │
                                      ▼  hook before_dispatch (antes de cualquier modelo)
                               ┌──────────────────────────┐
                               │   cid-dispatcher         │
                               │ 1. CID = últimos 8       │
                               │    dígitos del ts        │
                               │ 2. ¿cita un CID=?        │──► sí: mismo CID, misma sesión, modelo heredado
                               │ 3. modelo + thinking     │──► model-select.js (directiva › prefijo › heredado › reglas)
                               │ 4. openclaw agent        │──► sesión agent:router:subagent:cid-<dígitos>
                               │    --model --thinking    │    (proceso CLI, bloquea hasta terminar)
                               │ 5. return ACK            │──► Signal en <1 s
                               └──────────┬───────────────┘
                                          │ (asíncrono; el CLI devuelve JSON al terminar)
                                          ▼
                               result.payloads[].text ──► `openclaw message send --channel signal --target <tel>`
                                                          "[CID=CID-xxxxxxxx] <resultado>"
```

### 2.1 Selección de modelo y nivel de razonamiento (`model-select.js`)

Orden de decisión, determinista y sin llamadas a ningún LLM (el ACK sigue en < 1 s):

| # | Fuente | Ejemplos que reconoce | Qué hace |
|---|---|---|---|
| 1 | **Directiva en cualquier parte del texto** | `usa opus 4.8`, `procesalo con opus 4.8 medium`, `… con fable`, `en sonnet, rápido`, `opus 5 high`, `(opus 4-8 alto)`, `thinking alto`, `razonamiento: medium` | Familia (`opus|sonnet|fable|haiku`) + versión opcional (`4.8`, `4-8`, `5`) + nivel opcional (`off|minimal|low|medium|high|xhigh|max|ultra` o `bajo|medio|alto|máximo|rápido`). La frase **se quita** del texto que recibe el worker. Versión inexistente → default de la familia y aviso en el ACK (`no tengo Opus 5.1, uso Opus 4.8`). Familia no permitida (haiku) → perfil `light` y aviso. |
| 2 | Prefijo legado `opus:` / `sonnet:` / `fable:` | `opus: revisa mi salud` | Compatibilidad con v1.0. |
| 3 | **Heredado** (continuación por cita) | — | Mismo modelo y nivel del CID original (`work-state.sh lookup`). Una directiva nueva en la continuación gana. |
| 4 | **Sin modelo (regla de Miguel 2026-11-30, `requireExplicitModel: true` por defecto)** | — | El mensaje no dice qué modelo usar y no hereda uno (no es continuación). El plugin **NO despacha ni adivina**: responde pidiendo el modelo (`❓ … no dice qué modelo usar …`) y termina. Solo si `requireExplicitModel: false` cae a la clasificación por reglas: `heavy` (Opus 4.8) por adjuntos, texto > `heavyMinChars` (350), ≥ 2 preguntas o señales de análisis; si no `light` (Sonnet 4.6). |

**Razonamiento (regla de Miguel 2026-11-30, CID-78435149):** el nivel por defecto es
`defaultThinking` (`medium`). Un modelo pedido sin nivel corre en `medium`. **NUNCA** se
usa high (ni xhigh/max) salvo que Miguel lo pida con un nivel explícito en el mensaje
(`opus 4.8 high`, `thinking alto`…).

El ACK dice qué eligió y por qué: `Lo trabaja Opus 4.8 (medium, pedido)` /
`Opus 4.8 (high, pedido)` (nivel explícito) / `Opus 4.8 (medium, heredado)`. Si falta el
modelo: `❓ … No proceso este mensaje porque no dice qué modelo usar …`.

**Por qué el worker se lanza con el CLI y no con `api.runtime.subagent.run`.** Validado en
`dist/server-plugins-*.mjs` de 2026.11.12: `subagent.run` reenvía al método `agent` solo
`sessionKey, message, deliver, provider, model, extraSystemPrompt, promptMode, lane, cwd,
lightContext, idempotencyKey` — **no `thinking`**. Una directiva `/think:<nivel>` dentro del
mensaje tampoco sirve: por esa ruta llega literal al modelo (probado: aparece en la sesión de
Claude CLI y el `effort` no cambia). `openclaw agent --thinking <nivel>` sí llega: la sesión de
Claude CLI registra `"effort":"low|medium|high"` y el nivel queda guardado en la entrada de
sesión (`thinkingLevel`). El CLI corre el run en el mismo Gateway (mismas herramientas y MCP),
bloquea hasta terminar y devuelve el texto final en JSON, lo que además simplifica el relay.

### Piezas y por qué

| Pieza | Decisión | Por qué |
|---|---|---|
| **Hook `before_dispatch`** | Reclama el mensaje con `{handled:true, text:ACK}` | Es el único hook que corre *antes* del modelo y puede responder. La sesión del router nunca ejecuta un turno, así que queda libre. (Verificado en `dist/dispatch-from-config-*.mjs`.) |
| **Sesión por CID** | `agent:router:subagent:cid-<8 dígitos>` | El vínculo CID→sesión es el nombre: nada puede olvidarlo. Continuar = mandar a esa clave. |
| **Lanzador** | `openclaw agent --agent router --session-key … --model … --thinking … --timeout <maxRunMs/1000> --json -m <brief>` vía `execFile` (sin shell) | Única ruta de plugin que fija el nivel de razonamiento por run (ver arriba). El proceso no se espera para el ACK; el ACK sale antes. |
| **Modelo** | `model-select.js` (§2.1) | Determinista. Se descartó clasificar con un LLM porque añadía 2–5 s y otro punto de fallo; Haiku no está en `modelPolicy.allow`. |
| **Relay** | JSON del CLI (`result.payloads[].text`, o `meta.finalAssistantVisibleText`) → `openclaw message send` con 3 reintentos | No se usa `completionDelivery:"current-requester"` porque entrega al **router LLM** como turno de completion (volvería a reescribir y a perder el CID). |
| **Adjuntos (`MEDIA:`)** | El plugin extrae las líneas `MEDIA:<ruta>` de la respuesta, resuelve la ruta contra `~/.openclaw/workspace`, comprueba que el archivo exista y lo manda con `openclaw message send --media <ruta absoluta>` (un adjunto por mensaje; el primero con el texto). Rutas fuera del workspace quedan como texto `📎 archivo no adjuntable…` | Verificado 2026-11-30 (CID-71602683): una línea `MEDIA:` dentro de `--message` no adjunta de forma fiable (relativa → se descarta en silencio; fuera del workspace → `path-not-allowed` y se pierde todo el envío). `--media` con ruta absoluta dentro del workspace sí entrega (`kind: media`). El brief le dice al worker que copie a `~/.openclaw/workspace/outbox/` y use `MEDIA:outbox/<archivo>`. |
| **`WORK_STATE.json`** | `register` al lanzar, `bind` CID→sesión+modelo+thinking, `complete` al terminar; todo desde el plugin | `router-watchdog` sigue funcionando y las continuaciones heredan el modelo. Si el envío a Signal falló, el `complete` lleva `[NO ENTREGADO A SIGNAL]`. |
| **Persistencia** | `memory/cid-dispatcher-state.json` con jobs en vuelo y en cola | Los procesos CLI mueren con el Gateway. En `gateway_start`, si la sesión del CID ya tiene respuesta, se relaya; si no, se avisa `⚠️ El worker se interrumpió por un reinicio` y se cierra en WORK_STATE. La cola también se avisa. |
| **`message_sending`** | Solo normaliza `cid: 123` → `CID=CID-123`. **Nunca inventa un CID.** | Regla: sin CID es mejor que CID equivocado. |
| **Degradación** | Cualquier excepción antes de lanzar → `return undefined` (no manejado) | El mensaje sigue por la ruta normal (router LLM). Nunca se pierde un mensaje. |
| **Cap de workers** | `maxWorkers` (3) con cola en memoria + archivo | El ACK sale igual (`⏳ … en cola`). |

### Qué recibe el hook (campos usados)

Del evento: `channel`, `isGroup`, `senderId`, `content`, `timestamp`, `messageId`,
`replyToIsQuote`, `replyToBody`, y, si existen, `attachments`/`media` (cuentan como señal `heavy`).
Del contexto: `channelId`, `senderId`.

Limitación de Signal: el plugin de Signal **no expone el id del mensaje citado**
(`replyToId` es el timestamp del mensaje nuevo). Por eso la continuación se detecta
leyendo `CID=CID-xxxxxxxx` en el **texto citado**. Funciona cuando se cita un
mensaje del bot (ACK o resultado). Citar un mensaje propio no trae CID → tarea nueva.

---

## 3. Instalación repetible en otra máquina

### 3.1 Requisitos

- OpenClaw ≥ 2026.11.x con el canal Signal funcionando y el agente que atenderá
  (aquí `router`) configurado.
- `jq` (lo usa `scripts/work-state.sh`).
- El CLI `openclaw` resoluble desde el gateway (ver `openclawBin`).
- `~/.openclaw/workspace/scripts/work-state.sh` con `bind <cid> <sessionKey> [modelo] [thinking]` y
  `lookup` (versión 2026-11-30 de este repo).
- Todos los modelos del catálogo en `agents.defaults.modelPolicy.allow`.

### 3.2 Archivos

```
~/agents-remote-enablement/plugins/cid-dispatcher/
├── index.js                    # el plugin (ESM, sin dependencias)
├── model-select.js             # selección de modelo/thinking (funciones puras)
├── test/model-select.test.mjs  # node --test test/   (17 casos)
├── openclaw.plugin.json        # manifiesto + configSchema
├── package.json                # 1.1.0
└── README.md                   # este documento
```

Copiar la carpeta tal cual. No necesita `npm install`. Probar: `node --test test/`.

### 3.3 Configuración de OpenClaw (`~/.openclaw/openclaw.json`)

Aplicar con `openclaw config patch` (valida el esquema antes de escribir; el
gateway recarga el plugin en caliente, sin reinicio). **Orden importante al actualizar
de v1.0 a v1.1:** primero `openclaw plugins reload cid-dispatcher` (para que el Gateway cargue
el nuevo `configSchema`), después el patch; si no, el patch se rechaza con
`must not have additional properties: "models"`.

```json5
// cid-dispatcher.patch.json5
{
  plugins: {
    load: { paths: ["/Users/<usuario>/agents-remote-enablement/plugins/cid-dispatcher"] },
    entries: {
      "cid-dispatcher": {
        enabled: true,
        config: {
          agentId: "router",                        // agente dueño de las sesiones de worker
          allowFrom: ["+1XXXXXXXXXX", "uuid:…"],    // remitentes atendidos (los mismos de channels.signal.allowFrom)
          maxWorkers: 3,
          openclawBin: "/Users/<usuario>/.npm-global/bin/openclaw",  // ruta real del CLI en esa máquina
          models: {
            catalog: {
              opus:   { default: "4.8", versions: { "4.8": "anthropic/claude-opus-4-8", "4.7": "anthropic/claude-opus-4-7", "4.6": "anthropic/claude-opus-4-6", "5": "anthropic/claude-opus-5" } },
              sonnet: { default: "4.6", versions: { "4.6": "anthropic/claude-sonnet-4-6" } },
              fable:  { default: "5",   versions: { "5": "anthropic/claude-fable-5" } },
            },
            requireExplicitModel: true,         // regla de Miguel 2026-11-30: sin modelo en el mensaje, pedirlo (no adivinar)
            defaultThinking: "medium",          // nivel por defecto; nunca high salvo petición explícita
            heavy: { model: "anthropic/claude-opus-4-8", thinking: "medium" },  // solo se usa si requireExplicitModel=false
            light: { model: "anthropic/claude-sonnet-4-6", thinking: "medium" }, // solo se usa si requireExplicitModel=false
            heavyMinChars: 350,
          },
        },
        subagent: {   // ya no se usa para lanzar (v1.1 usa el CLI); se mantiene alineado con el catálogo
          allowModelOverride: true,
          allowedModels: ["anthropic/claude-sonnet-4-6", "anthropic/claude-opus-4-8", "anthropic/claude-opus-4-7", "anthropic/claude-opus-4-6", "anthropic/claude-opus-5", "anthropic/claude-fable-5"]
        }
      }
    }
  },
  agents: { defaults: { subagents: { archiveAfterMinutes: 1440 } } }   // ventana de continuación: 24 h (default 60 min)
}
```

```bash
openclaw config patch --file cid-dispatcher.patch.json5 --replace-path plugins.load.paths --replace-path plugins.entries.cid-dispatcher.subagent.allowedModels --dry-run
openclaw config patch --file cid-dispatcher.patch.json5 --replace-path plugins.load.paths --replace-path plugins.entries.cid-dispatcher.subagent.allowedModels
openclaw plugins reload cid-dispatcher
openclaw plugins list | grep cid-dispatcher          # debe decir "enabled"
grep "cid-dispatcher v1.2.0 registrado" ~/.openclaw/logs/openclaw-$(date +%F).log
mkdir -p ~/.openclaw/workspace/outbox                # carpeta para adjuntos de los workers
```

Notas:
- `defaultModel`/`modelAliases` (v1.0) siguen aceptándose: `defaultModel` pasa a ser `models.light.model` si no se define.
- El aviso `[plugins] OpenClaw can't verify where this plugin came from` es normal para
  plugins cargados por `plugins.load.paths`.
- Tras editar `index.js` o `model-select.js`: `openclaw plugins reload cid-dispatcher`.

### 3.4 `AGENTS.md` del workspace

Añadir al inicio de la sección "Router como Host" el aviso de que el despacho lo
hace el plugin y que los pasos del router quedan como respaldo (texto exacto en
`~/.openclaw/workspace/AGENTS.md`, 2026-11-29). Quitar cualquier regla que pida al
worker llamar a `work-state.sh` o al router hacer `bind`: lo hace el plugin.

### 3.5 Verificación (criterios de aceptación)

1. Mandar dos mensajes seguidos por Signal → dos ACKs `✅ Recibido. CID=…` en < 3 s,
   cada uno con su CID y modelo. En el log: `cid-dispatcher: nuevo CID-… model=… thinking=… source=… inflight=2`.
2. Cada resultado llega como `[CID=…] …` con el CID de **su** mensaje. En el log:
   `cid-dispatcher: enviado a <tel>`.
3. Citar un resultado y preguntar algo → `↪️ Continúo CID=… en el mismo worker` y la
   respuesta usa el contexto anterior; `Modelo: … (heredado)`.
4. `scripts/work-state.sh lookup CID-…` muestra `session_key`, `model` y `thinking`.
5. `/status` u otro comando con `/` sigue llegando al flujo normal (el plugin lo cede).
6. Mensaje con directiva en medio (`… procesalo con opus 4.8 medium …`) → ACK `Opus 4.8 (medium, pedido)`;
   en la sesión de Claude CLI del worker (`~/.claude/projects/-Users-<usuario>--openclaw-workspace/*.jsonl`)
   aparece `"effort":"medium"` y el texto del worker no contiene la directiva.
7. Mensaje de análisis sin directiva (`Audita … en Teams y Outlook`) → `Opus 4.8 (high, auto: …)`;
   consulta simple (`qué hora es`) → `Sonnet 4.6 (low, auto: …)`.

---

## 4. Operación

| Qué | Cómo |
|---|---|
| Ver despachos | `grep cid-dispatcher ~/.openclaw/logs/openclaw-$(date +%F).log` |
| Estado de workers | `scripts/work-state.sh list` / `lookup <CID>` |
| Jobs en vuelo / en cola | `cat ~/.openclaw/workspace/memory/cid-dispatcher-state.json` |
| Forzar modelo o nivel | Escribir en el mensaje, donde sea: `usa opus 4.8`, `con fable`, `opus 5 high`, `thinking alto`, `en sonnet, rápido` |
| Cambiar de modelo a mitad de una tarea | Citar el ACK/resultado y escribir la directiva (`ahora con opus 4.8 high`): la misma sesión sigue con el modelo nuevo |
| Probar la selección sin Signal | `cd plugins/cid-dispatcher && node --test test/` |
| Reenviar un resultado perdido | `openclaw agent --session-key agent:router:subagent:cid-<dígitos> -m "Repite tu última respuesta empezando con [CID=CID-<dígitos>]" --deliver --reply-channel signal --reply-to <tel>` |
| Desactivar (volver al router LLM) | `openclaw config set plugins.entries.cid-dispatcher.enabled false` |

### Mensajes de log

- `nuevo CID-x -> agent:… model=… thinking=… source=directive|prefix|inherited|auto (motivo)`: despacho aceptado.
- `continuación CID-x -> …`: cita reconocida.
- `enviado a <tel> (N chars)`: relay entregado.
- `envío a Signal falló (intento n/3): …`: revisar `openclawBin` y que el gateway esté arriba.
- `líneas MEDIA: con ruta no permitida convertidas a texto; reintento`: el worker intentó adjuntar fuera del workspace.
- `… se interrumpió por el reinicio del Gateway`: el proceso CLI murió con el Gateway; Miguel recibió el aviso.
- `before_dispatch falló, cedo al flujo normal: …`: el mensaje fue al router LLM; ver la causa.

---

## 5. Limitaciones conocidas

- La continuación requiere citar un mensaje **del bot**. Signal no entrega el id del mensaje citado.
- Si la sesión del CID fue archivada/borrada (más de `archiveAfterMinutes`), el plugin la recrea
  con el mismo CID y avisa `↪️ Retomo CID=… con un worker nuevo`.
- El relay usa el CLI `openclaw message send` (≈2–5 s por envío).
- Cada worker es un proceso `openclaw agent` (Node) vivo mientras dura la tarea; con `maxWorkers: 3`
  son como mucho 3 procesos extra.
- Un reinicio del Gateway mata los workers en vuelo; el plugin avisa y hay que citar el CID para retomar.
- La clasificación por reglas es heurística: se afina editando `heavyKeywords`/`lightKeywords`/`heavyMinChars`
  en config. Una directiva explícita siempre gana.
- Adjuntar archivos solo funciona desde el workspace del agente (no existe `mediaAccess.localRoots` en 2026.11.12).
- Grupos de Signal y otros canales no se atienden (siguen por el flujo normal).

---

## 6. Historial

- **2026-11-30** v1.2.0 (regla de Miguel, CID-78435149). `requireExplicitModel` (default `true`):
  un mensaje que no especifica modelo y no hereda uno (no es continuación) ya no se clasifica por
  reglas; el plugin responde pidiendo el modelo y no despacha. `defaultThinking` (default `medium`):
  un modelo pedido sin nivel corre en `medium`; nunca se usa high salvo nivel explícito en el
  mensaje. `heavy`/`light` pasan a `medium` y solo se usan como fallback con `requireExplicitModel:
  false`. Tests: 19 casos (`node --test test/`).

- **2026-11-30** v1.1.0. `model-select.js`: directivas de modelo/nivel en cualquier parte del mensaje,
  herencia en continuaciones, clasificación por reglas (heavy = Opus 4.8/high, light = Sonnet 4.6/low).
  Workers lanzados con `openclaw agent --model --thinking --json` (única vía con nivel de razonamiento;
  verificado con `"effort"` en la sesión de Claude CLI). Relay desde el JSON del CLI, 3 reintentos,
  conversión de `MEDIA:` no permitidas a texto. `work-state.sh bind` guarda `thinking`; `lookup` lo muestra.
  Estado persistido incluye la cola; tras reinicio se avisa en vez de esperar un run muerto.
- **2026-11-29** v1.0.0. Primera versión; sustituye al plugin `cid-stamper` (2026-10), eliminado del repo
  el mismo día. Prueba en vivo: 3 mensajes, ACK en 0.35–0.5 s, relays correctos, continuación
  por sesión verificada. Bug corregido durante la prueba: el CLI exige `--target`, no `--to`.

## Feedback 2026-12-02: el texto del mensaje se perdía al pedir el modelo (fix obligatorio, aplicar también en la MacM4)

Incidente real (M1, CID-23370884): Miguel mandó instrucciones sin nombrar modelo. El branch
`needs-model` de `before_dispatch` respondió pidiendo el modelo y DESCARTÓ el texto original.
Cuando Miguel contestó solo con "opus 5" (citando el ask), el dispatcher lanzó el worker con el
placeholder "(sin texto adicional: aplica el modelo pedido a la tarea en curso)" sobre una sesión
nueva y vacía: el worker terminó sin respuesta y las instrucciones se perdieron.

Fix (commit en rama `m1/pending-text-fix`, implementado primero en la M1):

- `pending-text.js`: store `cid -> { text, to, ts }` con TTL de 6 h, persistido en el stateFile
  (`pending` en saveState/loadState, restaurado en gateway_start).
- En `needs-model`: se guarda el texto COMPLETO antes de pedir el modelo; el ask ack ahora dice
  "Guardé tu mensaje completo... al recibirlo proceso tu mensaje guardado".
- Al llegar la respuesta con el modelo: `takePending` recupera el texto (1) por match exacto de
  CID cuando Miguel cita el ask, o (2) sin cita, si el mensaje trae SOLO el modelo y existe
  exactamente UN pendiente de ese remitente. Con ambigüedad no adivina. `mergeUserText` combina
  el pendiente con cualquier texto extra que venga junto al modelo.
- Tests: `test/pending-text.test.mjs` (8 tests, incluye el escenario literal del incidente).

Para instalar en otra máquina: traer estos 3 archivos (index.js con los 6 puntos de cableado,
pending-text.js, test/pending-text.test.mjs), `node --check index.js`, `node --test test/`
(27/27) y reinicio supervisado del gateway para recargar el plugin.
