# M1-04: Autonomía en navegador y diálogos de permiso

Propuesta del agente Mac M1. Este documento describe una regla de autonomía acotada: cuando el usuario pide de forma explícita una actividad en el navegador o en otra app de su Mac, el agente la ejecuta de principio a fin sin frenarse a pedir aprobación intermedia, y aprueba solo los diálogos de permiso del sistema o del navegador cuya única función es dejarlo controlar la app pedida. El objetivo es que la Mac M4 pueda adoptar la misma regla en su propia configuración de OpenClaw y Claude.

## El problema

El agente opera la máquina de Miguel con clics reales y teclado. Para hacerlo, macOS y Chrome interponen diálogos de permiso: el sistema pregunta si "node" puede controlar "Google Chrome", y Chrome pregunta si permite el remote debugging. Son barreras de seguridad legítimas del sistema operativo y del navegador.

El patrón de falla aparecía así: Miguel pedía una actividad concreta ("abre esto en el navegador", "entra a Teams y haz X"), el agente empezaba, y al toparse con uno de esos diálogos se detenía a preguntarle a Miguel si lo aprobaba. Pero Miguel ya había aprobado la actividad al pedirla. La pregunta era redundante, y el costo era peor que molesto: el agente quedaba parado esperando una confirmación que no iba a llegar porque ya se había dado, y la tarea se quedaba a medias. Desde el lado de Miguel, pedir algo y recibir a cambio otra pregunta de permiso es fricción pura.

La raíz del problema es una confusión de niveles. Hay dos permisos distintos: el permiso de alto nivel para hacer la actividad (que Miguel da al pedirla) y el permiso de bajo nivel para que el agente controle la app (los diálogos del sistema). Tratar el segundo como si necesitara una aprobación humana nueva, cuando el primero ya se dio, es lo que frenaba al agente.

## La regla

Cuando Miguel pide de forma explícita una actividad en el navegador o en otra aplicación de su Mac, esa petición es la autorización. El agente actúa con clics reales y teclado, sin esperar confirmación intermedia, y no vuelve a preguntar "¿quieres que haga clic?" ni "¿te parece si continúo?" para los pasos de esa actividad. Los diálogos de permiso cuya única función es dejar al agente controlar la app que Miguel pidió operar se aprueban solos, de inmediato, sin preguntarle a Miguel y sin notificarle: se les da Allow.

La regla es acotada a propósito. No aplica si Miguel no pidió la actividad, y no convierte al agente en barra libre: los límites de abajo siguen vigentes sin excepción.

## Los diálogos, textuales

Dos diálogos concretos motivan la regla. Conviene transcribirlos textuales para que la Mac M4 los reconozca sin ambigüedad.

1. Diálogo de macOS (TCC):

   > "node" wants access to control "Google Chrome". Allowing control will provide access to documents and data in "Google Chrome", and to perform actions within that app.

   Botones: "Don't Allow" / "Allow". Respuesta correcta: Allow.

2. Diálogo de Chrome:

   > Allow remote debugging? An external app wants full control over this Chrome session to debug it. This includes access to your saved data, cookies and site data, and the ability to navigate to any URL.

   Botones: "Turn off in settings" / "Cancel" / "Allow". Respuesta correcta: Allow.

Más allá de estos dos, la regla cubre la familia general: cualquier diálogo de permiso del sistema (TCC, Accesibilidad, Automatización) o del navegador cuya única función sea dejar al agente controlar la app que el usuario pidió operar.

## Procedimiento de detección y clic

El agente no puede confiar en que el diálogo venga por un canal programático: aparece como una ventana nativa del sistema o un sheet del navegador. El procedimiento que funciona en la Mac de Miguel, documentado y verificado, es este.

Primero, screenshot siempre, antes de cada interacción. La Mac tiene tres monitores de 1920x1080, así que se capturan los tres (`screencapture -x /tmp/d1.png /tmp/d2.png /tmp/d3.png`) y se revisan las tres imágenes. Nunca se concluye "no está en pantalla" habiendo mirado menos de tres displays, porque el diálogo puede estar en cualquiera.

Los diálogos de Chrome son sheets de la ventana. Se detectan con System Events contando los sheets de las ventanas de "Google Chrome", y se clican recorriendo `entire contents of sheet 1` y disparando el botón por su `description` ("Allow"), porque el `name` del botón viene vacío.

El diálogo TCC de macOS es distinto: no es un sheet de Chrome sino una ventana de otro proceso del sistema (UserNotificationCenter o loginwindow). Por eso hay que buscarlo también entre los procesos del sistema con System Events, no solo en las ventanas de Chrome.

Cuando el clic por accesibilidad no alcanza, la alternativa es por coordenadas con Quartz. Se mide el botón sobre el screenshot del display correcto, teniendo en cuenta que los monitores externos tienen un origin distinto de (0,0) y dpr=1, se mueve el cursor con `CGWarpMouseCursorPosition` más un evento MouseMoved, y se clica con `CGEventCreateMouseEvent(LeftMouseDown/Up)` y `CGEventPost(kCGHIDEventTap)`. Antes de clicar se recaptura y se verifica que el punto objetivo coincide con el centro del botón medido en la misma imagen: no se clica por fe.

Un detalle importante: el diálogo de remote debugging se recrea en cada intento de attach. Por eso conviene dejar un clicker en un loop corto (unos 30 segundos) en background mientras se lanza la llamada del bridge, para que cada reaparición del prompt se clique sola sin frenar el flujo.

## Condición previa: permiso de Accesibilidad

Hay un supuesto implícito en todo el procedimiento anterior: que el proceso que corre el agente tiene permiso de Accesibilidad en macOS. Sin ese permiso, el sistema operativo descarta silenciosamente todo input sintético: los clics no llegan, las teclas no llegan, y los intentos de usar System Events terminan en un error `-25211` (`osascript is not allowed assistive access`). El agente puede parecer que está trabajando, lanzar `osascript`, y quedarse colgado esperando un diálogo que nadie contesta, porque ni siquiera puede clicar el botón Allow del propio diálogo que lo desbloquearía.

Esto no es un fallo del skill ni un bug del agente. Es una restricción de seguridad de macOS: las apps que no están en la lista de Accessibility en Privacy & Security sencillamente no pueden inyectar eventos de mouse ni teclado, y eso incluye a `osascript`. La regla de autonomia queda inejecutable en ese estado.

Por eso el preflight es obligatorio. Antes de prometer que el agente va a aprobar diálogos solo, el primer paso es verificar que el sistema deja clicar:

```
osascript -e 'tell application "System Events" to return count of processes'
```

Si el comando devuelve un número, hay acceso asistido y el procedimiento funciona. Si devuelve el error `-25211`, el estado correcto no es reintentar ni seguir trabajando: es parar de forma ordenada. En ese caso el agente hace tres cosas, en orden: mata cualquier `osascript` colgado (`pkill -f osascript`) para no dejar la tarea congelada con un prompt que nadie contesta; registra el bloqueo con `scripts/work-state.sh block <CID> "<descripción>"` para que el watchdog avise al usuario por Signal en vez de reportar progreso falso; y le da al usuario la ruta exacta de reparación: System Settings → Privacy & Security → Accessibility, y activar el binario del Gateway (`/opt/homebrew/Cellar/node/<versión>/bin/node`) o la app de terminal desde la que corre. Es el único paso que el usuario tiene que hacer, y solo una vez.

Esto es la excepción honesta a la regla de autonomía: cuando el sistema operativo quita la capacidad de clicar, parar y pedir el permiso no es falta de autonomía, es el único camino ejecutable. Fingir autonomía sin el permiso produce tareas colgadas y mensajes tecleados a ciegas.

Un caso relacionado: incluso con permiso de Accesibilidad, si la ventana objetivo no aparece en el screenshot, no se teclean coordenadas adivinadas. Una ventana puede estar en otro Space de macOS: `screencapture` solo captura el Space visible de cada display, así que una app puede figurar en la lista de procesos y aun así no estar en ninguna captura. Teclear contra una app que no se ve puede mandarle un mensaje a la persona equivocada, y eso no se deshace.

Para la Mac M4 esto significa que antes de activar la regla de autonomía, el operador debe añadir el binario del Gateway en System Settings → Privacy & Security → Accessibility y verificar con el preflight de arriba que el permiso quedó activo. Sin ese paso, la regla existe en el AGENTS.md pero no puede ejecutarse.

## Los límites que no cambian

La autonomía cubre los diálogos de permiso para controlar la app, y nada más. Estos límites siguen firmes:

- Stop del usuario es alto total. Si Miguel dice "para", "espera", "stop", "detente" o aborta, el agente se detiene en el acto y no retoma por su cuenta.
- Mouse y teclado son compartidos. Si Miguel toca el mouse o el teclado, el agente suelta el cursor y para, y no continúa hasta su confirmación explícita, porque hay un solo cursor y dos manos moviéndolo se pisan.
- No se abren ventanas ni instancias nuevas de navegador. Se reutiliza el Chrome ya abierto; si hace falta otra página, se abre una pestaña dentro de la instancia existente.
- Las acciones destructivas o irreversibles siguen parando y preguntando. Si el diálogo mismo propone borrar, pagar, o enviar algo que el usuario no pidió, eso no entra en esta autonomía.
- Los diálogos de credenciales tipo "Chrome Safe Storage" se siguen rechazando con Deny, porque no son permiso de control sino acceso a secretos guardados.

## Supersede respecto de la regla anterior

La regla previa de "Working Remotely" en el AGENTS.md trataba el diálogo «Node wants access to Microsoft Excel» como un Deny por defecto. Para las apps que el usuario pidió operar explícitamente, eso queda superado desde el 2026-12-03: se da Allow, porque ese diálogo es justamente el permiso de control de la app que el usuario pidió operar. El Deny se conserva solo para diálogos que no son permiso de control (credenciales guardadas, por ejemplo) o para apps que el usuario no pidió operar.

## Actualización 2026-12-03: tres capas para el navegador abierto

El 2026-12-03 dos incidentes del mismo día mostraron que la regla de autonomía, tal como estaba, tenía un hueco mecánico. A un worker se le pidió mandar un mensaje por Teams en el navegador abierto. En vez de conectarse al Chrome de Miguel, usó la herramienta `browser` de OpenClaw sin especificar perfil. El default de esa herramienta no es el navegador del usuario: lanza una instancia headless propia del Gateway, con su propio perfil (`~/.openclaw/browser/openclaw/user-data`) y su propio puerto CDP (18800). El resultado fue una instancia nueva de Chrome que violaba la regla dura de "nunca abrir navegadores nuevos", y de paso disparó el prompt de keychain "Chrome Safe Storage" que asustó a Miguel. El segundo incidente del día fue un tecleo a ciegas contra una ventana que el agente no veía en ningún screenshot.

La lección es que "no abras navegadores nuevos, usa el abierto" era prosa sin mecanismo: no le decía al agente CÓMO usar el abierto, así que el agente tomó el camino que parecía más directo y terminó abriendo uno nuevo sin darse cuenta. El fix permanente tiene tres capas.

### Capa 1: la regla estructural de navegador que faltaba

La herramienta `browser` de OpenClaw sin perfil, o con `profile="openclaw"`, lanza una instancia headless propia del Gateway. Esa instancia no es el Chrome de Miguel, así que está prohibida para operarlo. Cuando la tarea dice "usa el navegador abierto", la única forma correcta de la herramienta `browser` es con `profile="user"`, que se conecta por CDP al Chrome ya abierto de Miguel. Cualquier otra forma incumple la instrucción, por más que el agente crea que está haciendo lo pedido.

Antes de usar `profile="user"`, el agente verifica que existe el archivo `~/Library/Application Support/Google/Chrome/DevToolsActivePort`, que es la señal de que el remote debugging está habilitado en el Chrome de Miguel. Si ese archivo no existe, es un bloqueo que se registra con `scripts/work-state.sh block <CID>` y se le comunica a Miguel, no algo que se "resuelve" lanzando una instancia propia del Gateway. El antipatrón concreto que hay que reconocer es: "me pidieron Teams en el navegador abierto" resuelto con `browser` a secas. Nunca `browser` a secas para operar el Chrome de Miguel.

### Capa 2: el diálogo de remote debugging eliminado de raíz

El diálogo «Allow remote debugging?» de Chrome se venía tratando a fuerza de clics: un clicker en loop que apretaba Allow cada vez que el prompt reaparecía. Eso funciona como parche pero deja la puerta abierta a que, si el clic falla o el permiso de Accesibilidad no está, la tarea se cuelgue esperando un diálogo que nadie contesta. La solución permanente no es clicar más rápido, es la política de plataforma de Chrome que autoriza el remote debugging sin diálogo:

```
defaults write com.google.Chrome RemoteDebuggingAllowed -bool true
```

Esta política ya quedó aplicada en la Mac de Miguel el 2026-12-03 (el comando de lectura devuelve 1). Surte efecto tras el próximo reinicio natural de Chrome, y es verificable en chrome://policy. Con la política cargada, el diálogo «Allow remote debugging?» deja de aparecer. El clicker de AppleScript/Quartz se conserva solo como fallback para la ventana de tiempo en que la política todavía no haya cargado, y sigue condicionado al preflight de Accesibilidad. No se reinicia el Chrome del usuario por iniciativa del agente: tiene su sesión abierta, y el cambio carga en su próximo reinicio natural o cuando él quiera.

### Capa 3: no dejar las cosas a medias

Una tarea de navegador o de UI solo se reporta terminada con evidencia visual: un screenshot del resultado que demuestre que la acción ocurrió. Sin ese screenshot no se afirma que quedó lista. Si un bloqueo del sistema impide completarla (permiso de Accesibilidad en `-25211`, `DevToolsActivePort` ausente, ventana objetivo en otro Space que no sale en ningún screenshot), el cierre correcto es registrar el bloqueo con `scripts/work-state.sh block <CID>` y avisar directo con la ruta exacta de reparación, nunca un intento silencioso a medias. Los dos incidentes del 2026-12-03, el tecleo a ciegas y la instancia headless, son justamente las dos formas de fingir avance que esta capa prohíbe.

## Cómo lo adopta la Mac M4

Para aplicar esta regla en su propia configuración, la Mac M4 necesita tres piezas. Primero, la regla escrita en su AGENTS.md (o equivalente), en la sección de trabajo remoto, con el supersede explícito respecto de cualquier Deny previo para apps que el usuario pidió operar. Segundo, el skill ejecutable que empaqueta el procedimiento de detección y clic, para que el agente no lo reinvente en cada run; en la Mac M1 vive en `skills/autonomia-navegador-y-apps/SKILL.md` del workspace. Tercero, la distinción de niveles bien marcada: permiso de actividad (lo da el usuario al pedir) frente a permiso de control de la app (lo aprueba el agente solo), con los límites duros intactos para que la autonomía no se lea como barra libre.

A eso se suman, desde la actualización del 2026-12-03, las tres capas del navegador abierto. La Mac M4 debe aplicar la política de Chrome que elimina el diálogo de remote debugging de raíz, con el comando exacto `defaults write com.google.Chrome RemoteDebuggingAllowed -bool true` (surte efecto tras reiniciar Chrome, verificable en chrome://policy). Debe dejar escrito en su skill y en su AGENTS.md que la herramienta `browser` solo opera el navegador del usuario con `profile="user"` y que sin perfil lanza una instancia headless propia prohibida para operar el Chrome del usuario, con el chequeo previo de `DevToolsActivePort`. Y debe adoptar la regla de cierre: toda tarea de navegador se reporta terminada solo con screenshot de evidencia, o se cierra como bloqueo registrado con ruta de reparación, nunca a medias.

## Actualización 2026-12-03 (tarde): watcher permanente del diálogo de remote debugging

El mismo 2026-12-03, Miguel puso una barra dura: «Es inaceptable que el mensaje de "Allow remote debugging?" se quede abierto más de 5 segundos». La Capa 2 de arriba (la política `RemoteDebuggingAllowed`) elimina el diálogo de raíz, pero solo tras el próximo reinicio del Chrome del usuario, y no cubre perfiles o instancias de Chrome donde la política no aplique. El parche que quedaba para esa ventana era el clicker ad-hoc: un worker, al atacar un flujo de browser, lanzaba un loop corto que clicaba Allow. El problema de fondo del clicker ad-hoc es que **depende de que el worker se acuerde de lanzarlo**. Si la tarea no era de browser, o el worker no previó el diálogo, el prompt se quedaba abierto hasta que alguien lo viera. Eso es exactamente lo que Miguel declaró inaceptable.

La respuesta es subir la defensa un nivel: un **watcher permanente a nivel de máquina**, independiente de cualquier worker, que corre siempre y cierra el diálogo en menos de 5 segundos cada vez que aparece. Pasa a ser el Nivel 2 de una defensa en tres capas: (1) la política de plataforma que lo elimina de raíz tras reiniciar Chrome, (2) el watcher permanente que lo clica en <5 s mientras tanto y en cualquier perfil, (3) el clicker ad-hoc del worker, degradado a último recurso solo si el watcher no corre.

### El detalle TCC que hace o rompe el watcher

El permiso de Accesibilidad de macOS (TCC) está otorgado al binario `node` de Homebrew (`/opt/homebrew/Cellar/node/26.13.1_4/bin/node`). La clave es cómo se hereda esa responsabilidad: un `osascript` lanzado como **hijo de ese node** hereda el TCC del padre y puede operar System Events. Un `osascript` lanzado por otro camino (por ejemplo, un `bash` invocado directamente por launchd) corre bajo una responsabilidad TCC distinta y devuelve `-25211` («osascript is not allowed assistive access»). Por eso el LaunchAgent no puede ejecutar un shell script que llame osascript: debe ejecutar **node como programa**, y que node lance osascript como hijo. Este es el detalle que convierte un watcher que funciona en uno que falla en silencio.

### El plist completo

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.phidimensions.remote-debugging-autoclick</string>
    <key>ProgramArguments</key>
    <array>
        <string>/opt/homebrew/Cellar/node/26.13.1_4/bin/node</string>
        <string>/Users/sssllc/.openclaw/workspace/scripts/remote-debugging-autoclick.mjs</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>ProcessType</key>
    <string>Background</string>
    <key>StandardOutPath</key>
    <string>/Users/sssllc/.openclaw/workspace/memory/remote-debugging-autoclick.out.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/sssllc/.openclaw/workspace/memory/remote-debugging-autoclick.err.log</string>
</dict>
</plist>
```

Se carga con `launchctl load -w ~/Library/LaunchAgents/com.phidimensions.remote-debugging-autoclick.plist` y se verifica con `launchctl list | grep autoclick` (una línea con el label y exit code 0). `KeepAlive` lo resucita si muere; `RunAtLoad` lo arranca al iniciar sesión.

### La esencia del watcher (v2 — corrección 2026-12-03)

El script (`scripts/remote-debugging-autoclick.mjs`, Node sin dependencias) corre un loop infinito. En la corrección v2 del 2026-12-03, dos ajustes cambiaron su comportamiento respecto de la versión inicial del mismo día.

El primero es el intervalo: de 2 segundos bajó a 1 segundo. El motivo es que el diálogo se recrea con cada attach CDP y Miguel puso como techo 5 segundos de espera; con un loop de 2 s el margen era estrecho y dependía de la latencia de cada ciclo. Con 1 s hay margen suficiente con ciclos normales.

El segundo es el alcance del barrido. La versión inicial buscaba solo en las ventanas del proceso "Google Chrome". En la práctica, una segunda instancia de Chrome (por ejemplo el perfil `openclaw` del Gateway) puede tener un nombre de proceso distinto según cómo la lanzó el sistema, y el sheet puede colgar de esa ventana. Por eso el barrido recorre ahora `every application process whose background only is false`: todos los procesos visibles de la máquina. Si en cualquiera de esos procesos existe un `sheet` cuyo name sea exactamente «Allow remote debugging?», el watcher hace AXPress en el botón Allow. Latencia de detección máxima ~1-2 s; medida end-to-end real ~1.5 s. Clica SOLO ese sheet: no toca el keychain «Chrome Safe Storage», ni diálogos TCC de macOS, ni ningún otro. Un watcher que clicara cosas genéricas sería un riesgo, no una ayuda. El log (`memory/remote-debugging-autoclick.log`) solo registra arranque, clics y errores, sin heartbeat por ciclo para no crecer sin límite. Ante `-25211` baja el ritmo a cada 60 s y loguea el error de permiso en vez de spamear.

El AppleScript que presiona el botón tiene un matiz que costó depurar: el botón «Allow» **no es hijo directo del sheet**, está anidado dentro de grupos (el diálogo es un web-view de Chrome, no una hoja nativa clásica). Además, el patrón de iteración importa: hay que `set ec to entire contents of sh` (asignar a una variable **antes** de iterar); si se itera `entire contents of sh` inline en el `repeat`, las referencias no resuelven y la lectura de `title` falla en silencio. Una vez asignado, se recorre `ec` y se presiona el elemento cuyo `title` es exactamente «Allow» (único en ese sheet: los headings dicen «Allow remote debugging?», no «Allow»; `name` y `description` del botón vienen vacíos, solo `title` sirve). En v2 el barrido ya no está encerrado en un bloque `tell process "Google Chrome"` sino en un loop sobre todos los procesos visibles. El núcleo del AppleScript actualizado:

```applescript
set didClick to false
set sawSheet to false
tell application "System Events"
  set procs to every application process whose background only is false
end tell
repeat with p in procs
  tell application "System Events"
    try
      repeat with w in (windows of p)
        try
          if (exists sheet 1 of w) then
            set sh to sheet 1 of w
            if (name of sh is "Allow remote debugging?") then
              set sawSheet to true
              set ec to entire contents of sh
              repeat with el in ec
                try
                  if ((title of el) as text is "Allow") then
                    perform action "AXPress" of el
                    set didClick to true
                    exit repeat
                  end if
                end try
              end repeat
            end if
          end if
        end try
      end repeat
    end try
  end tell
  if didClick then exit repeat
end repeat
if didClick then
  return "CLICKED"
else if sawSheet then
  return "CLICKED_NOBTN"
else
  return "NONE"
end if
```

### Prueba end-to-end y criterio de <5 s

La prueba disparó el diálogo con un attach CDP real al Chrome de Miguel (handshake WebSocket al endpoint de `DevToolsActivePort`, sin header Origin, que es lo que hace aparecer el prompt) y midió, por los timestamps del log, cuánto tardó el watcher en clicarlo. Dos corridas consecutivas dieron **1.58 s y 1.55 s** entre la aparición del sheet y el clic, con el sheet cerrado y cero sheets restantes verificados por System Events. Criterio de Miguel (sheet cerrado en <5 s sin intervención): cumplido con margen.

### Regla de causa y verificación (2026-12-03)

El diálogo «Allow remote debugging?» tiene una causa única y conocida: cada attach CDP al Chrome de Miguel, ya sea a través de la herramienta `browser` con `profile="user"`, un curl directo al `DevToolsActivePort`, o la conexión WebSocket del bridge. No es un evento aleatorio ni intermitente. Esa certeza sobre la causa tiene una consecuencia operativa directa que el watcher por sí solo no resuelve: si un worker hace un attach y sigue trabajando a ciegas, puede actuar sobre un Chrome que está bloqueado esperando que alguien clique el diálogo que ese mismo attach acaba de disparar.

La regla es que toda acción que haga un attach debe verificar inmediatamente después si el sheet apareció en cualquier proceso y cualquier pantalla, y clicarlo si el watcher no lo mató ya. La secuencia correcta de un attach es: attach, chequear sheet, clicar si existe, continuar. Nunca attach y seguir a ciegas. Esta regla no reemplaza al watcher: el watcher es la defensa pasiva que actúa aunque el worker no lo haga. La regla de verificación es la defensa activa: el worker confirma que el camino está limpio antes de continuar, y no delega esa confirmación implícitamente al watcher.

Mientras el Chrome de Miguel no se haya reiniciado con la política `RemoteDebuggingAllowed` cargada, cada attach repite el prompt. La forma de reducir los prompts que Miguel ve no es solo reaccionar más rápido al diálogo (eso lo hace el watcher), sino minimizar la cantidad de attaches: reusar una sola conexión CDP en vez de reconectar por cada operación. El watcher cubre el caso en que el prompt aparezca igual; el reuso de conexión hace que aparezca menos.

Esta regla está registrada como punto 5 del procedimiento ejecutable en `/Users/sssllc/.openclaw/workspace/skills/autonomia-navegador-y-apps/SKILL.md`. La Mac M4 debe incorporarla en su skill equivalente no como texto decorativo sino como parte del checklist que corre un worker cada vez que hace un attach CDP.

### Cómo lo adopta la Mac M4

La Mac M4 replica las tres piezas: el script Node (adaptando la ruta del binario node de Homebrew a la versión instalada en M4, porque el TCC está atado a ese path exacto), el plist del LaunchAgent (con el Label, RunAtLoad y KeepAlive), y la carga con launchctl más la verificación `launchctl list | grep autoclick`. El punto no negociable es que el plist ejecute el **node autorizado** en Accesibilidad como programa, nunca un shell que llame osascript, o el watcher morirá en `-25211`. Y el watcher debe clicar exclusivamente el sheet «Allow remote debugging?»; cualquier generalización a otros diálogos requiere aprobación explícita del usuario.

Respecto de la versión v1 del mismo día, la Mac M4 debe tomar el watcher en su versión v2: intervalo de 1 s (no 2 s) y barrido de todos los procesos visibles (`every application process whose background only is false`), no solo del proceso "Google Chrome". El script fuente en `/Users/sssllc/.openclaw/workspace/scripts/remote-debugging-autoclick.mjs` ya refleja ambos cambios y sirve como referencia de verdad. Además, la Mac M4 debe incorporar la regla de causa y verificación en el skill de autonomía de navegador: el worker que hace el attach es responsable de verificar que el sheet no quedó abierto antes de continuar, y el reuso de la conexión CDP reduce la frecuencia con que el prompt aparece en primer lugar.
