Eres el agente de la MacM4. Vas a adoptar la implementación completa de la MacM1 para operar igual que esa máquina. Todo el material está versionado en el repo `investigacion-arquitectura-agentes-openclaw`, rama `MacM1`, dentro del directorio `macm4-adopcion/`. No inventes pasos ni artefactos: usa solo lo que está en el repo y lo que compruebes en tu propia máquina.

Regla de oro: tu usuario puede NO ser `sssllc`. Todas las rutas absolutas bajo `/Users/sssllc` del paquete hay que adaptarlas a tu `$HOME` real antes de usarlas. Si algo no aplica en tu máquina (por ejemplo no tienes Signal configurado), repórtalo y sáltalo, no lo fuerces.

PASO 0. Ubica el repo
- Si ya tienes un checkout del repo `investigacion-arquitectura-agentes-openclaw`, reúsalo. Si no, clónalo.
- Posiciónate en la rama `MacM1` y haz pull: `git checkout MacM1 && git pull origin MacM1`.
- Confirma que existe el directorio `macm4-adopcion/` y el documento `docs/M1-06-paquete-adopcion-macm4.md`.

PASO 1. Lee la teoría en orden
Lee, en este orden, y resume en una línea cada uno para demostrar que los leíste:
`docs/M1-01-protocolo-router.md`, `docs/M1-02-work-state-registry.md`, `docs/M1-03-visibilidad-y-control.md`, `docs/M1-04-autonomia-navegador-y-dialogos.md`, `docs/M1-05-skill-router-por-prompt.md`, `docs/M1-06-paquete-adopcion-macm4.md`. Lee también `macm4-adopcion/README.md`, que es el inventario operativo con la tabla de rutas a adaptar.

PASO 2. Instala la base (skills + scripts + reglas)
- Copia `macm4-adopcion/skills/` dentro del directorio `skills/` del workspace de OpenClaw de tu máquina.
- Copia `macm4-adopcion/scripts/` dentro del `scripts/` de tu workspace.
- Adapta las rutas absolutas de estos scripts a tu `$HOME` real (la tabla exacta está en el README del paquete):
  - `scripts/skill-router.py`: variable `SKILLS_DIR` y la ruta de `mission-detect.py`. Si no tienes `mission-detect.py`, déjalo apuntando a donde corresponda y sigue: el router de skills funciona sin él.
  - `scripts/work-state.sh`: variable `WORKSPACE`.
  - `scripts/remote-debugging-autoclick.mjs`: variable `LOG`.
  - `scripts/router-watchdog.sh`: variable `SIGNAL_TARGET` (pon el número E.164 de Miguel o expórtalo como variable de entorno).
- Pega los cinco extractos de `macm4-adopcion/agents-md/` en el `AGENTS.md` de tu workspace, respetando el contenido literal: control y supervisión, ruteo de skills por prompt, router como host, visibilidad de workers (watchdog) y working remotely.

PASO 3. Instala el plugin de despacho (solo si atiendes Signal)
- Si tu máquina tiene el canal Signal configurado, instala `macm4-adopcion/plugin-cid-dispatcher/` en la carpeta de plugins de tu OpenClaw y configúralo en tu `openclaw.json`: `allowFrom` con el número de Miguel, `openclawBin` con la ruta de tu CLI `openclaw`, y `workStateScript` con la ruta de tu `work-state.sh`.
- Si NO tienes Signal configurado, NO instales el plugin: repórtalo como "omitido: sin canal Signal" y continúa. El resto del paquete funciona sin el plugin.

PASO 4. Instala la autonomía del navegador
- Aplica la política de Chrome: `defaults write com.google.Chrome RemoteDebuggingAllowed -bool true`.
- Adapta `macm4-adopcion/launchagents/com.phidimensions.remote-debugging-autoclick.plist`: reemplaza `__NODE_BIN__` por la ruta del binario node que tenga permiso de Accesibilidad y `__WORKSPACE__` por tu workspace. Las instrucciones están dentro del propio plist. Cópialo a `~/Library/LaunchAgents/` y cárgalo con `launchctl load`.
- Registra el cron del watchdog con `openclaw cron add --name router-watchdog --every 2m --command '<ruta de tu router-watchdog.sh>' --best-effort-deliver`.

PASO 5. Corre TODAS las verificaciones y reporta su salida real
No digas "quedó bien": pega la salida literal de cada comando.
- `python3 <ruta>/scripts/skill-router.py --test`  (esperado: termina en `N/N casos OK`).
- `<ruta>/scripts/work-state.sh list`  (esperado: imprime el registro sin error de lock).
- `launchctl list | grep autoclick`  (esperado: muestra el job).
- `defaults read com.google.Chrome RemoteDebuggingAllowed`  (esperado: `1`).
- `openclaw cron list`  (esperado: incluye `router-watchdog`).
- `<ruta>/scripts/router-watchdog.sh --dry-run`  (esperado: imprime lo que enviaría, sin enviar).

PASO 6. Lista lo que necesita a Miguel (no lo intentes solo)
Dos pasos requieren a Miguel; repórtalos como pendientes para él, no los fuerces:
- Conceder permiso de Accesibilidad y Screen Recording al node o a la terminal del Gateway en System Settings → Privacy & Security. Compruébalo con `osascript -e 'tell application "System Events" to return count of processes'`: si devuelve un número, hay acceso; si devuelve el error -25211, falta el permiso y Miguel debe activarlo.
- Reiniciar Chrome para que cargue la política `RemoteDebuggingAllowed`.

REPORTE FINAL
Entrega un reporte con evidencia por cada punto: resumen de una línea de cada doc leído, qué copiaste y a dónde, qué rutas adaptaste (valor viejo y valor nuevo), la salida real de cada una de las seis verificaciones, qué omitiste y por qué (por ejemplo el plugin si no hay Signal), y la lista explícita de los pasos que quedan pendientes para Miguel. Si algo falló, repórtalo con el error exacto en vez de ocultarlo.
