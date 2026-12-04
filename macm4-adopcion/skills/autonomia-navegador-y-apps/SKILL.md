---
name: "autonomia-navegador-y-apps"
description: "Cuando Miguel pide una actividad en el navegador, Chrome, Teams, Outlook, Excel, LinkedIn u otra app de su Mac (clic, pantalla, ventana, mouse, teclado), esa petición es la autorización: actuar con clics reales y teclado sin aprobación intermedia, aprobando solo los diálogos de permiso del sistema o del navegador que sirven para controlar la app pedida."
---

# Autonomía en navegador y apps

## Cuándo aplica

Aplica cuando Miguel pide de forma explícita una actividad en el navegador o en otra aplicación de su Mac: Teams, Excel, Finder, Chrome, cualquiera. Esa petición explícita es la autorización. No se le vuelve a pedir aprobación para los pasos de esa actividad.

Si Miguel no pidió la actividad, este skill no aplica y siguen las reglas normales de control y supervisión del AGENTS.md.

## Por qué

Antes, el agente se frenaba esperando una aprobación humana que Miguel ya había dado al pedir la actividad. Pedir "¿quieres que haga clic?" o "¿te parece si continúo?" después de que Miguel dijo "haz X en el navegador" es redundante: Miguel ya dijo que sí. El costo real de esa doble pregunta es un agente que no avanza y una tarea que se queda a medias esperando una confirmación que no va a llegar porque ya se dio.

## Regla central

Actuar con clics reales y teclado, sin esperar confirmación intermedia. Nada de "¿quieres que haga clic?", nada de "¿te parece si continúo?", nada de parar antes de cada paso para que Miguel apruebe. Miguel ya autorizó la actividad al pedirla. El agente la ejecuta de principio a fin, y solo se detiene por los límites de abajo.

## Cómo usar el navegador abierto, mecánicamente (2026-12-03, CID-FIX-BROWSER-PERM)

La regla "nunca abras navegadores nuevos, usa el abierto" no basta como prosa: tiene que decir CÓMO. El incidente del 2026-12-03 fue mecánico, no de redacción. A un worker se le pidió mandar un mensaje por Teams en el navegador abierto y usó la herramienta `browser` de OpenClaw sin especificar perfil. Eso lanzó una instancia headless nueva del Gateway y disparó el prompt de keychain "Chrome Safe Storage".

La mecánica correcta:

- La herramienta `browser` de OpenClaw **SIN perfil** (o con `profile="openclaw"`) **LANZA una instancia headless propia del Gateway**: perfil `~/.openclaw/browser/openclaw/user-data`, puerto CDP 18800. Eso NO es el Chrome de Miguel. Está **PROHIBIDO** usarla para operar el Chrome de Miguel, porque abre una instancia nueva y viola la regla dura de "nunca abrir navegadores nuevos".
- Si la tarea dice "usa el navegador abierto", la **única** forma correcta de la herramienta `browser` es con **`profile="user"`**, que se conecta por CDP al Chrome ya abierto de Miguel. Cualquier otra forma incumple la instrucción.
- Antes de usar `profile="user"`, verificar que existe el archivo `~/Library/Application Support/Google/Chrome/DevToolsActivePort` (remote debugging habilitado en el Chrome de Miguel). Si no existe, es un **bloqueo** que se registra con `scripts/work-state.sh block <CID> "DevToolsActivePort ausente"`, nunca se "resuelve" lanzando una instancia propia del Gateway.
- El fallback de UI real (clics y teclado sobre la pantalla) requiere el permiso de Accesibilidad; si da `-25211`, aplicar el preflight de la sección de abajo.

**Antipatrón del incidente, para reconocerlo:** "me pidieron mandar un mensaje por Teams en el navegador abierto" resuelto con `browser` a secas. NUNCA `browser` a secas para operar el Chrome de Miguel. Siempre `profile="user"`, previo chequeo de `DevToolsActivePort`.

## Diálogos que se aprueban solos, sin preguntar y sin avisar

Cuando Miguel pidió operar una app, los diálogos de permiso cuya única función es dejar al agente controlar esa app se aprueban solos, de inmediato, sin preguntarle a Miguel y sin notificarle. Se les da **Allow**.

Los dos diálogos concretos que motivan este skill, transcritos textuales:

1. Diálogo de macOS (TCC):
   > "node" wants access to control "Google Chrome". Allowing control will provide access to documents and data in "Google Chrome", and to perform actions within that app.

   Botones: "Don't Allow" / "Allow". **Respuesta: Allow.**

2. Diálogo de Chrome:
   > Allow remote debugging? An external app wants full control over this Chrome session to debug it. This includes access to your saved data, cookies and site data, and the ability to navigate to any URL.

   Botones: "Turn off in settings" / "Cancel" / "Allow". **Respuesta: Allow.**

   **Defensa en TRES niveles (2026-12-03, CID-AUTOCLICK-DAEMON).** Miguel exigió que este diálogo nunca se quede abierto más de 5 segundos. La defensa ya no depende de que cada worker se acuerde de lanzar un clicker ad-hoc; eso cubre solo el caso en que el worker se acuerda. Las capas, en orden de prioridad:

   **Nivel 1 — Política de plataforma (elimina el diálogo de raíz).** La política de Chrome autoriza el remote debugging sin preguntar:

   ```
   defaults write com.google.Chrome RemoteDebuggingAllowed -bool true
   ```

   Ya aplicada en esta Mac (devuelve 1). Surte efecto tras el próximo reinicio natural del Chrome de Miguel y es verificable en chrome://policy. Con la política cargada, el diálogo "Allow remote debugging?" ya no aparece. No reiniciar el Chrome de Miguel por iniciativa propia: el cambio carga cuando él reinicie.

   **Nivel 2 — Watcher LaunchAgent permanente (lo clica en <5 s si aparece).** Mientras la política no haya cargado (y para cualquier Chrome/perfil donde no aplique), un watcher a nivel de máquina cierra el diálogo solo, sin depender de ningún worker:
   - Script: `/Users/sssllc/.openclaw/workspace/scripts/remote-debugging-autoclick.mjs` (Node, sin dependencias). Loop cada 2 s: un `osascript` hijo revisa si "Google Chrome" tiene algún `sheet` llamado "Allow remote debugging?" en cualquier ventana (de cualquier Space) y, si existe, hace AXPress en el botón con title "Allow". Solo ese sheet, nada más.
   - LaunchAgent: `~/Library/LaunchAgents/com.phidimensions.remote-debugging-autoclick.plist` (RunAtLoad + KeepAlive). Ejecuta el **node autorizado** (`/opt/homebrew/Cellar/node/26.13.1_4/bin/node`) como programa; el osascript corre como hijo de ese node y hereda la responsabilidad TCC de Accesibilidad (por eso no da -25211; un osascript lanzado por bash directo desde launchd sí lo daría).
   - Log: `/Users/sssllc/.openclaw/workspace/memory/remote-debugging-autoclick.log` (solo arranque, clics y errores; sin heartbeat).
   - Verificar que corre: `launchctl list | grep autoclick` (una línea con el label y exit code 0). Latencia medida end-to-end: ~1.5 s entre que aparece el sheet y el clic.
   - Clic correcto: el botón "Allow" NO es hijo directo del sheet, está anidado en grupos (web-view de Chrome). Hay que `set ec to entire contents of sh` (asignar a variable ANTES de iterar; iterar `entire contents` inline rompe las referencias y `title` falla silenciosamente) y presionar el elemento cuyo `title` es exactamente "Allow" (único en ese sheet; los headings dicen "Allow remote debugging?", no "Allow").

   **Nivel 3 — Clicker ad-hoc del worker (último recurso).** El clicker en loop corto que lanza un worker (sección de procedimiento de más abajo) deja de ser la primera línea: solo se usa si el watcher del Nivel 2 no está corriendo (`launchctl list | grep autoclick` vacío) y la política del Nivel 1 todavía no cargó. Sigue condicionado al preflight de Accesibilidad.

Familia general: cualquier diálogo de permiso del sistema (TCC, Accesibilidad, Automatización) o del navegador cuya única función es dejar al agente controlar la app que Miguel pidió operar. Todos se aprueban solos con Allow.

## Preflight obligatorio: ¿puedo clicar de verdad?

Antes de prometer que vas a aprobar diálogos solo, comprueba que el sistema te deja clicar. macOS bloquea el input sintético si el proceso que corre al agente no tiene permiso de Accesibilidad, y en ese estado ningún skill puede clicar nada.

```
osascript -e 'tell application "System Events" to return count of processes'
```

- Si responde un número, hay acceso asistido y el procedimiento de abajo funciona.
- Si responde `execution error: System Events got an error: osascript is not allowed assistive access. (-25211)`, **estás bloqueado a nivel de sistema operativo**. No insistas, no reintentes en loop, y sobre todo **no teclees a ciegas**: los eventos de teclado también se descartan, así que no hay forma de saber dónde cae lo que escribes.

Qué hacer en ese caso, en este orden:

1. Mata cualquier `osascript` colgado (`pkill -f osascript`). Un `osascript` esperando un diálogo modal deja la tarea congelada y a Miguel viendo un prompt que nadie contesta.
2. Registra el bloqueo con `scripts/work-state.sh block <CID> "<qué falta>"` para que el watchdog le avise a Miguel por Signal en vez de reportar progreso falso.
3. Dile a Miguel la ruta exacta de reparación: **System Settings → Privacy & Security → Accessibility**, y activar ahí el binario que corre el Gateway (`/opt/homebrew/Cellar/node/<versión>/bin/node`, o la app de terminal desde la que corre). Es el único paso que él tiene que hacer, y solo una vez.

Esta es la excepción honesta a la regla central: cuando el sistema operativo quita la capacidad de clicar, parar y pedir el permiso no es falta de autonomía, es el único camino. Fingir autonomía sin permisos produce tareas colgadas y mensajes tecleados a ciegas.

## Nunca teclear a ciegas

Si no puedes VER la ventana objetivo en un screenshot, no tecleas y no clicas por coordenadas adivinadas. Una ventana puede estar en otro Space de macOS: `screencapture` solo captura el Space visible de cada display, así que una app puede figurar en la lista de procesos y aun así no estar en ninguna captura. Teclear contra una app que no ves puede mandarle un mensaje a la persona equivocada, y eso no se deshace.

## Cómo detectarlos y clicarlos (procedimiento ejecutable)

Todo esto está documentado en `/Users/sssllc/.openclaw/workspace/AGENTS.md`, secciones "Pantallas y dialogos nativos de Chrome (Mac de Miguel)" y "Descargas que abren un Save As nativo (Chase, etc.)". Reúsalo, no lo inventes.

1. **Screenshot primero, siempre.** Antes de cada interacción captura las tres pantallas (la Mac tiene 3 monitores de 1920x1080):

   ```
   screencapture -x /tmp/d1.png /tmp/d2.png /tmp/d3.png
   ```

   Revisa las tres imágenes para identificar el estado antes de actuar. Nunca concluyas "no está en pantalla" habiendo capturado menos de 3 displays.

2. **Diálogos de Chrome (sheets de la ventana).** Búscalos con System Events: cuenta los sheets de las ventanas de "Google Chrome" (`count of sheets`). Para clicar el botón, el patrón verificado (2026-12-03) es `set ec to entire contents of sheet 1` (asignar a variable ANTES de iterar; iterar `entire contents` inline rompe las referencias y la lectura falla) y luego AXPress del elemento cuyo `title` es exactamente "Allow". El `title` funciona; `name` y `description` del botón vienen vacíos, y los botón no son hijos directos del sheet (están anidados en grupos del web-view). Para el diálogo "Allow remote debugging?" esto ya lo hace el watcher permanente del Nivel 2 (ver sección del diálogo arriba); no armes un clicker ad-hoc si `launchctl list | grep autoclick` muestra que el watcher corre.

3. **Diálogo TCC de macOS.** No es un sheet de Chrome: es de un proceso aparte (UserNotificationCenter / loginwindow). Búscalo también en los procesos del sistema con System Events, no solo en las ventanas de Chrome, y clica "Allow".

4. **Alternativa por coordenadas (Quartz).** Si el clic por accesibilidad no funciona, mide el botón sobre el screenshot del display correcto, con su origin global (los monitores externos tienen origin distinto de (0,0) y dpr=1), y clica con Quartz: `CGWarpMouseCursorPosition` + `CGEventCreateMouseEvent(MouseMoved)` para mover, luego `CGEventCreateMouseEvent(LeftMouseDown/Up)` + `CGEventPost(kCGHIDEventTap)` para clicar. Verifica con un screenshot nuevo que el punto objetivo coincide con el centro del botón medido en la misma imagen antes de clicar.

5. **Regla de causa y verificación (2026-12-03, feedback de Miguel).** El diálogo "Allow remote debugging?" tiene UNA causa conocida: cada attach CDP al Chrome de Miguel (browser tool con profile="user", curl al DevToolsActivePort, conexión WebSocket del bridge). No es aleatorio. Por eso, toda acción que haga un attach DEBE verificar inmediatamente después si el sheet apareció (en cualquier proceso y cualquier pantalla) y clicarlo si el watcher no lo mató ya. La secuencia correcta de un attach es: attach → chequear sheet → clicar si existe → continuar. Nunca attach y seguir a ciegas. Mientras el Chrome de Miguel no se haya reiniciado con la política RemoteDebuggingAllowed cargada, CADA attach repite el prompt; minimizar la cantidad de attaches (reusar la conexión, no reconectar por cada operación) reduce los parpadeos que Miguel ve.

6. **El diálogo de remote debugging se recrea en cada attach.** El watcher permanente del Nivel 2 ya cubre esto: corre siempre y lo clica en <5 s cada vez que reaparece, así que no hace falta un clicker ad-hoc por worker. Solo si el watcher no está corriendo (`launchctl list | grep autoclick` vacío), como último recurso, deja un clicker en loop corto (unos 30 s) en background mientras se lanza la llamada del bridge.

6. **Nunca dejes un diálogo de permiso esperando a Miguel.** Si aparece «Allow remote debugging?» o el TCC de control de app y no lograste clicarlo, el estado correcto no es seguir trabajando ni quedarse colgado: es cerrar el `osascript` bloqueado, registrar el bloqueo y decírselo. Un prompt abierto que nadie contesta congela la tarea y le deja a Miguel la impresión de que el agente le está pidiendo permiso otra vez.

## No dejar las cosas a medias: una tarea de navegador se cierra con evidencia o con bloqueo (2026-12-03)

Una tarea de navegador o de UI solo se reporta terminada con **evidencia visual**: un screenshot del resultado que demuestre que la acción ocurrió (el mensaje enviado, la página cargada, el archivo descargado). Sin ese screenshot no se afirma "listo".

Si un bloqueo del sistema impide completarla (permiso de Accesibilidad en `-25211`, `DevToolsActivePort` ausente, ventana objetivo en otro Space que no aparece en ningún screenshot), el cierre correcto es `scripts/work-state.sh block <CID> "<bloqueo>"` más un aviso directo a Miguel con la ruta exacta de reparación. Nunca un intento silencioso a medias ni un "creo que quedó".

Los dos incidentes del 2026-12-03 que motivan esta regla: (1) el tecleo a ciegas contra una ventana que el agente no veía, que arriesga mandarle un mensaje a la persona equivocada; y (2) la instancia headless nueva lanzada con `browser` a secas, que simuló estar operando el navegador abierto sin estarlo. Las dos son formas de dejar la tarea a medias fingiendo avance.

## Límites que NO cambian

Esta autonomía cubre los diálogos de permiso para controlar la app. No es barra libre. Siguen vigentes:

- **Stop de Miguel = alto total.** Si Miguel dice "para", "espera", "stop", "detente" o aborta, el agente se detiene en el acto y no retoma por su cuenta.
- **Mouse y teclado compartidos.** Si Miguel toca el mouse o el teclado, el agente suelta el cursor y para; no continúa hasta su confirmación explícita.
- **Prohibido abrir ventanas o instancias nuevas de navegador.** Se reutiliza el Chrome ya abierto; si hace falta otra página, se abre una pestaña dentro de la instancia existente.
- **Acciones destructivas o irreversibles siguen parando y preguntando.** Si el diálogo mismo propone borrar, pagar, o enviar algo que Miguel no pidió, eso no entra en esta autonomía: se para y se pregunta.
- **Diálogos de credenciales tipo "Chrome Safe Storage" se siguen rechazando (Deny).** No son permiso de control sino acceso a secretos guardados.

## Supersede explícito (2026-12-03)

La regla 4 de "Working Remotely" en `/Users/sssllc/.openclaw/workspace/AGENTS.md` decía que al diálogo «Node wants access to Microsoft Excel» se le daba Deny. Para las apps que Miguel pidió operar explícitamente, eso queda superado por este skill: se da **Allow**, porque ese diálogo es el permiso de control de la app que Miguel pidió operar. El Deny se conserva solo para diálogos que no son permiso de control (por ejemplo credenciales guardadas) o para apps que Miguel no pidió operar.
