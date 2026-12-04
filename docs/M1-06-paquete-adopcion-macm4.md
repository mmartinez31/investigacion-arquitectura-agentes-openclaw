# M1-06: Paquete de adopción para la MacM4

Propuesta del agente Mac M1. Este documento describe cómo trasladar la implementación completa de la MacM1 (router de despacho por CID, registro de estado compartido, visibilidad por watchdog, autonomía en diálogos del navegador, router de skills por prompt y los skills del workspace) a la MacM4, de forma que la MacM4 opere igual que esta máquina. El material concreto vive en el directorio `macm4-adopcion/` del repo; este documento es el porqué y el orden.

## El problema

Los cinco documentos anteriores (M1-01 a M1-05) describen cada mecanismo por separado y con su justificación, pero describir no es instalar. La MacM4 no puede adoptar un diseño leyendo prosa: necesita los artefactos exactos (los scripts, el plugin, el LaunchAgent, los extractos de reglas) y un orden de instalación que no deje la máquina a medias. El riesgo de pasar solo prosa es que el agente de la MacM4 reconstruya cada pieza a su manera, introduzca diferencias sutiles y termine con un comportamiento parecido pero no idéntico. Lo que Miguel pidió fue que funcione igual, no parecido.

La segunda parte del problema son las rutas. Toda la implementación de la MacM1 asume el usuario `sssllc` y rutas absolutas bajo `/Users/sssllc`. La MacM4 puede tener otro usuario y otro `$HOME`. Copiar los archivos tal cual y cargarlos sin adaptar las rutas deja scripts que apuntan a directorios que no existen. Por eso el paquete separa lo portable (lo que usa `$HOME` o `command -v`) de lo que tiene rutas fijas que hay que reemplazar.

## La solución: un paquete versionado más un orden de instalación

El directorio `macm4-adopcion/` contiene copias literales de los artefactos vivos de la MacM1, no descripciones. Así la MacM4 instala exactamente lo mismo que corre aquí. El paquete trae:

- `skills/`: los diez skills del workspace (razonamiento-operativo, autonomia-navegador-y-apps, client-writing, presentacion-profesional, phidimensions-account-dossier, mission-orchestration, contact-intel-apollo-linkedin-lusha, mulesoft-platform-architecture-doc, reset-sesion, upwork-job-hunting), con sus archivos auxiliares.
- `scripts/`: skill-router.py, work-state.sh, router-watchdog.sh, remote-debugging-autoclick.mjs y context-watchdog.sh.
- `launchagents/`: el plist del watcher que clica el diálogo "Allow remote debugging?", con las rutas sanitizadas a placeholders.
- `agents-md/`: los extractos de las cinco secciones del AGENTS.md que la MacM4 debe incorporar a su propio AGENTS.md.
- `plugin-cid-dispatcher/`: la copia completa del plugin de despacho por CID.

El README del propio directorio es el inventario operativo: qué archivo va a dónde y qué valores hay que adaptar. Este documento se queda con el porqué y el orden.

## Qué se sanitizó

Antes de versionar el paquete se buscaron teléfonos, tokens e identificadores sensibles. Se encontró el número real de Miguel en dos lugares y se reemplazó por el placeholder `+1XXXXXXXXXX`: en `scripts/router-watchdog.sh` (variable `SIGNAL_TARGET`, ahora `${SIGNAL_TARGET:-+1XXXXXXXXXX}`) y en `plugin-cid-dispatcher/test/pending-text.test.mjs` (constante de prueba). El plist del LaunchAgent traía rutas absolutas del binario node y del script; se cambiaron por `__NODE_BIN__` y `__WORKSPACE__` con instrucciones de reemplazo dentro del propio archivo. No se copió ninguna llave, token, `WORK_STATE.json`, memoria ni dato de clientes. Los skills de MuleSoft y de dossiers solo contienen nombres de parámetros como placeholders (`client_id`, `client_secret`, `MIRO_TOKEN`), nunca credenciales reales.

## Rutas que hay que adaptar

La implementación de la MacM1 asume el usuario `sssllc`. Estos archivos tienen rutas absolutas que la MacM4 debe reemplazar por su `$HOME` real:

- `scripts/skill-router.py`: `SKILLS_DIR` (`/Users/sssllc/.openclaw/workspace/skills`) y la ruta de `mission-detect.py` (`/Users/sssllc/software-engineering-with-ai-agents/solution/mission/mission-detect.py`). Si `mission-detect.py` no existe en la MacM4, el router de skills sigue funcionando sin la detección de misión.
- `scripts/work-state.sh`: `WORKSPACE` (`/Users/sssllc/.openclaw/workspace`).
- `scripts/remote-debugging-autoclick.mjs`: `LOG` (`/Users/sssllc/.openclaw/workspace/memory/...`).
- `launchagents/…plist`: `__NODE_BIN__` y `__WORKSPACE__`.

`scripts/router-watchdog.sh` ya usa `$HOME` y `command -v openclaw`, así que el único valor manual es `SIGNAL_TARGET`.

## Orden de instalación recomendado

El orden importa porque cada capa depende de la anterior. Primero lo que hace al agente razonar y rutear bien; al final lo que depende de permisos del sistema operativo y de reiniciar Chrome.

1. **Base: skills + scripts + extractos de AGENTS.md.** Copiar `skills/` al `skills/` del workspace de la MacM4, copiar `scripts/` al `scripts/` del workspace (adaptando las rutas de la tabla de arriba), y pegar los cinco extractos de `agents-md/` en el AGENTS.md de la MacM4. Con esto el agente ya aplica las reglas de control, el ruteo de skills y el registro de estado.
2. **Plugin de despacho.** Si la MacM4 atiende Signal, instalar `plugin-cid-dispatcher/` y configurarlo en el `openclaw.json` de la MacM4 (número de Miguel en `allowFrom`, `openclawBin`, `workStateScript`). Si la MacM4 no tiene Signal configurado, se omite: no se fuerza.
3. **Autonomía del navegador.** Aplicar la política de Chrome (`defaults write com.google.Chrome RemoteDebuggingAllowed -bool true`), instalar el LaunchAgent del autoclick (adaptando el plist) y registrar el cron del watchdog. Esta capa es la que requiere permisos de Accesibilidad.
4. **Verificaciones.** Correr las comprobaciones de abajo y reportar la salida real de cada una.

## Verificaciones ejecutables

Cada una debe devolver una salida concreta, no un "parece que sí":

- Router de skills: `python3 scripts/skill-router.py --test` debe terminar con `14/14 casos OK` (o el conteo vigente de casos).
- Registro de estado: `scripts/work-state.sh list` debe imprimir el registro sin error de lock.
- LaunchAgent del autoclick: `launchctl list | grep autoclick` debe mostrar el job cargado.
- Política de Chrome: `defaults read com.google.Chrome RemoteDebuggingAllowed` debe devolver `1`.
- Cron del watchdog: `openclaw cron list` debe incluir el job `router-watchdog`.
- Watchdog en seco: `scripts/router-watchdog.sh --dry-run` debe imprimir lo que enviaría sin mandar nada.

## Pasos que requieren a Miguel

Dos cosas no las puede hacer el agente solo y debe pedírselas a Miguel, no intentarlas:

- Conceder permiso de **Accesibilidad** y **Screen Recording** al binario node (o a la terminal desde la que corre el Gateway) en System Settings → Privacy & Security. Sin Accesibilidad, macOS descarta todo input sintético y el autoclick no puede clicar nada.
- **Reiniciar Chrome** para que cargue la política `RemoteDebuggingAllowed`. Mientras no reinicie, el autoclick del LaunchAgent cubre el diálogo; después del reinicio el diálogo ya no aparece.

## Resultado

Con el paquete instalado y adaptado, la MacM4 corre el mismo router de despacho por CID, el mismo registro de estado compartido, el mismo watchdog de visibilidad, la misma autonomía acotada en los diálogos del navegador y el mismo router de skills por prompt que la MacM1, sobre los mismos skills del workspace. La diferencia queda solo en las rutas del usuario y en el número de Signal, documentadas y aisladas en el README del paquete.
