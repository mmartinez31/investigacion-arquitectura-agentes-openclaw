# Paquete de adopción para la MacM4

Este directorio contiene copias literales de los artefactos vivos de la MacM1 que
la MacM4 necesita para operar igual que esta máquina: el router de despacho por CID,
el registro de estado compartido, la visibilidad por watchdog, la autonomía acotada
en diálogos del navegador, el router de skills por prompt y los skills del workspace.

La teoría y el porqué de cada pieza está en los documentos `docs/M1-01` a `docs/M1-06`
del repo. Este README es el inventario operativo: qué archivo es, a dónde va en la
MacM4 y qué rutas o valores hay que adaptar antes de usarlo.

## Contenido

```
macm4-adopcion/
  skills/                 copias de los 10 skills del workspace (portables)
  scripts/                skill-router.py, work-state.sh, router-watchdog.sh,
                          remote-debugging-autoclick.mjs, context-watchdog.sh
  launchagents/           plist del autoclick del diálogo Allow remote debugging
  agents-md/              extractos de AGENTS.md para pegar en el AGENTS.md de MacM4
  plugin-cid-dispatcher/  copia completa del plugin de despacho por CID
  PROMPT-MACM4.md         prompt de instalación completa (MacM4 sin ninguna base)
  PROMPT-MACM4-DELTA.md   prompt de actualización rápida (solo cambios del 2026-12-04)
  README.md               este archivo
```

## Qué prompt usar

| Situación | Prompt |
|---|---|
| La MacM4 no tiene nada instalado todavía (primera vez). | `PROMPT-MACM4.md` (instalación completa). |
| La MacM4 ya tiene la base (CID, work-state, watchdog, plugin base, skills viejos) y solo necesita las actualizaciones del 2026-12-04. | `PROMPT-MACM4-DELTA.md` (solo el delta). |

El delta cubre cuatro bloques: (1) skills `autonomia-navegador-y-apps` y `razonamiento-operativo` actualizados, (2) script `skill-router.py` nuevo + sección de ruteo de skills en AGENTS.md, (3) política de Chrome + watcher autoclick + sección Working Remotely actualizada en AGENTS.md, y (4) actualización del plugin `cid-dispatcher` con la integración de skill-router (solo si la MacM4 atiende Signal).

## Rutas y valores que hay que adaptar (MacM1 usa el usuario `sssllc`)

El usuario de la MacM4 puede NO ser `sssllc`. Antes de instalar, reemplaza estas
rutas absolutas por las de la MacM4 (usa el `$HOME` real del usuario).

| Archivo | Línea / variable | Valor MacM1 | Qué hacer en MacM4 |
|---|---|---|---|
| `scripts/skill-router.py` | `SKILLS_DIR` | `/Users/sssllc/.openclaw/workspace/skills` | Apuntar al `skills/` del workspace de MacM4. |
| `scripts/skill-router.py` | ruta de `mission-detect.py` | `/Users/sssllc/software-engineering-with-ai-agents/solution/mission/mission-detect.py` | Apuntar a `mission-detect.py` si existe; si no está, el router de skills sigue funcionando sin la detección de misión. |
| `scripts/work-state.sh` | `WORKSPACE` | `/Users/sssllc/.openclaw/workspace` | Apuntar al workspace de MacM4. |
| `scripts/remote-debugging-autoclick.mjs` | `LOG` | `/Users/sssllc/.openclaw/workspace/memory/remote-debugging-autoclick.log` | Apuntar a `memory/` del workspace de MacM4. |
| `scripts/router-watchdog.sh` | `SIGNAL_TARGET` | placeholder `+1XXXXXXXXXX` (ya sanitizado) | Poner el número E.164 de Miguel, o exportarlo como variable de entorno `SIGNAL_TARGET`. Usa `$HOME` y `command -v openclaw`, así que el resto es portable. |
| `launchagents/com.phidimensions.remote-debugging-autoclick.plist` | `__NODE_BIN__`, `__WORKSPACE__` | placeholders | Reemplazar por la ruta del node con permiso de Accesibilidad y por el workspace de MacM4. Instrucciones dentro del propio plist. |

## Qué se sanitizó

- `scripts/router-watchdog.sh`: el `SIGNAL_TARGET` tenía el número real de Miguel.
  Se reemplazó por `${SIGNAL_TARGET:-+1XXXXXXXXXX}` con nota de adaptación.
- `plugin-cid-dispatcher/test/pending-text.test.mjs`: la constante `MIGUEL` tenía el
  número real. Se reemplazó por `+1XXXXXXXXXX`.
- `launchagents/…plist`: se reemplazaron las rutas absolutas del node y del script
  por los placeholders `__NODE_BIN__` y `__WORKSPACE__`.
- NO se copió ninguna llave, token, `WORK_STATE.json`, memoria, ni datos de clientes.
  Los skills `mulesoft-platform-architecture-doc` y `phidimensions-account-dossier`
  solo contienen nombres de parámetros (`client_id`, `client_secret`, `MIRO_TOKEN`)
  como placeholders, no credenciales reales.

## Orden de instalación recomendado

El detalle ejecutable está en `docs/M1-06-paquete-adopcion-macm4.md`. Resumen:

1. Skills + scripts + extractos de `agents-md/` (base: el agente ya razona y rutea).
2. Plugin `cid-dispatcher` (si la MacM4 atiende Signal; si no, se omite).
3. LaunchAgent del autoclick + política de Chrome + cron del watchdog.
4. Verificaciones ejecutables.

## Pasos que requieren a Miguel (no los intenta el agente solo)

- Conceder permiso de **Accesibilidad** y **Screen Recording** al node/terminal en
  System Settings → Privacy & Security.
- Reiniciar Chrome para que cargue la política `RemoteDebuggingAllowed`.
