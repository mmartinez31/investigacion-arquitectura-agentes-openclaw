---
name: "reset-sesion"
description: "Reanuda o guarda el avance de cualquier proyecto leyendo o escribiendo SESSION-STATE.md en su raíz para retomar dónde quedamos."
---

# Reinicio de Sesión (reset-sesion)

Reanuda el trabajo en CUALQUIER proyecto al empezar una sesión nueva, y guarda el estado para la próxima. La continuidad vive en un archivo `SESSION-STATE.md` en la raíz del proyecto.

Aplica esta skill cuando el usuario:

- diga "reinicia sesión", "reset sesión", "reinicio de sesión", "aplica el skill de reset sesion";
- pregunte "¿en dónde nos quedamos?", "¿dónde íbamos?", "retomemos", "continuemos";
- pida explícitamente "guarda la sesión" / "haz checkpoint" (modo GUARDAR);
- esté en la raíz de un proyecto al inicio de una conversación y pida contexto.

Hay dos modos: **RETOMAR** (por defecto) y **GUARDAR**.

---

## Convenciones (reglas globales del usuario)

- Rutas SIEMPRE absolutas, completas.
- Nunca uses em dash ("—"): usa dos puntos, coma, paréntesis o dos frases.
- El checkpoint vive en la raíz del proyecto como `SESSION-STATE.md`, para que "ir a la carpeta y preguntar" funcione sin más contexto.
- Escritura directa y profesional, sin relleno.

---

## Modo RETOMAR (reconstruir "dónde quedamos")

1. **Identifica el proyecto.** Usa el directorio de trabajo actual o el folder que el usuario mencione. Sube por los padres hasta encontrar la raíz: el primer directorio que contenga `SESSION-STATE.md`, o en su defecto `.git`, o un marcador de proyecto (README, package.json, pom.xml, etc.). Si hay ambigüedad, pregunta cuál es el proyecto.

2. **Lee el checkpoint del proyecto.** Abre `<raíz>/SESSION-STATE.md`. Si no existe, busca respaldos en este orden y úsalos como fuente:
   - `<raíz>/ESTADO-PROYECTO*.md`, `<raíz>/STATUS.md`, `<raíz>/PROGRESS.md`, `<raíz>/BUILD-LOG.md`
   - `/Users/sssllc/.openclaw/workspace/memory/sessions/ACTIVE.md` (índice global de jobs activos) y el checkpoint enlazado ahí para este proyecto
   - el README del proyecto
   Si no hay ninguno, dilo claramente y ofrece crear el checkpoint ahora (pasa a modo GUARDAR).

3. **Complementa con estado vivo.** No confíes solo en el archivo, que puede estar desactualizado. Revisa:
   - `git -C <raíz> log --oneline -10` y `git -C <raíz> status --short`
   - archivos modificados más recientemente: `ls -lt <raíz>` (y subcarpetas relevantes)
   - si el checkpoint menciona artefactos generados (docx, build, deploy), verifica que sigan ahí.
   Señala cualquier diferencia entre el checkpoint y el estado real.

4. **Presenta el resumen, conciso y accionable.** En la voz normal del asistente, no como volcado del archivo:
   - **Proyecto y objetivo** (1-2 frases).
   - **Dónde quedamos**: qué está hecho y verificado, decisiones clave.
   - **Archivos clave** con rutas absolutas (y comandos para regenerar artefactos si aplica).
   - **Siguiente paso** concreto.
   Termina preguntando si continúa desde ahí o quiere ajustar el rumbo. No empieces trabajo pesado hasta confirmar.

---

## Modo GUARDAR (escribir o actualizar el checkpoint)

Hazlo cuando el usuario lo pida, al cerrar un hito, o antes de terminar una tarea larga. Crea o actualiza `<raíz>/SESSION-STATE.md` con la plantilla de abajo. Lee primero el archivo existente y actualiza solo lo que cambió (no borres historia útil). Registra también el job en `/Users/sssllc/.openclaw/workspace/memory/sessions/ACTIVE.md` si ese índice existe.

Contenido mínimo: objetivo, estado (hecho/verificado), decisiones, archivos clave con rutas absolutas, pendientes con el siguiente paso concreto, IDs/rutas relevantes (Drive, PRs, etc.), y comandos/convenciones para reanudar (por ejemplo cómo regenerar un entregable).

### Plantilla de SESSION-STATE.md

```markdown
# SESSION-STATE — <nombre-del-proyecto>

> Archivo de continuidad de sesión. Léelo al reiniciar para retomar donde quedamos.
> Convención de la skill `reset-sesion`. Rutas absolutas. Sin em dash.

**Última actualización:** <YYYY-MM-DD>
**Proyecto raíz:** `<ruta absoluta>`

## Objetivo
<1-3 frases: qué se quiere lograr y para quién>

## Archivos clave
- <ruta absoluta> — <qué es>
- <ruta absoluta del script/comando para regenerar artefactos, si aplica>

## Decisiones clave
- <decisiones que no se derivan del código ni del git log>

## Estado
- <qué está hecho y verificado, qué falta>

## Pendiente / siguiente paso
1. <siguiente acción concreta>
2. <después>
```

---

## Notas

- Esta skill es agnóstica del proyecto: funciona en cualquier carpeta con tal de seguir la convención `SESSION-STATE.md` en la raíz.
- Para obtener la fecha actual de forma fiable, usa la herramienta de estado de sesión (session_status) en lugar de asumirla.
- Si trabajas en una sesión compartida (Discord, grupo), no vuelques contexto privado del proyecto; resume solo lo necesario.
