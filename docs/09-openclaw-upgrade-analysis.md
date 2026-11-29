# Análisis de Actualización OpenClaw
## 2026.7.1-2 → 2026.11.12

Fecha de análisis: 2026-11-29
Analizado por: Agente Mac M4 (Fable 5), CID=16132901
Fuentes: 34 changelogs oficiales (raw.githubusercontent.com/openclaw/openclaw/main/CHANGELOG/), docs oficiales (docs/start/wizard.md, docs/concepts/multi-agent.md), docs locales de la versión instalada.

---

## Versiones

| | Versión |
|---|---|
| Instalada | 2026.7.1-2 |
| Última estable | 2026.11.12 |
| Beta disponible | 2026.12.1-beta.2 |
| Versiones entre medio | 34 releases (2026.8.1 → 2026.11.12), incluidas 4 de seguridad (10.6, 10.8, 10.9, 11.3) |

---

## Modo "Agente Central + Sub-Agentes"

### Qué es
Es el **team preset** de OpenClaw: un agente coordinador ("chief of staff") más especialistas (researcher, writer, reviewer), cada uno como agente completo y aislado (workspace, session store e identidad propios). El coordinador es el único punto de contacto con el humano: delega trabajo acotado a los especialistas vía el mecanismo de subagentes, verifica sus resultados y reporta un resultado coherente. Los especialistas tienen `allowAgents: []`, así que la delegación es estrictamente de un nivel.

### En qué versión apareció
**2026.9.5.** Del changelog: "guided setup for your own team of specialist agents... Start with a chief of staff, researcher, writer and reviewer" (PR #145712 "Create agents from roles or a team preset"). El routing multi-agente ya existía antes (los docs de 2026.7.1 tienen `concepts/multi-agent.md`), pero el wizard con la opción de equipo es nuevo de 9.5 y sigue presente en 11.x/12.x. La pregunta que vio Miguel en la otra laptop ("One agent" vs "A small team: a chief of staff plus specialists") es exactamente esta opción.

### Cómo funciona / se configura
- Onboarding: elegir la opción de equipo, o `openclaw onboard --team`.
- Instalación existente: `openclaw agents team create` (con Gateway detenido); opciones `--coordinator`, `--prefix`, `--workspace-root`.
- Config resultante (docs/concepts/multi-agent.md):

```json5
agents: {
  entries: {
    coordinator: { subagents: { allowAgents: ["researcher","writer","reviewer"], delegationMode: "prefer" } },
    researcher: { subagents: { allowAgents: [] } },
    writer:     { subagents: { allowAgents: [] } },
    reviewer:   { subagents: { allowAgents: [] } },
  },
}
```

- `allowAgents` es el control duro (a qué agentes puede spawnear el coordinador); `delegationMode: "prefer"` es guía de prompt, no un scheduler.
- Los contratos de rol viven en el AGENTS.md de cada agente; las instrucciones de rol exigen aprobación humana antes de envíos externos, publicaciones, compras, borrados o cambios en producción.

### Diferencia vs modo actual
Es la misma forma arquitectónica que el setup hecho a mano (router de Signal + workers vía sessions_spawn), pero productizada: se podría bindear Signal al coordinador y tener el equivalente de fábrica. Lo que NO trae: la disciplina operativa custom (CID, WORK_STATE.json, router-watchdog, checkpoints, candado de pantalla, selección de modelo por tabla). El preset da el aislamiento y el cableado; la capa de supervisión seguiría siendo nuestra.

### Relevancia para Miguel
Media. No reemplaza el router actual uno a uno, pero dos features que llegaron junto con él sí son directamente útiles al setup actual:
- **`completionTarget: "parent"`** (9.5): el padre revisa en privado el resultado del subagente y puede pedir más trabajo antes de que nada llegue al canal. Evita que chatter crudo de workers llegue a Signal.
- **Preferencias de comunicación entre sesiones** (10.10): Always/Ask/Never por conversación para mensajes inter-sesión.

---

## Features nuevas de alto impacto

| Feature | Versión | Por qué importa aquí |
|---|---|---|
| `completionTarget: "parent"` en spawn (revisión privada del resultado del worker) | 2026.9.5 | El router puede filtrar/verificar antes de reenviar a Signal |
| Team preset / onboarding multi-agente | 2026.9.5 | Versión de fábrica del patrón router+workers |
| Atomic Updates (ensayar la versión candidata antes de activarla) | 2026.9.5 | Updates futuros mucho más seguros |
| Aprobaciones de automatización "approve once" por operación exacta | 2026.8.1 | Menos fricción para el watchdog y crons |
| Búsqueda de conversaciones pasadas | 2026.8.1 | Recall operativo sin memory_search |
| Swarm (subagentes paralelos acotados) on by default | 2026.9.2 | Fan-out nativo sin scripts |
| Cold storage de historiales grandes + opción PostgreSQL | 2026.11.5 | Sesiones largas del router dejan de engordar el SQLite activo |
| `sessions_create` (sesiones independientes persistentes) | 2026.11.5 | Workers de larga vida sin padre bloqueado |
| Monitoreo de heap Prometheus + alerta de presión sostenida | 2026.11.5 | Encaja directo con el stack Grafana existente |
| Deep Research (reportes citados multi-fuente, on by default) | 2026.11.10 | Research delegado de fábrica |
| Browser handoff "Take control"/"Release control" | 2026.11.10 | Formaliza el flujo "Miguel hace el login/captcha" sin hacks |
| Exec durable en background que sobrevive restarts del Gateway | 2026.11.10 | Resuelve la regla "procesos que deben sobrevivir al turno" |
| Goals con continuación automática | 2026.11.10 | El agente sigue tomando turnos hasta cerrar el goal |
| Update schedules automáticos (`update.auto.schedule`) | 2026.11.10 | Mantenerse al día sin saltos de 4 meses |
| Screenshots de tabs en background en Chrome HEADED sin robar foco | 2026.11.9 | Elimina el robo de foco mientras Miguel mira la pantalla |

Modelos: Claude Opus 5.5 (9.6), Sonnet 5.5 (9.7), Haiku 5.5 (9.9, se vuelve el alias `haiku` y el utility model de Anthropic), GPT-6.x, Gemini 4 Argon. Los aliases ruedan: pinear versiones explícitas si se quiere estabilidad.

---

## Cambios que podrían romper el setup actual

| Cambio | Versión | Impacto en setup de Miguel | Acción requerida |
|---|---|---|---|
| Node mínimo 24.16+/26.1+ (luego 24.22.1+/26.12.1+) | 9.3, 10.6 | Node actual es v26.3.0 → por debajo de 26.12.1 | **Actualizar Node ANTES de OpenClaw** (riesgo de truncación SQLite si no) |
| Upgrade escalonado obligatorio: formatos retirados exigen pasar por 2026.9.5 (+`doctor --fix`) y estados JSON retirados por 2026.9.7 | 10.5 | Venimos de 7.1: aplica | Ruta 7.1 → 9.5 → 9.7 → 10.x → 11.12, con `doctor --fix` en cada escala |
| Schema de DB one-way: 21 (9.5), 24→25 (10.5), cold storage (11.5) | 9.5/10.5/11.5 | Sin backup no hay rollback | Backup verificado (SQLite + WAL) + copia de openclaw.json antes de cada escala |
| Claude CLI managed pasa a la superficie de tools de OpenClaw: deja de cargar CLAUDE.md, hooks, plugins, auto-memory y MCP propios de Claude; 1 sesión nativa fresca por conversación al upgradear | 10.7 (y de nuevo 11.10 con WebSearch nativo) | TODO el fleet corre claude-cli; el auto-memory de Claude Code (MEMORY.md del proyecto) deja de inyectarse igual | Verificar tras upgrade; `plugins.entries.anthropic.config.managedNativeTools` para reactivar tools nativas |
| Heartbeat → Automations (migración) | 11.5 | HEARTBEAT.md y config de heartbeat | Dejar que el updater migre; revisar destinos de entrega |
| Skill Workshop pasa a plugin bundled; key `skills.workshop` retirada rompe `/update` hasta `doctor --fix` | 11.10/11.11 | Usamos skill_workshop | `doctor --fix` obligatorio; config queda en `plugins.entries.skill-workshop.config` |
| Tasks y TaskFlow REMOVIDOS (paneles, APIs, webhooks) | 9.7 | Skills `taskflow` y `taskflow-inbox-triage` del catálogo | Migrar a subagentes/`runId`; `doctor --fix` |
| `doctor --json` devuelve exit codes distintos de cero en más casos | 11.1 | Scripts que envuelvan doctor | Actualizar scripts |
| SIGUSR1 pasa a debugger; restart = SIGUSR2 | 9.6 | Si algún script/LaunchAgent señaliza el Gateway | Usar `openclaw gateway restart` |
| Endurecimiento de exec allowlists (test/`[`, env-changing, `env -S`) | 11.3/11.6/11.9 | Comandos que corrían sin prompt pueden empezar a pedir aprobación | Revisar allowlist del router tras upgrade |
| Daemon de Signal con entorno restringido (no hereda proxy/trust-store/wrappers) | 11.3 | Solo si el daemon usa env custom (no parece) | Verificar |
| Defaults de visibilidad entre sesiones ampliados (`tools.sessions.visibility`) | 8.2/9.2 | Workers ven más sesiones por defecto | Fijar `tree`/`agent` si se quiere acotar |
| Reset de sesión: ya NO hay reset implícito diario/idle sin política | 8.1 | Si el router dependía del reset diario | Fijar política explícita de reset |
| Dreaming, self-learning y recall de conversaciones ON por defecto; Skill Workshop aplica sin prompt | 8.1 | Comportamiento de memoria menos determinista | Revisar y apagar lo no deseado (`skills.workshop.approvalPolicy: "pending"`) |
| Providers desagregados a plugins (iMessage, Mistral, etc.); OpenProse removido; `codex/*`→`openai/*` | 8.1 | Bajo (no usamos esos providers) | `doctor --fix` |
| Cron: jobs sin cuenta guardada deben seleccionar `model@profile` explícito | 10.10/11.2 | router-watchdog y demás crons | `doctor --fix` registra la cuenta; verificar jobs |
| Log file se mueve al state directory en setups con state dir separado | 11.6 | Colectores de logs externos | Verificar rutas |
| ~45 migraciones de aliases de config con fecha 2026-11-29 (incl. `agents.defaults.model`, `memory.search`, heartbeat top-level, dmPolicy/allowFrom, sender keys `e164:` en approvals) | 11.12 | openclaw.json usa varios de estos | `doctor --fix` las migra; revisar diff de config |
| Compaction checkpoints retirados (`sessions.compaction.list/branch/restore`) | 9.6 | No los usamos | Ninguna |
| Haiku 5.5 = alias `haiku` y utility default | 9.9 | Tabla de modelos del router usa ID explícito de Haiku 4.5 → sin impacto | Pinear IDs explícitos (ya se hace) |

Nota sobre `outputLimits`: la key de config no cambió en ninguna versión. Al contrario, 10.2/10.8/11.6 arreglan exactamente la familia de fallas "turn output exceeded limit" (reportes finales perdidos en streams largos de claude-cli, fail-fast en vez de colgarse ~15 min, retry que puede reanudar tras output-limit en el primer turno).

---

## Mejoras de estabilidad relevantes

Las fallas que hoy golpean este setup tienen fixes acumulados directos:

1. **Entrega de resultados de subagentes** (la causa raíz de los "zombies" del WORK_STATE): cientos de fixes en 9.x-11.x. Resultados de hijos ya no se pierden al terminar el turno del padre (11.4), se recuperan tras restart del Gateway (10.5, 11.6, 11.7), el padre es notificado si el hijo muere en un crash (11.12), respuestas de subagentes CLI llegan completas y no truncadas (9.8/9.9), resultados exactamente una vez (9.8).
2. **claude-cli**: recuperación de context-exhaustion en sesión fresca (7.1+), `contextTokens` alimenta el auto-compactor nativo de Claude Code (8.1), turnos siguen vivos durante compaction nativa silenciosa (9.7), modelos del catálogo hosted reciben su ventana de contexto REAL en vez de 128k/200k (11.8/11.11: afecta directo la matemática del checkpoint-al-75% del context-watchdog, que hoy sobreestima por asumir 200k).
3. **Signal**: mensajes buffereados ya no se saltan tras reconexión (11.4), reconexión automática de conexiones muertas (11.5), approvals respondibles mientras el turno espera (11.12), controles stop/status responsivos durante turnos activos (8.1).
4. **Cron**: un job viejo ya no interrumpe ni desarma los tools de una conversación más nueva en la misma sesión (9.9: exactamente el perfil de riesgo de un watchdog cada 2 min), jobs aislados con NO_REPLY que spawnean subagentes fire-and-forget ya no entran en error backoff (11.8), one-shot ya no queda colgado hasta timeout tras retorno del hijo (11.11).
5. **Memoria/OOM**: indexación de historiales grandes con menos RAM (11.1-11.4), compaction de sesiones grandes medida por tamaño real serializado (11.11), budgets de exec cuentan páginas compartidas una sola vez (11.12), Doctor ya no puede truncar MEMORY.md (11.4, con copias de recuperación).
6. **Updates**: Atomic Updates con estado candidato (9.5), rollback y recuperación de updates interrumpidos endurecidos release tras release, directorio propio por release (11.10).

---

## Recomendación

### ¿Actualizar a 2026.11.12?
**Veredicto: Sí, con precauciones (upgrade escalonado y supervisado).**

**Riesgos principales:**
1. **Salto de 4 meses con 3 migraciones de schema one-way** (9.5, 10.5, 11.5): sin backup verificado en cada escala no hay vuelta atrás. 10.5 además exige explícitamente pasar por 9.5 y 9.7 viniendo de versiones con formatos retirados.
2. **Cambio de superficie claude-cli (10.7/11.10)**: cada conversación existente arranca una sesión nativa fresca de Claude Code en su primer turno post-upgrade, y deja de cargar CLAUDE.md/hooks/auto-memory nativos. El comportamiento de los agentes puede cambiar sutilmente (11.7 además quita la guía de coding por defecto de Claude Code). Hay que re-validar el router y los workers tras el salto.
3. **Defaults nuevos que relajan control**: visibilidad de sesiones ampliada, Swarm/delegación recursiva on, dreaming/self-learning/recall on, Skill Workshop auto-apply. Cada uno tiene opt-out, pero hay que fijarlos explícitamente en openclaw.json o el comportamiento cambia solo.
4. Endurecimiento de exec approvals (11.3/11.6): comandos que hoy corren sin prompt pueden empezar a pedir aprobación y romper automatizaciones silenciosamente.

**Beneficios principales:**
1. Decenas de fixes que apuntan exactamente a los dolores documentados de este setup: workers zombie (entrega de resultados de subagentes), pérdida de mensajes de Signal, crons que pisan conversaciones, "turn output exceeded limit", OOM en indexación, ventana de contexto real para el watchdog de contexto.
2. 4 releases de seguridad pendientes (10.6, 10.8, 10.9, 11.3: remediación eMudhra, sandbox escapes, exposición de credenciales). Quedarse en 7.1 es quedarse sin esos parches.
3. Features que formalizan lo que hoy es artesanal: `completionTarget:"parent"`, exec durable que sobrevive restarts, browser handoff para logins de Miguel, Atomic Updates, update schedules, heap metrics para Grafana.
4. Cold storage: las sesiones eternas del router dejan de engordar la DB activa.

**Plan de actualización seguro:**
1. Backup completo: `openclaw.json`, `~/.openclaw` (estado + DBs SQLite CON archivos WAL), workspace `memory/`, y anotar la versión exacta instalada (2026.7.1-2) para poder restaurar con build igual.
2. Actualizar Node a ≥26.12.1 (hoy: 26.3.0).
3. Escala 1: actualizar a **2026.9.5** → `openclaw doctor --fix` → smoke test (Signal ACK, spawn de un worker, cron watchdog, memory_search).
4. Escala 2: actualizar a **2026.9.7** → `doctor --fix` (retiro de Tasks/TaskFlow, Tool Search) → smoke test.
5. Escala 3: actualizar a **2026.11.12** (pasa por las migraciones de 10.5/10.7/11.5/11.10) → `doctor --fix` → revisar el diff de openclaw.json que dejaron las ~45 migraciones de aliases.
6. Post-upgrade, fijar explícitamente: `tools.sessions.visibility` (acotar), Swarm/delegación recursiva (si no se quieren), dreaming/self-learning/recall (apagar lo no deseado), `skills.workshop.approvalPolicy: "pending"` → ahora bajo `plugins.entries.skill-workshop.config`, política de reset de sesión del router, y revisar exec allowlists y los crons (`model@profile`).
7. Re-validar los scripts propios: work-state.sh (sin cambios esperados), router-watchdog.sh (verificar que `openclaw cron`/sesiones siguen respondiendo igual), context-watchdog.sh (recalibrar: con 11.11 OpenClaw conoce la ventana real de Fable/Opus, el % deja de estar sobreestimado), cualquier wrapper de `doctor --json` (exit codes nuevos).
8. Ventana de ejecución: hacerlo con Miguel disponible y sin workers activos (cap a 0), porque cada conversación claude-cli resetea su sesión nativa en el primer turno post-upgrade.

Esfuerzo estimado del upgrade completo con validación: una sesión de trabajo dedicada (2-4 horas), la mayor parte en smoke tests y revisión del diff de config, no en los updates en sí.

### ¿Considerar beta 2026.12.1?
**Veredicto: No recomendado.** El salto estable ya cruza 3 migraciones de schema y 2 cambios de superficie de claude-cli; agregar una beta encima suma riesgo sin un feature identificado que la justifique. Reevaluar cuando 2026.12.x sea estable, idealmente ya con `update.auto.schedule` activado para no volver a acumular 4 meses.

---

## Preguntas abiertas

1. **¿Adoptar el team preset o mantener el router artesanal?** El preset da aislamiento por agente de fábrica, pero la capa de supervisión (CID, WORK_STATE, watchdog, candado de pantalla) seguiría siendo custom. Posible camino medio: mantener el router y adoptar solo `completionTarget:"parent"` y las preferencias de comunicación inter-sesión.
2. **Efecto exacto de 10.7 sobre el auto-memory de Claude Code** (el MEMORY.md de `~/.claude/projects/...` que hoy se inyecta): los changelogs dicen que managed turns dejan de cargarlo; hay que verificar en la práctica qué memoria ve cada worker tras el upgrade.
3. **¿El router-watchdog como cron sobrevive la migración Heartbeat→Automations sin cambios?** Es cron puro (no heartbeat), así que en principio sí, pero validar en la escala 3.
4. **Skills `taskflow`/`taskflow-inbox-triage` del catálogo**: confirmar si algo los usa antes de 9.7 (donde TaskFlow desaparece).
5. Las fechas de deprecación 2026-11-29 (hoy) son "compatibility review dates": los shims siguen; confirmar en 2026.12.x cuándo se vuelven removals reales.
