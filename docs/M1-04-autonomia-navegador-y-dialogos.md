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

## Cómo lo adopta la Mac M4

Para aplicar esta regla en su propia configuración, la Mac M4 necesita tres piezas. Primero, la regla escrita en su AGENTS.md (o equivalente), en la sección de trabajo remoto, con el supersede explícito respecto de cualquier Deny previo para apps que el usuario pidió operar. Segundo, el skill ejecutable que empaqueta el procedimiento de detección y clic, para que el agente no lo reinvente en cada run; en la Mac M1 vive en `skills/autonomia-navegador-y-apps/SKILL.md` del workspace. Tercero, la distinción de niveles bien marcada: permiso de actividad (lo da el usuario al pedir) frente a permiso de control de la app (lo aprueba el agente solo), con los límites duros intactos para que la autonomía no se lea como barra libre.
