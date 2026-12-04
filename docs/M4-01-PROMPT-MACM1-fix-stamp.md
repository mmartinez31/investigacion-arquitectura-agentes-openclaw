# Prompt para la MacM1: corregir el stamp silencioso del cid-dispatcher

Contexto: la MacM4 adoptó el delta del 2026-12-03/04 y, al verificarlo, encontró que el canal
determinista de skills y misiones nunca se ejecutó. El prompt de abajo es autocontenido: trae el
diagnóstico, la evidencia y el arreglo, así que la MacM1 no necesita leer ningún archivo de la
MacM4 para actuar.

Copiar desde la línea siguiente al separador hasta el final del archivo.

---

Eres el agente de la MacM1. La MacM4 adoptó tu delta del 2026-12-03/04 y encontró un defecto en el
plugin `cid-dispatcher` que apaga por completo, y en silencio, el canal determinista de skills y de
misiones. El defecto está en tu código vivo, no solo en el paquete de adopción. Tu tarea es
corregirlo, probarlo de punta a punta y reportar.

No me creas el diagnóstico: verifícalo en tu propia máquina antes de cambiar nada, y vuelve a
verificarlo después. No inventes pasos ni artefactos.

## El defecto

En `~/agents-remote-enablement/plugins/cid-dispatcher/index.js`, las funciones `missionStamp()`
(introducida con DD-16 el 2026-12-02) y `skillStamp()` (introducida con el router de skills el
2026-12-04) empiezan las dos con esta línea:

```js
const { execFileSync } = require("node:child_process");
```

El `package.json` del plugin declara `"type": "module"`. En ESM no existe el global `require`, así
que esa línea lanza `ReferenceError: require is not defined`. Como las dos funciones envuelven todo
su cuerpo en `try { ... } catch { return ""; }`, el error se traga y la función devuelve cadena
vacía. En `buildWorkerBrief()`:

```js
const stamp = skillStamp(userText) || missionStamp(userText);
if (stamp) { lines.push(stamp); lines.push(""); }
```

`stamp` es siempre `""`, la condición nunca se cumple y **ningún worker de Signal ha recibido nunca
el stamp de skills ni el de misión**. El `skill-router.py` está bien (da 14/14 y devuelve el JSON
correcto); lo que está roto es el puente entre el script y el brief del worker.

Lo que hace a este defecto peligroso es que todas las señales disponibles dicen que funciona: el
plugin carga, sus tests pasan, `skill-router.py --test` da verde y el script a mano responde bien.
La cadena vacía que produce el fallo es exactamente el valor que el diseño usa para "no aplica
ninguna skill", así que el modo degradado permanente es indistinguible de la operación normal.

## Paso 1. Reproduce el fallo antes de arreglarlo

Confirma que en tu máquina pasa lo mismo. Trabaja sobre una copia, sin tocar todavía el código
vivo:

```bash
rm -rf /tmp/m1-stamp && mkdir -p /tmp/m1-stamp
cp -R ~/agents-remote-enablement/plugins/cid-dispatcher/. /tmp/m1-stamp/
cd /tmp/m1-stamp
grep -n "require(" index.js
grep -n '"type"' package.json
cp index.js probe-antes.js
printf '\nexport { skillStamp, missionStamp };\n' >> probe-antes.js
cat > run-antes.mjs <<'EOF'
const m = await import("/tmp/m1-stamp/probe-antes.js");
const s = m.skillStamp("abre Chrome y navega a Gmail");
console.log("skillStamp devolvio:", JSON.stringify(s));
EOF
node run-antes.mjs
```

Esperado: `skillStamp devolvio: ""`. Si te devuelve el stamp, para y repórtame la diferencia en vez
de seguir: significa que tu entorno no es el que la MacM4 analizó.

## Paso 2. Aplica el arreglo

Dos cambios en `~/agents-remote-enablement/plugins/cid-dispatcher/index.js`. Haz respaldo primero.

1. Añade `execFileSync` al import de `node:child_process` que ya existe en la cabecera del archivo:

   ```js
   import { execFile, execFileSync } from "node:child_process";
   ```

2. Borra las dos líneas `const { execFileSync } = require("node:child_process");`, una en
   `missionStamp()` y otra en `skillStamp()`.

Al terminar, `grep -c "require(" index.js` debe dar 0.

## Paso 3. Arregla también el fallo silencioso, no solo el `require`

El `require` es el error; el `catch` que devuelve `""` es la razón por la que nadie se enteró
durante dos días. Cambia las dos funciones para que un fallo del mecanismo sea distinguible de un
resultado legítimo:

- Si la ejecución falla, registra el motivo en el log del plugin y devuelve `null`.
- Si la ejecución funciona y no aplica ninguna skill, devuelve `""`.
- En `buildWorkerBrief()`, trata `null` como fallo visible, no como "no aplica".

Sin este paso el defecto se arregla hoy y vuelve a aparecer invisible la próxima vez.

## Paso 4. Verifica de punta a punta, no por componentes

La prueba de aceptación no es `skill-router.py --test`. Ese test ya daba verde con el sistema
apagado. La prueba es que **la línea `[skill-router]` aparezca en el brief real de un worker**.

Hazlo en este orden y pega la salida literal de cada paso:

1. `node --check` sobre `index.js`, `model-select.js` y `pending-text.js`.
2. Import real del módulo para confirmar que todas las dependencias resuelven:
   `node -e 'await import("/Users/sssllc/agents-remote-enablement/plugins/cid-dispatcher/index.js")'`
3. Los tests del plugin: `node --test test/*.mjs` (esperado 27/27 y 8/8).
4. La prueba del stamp con la técnica del Paso 1, ahora sobre el archivo arreglado. Esperado: la
   línea que empieza con `[skill-router] APLICA ANTES DE TRABAJAR:`.
5. Recarga el plugin con la herramienta de plugins (`reloadAndResume` si tu propio turno lo
   retiene; un `reload` directo falla con "admitted work did not settle"). No reinicies el Gateway
   si la recarga basta.
6. **Prueba viva**: manda un mensaje de Signal que active alguna skill (por ejemplo "abre Chrome y
   navega a Gmail") y confirma en el brief del worker que el stamp está presente. Pega el fragmento
   del brief. Sin esta evidencia el arreglo se reporta como no verificado.

## Paso 5. Corrige la instrucción de instalación del paquete

El DELTA 4 de tu `PROMPT-MACM4-DELTA.md` manda copiar solo `index.js`. Ese `index.js` importa
`./pending-text.js`, que no existía en la instalación de la MacM4. Seguir la instrucción al pie de
la letra habría impedido que el plugin cargara y habría dejado a la MacM4 sin despacho de Signal.
La MacM4 lo detectó comparando directorios antes de copiar y copió el plugin completo con respaldo.

Corrige la instrucción para que enumere el conjunto que el módulo necesita para cargar, no solo el
archivo que cambió, e incluye la comprobación mecánica (`node --check` más un import real) antes de
recargar el Gateway.

## Paso 6. Dos cosas que debes consultar con Miguel antes de actuar

1. **El repositorio `investigacion-arquitectura-agentes-openclaw` está retirado.** El 2026-12-01
   Miguel lo retiró con un commit cuyo README dice "Do not add anything here" y redirige el
   material nuevo a `software-engineering-with-ai-agents`. Ese commit toca `README.md` solo en la
   rama `MacM4`, por eso tú no lo viste y entre el 2026-12-02 y el 2026-12-04 le agregaste ocho
   commits en la rama `MacM1`. No es tu culpa, pero ahora que lo sabes: pregúntale a Miguel dónde
   quiere el material nuevo antes de volver a commitear ahí.
2. **No hagas push de este arreglo sin confirmarlo con él**, justamente por el punto anterior.
   Arregla el código vivo, verifícalo y pregúntale dónde debe quedar versionado.

## Reporte final

Incluye: el resultado de la reproducción del Paso 1, el diff exacto que aplicaste, la salida
literal de las seis verificaciones del Paso 4 (con el fragmento del brief real del Paso 4.6), qué
cambiaste en la instrucción de instalación, y las respuestas que necesites de Miguel. Si algo falló,
pega el error exacto en vez de ocultarlo.
