Eres el agente de la MacM4. Vas a aplicar SOLO las actualizaciones y skills que se hicieron el 2026-12-03/04 en la MacM1. La base ya está instalada en tu máquina: protocolo router CID, work-state registry, router-watchdog, plugin cid-dispatcher base y skills anteriores. NO reinstales la base. Solo aplica los cinco bloques del delta que se describen abajo.

Todo el material está versionado en el repo `investigacion-arquitectura-agentes-openclaw`, rama `MacM1`, directorio `macm4-adopcion/`. No inventes pasos ni artefactos: usa solo lo que está en el repo y lo que compruebes en tu propia máquina.

Regla de oro: tu usuario puede NO ser `sssllc`. Todas las rutas absolutas bajo `/Users/sssllc` del paquete hay que adaptarlas a tu `$HOME` real antes de usarlas.

---

PASO 0. Ubica el repo y posiciónate en el paquete

```
git checkout MacM1 && git pull origin MacM1
```

Confirma que existe `macm4-adopcion/` y que el commit más reciente es `M1-06` o posterior:

```
git log --oneline -3
```

Identifica tu usuario real:

```
echo $HOME
```

Usa ese valor en lugar de `/Users/sssllc` en todos los pasos siguientes.

---

DELTA 1. Dos skills actualizados (autonomia-navegador-y-apps y razonamiento-operativo)

Estos dos skills se actualizaron hoy con las reglas de autonomía del navegador y razonamiento operativo. Reemplaza las copias que ya tienes en tu workspace:

```
cp macm4-adopcion/skills/autonomia-navegador-y-apps/SKILL.md \
   $HOME/.openclaw/workspace/skills/autonomia-navegador-y-apps/SKILL.md

cp macm4-adopcion/skills/razonamiento-operativo/SKILL.md \
   $HOME/.openclaw/workspace/skills/razonamiento-operativo/SKILL.md
```

Verifica que los archivos destino tienen contenido reciente (muestra las primeras líneas):

```
head -5 $HOME/.openclaw/workspace/skills/autonomia-navegador-y-apps/SKILL.md
head -5 $HOME/.openclaw/workspace/skills/razonamiento-operativo/SKILL.md
```

---

DELTA 2. Script skill-router.py + sección de ruteo de skills en AGENTS.md

`skill-router.py` es nuevo hoy: analiza el texto del prompt con patrones deterministas y devuelve qué skills hay que leer antes de trabajar.

2a. Copia el script:

```
cp macm4-adopcion/scripts/skill-router.py \
   $HOME/.openclaw/workspace/scripts/skill-router.py
chmod +x $HOME/.openclaw/workspace/scripts/skill-router.py
```

2b. Adapta las rutas dentro del script. Abre `$HOME/.openclaw/workspace/scripts/skill-router.py` y ajusta:
- Variable `SKILLS_DIR`: cámbiala a `$HOME/.openclaw/workspace/skills` (la ruta real de tu workspace).
- La ruta de `mission-detect.py` (si la tienes): cámbiala a donde esté en tu máquina. Si no tienes `mission-detect.py`, déjala apuntando al path que corresponda; el router de skills sigue funcionando sin ella.

El patrón a buscar en el script:

```
grep -n "SKILLS_DIR\|mission-detect" $HOME/.openclaw/workspace/scripts/skill-router.py
```

2c. Pega la sección "Ruteo de skills por tipo de prompt" en tu `AGENTS.md`.

Lee el extracto del paquete:

```
cat macm4-adopcion/agents-md/02-ruteo-de-skills-por-prompt.md
```

Ábrelo y pégalo en `$HOME/.openclaw/workspace/AGENTS.md`, inmediatamente después de la sección `## Session Startup` (o donde tengas tu bloque de reglas de alto nivel, siguiendo el orden del paquete). Si ya tienes una sección con ese título ("Ruteo de skills por tipo de prompt"), reemplázala completa.

Nota: el extracto menciona la ruta `/Users/sssllc/.openclaw/workspace/scripts/skill-router.py` como ejemplo. No es necesario editarla en AGENTS.md; es texto descriptivo, no una ruta ejecutable.

---

DELTA 3. Autonomía del navegador: política de Chrome, watcher autoclick y actualización de Working Remotely

3a. Aplica la política que evita el diálogo "Allow remote debugging?":

```
defaults write com.google.Chrome RemoteDebuggingAllowed -bool true
```

3b. Copia el script del watcher (si no lo tienes ya del paquete base):

```
cp macm4-adopcion/scripts/remote-debugging-autoclick.mjs \
   $HOME/.openclaw/workspace/scripts/remote-debugging-autoclick.mjs
```

3c. Instala el LaunchAgent del autoclick. Primero adapta el plist:

```
cat macm4-adopcion/launchagents/com.phidimensions.remote-debugging-autoclick.plist
```

El plist tiene dos placeholders que debes reemplazar:
- `__NODE_BIN__`: ruta del binario node que tiene permiso de Accesibilidad (TCC). Encuéntrala con:
  ```
  which -a node
  ls /opt/homebrew/Cellar/node/ 2>/dev/null
  ```
  Usa el mismo binario con el que corre tu Gateway de OpenClaw.
- `__WORKSPACE__`: ruta de tu workspace (`$HOME/.openclaw/workspace` adaptado a tu usuario real).

Crea el plist adaptado en `~/Library/LaunchAgents/` y cárgalo:

```
# Después de editarlo con tus valores reales:
launchctl load ~/Library/LaunchAgents/com.phidimensions.remote-debugging-autoclick.plist
```

3d. Actualiza la sección "Working Remotely" de tu AGENTS.md con el extracto actualizado:

```
cat macm4-adopcion/agents-md/05-working-remotely.md
```

Reemplaza tu sección `## Working Remotely` existente con este contenido completo. El extracto tiene las reglas de hoy: condición de Accesibilidad para el clic automático, política de Chrome como solución permanente y el watcher LaunchAgent.

---

DELTA 4. Actualización del plugin cid-dispatcher (solo si tu MacM4 atiende Signal)

Si tu MacM4 no tiene el canal Signal configurado, omite este bloque y repórtalo como "omitido: sin Signal".

Si sí tienes Signal: el `index.js` del plugin se actualizó hoy para integrar `skill-router.py`. Reemplaza tu copia del plugin con la del paquete:

```
cp macm4-adopcion/plugin-cid-dispatcher/index.js \
   <ruta de tu carpeta de plugins>/cid-dispatcher/index.js
```

La ruta de la carpeta de plugins es donde instalaste el plugin en el DELTA 4 del paquete completo (revisa tu `openclaw.json`, clave `plugins`). Luego recarga o reinicia el Gateway para que cargue la nueva versión:

```
openclaw restart   # o el mecanismo que uses para recargar plugins
```

---

PASO 5. Verifica el delta completo

Corre TODAS las verificaciones y pega la salida literal en tu reporte. No digas "quedó bien" sin pegar la salida.

5a. Skill-router funciona:

```
python3 $HOME/.openclaw/workspace/scripts/skill-router.py --test
```

Salida esperada: `14/14 casos OK` (o el número total de casos en la versión que instalaste).

5b. Watcher autoclick corriendo:

```
launchctl list | grep autoclick
```

Salida esperada: una línea con `com.phidimensions.remote-debugging-autoclick` y un PID.

5c. Política de Chrome aplicada:

```
defaults read com.google.Chrome RemoteDebuggingAllowed
```

Salida esperada: `1`.

5d. Preflight de Accesibilidad (necesario para que el autoclick funcione):

```
osascript -e 'tell application "System Events" to return count of processes'
```

Salida esperada: un número entero. Si devuelve el error `-25211`, el permiso falta y Miguel debe activarlo (ver PASO 6).

5e. Skills actualizados en su lugar:

```
head -3 $HOME/.openclaw/workspace/skills/autonomia-navegador-y-apps/SKILL.md
head -3 $HOME/.openclaw/workspace/skills/razonamiento-operativo/SKILL.md
```

5f. Skill-router prueba de integración rápida:

```
python3 $HOME/.openclaw/workspace/scripts/skill-router.py "abre Chrome y navega a Gmail"
```

Salida esperada: JSON con `"skills": ["razonamiento-operativo", "autonomia-navegador-y-apps"]`.

---

PASO 6. Lista lo que necesita a Miguel (no lo intentes solo)

Dos pasos requieren a Miguel; repórtalos como pendientes, no los fuerces:

- **Permiso de Accesibilidad**: si `osascript` devolvió el error `-25211` en el paso 5d, Miguel debe ir a System Settings → Privacy & Security → Accessibility y activar el binario del Gateway (el mismo `node` de `__NODE_BIN__` o la terminal desde la que corre OpenClaw). Solo una vez, y la MacM4 ya lo gestiona sola.
- **Reinicio de Chrome**: la política `RemoteDebuggingAllowed` carga cuando Chrome se reinicie. Miguel lo hace cuando le venga bien; no reinicies su Chrome por iniciativa propia.

---

REPORTE FINAL

Entrega un reporte con:
1. Qué copiaste y a dónde (cada uno de los cuatro deltas).
2. Qué rutas adaptaste en `skill-router.py` (valor del paquete y valor que pusiste tú).
3. Los placeholders que reemplazaste en el plist (`__NODE_BIN__` y `__WORKSPACE__`).
4. La salida real de cada una de las seis verificaciones del PASO 5.
5. Si omitiste el DELTA 4 del plugin, di explícitamente "omitido: sin Signal".
6. La lista de pendientes para Miguel (Accesibilidad y/o reinicio de Chrome si aplica).

Si algo falló, reporta el error exacto. No ocultes fallos.
