---
name: "contact-intel-apollo-linkedin-lusha"
description: "Capturar contactos B2B (email/teléfono) con Apollo web y LinkedIn+extensión Lusha; control de mouse SO con regla de no pisar el mouse del usuario."
---

# Capturar contactos con Apollo y LinkedIn+Lusha

Procedimiento para capturar email/teléfono verificados de prospectos B2B usando el browser perfil `user` (sesión real de Miguel, logueado en Apollo y Lusha). Registra lo que funciona y lo que NO, descubierto en producción.

## REGLA DURA: no pisar el mouse de Miguel (oversight)
Antes de CUALQUIER acción que use el mouse a nivel sistema (cliclick), **detecta si Miguel está usando el mouse**:
1. Lee la posición: `cliclick p:.`; espera ~1.5s; léela otra vez.
2. Si cambió sin que YO haya mandado un movimiento, **Miguel está usando el mouse**.
En ese caso: **PARA, no muevas ni cliques nada**, y avísale en el chat: "Voy a usar el mouse; por favor deja de moverlo y dime cuando termines." Espera su instrucción explícita ("continúa") antes de tocar el mouse. Compartimos el mismo cursor: si los dos lo movemos, mis clics caen en otro lado y se arruina todo. Relacionado con [[feedback-parar-en-stop-y-duda]].

## Antes de empezar (obligatorio)
- Candado de pantalla: `~/.openclaw/workspace/locks/screen-lock.sh acquire <tarea>`; `renew <tarea>` en CADA turno; `release` al terminar la ronda.
- Browser: usar siempre `profile:"user"` (sesión logueada). Verificar con `browser status`.
- **Higiene de ventanas/pestañas:** trabaja SIEMPRE en la pestaña/ventana que Miguel mira. Corre `browser tabs` y confirma el `targetId`; abre los perfiles nuevos en ESA ventana. Cada ventana puede tener distinto ancho; calibra coordenadas con un screenshot de la ventana correcta. Ojo: con varios monitores la ventana puede estar en X negativa.
- Eficiencia de tokens: extrae datos con `browser act kind:evaluate` (JS) en vez de `snapshot` aria completo. Usa `snapshot interactive maxChars:1500` solo cuando necesites un ref.

## Lectura de pantalla (sin imagen del MCP)
`browser screenshot` FALLA la validación Zod al retornar (error MCP), PERO el JPEG SÍ se escribe en disco. NO usa el mouse. Flujo:
1. `browser screenshot profile:user targetId:<tab> type:jpeg` -> ignora el error.
2. `find ~/.openclaw/media/browser -mmin -1 -iname '*.jpg' | xargs ls -t | head -1` -> archivo más nuevo.
3. `Read <archivo.jpg>` -> lee la imagen y OCR de lo que haga falta (panel Lusha, etc.).

## Apollo (app.apollo.io)
### Funciona
- **Atasco de vista guardada:** la página People puede quedar en una vista guardada (p.ej. "Copy of Default view") con "Total 0" (busca tus registros guardados, no la base global). Cambia el combobox "Seleccionar vista" a **"Vista predeterminada" (Sistema)**.
- **Por nombre:** URL `https://app.apollo.io/#/people?page=1&qKeywords=<Nombre>`. Devuelve homónimos.
- **Por empresa (lo más confiable):** filtro "Empresa" -> input `Buscar empresas` -> selecciona la opción (p.ej. `Seguros Mundial | segurosmundial.com.co`).
- **Inputs React:** ubicar el `<input>` por placeholder y usar native value setter + evento `input` (no `act:type`, que golpea el wrapper).
- **Extracción barata (JS):** `document.querySelectorAll('a[href*="/people/"]')`, subir al row, leer nombre+cargo+empresa.
### No funciona / trampas
- qKeywords con nombre+empresa juntos -> 0 (campos separados).
- Apollo puede NO tener a la persona (caso real: decisores de TI de Seguros Mundial ausentes). Si la empresa lista ~18 y no está tu objetivo, pasa a Lusha.

## LinkedIn (perfil user)
### Funciona
- Búsqueda: `https://www.linkedin.com/search/results/people/?keywords=<Nombre+Empresa>`; extrae perfiles con JS (`a[href*="/in/"]`, `closest('li')`).
- El `innerText` del body trae nombre+headline aunque `h1` salga vacío.
- "Contact info": `.click()` por JS abre el modal; normalmente solo correo genérico/RR.HH.

## Lusha (extensión sobre LinkedIn) — fuente principal
### Funciona
- Inyecta un panel a la derecha con email/teléfono + badge de calidad (A+, etc.).
- Si el contacto YA fue revelado (cache), el dato aparece como texto y se LEE por screenshot-en-disco (no mueve el mouse).
- El panel trunca emails largos con "..."; la parte local suele verse completa y el dominio se confirma abajo; reconstruye verificable, no adivinado.
### No funciona (causa raíz)
- El panel es un **IFRAME CROSS-ORIGIN de la extensión** (`elementFromPoint` -> `IFRAME#LU__extension_iframe`). Su contenido NO es legible por JS y `browser clickCoords`/`act:click` NO accionan su botón "Show details" (clic sintético no entra al iframe).
- `app.lusha.com` NO resuelve (DNS ENOTFOUND).

## Reveal de datos enmascarados: clic real a nivel SO (cliclick)
El único clic que el iframe de Lusha acepta es un clic REAL del SO. Dos vías:
- **(A) Miguel hace el clic.** Lo más confiable. Tú lees por screenshot y registras.
- **(B) OpenClaw con cliclick** (requiere setup; aplica primero la REGLA DURA de no pisar el mouse):
  - **Requisitos:** `brew install cliclick`; y permiso de **Accesibilidad de macOS** para el binario host (node de OpenClaw, `/opt/homebrew/opt/node/bin/node`). Sin Accesibilidad, los movimientos se ignoran con warning. Abrir el panel correcto: `open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"`.
  - **Ventana activa:** un clic sobre ventana inactiva en macOS solo la enfoca (se "traga" el clic). Activa Chrome antes (`osascript -e 'tell application "Google Chrome" to activate'`). Caveat: si hay varias ventanas de Chrome, la activación trae la frontmost, que puede no ser la del perfil; AppleScript a veces devuelve `windows=0` (sin permiso de Automatización para Chrome). Verifica que el clic aterriza (ver calibración).
  - **Coordenadas multi-monitor:** cliclick usa un espacio TODO-POSITIVO con origen en la esquina del bounding box de todos los monitores. Obtén los límites: `osascript -e 'tell application "Finder" to get bounds of window of desktop'` -> `{minX,minY,maxX,maxY}`. Entonces `cliclick_X = macG_X - minX`, `cliclick_Y = macG_Y - minY`. `macG_X = window.screenX + viewport_x`. OJO: `window.screenY` suele ser el TOPE DEL VIEWPORT (no sumar el alto del chrome); confírmalo con calibración, no asumas.
  - **Calibración exacta (no adivinar Y):** inyecta un listener `document.addEventListener('click',e=>window.__lastClick={x:e.clientX,y:e.clientY},true)`, haz UN clic en zona de la PÁGINA (no el iframe), lee `window.__lastClick` y despeja el desfase real entre cliclick y viewport. Con el desfase, calcula el botón objetivo. Si `__lastClick` es null, el clic no cayó en la página (ventana inactiva o monitor equivocado): corrige antes de seguir.
  - **Verificación:** tras clicar "Show details", screenshot-en-disco; éxito = el dato se desenmascara y los créditos bajan. Si no, NO repitas a ciegas: re-calibra o pásalo a la vía (A).

## Registro del dato (trazabilidad obligatoria)
Por cada contacto: nombre, cargo exacto (LinkedIn), email, teléfono, **fuente** (Lusha/Apollo), **fecha**, **calidad** (badge Lusha), y si fue cache o reveal. Cruzar Apollo + Lusha. Nada se envía a ningún contacto sin OK de Miguel. Ver `[[feedback-trazabilidad-y-calidad-inteligencia]]`, `[[feedback-browser-ventana-correcta]]`, `[[feedback-parar-en-stop-y-duda]]`.
