---
name: "razonamiento-operativo"
description: "Cómo razonar cualquier tarea operativa en la Mac de Miguel (abre, mueve, descarga, sube, revisa el chat, envía mensaje, screenshot, opera una app, pantalla, ventana): plan humano primero con meta y submetas, un intento por paso verificado, trabajo en pantalla 2 y narración paso a paso."
---

# Razonamiento operativo

Regla de Miguel (2026-12-04), nacida de un incidente real: tres workers y la sesión principal
quemaron más de una hora intentando mandar UN mensaje de Teams, probando herramientas al azar
(CDP, screenshots, Spaces, AX) sin un plan. Un humano lo habría pensado así: "¿Cómo mando un
mensaje a Karen por Teams? Primero abro Teams, tengo 2 monitores así que lo pongo en el
segundo, luego busco el chat de Karen, lo abro, escribo, envío". Este skill obliga a razonar
así siempre.

## El algoritmo (antes de tocar cualquier herramienta)

1. **Enuncia la meta en una frase de usuario**, no de herramienta. "Mandar X a Karen por
   Teams", no "hacer attach CDP al puerto 9222".
2. **Descompón en submetas humanas**, en orden: encontrar la app → ponerla donde pueda verla
   y trabajar → encontrar el objeto (chat, archivo, botón) → actuar → verificar.
3. **Elige UN camino por submeta ANTES de ejecutar**, el más simple que un humano usaría.
   Si existe un dato ya verificado hoy (ventana conocida, método que ya funcionó), ese camino
   gana. Nada de probar 4 mecanismos en paralelo a ver cuál pega.
4. **Un intento por paso, verificación inmediata.** Si el paso falló, diagnostica POR QUÉ
   falló (un dato, no una teoría) antes del siguiente intento. Dos fallos del mismo paso con
   la misma técnica = la técnica está mal, no insistas con ella.
5. **Presupuesto por submeta: ~3 minutos.** Si una submeta se come el presupuesto, parar,
   decir el bloqueo real y el dato que falta. Ciclar en silencio está prohibido.
6. **Narra cada paso a Miguel** en el reporte: "Paso 1: localicé la ventana (cómo). Paso 2:
   la moví a la pantalla 2. Paso 3: ...". Sin narración no hay forma de corregir el
   razonamiento.

## Reglas de pantalla (Miguel, 2026-12-04)

- **La ventana de OpenClaw (Control/chat) se queda donde está.** No se mueve, no se tapa,
  no se le roba el foco más tiempo del necesario.
- **Cuando hay más de 1 pantalla, el trabajo va en la OTRA pantalla.** Mover ahí la ventana
  de la app objetivo (set bounds al origin del display secundario) antes de operarla. Así
  Miguel ve el chat de OpenClaw en una pantalla y el trabajo del agente en la otra.
- Geometría: `CGGetActiveDisplayList` + `CGDisplayBounds` da el origin de cada display. El
  display que contiene la ventana de OpenClaw Control es el reservado.

## Hechos de ESTA Mac (verificados 2026-12-04, revalidar si algo falla)

- **screencapture sin permiso de Screen Recording devuelve SOLO el wallpaper**: las ventanas
  no salen. Si una captura muestra "escritorio vacío" pero AX o Quartz reportan ventanas
  onscreen, el problema es el permiso de captura, NO que la ventana no exista. Chequeo:
  `CGWindowListCopyWindowInfo` (layer 0, onscreen) vs lo que muestra la imagen. Fix único de
  Miguel: System Settings → Privacy & Security → Screen & System Audio Recording → activar el
  node del Gateway.
- **La vía confiable para operar web apps en Chrome es el árbol de accesibilidad**, no los
  pixeles: `AXEnhancedUserInterface = true` en el proceso Chrome expone el contenido web
  (botones, filas, cajas) con títulos; se navega con AXPress/AXFocused y se verifica leyendo
  el árbol. No requiere ver la pantalla y no depende de CDP (cero prompts de remote
  debugging).
- Chrome AppleScript (`tell application "Google Chrome"`) da tabs/URLs y cambia el tab
  activo; System Events solo ve ventanas del Space actual; las ventanas de Chrome listadas
  por su scripting existen aunque AX no las vea.
- El mensaje con tildes se pega con pbcopy (LANG UTF-8) + Cmd+V; verificar el contenido del
  compose leyendo su value en el árbol AX antes de Enter.

## Persistencia

Cada hecho nuevo de esta máquina que cueste más de un intento descubrir se escribe aquí o en
`memory/YYYY-MM-DD.md` el mismo día. Repetir un descubrimiento es un defecto.
