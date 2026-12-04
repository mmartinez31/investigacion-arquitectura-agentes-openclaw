---
name: "presentacion-profesional"
description: "Crear presentaciones y plantillas cliente-ready: fuentes conciliadas, panel evaluador, build python-pptx, checks 3B.4, QA en Google Slides, tono formal LATAM."
---

# Presentación profesional (PPTX cliente-ready)

Proceso para crear presentaciones nuevas a partir de documentos fuente, con la calidad validada en los proyectos Fragua y GCO (junio 2026) e incorporando las rondas de revisión de Miguel a los decks entregados. El objetivo, la audiencia y los documentos cambian en cada proyecto; este proceso no.

## Antes de empezar

Lee SIEMPRE estos archivos como reglas de trabajo:

1. Las guías de estilo de Miguel: la master en `~/writing_style_guides/WRITING_STYLE_MASTER.md`, y la de presentaciones (`style-presentations-proposals.md`) ahora en `~/presentations_style_guides/`, incluida su PART 3B (lenguaje y tono para decks cliente-facing en México/LATAM). PART 3B prevalece sobre cualquier regla de este skill si hay conflicto.
2. `~/.openclaw/workspace/fragua_presentacion/log/lecciones-y-recomendaciones.md` — secciones "Recomendaciones GENERALES" y lecciones por proyecto. Es un archivo acumulativo entre proyectos: al terminar, AGREGA tus lecciones nuevas ahí (nunca lo sobreescribas).
3. `~/.openclaw/workspace/fragua_presentacion/log/principios-de-diseno.md` — sistema de diseño y jerarquía tipográfica de referencia.
4. Como referencia de implementación: `~/.openclaw/workspace/fragua_presentacion/build_deck.py` (helpers `txt`/`rect`/`card`/`title_block`/`brand`, Gantt por shapes, sistema de color).
5. Si el entregable incluye una plantilla de captura que el cliente llena (Excel de inventario/discovery), aplica además la regla **3B.20** del style guide: el cliente entrega hechos y conteos, nunca autoevaluaciones Baja/Media/Alta; el Excel solo lleva el inventario y es autoexplicativo (las explicaciones van en una guía aparte); nivel de obligación en el texto del título del grupo, no en el color; sin tiempos de llenado; valida con role-play de un agente en el rol del lector.

## Proceso obligatorio, en orden

### 1. Fuentes primero

- Lee TODOS los documentos fuente antes de redactar nada. Para .docx usa `textutil`; para .xlsx usa openpyxl; para extraer logos de PDFs usa PyMuPDF.
- Logos: usa los assets oficiales de `/Users/sssllc/phidimensions_marketing/logos/` con la variante correcta por fondo (horizontal dark-background en portadas/cierres oscuros; versión white-background en pies de página claros). Extracciones de PDF a baja resolución NO sirven para decks de cliente: si falta un asset, pídelo a Miguel ANTES de construir.
- Cada número del deck debe rastrearse a una fuente. Si dos fuentes difieren, el deck concilia explícitamente (ej.: "10 desplegadas, 5 con tráfico") y la discrepancia se anota en `log/reporte-discrepancias.md`.
- Números de inventario que pueden crecer se presentan como "aproximadamente N". El esfuerzo se presenta como inversión ("aprox. N horas de esfuerzo combinado entre arquitectura y desarrollo como parte de la inversión de PhiDimensions"), nunca como cifra seca.
- No inventes datos. Si falta algo (tarifas, fechas, acuerdos), se declara como pendiente explícito; un monto inventado es peor que su ausencia.

### 2. Evaluación antes de pulir

- Con el contenido en borrador (antes de invertir en maquetación), evalúalo con un panel de 3-4 subagentes en paralelo con roles que correspondan a la audiencia real que verá el deck (en Fragua: PM, CIO, arquitecto de infraestructura, arquitecto de soluciones; el CIO y el de infraestructura encontraron las fallas más graves — incluye siempre un rol escéptico de negocio y uno técnico profundo).
- Suma SIEMPRE una pasada con el lente de "audiencia técnica exigente en México/LATAM": registro formal, títulos directos, vocabulario aceptado (ver sección de redacción).
- Aplica el 100% de los hallazgos críticos. Los que decidas NO aplicar, documéntalos en el log de decisiones con la razón.

### 3. Construcción por script

- Genera el deck con python-pptx en un `build_deck.py` que es LA fuente de verdad: para cambios se edita el .py y se re-corre; nunca se edita el .pptx a mano.
- Charts, Gantt y diagramas con shapes nativos de PowerPoint, no imágenes: sobreviven la importación a Google Slides y quedan editables por Miguel y el cliente.
- Fuente Arial (o equivalente garantizado en Google Slides); las fuentes exóticas se sustituyen y rompen el layout.
- En Gantts por shapes: toda barra debe mostrar su etiqueta. Si usas un umbral de ancho para decidir si la barra lleva texto, las barras cortas quedan mudas: baja el umbral y reduce la fuente en barras angostas en vez de omitir el texto.
- Orden del deck: los Pre-Requisitos del cliente (lo que puede arrancar hoy) van AL INICIO, no al final. En listas priorizadas, lo que "bloquea el inicio" va arriba.

### 4. Verificación programática después de CADA regeneración

Antes de considerar listo cualquier entregable (y de nuevo tras cada corrección), corre un check por código (python-pptx/openpyxl) sobre TODO el texto que valide:

- **La tabla COMPLETA de vocabulario prohibido de 3B.4** (aporta/aportan, traslape/solapamiento, reversa, "vive en", lámina, humo suelto, etc.). Lección dura: "aporta" reapareció en el deck GCO porque el check de esa ronda no incluía la tabla 3B.4 — el check sin la tabla NO cuenta como check.
- Framing "ustedes X; nosotros Y" (3B.21): busca "ustedes", "nos dan", "aporta" en cualquier forma.
- Jerga interna de estimación ("supuesto" — usa word boundary: "presupuesto" es falso positivo) y meta-instrucciones sobre el documento ("se llena una sola vez") (3B.18/3B.19).
- En plantillas de captura: cero escalas Baja/Media/Alta u opciones "Medio/Bajo" (3B.20).
- Em-dashes y en-dashes (—/–) en cero.
- Nombres de personas en cero; nombres de vendors de infraestructura del cliente en cero (salvo la plataforma objeto del proyecto).
- Datos de contacto correctos (ver "Cierre" abajo) y ausencia de correos prohibidos (`miguel@phidimensions.com`, `miguel@sysandsoftware.com` en materiales PhiDimensions).
- Presencia de las frases esperadas de la ronda de correcciones (no solo ausencia de las prohibidas).

### 5. Registro (carpeta log/)

Crea junto al deck una subcarpeta `log/` con:

- `log-decisiones.md` — fuentes leídas, decisiones con razón, hallazgos no aplicados con razón, iteraciones.
- `reporte-discrepancias.md` — diferencias entre documentos fuente y cómo se resolvieron.
- `principios-de-diseno.md` — los principios aplicados a ESTE deck.
- Lecciones nuevas → se agregan al archivo acumulativo compartido (punto 2 de "Antes de empezar").

### 6. QA visual al final (Google Slides, no Keynote)

- El entorno real donde el cliente verá el deck es Google Slides; Keynote vía AppleScript falla por permisos de automatización, y esta máquina NO tiene LibreOffice/soffice.
- Flujo probado: subir el .pptx a Google Drive con el browser tool (perfil `user`; el archivo debe estar en `~/.openclaw/media/inbound/`; flujo New > File upload, hacer visible el `input[type=file]` oculto vía evaluate con un `aria-label` propio, snapshot para obtener su ref, y `action=upload` con `inputRef`; un archivo a la vez).
- Para revisar: exportar `https://docs.google.com/presentation/d/<id>/export/pdf` (se descarga a ~/Downloads aunque navigate reporte timeout) y renderizar páginas a PNG con PyMuPDF (`get_pixmap(dpi=110)`). La acción `screenshot` del browser tool falla en perfil `user`.
- Revisa CADA slide: barras o pills sin etiqueta, colisiones en la zona inferior (pie de página vs línea de hitos vs logo, y > 6.4"), textos cortados, fuentes sustituidas.
- Corrige en el .py, regenera y re-verifica el slide corregido.

### Reglas de Drive (lecciones operativas)

- **Para actualizar un archivo ya entregado usa "Replace existing file", no papelera + re-subida**: Replace conserva el file ID y los links compartidos siguen válidos (queda como nueva Version del mismo archivo).
- **ANTES de cualquier Replace, descarga la versión vigente de Drive y haz diff contra tu build local**: Miguel edita directo en Drive y sus cambios se pierden si reemplazas a ciegas (así se rescataron 4 correcciones suyas en Fragua, incluido el correo de cierre).
- Si la subida se queda atorada en "Starting upload..." con Retry/Cancel, NO es problema de red: busca el diálogo OCULTO "already exists" (Replace / Keep both) que espera un clic — "Replace existing file" + Upload lo destraba.
- Mover a papelera en Drive: clic real por REF del snapshot en "Move to trash" + confirmar el diálogo (a veces oculto). Atajos de teclado y cut/paste NO funcionan vía CDP; el picker de "Move" vive en un iframe y no es viable — si hay que cambiar de carpeta, sube el archivo de nuevo en el destino (el ID cambia: avisa y registra el nuevo ID).
- El screen lock (`~/.openclaw/workspace/locks/screen-lock.sh`) es obligatorio para cualquier uso del browser visible; renueva cada turno y libera al terminar la tanda.

## Reglas de redacción no negociables

### Tono y registro (México/LATAM)

- Registro formal SIEMPRE: la informalidad mata credibilidad en presentaciones profesionales en México. Nada de frases coloquiales ni de reusar frases informales que el cliente dijo en sesión ("la foto completa").
- Cero estilo marketing: si una slide suena a deck de marketing de Salesforce, se reescribe. Sin fluff, directo y preciso.
- **Títulos: nombran el proceso o la cosa, NUNCA el beneficio ni el viaje (3B.22).** El título es una frase nominal que dice de QUÉ trata la slide: "Proceso de estimado de migración", "Clasificación de la complejidad", "Puesta en marcha". Patrones rechazados explícitamente por Miguel ("no podemos sonar muy marketing"): títulos de viaje/arco ("Del inventario al estimado de migración", "De X a Y"), títulos de beneficio ("Insumos que reducen el llenado manual" — el beneficio puede ir en el cuerpo como consecuencia factual, jamás como titular), títulos de afirmación/principio ("La complejidad se deriva de los datos"), y títulos creativos ("Dos frentes a la vez, sin esperas"). Prueba rápida: si el título funciona como etiqueta de carpeta o capítulo, pasa; si lee como tagline, se reescribe.
- **Nada de "ustedes X; nosotros Y" (3B.21).** La división de trabajo (el cliente entrega hechos, la firma deriva el juicio) es un principio interno de diseño, NUNCA se enuncia al cliente como trato: "Ustedes aportan hechos; nosotros estimamos" y "nos dan los hechos" fueron rechazados como transaccionales y condescendientes. Enuncia el proceso de forma factual e impersonal; nombrar a la firma como actor está bien ("PhiDimensions deriva la complejidad"), contraponerla a "ustedes" no.
- Una idea por slide; máximo 3-4 métricas grandes por slide de números; el número 3 veces más grande que su etiqueta.

### Vocabulario (términos aceptados en TI México/LATAM)

- **Valida cada palabra antes de usarla**: si hay duda de que sea de uso común en ambientes profesionales de TI en México/LATAM, sustitúyela por una alternativa simple o por el término estándar en inglés. Los términos de industria en inglés son aceptables y preferibles a traducciones forzadas (overlap, rollback, cutover, release, sign-off, war room, smoke tests).
- "slide", no "lámina". "Cutover", no "el corte". "Pruebas de humo (smoke tests)" explicado, nunca "humo" suelto. "Desarrolla/configura/entrega", no "aporta".
- "**Overlap**" / "sin overlap", NO "solapamiento" NI "traslape" NI "translape" (lección dura: "solapados" se corrigió primero a "traslape" y Miguel también lo rechazó — al reemplazar una palabra prohibida, re-valida que el reemplazo sí sea de uso común).
- "**Rollback**" / "plan de rollback", NO "reversa" ("reversa no se entiende").
- "se encuentra en" / "está en", NO "vive en" ("el registro vive en el plan" es coloquial de blog, no español formal de negocios).
- Omite palabras y frases innecesarias o de mal gusto: "sin debate", "no opiniones".
- Sin em-dashes ni en-dashes; español con acentos correctos.

### Precisión y responsabilidades

- Verbos precisos = alcance percibido: en una migración se "migra", no se "reconstruye". Audita cada verbo contra lo que el engagement realmente es.
- **Verifica qué ES el trabajo antes de nombrarlo**: antes de escribir que la firma "desarrolla" o "configura" algo, confirma en qué consiste la tarea real y usa el verbo que corresponde. Ej.: el mapeo de endpoints nuevos es configuración de property files, no desarrollo → "configura el mapeo", no "desarrolla". El verbo es una afirmación factual sobre alcance y costo, no una elección de estilo.
- **Específico sin repetitivo**: cada responsabilidad nombra de quién es el equipo ("los equipos de QA de [Cliente]", no "los equipos de QA" a secas). Establecido el dueño de un bloque, las frases siguientes pueden apoyarse en él — especificidad sí, martilleo no.
- Cero nombres propios de personas: solo equipos con su función ("el equipo de redes de [Cliente]", "el equipo comercial", "los responsables de negocio y TI").
- Cero horas/fechas operativas comprometidas ("después de las 10 PM"): di "ventana de cambio acordada con [Cliente]".
- Las decisiones del cliente NO se proponen: umbrales de rollback/SLA los define el cliente según su impacto al negocio (ni siquiera como "propuesta a calibrar"). Cutover/rollback se presenta como estrategia conjunta con el equipo del cliente. Sé prudente y considerado.
- **Tampoco se definen procesos ni tiempos operativos del cliente**: ventanas de monitoreo, periodos de respaldo/retención ("intacta 72 horas"), calendarios de desactivación → "el tiempo que defina [Cliente]" / "según lo defina el equipo de [Cliente]".
- **Los productos de la infraestructura del cliente NO se nombran ni se instruyen**: vendors de CDN/WAF, DNS, IdP que no son el objeto del engagement se refieren genéricamente ("el WAF", "el DNS interno/corporativo"), describiendo el EFECTO ("se actualiza la configuración del WAF y del DNS para redirigir el tráfico a la nueva organización"), nunca la mecánica interna de la herramienta ("el origin de la property de Akamai" — rechazado: jerga de vendor confusa, y configurar esos productos es responsabilidad de los equipos de infra del cliente). La plataforma objeto del proyecto (ej. Anypoint Platform) sí se nombra.
- Correcciones compartidas se redactan compartidas: "[Firma] lo corrige en conjunto con el equipo de [Cliente]".
- Comparativos lado a lado con match 1-1 estricto: cada línea de un lado tiene su contraparte en el otro (misma métrica, mismo orden). O incluyes todo o no haces el comparativo.
- Notas técnicas alarmantes se acotan con precisión: no "el historial de versiones no se preserva" sino "el versionamiento del Design Center de la plataforma actual no se preserva".
- Validaciones intermedias nunca implican cierre: di siempre qué sigue (pruebas, plan de cutover, redirección del tráfico vía WAF/DNS, estabilización).
- Licenciamiento y temas comerciales fuera de decks técnicos (motivación, riesgos y próximos pasos incluidos), salvo slide comercial explícita.
- Solo afirmar lo que las fuentes registran ("estimación presentada", no "aprobada" si no consta aprobación).
- Los riesgos se declaran antes de que el cliente los nombre, cada uno con mitigación activa, incluidos los incómodos.
- Si el plan depende de insumos del cliente, esa dependencia es visible en el cronograma (fila propia en el Gantt), no solo en una lista.
- Nunca prometer "réplica exacta" de infraestructura; "réplica funcional" es defendible.
- El mecanismo técnico del momento crítico (cutover, go-live) se describe como realmente opera, no con el cliché de la industria.
- Criterios de éxito en orden cronológico o de importancia; el sign-off de QA va primero.
- **Cierre que posiciona con un próximo paso con dueño; no agradece. Datos de contacto: el correo PhiDimensions de Miguel es `mmartinez@phidimensions.com` (confirmado 2026-06-12). PROHIBIDOS en materiales: `miguel@phidimensions.com` (no existe como su correo; error histórico que llegó a decks) y `miguel@sysandsoftware.com` (entidad distinta, Systems & Software Solutions). Ante cualquier otro dato de contacto, verificar con Miguel.**
- Comunicar desde el valor ("X corrige lo que la migración haya causado"), no desde la defensa ("no nos hacemos responsables de...").
- El color codifica, no decora: un color de estructura, un acento, y rojo SOLO para riesgo real o momentos críticos.
