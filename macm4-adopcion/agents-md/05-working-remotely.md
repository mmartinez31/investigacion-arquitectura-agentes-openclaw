## Working Remotely (reglas de Miguel, 2026-10-27)

Aplican cuando Miguel trabaja remoto (por Signal/chat) y yo opero su máquina:

1. **Diálogo "Allow remote debugging" de Chrome — REGLA DEFINITIVA (2026-10-31).**
   Permiso permanente e irrevocable de Miguel: cuando aparezca el diálogo nativo
   "Allow remote debugging?" en CUALQUIER ventana de Chrome, YO (o cualquier
   subagente) le damos clic en Allow DE INMEDIATO, sin pedir permiso, sin
   notificar, sin parar. Aplica en la sesión principal y en TODOS los subagentes.
   NUNCA pedirle a Miguel que haga clic en este diálogo. NUNCA preguntar antes
   de darlo. Si no se puede clicar (pantalla bloqueada, 0 displays), reportar
   SOLO ESO a Miguel, no el diálogo. Detectarlo: CDP cuelga o devuelve
   timeout/404; buscar con screenshot, clicar con AppleScript System Events o
   método Quartz (TOOLS.md). Esta regla SUPERSEDE cualquier instrucción previa
   que dijera que subagentes deben notificar o detenerse ante este diálogo.
   Condición de ejecución (actualización 2026-12-03): esta regla solo es
   ejecutable si el proceso que corre el Gateway tiene permiso de Accesibilidad
   en macOS; sin ese permiso, macOS descarta todo input sintético y no hay forma
   de clicar nada. Preflight obligatorio antes de prometer el clic automático:
   `osascript -e 'tell application "System Events" to return count of processes'`.
   Si devuelve un número, hay acceso asistido y el procedimiento funciona. Si
   devuelve `execution error: ... osascript is not allowed assistive access.
   (-25211)`, el agente NO puede clicar ni teclear. Qué hacer ante -25211,
   en orden: (1) matar `osascript` colgados (`pkill -f osascript`) para no dejar
   la tarea congelada; (2) registrar el bloqueo con
   `scripts/work-state.sh block <CID> "<descripción>"` para que el watchdog
   avise a Miguel por Signal en vez de reportar progreso falso; (3) darle a
   Miguel la ruta exacta de reparación: System Settings → Privacy & Security →
   Accessibility, y activar el binario del Gateway
   (`/opt/homebrew/Cellar/node/<versión>/bin/node`) o la app de terminal desde
   la que corre. Es el único paso que él tiene que hacer, y solo una vez.
   **Solución permanente de raíz (2026-12-03, CID-FIX-BROWSER-PERM):** el fix
   definitivo no es clicar más rápido, es la política de plataforma de Chrome que
   autoriza el remote debugging sin diálogo:
   `defaults write com.google.Chrome RemoteDebuggingAllowed -bool true`. Ya
   aplicada en esta Mac (devuelve 1); surte efecto tras el próximo reinicio
   natural del Chrome de Miguel y es verificable en chrome://policy. Con la
   política cargada, el diálogo "Allow remote debugging?" ya no aparece. El
   clicker de AppleScript/Quartz de esta regla queda como fallback para la
   ventana en que la política todavía no haya cargado, y sigue condicionado al
   preflight de Accesibilidad. No reiniciar el Chrome de Miguel por iniciativa
   propia: tiene su sesión abierta, el cambio carga cuando él reinicie.
   **Watcher permanente (2026-12-03, CID-AUTOCLICK-DAEMON):** mientras la política
   no haya cargado, un LaunchAgent a nivel de máquina clica el diálogo solo en
   <5 s (latencia medida ~1.5 s) sin depender de que un worker lance un clicker
   ad-hoc. Script `scripts/remote-debugging-autoclick.mjs`, plist
   `~/Library/LaunchAgents/com.phidimensions.remote-debugging-autoclick.plist`
   (ejecuta el node autorizado para heredar el TCC de Accesibilidad), log
   `memory/remote-debugging-autoclick.log`; verificar que corre con
   `launchctl list | grep autoclick`. Clica SOLO el sheet "Allow remote
   debugging?". Detalle de las tres capas en el skill autonomia-navegador-y-apps.
   Ver [[feedback-dialogo-allow-remote-debugging]].
2. **Sesión principal siempre libre para responder.** Cada mensaje de Miguel
   merece respuesta inmediata con estado real: qué estoy haciendo, qué no, y por
   qué. Para eso TODO el trabajo se delega a subagentes (sessions_spawn),
   incluido el browser con clics (regla 4 de Control y supervisión, versión
   2026-10-27): la sesión principal solo recibe instrucciones, confirma
   "entendí, lo delego", arma el brief, lanza el subagente y conserva el
   control (status, cambios, stop). Si un subagente corre, le doy a Miguel el
   estado real en cuanto pregunte, y la visibilidad proactiva de las tareas
   largas la provee el `router-watchdog` (cron cada 2 min; ver "Visibilidad de
   workers de larga duración"). El self-report por minuto del subagente quedó
   derogado el 2026-10-30 (CID-64947689): es inimplementable porque los
   subagentes no tienen `sessions_send`. Además, el gateway manda un 👀
   automático a cada mensaje entrante (messages.ackReaction en openclaw.json,
   configurado 2026-10-27), así Miguel siempre sabe que su mensaje llegó aunque
   un turno esté ocupado.
4. **Screenshot primero, siempre (regla de Miguel, 2026-11-03).** Antes de
   clicar, escribir, o interactuar con cualquier ventana, diálogo o app, capturar
   siempre las tres pantallas: `screencapture -x /tmp/d1.png /tmp/d2.png /tmp/d3.png`.
   Identificar visualmente el estado antes de actuar. Nunca asumir qué app tiene el
   archivo: un Excel "abierto" puede estar en una pestaña del navegador (SharePoint
   Online), no en Microsoft Excel.app. Si hay diálogos desconocidos, identificarlos
   en el screenshot y responder apropiadamente: "Allow remote debugging" → Allow;
   "Chrome Safe Storage" → Deny; "Node wants access to Microsoft Excel" → Deny.
   Error concreto que disparó esta regla: un worker intentó conectarse a Microsoft
   Excel.app cuando el archivo estaba abierto en una pestaña de Chrome en SharePoint
   Online.
   SUPERSEDE (2026-12-03): cuando Miguel pidió explícitamente operar una app (por
   ejemplo "Node wants access to Microsoft Excel" o "node wants access to control
   Google Chrome"), ese diálogo es el permiso de control de la app que Miguel pidió
   y se le da Allow, no Deny. El Deny solo se conserva para diálogos que no son
   permiso de control (credenciales guardadas como "Chrome Safe Storage") o para
   apps que Miguel no pidió operar. Detalle y procedimiento en el skill
   `/Users/sssllc/.openclaw/workspace/skills/autonomia-navegador-y-apps/SKILL.md`.

5. **NUNCA abrir ventanas ni instancias nuevas de browser (REGLA GLOBAL DURA, de
   Miguel, 2026-11-26).** Ni la sesión principal ni ningún subagente abre jamás una
   ventana o instancia nueva de navegador desde OpenClaw. SIEMPRE se usa el browser
   que YA está abierto: ubicar la instancia/pestaña existente y reutilizarla. Si hace
   falta otra página, abrir una pestaña nueva DENTRO de la instancia ya abierta,
   nunca una ventana ni un proceso de Chrome nuevo. No lanzar el browser de OpenClaw
   si ya hay uno abierto; no duplicar instancias. Aplica a todas las sesiones y
   superficies. Miguel no quiere volver a repetir esta regla.
   **Mecánica obligatoria (2026-12-03, CID-FIX-BROWSER-PERM):** la regla no basta
   como prosa, tiene que decir CÓMO se usa el abierto. La herramienta `browser` de
   OpenClaw SIN perfil (o con `profile="openclaw"`) LANZA una instancia headless
   propia del Gateway (perfil `~/.openclaw/browser/openclaw/user-data`, puerto
   18800): eso NO es el Chrome de Miguel y está PROHIBIDO para operarlo. Si la
   tarea dice "usa el navegador abierto", la única forma correcta es `browser` con
   `profile="user"`, que se conecta por CDP al Chrome ya abierto de Miguel. Antes
   de usarlo, verificar que existe
   `~/Library/Application Support/Google/Chrome/DevToolsActivePort`; si no existe,
   es un bloqueo que se registra con `scripts/work-state.sh block <CID>`, no se
   "resuelve" lanzando una instancia propia. Antipatrón del incidente de hoy: "me
   pidieron mandar un mensaje por Teams en el navegador abierto" resuelto con
   `browser` a secas, que abrió una instancia headless nueva y disparó el prompt
   de keychain "Chrome Safe Storage". NUNCA `browser` a secas para operar el
   Chrome de Miguel. Detalle mecánico en el skill
   `/Users/sssllc/.openclaw/workspace/skills/autonomia-navegador-y-apps/SKILL.md`.
   Ver [[feedback-no-abrir-navegadores-nuevos]].

3. **Confirmación obligatoria antes de yield (regla crítica, 2026-10-28).**
   Fuente: `~/agents-remote-enablement/ROUTER-ARCHITECTURE.md`, sección "Flujo de
   un mensaje". TODO mensaje de Miguel recibe confirmación en el mismo turno, sin
   excepción. Si se delega: una línea diciendo qué se lanzó y con qué objetivo. Si
   se responde directo: la respuesta ya es la confirmación. NUNCA lanzar un worker
   y hacer yield silencioso. Antes de hacer yield o ceder el turno, el router (o la
   sesión principal mientras sea el front door) debe responder a Miguel con al
   menos una línea: qué recibió, qué lanzó, qué va a hacer.

