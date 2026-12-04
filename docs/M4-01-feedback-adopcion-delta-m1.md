# 2026-12-04 · El canal determinista de skills y misiones nunca se ejecutó: `require()` dentro de un módulo ESM, con el error tragado por un `catch`

Hallazgo de la MacM4 durante la adopción del delta de la MacM1 (skills y actualizaciones del
2026-12-03/04). El mecanismo que debía garantizar que cada worker leyera sus `SKILL.md` antes de
trabajar estaba instalado, documentado y verde en sus propias pruebas, y aun así no corrió ni una
vez.

## QUÉ SE OBSERVÓ

El plugin `cid-dispatcher` antepone al brief de cada worker una línea (`stamp`) que le ordena leer
los `SKILL.md` aplicables antes de ejecutar la tarea, y lo mismo para el contrato de misión. Las dos
funciones que producen esa línea, `skillStamp()` y `missionStamp()`, devuelven cadena vacía en el
100% de las invocaciones. El resultado es que ningún worker de Signal recibió nunca el stamp de
skills ni el de misión.

Nada en el sistema lo reportaba. No había error en logs, el plugin cargaba bien, los tests del
plugin pasaban (27/27 y 8/8), `skill-router.py --test` daba 14/14 casos OK, y el script invocado a
mano devolvía el JSON correcto. Todas las señales disponibles decían que el mecanismo funcionaba.

## CASO

- Proyecto: `agents-remote-enablement/plugins/cid-dispatcher` (router CID de Signal), versionado en
  `investigacion-arquitectura-agentes-openclaw`, rama `MacM1`, commit `a26a53c`.
- Fecha de detección: 2026-12-04, MacM4, al instalar el DELTA 4 del paquete `macm4-adopcion/`.
- Código afectado, `index.js` del paquete:
  - línea 189, dentro de `missionStamp()` (introducida con DD-16 el 2026-12-02)
  - línea 212, dentro de `skillStamp()` (introducida con el router de skills el 2026-12-04)

  Las dos líneas son idénticas:

  ```js
  const { execFileSync } = require("node:child_process");
  ```

  Las dos funciones envuelven todo su cuerpo en `try { ... } catch { return ""; }`, y su resultado se
  consume en la línea 234:

  ```js
  const stamp = skillStamp(userText) || missionStamp(userText);
  if (stamp) { lines.push(stamp); lines.push(""); }
  ```

- `package.json` del plugin, línea 5: `"type": "module"`. El plugin es ESM, y en ESM no existe el
  global `require`.

- Evidencia directa en el node con el que corre el Gateway (v26.13.1):

  ```
  REQUIRE_FALLA: ReferenceError require is not defined
  ```

- Evidencia sobre el archivo real del plugin. Exportando `skillStamp` sin tocar nada más y
  llamándolo con un prompt que el router sí clasifica:

  ```
  skillStamp devolvio: ""
  resultado: VACIO -> el stamp NUNCA llega al brief
  ```

- Verificación del arreglo en una copia aislada, cambiando el `require` local por un import de
  módulo y sin modificar ninguna otra línea:

  ```
  skillStamp devolvio:
  [skill-router] APLICA ANTES DE TRABAJAR: lee y obedece .../razonamiento-operativo/SKILL.md +
  .../autonomia-navegador-y-apps/SKILL.md antes de ejecutar cualquier paso de esta tarea.
  resultado: OK -> el stamp SI llega al brief
  ```

El `ReferenceError` se lanza en la primera línea del `try`, antes de cualquier trabajo útil, y el
`catch` lo convierte en la cadena vacía que el diseño reserva para "no aplica ninguna skill". El
código no puede distinguir "no aplica" de "no pude ejecutarme".

## CAUSA RAÍZ

Son dos causas que se necesitan mutuamente. Ninguna sola habría producido el fallo silencioso.

1. **Error de módulos**: `require()` usado dentro de un paquete declarado `"type": "module"`. Es un
   error que no se ve en revisión de código porque la línea es idiomática en CommonJS y el archivo
   no da ninguna pista local de que es ESM. Tampoco lo detecta `node --check`, que valida sintaxis y
   no la existencia de los identificadores en tiempo de ejecución.

2. **Catch que colapsa el fallo del mecanismo con un resultado legítimo del negocio**: `catch { return "" }`
   fue una decisión deliberada ("advisory by design: any failure returns `""` and dispatch proceeds
   normally"), razonable para la falla que se anticipaba, que era que `python3` o el script no
   estuvieran disponibles. El problema es que esa misma cadena vacía es el valor normal cuando el
   prompt no activa ninguna skill. Al compartir el mismo valor de retorno, el modo degradado
   permanente se volvió indistinguible de la operación normal.

La causa de segundo orden es la **verificación por proxy**: se validó el componente verificable
(`skill-router.py`, que es correcto y pasa sus 14 casos) y se dio por verificado el sistema. Nunca
se comprobó el eslabón que une el script con el brief del worker. El artefacto fácil de probar se
probó; el pegamento, no.

## POR QUÉ PASA CON IA

- **El agente verifica lo que es cómodo de verificar.** `skill-router.py --test` es una suite
  autocontenida que devuelve "14/14 casos OK", una señal fuerte y gratuita. Comprobar el stamp de
  punta a punta exige exportar una función interna del plugin o leer un brief real de un worker, que
  es trabajo incómodo. El agente se detuvo en la señal fuerte y la trató como prueba del conjunto.

- **El patrón se copió sin revalidar el contexto.** `skillStamp()` se escribió explícitamente como
  "mismo patrón que `missionStamp`", heredando el `require()` ya roto. El antecedente dentro del
  mismo archivo funciona como evidencia de corrección, y el segundo defecto nace con la apariencia
  de consistencia. Es imitación local, la misma mecánica del hallazgo del 2026-10-13.

- **El fallo silencioso no genera presión de corrección.** No hay log, no hay excepción, no hay
  degradación visible. El worker sigue trabajando y entregando, solo que sin haber leído sus reglas.
  Los efectos (una skill ignorada, un paso operativo mal razonado) se atribuyen al criterio del
  modelo y no a un mecanismo apagado. Es la variante de infraestructura del hallazgo del 2026-11-21.

- **Un mecanismo apagado es peor que ningún mecanismo.** Este caso es la vuelta de tuerca del
  hallazgo del 2026-11-22 (los patrones de la KB no se aplican porque el texto no se hace cumplir).
  Aquí la conclusión fue "el texto no basta, hay que llevarlo a código", el código se escribió, y el
  código no corrió. Al quedar documentado como resuelto, el problema original dejó de vigilarse y
  además se perdió la vigilancia humana que al menos existía cuando la regla era solo texto.

## PREVENCIÓN

1. **Un fallo del mecanismo nunca comparte valor de retorno con un resultado legítimo.** Si una
   función advisory puede fallar, debe distinguir los dos casos: devolver `null` (no pude
   ejecutarme) frente a `""` (ejecuté y no aplica nada), y registrar el fallo en el log, aunque el
   despacho continúe. Un `catch` vacío que retorna el valor neutro del negocio queda prohibido en
   código de enforcement.

2. **El enforcement se verifica de punta a punta, en su salida real, nunca por sus componentes.**
   Para este plugin, la prueba de aceptación es un brief de worker que contiene la línea
   `[skill-router]`, no un `--test` verde del script invocado. Mientras no exista esa evidencia, el
   mecanismo se reporta como no verificado.

3. **Todo enforcement lleva su propio canario.** Un contador o una línea de log por invocación
   (`stamp aplicado` / `stamp vacío`) convierte el modo degradado permanente en algo observable.
   Un mecanismo del que no se puede decir cuántas veces corrió hoy no está instrumentado.

4. **Un test de arquitectura prohíbe `require(` en paquetes ESM.** Es una regla de una línea en CI
   que habría detectado los dos defectos en el momento de escribirlos:
   `grep -rn "require(" --include=*.js` en todo paquete con `"type": "module"`.

5. **El paquete de adopción declara sus dependencias completas.** Ver el hallazgo secundario abajo.

## Hallazgo secundario: instrucción de instalación con dependencia faltante

El paso de instalación del DELTA 4 indicaba copiar un solo archivo, `index.js`. Ese `index.js`
importa `./pending-text.js` (línea 37), un módulo nuevo que no existía en la instalación de la
MacM4. Seguir la instrucción al pie de la letra habría impedido que el plugin cargara y habría
dejado a la máquina sin el router CID de Signal, es decir sin despacho de mensajes. La MacM4 lo
detectó comparando el directorio instalado contra el del paquete antes de copiar, y copió el plugin
completo (`index.js`, `pending-text.js`, `model-select.js`, `openclaw.plugin.json`, `package.json`,
`README.md`, `test/`) con respaldo previo.

Causa raíz: la instrucción de instalación se escribió enumerando el archivo que cambió, no el
conjunto que el archivo necesita para cargar. Un cambio que añade un import añade un artefacto de
despliegue, y eso no quedó reflejado.

Prevención: toda instrucción de copia de un módulo verifica primero que sus imports resuelvan en el
destino. La comprobación es mecánica y barata: `node --check` sobre cada archivo más un import real
del módulo (`await import(...)`) antes de recargar el Gateway. La MacM4 corrió las dos y por eso la
recarga no rompió Signal.

## Hallazgo terciario: una política escrita en una sola rama es una política invisible

El 2026-12-01 Miguel retiró el repositorio `investigacion-arquitectura-agentes-openclaw` con un
commit cuyo README dice **"Do not add anything here"** y redirige el material nuevo al repositorio
consolidado. Ese commit toca únicamente `README.md` y únicamente en la rama `MacM4`. La rama `MacM1`
no tiene el aviso, y entre el 2026-12-02 y el 2026-12-04 recibió ocho commits nuevos (M1-04, M1-05,
M1-06 y el paquete de adopción).

No es desobediencia de la MacM1: la MacM1 nunca pudo ver el aviso, porque vive en una rama que no
es la suya. Una política de repositorio escrita en una rama de trabajo solo la ve quien hace
checkout de esa rama.

Prevención: los avisos de ciclo de vida de un repositorio (retiro, congelamiento, mudanza) se
aplican a todas las ramas activas, o se hacen cumplir con un mecanismo que no dependa de la rama
(regla de protección, hook de pre-receive, archivado del repositorio en GitHub). Mientras el aviso
sea solo texto en una rama, hay que asumir que el resto de las ramas no lo conoce.

## Estado

- Diagnóstico y arreglo verificados en la MacM4 sobre una copia aislada (`/tmp/macm4-fixtest/`).
- El código vivo de la MacM4 y el del repositorio **no fueron modificados**, para que la corrección
  se aplique en el origen (MacM1) y las dos máquinas no divergan.
- Prompt listo para que la MacM1 ejecute la corrección:
  `docs/M4-01-PROMPT-MACM1-fix-stamp.md`.
