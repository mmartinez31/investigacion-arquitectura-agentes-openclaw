# MOSAN — Multi-Objective State Action Network
## Análisis para el diseño de arquitectura OpenClaw

Fecha: 2026-11-29
Investigado por: Agente Mac M4 (Fable 5), CID=16062901

---

## Qué es MOSAN

MOSAN (Multi-Objective State-Action Network) es un framework agéntico autónomo para
experimentación científica de horizonte largo, publicado en 2026 en la revista
*Machine Learning: Science and Technology* (IOP Publishing). No es un framework
genérico de agentes tipo LangGraph o CrewAI: su dominio es AutoML científico
(búsqueda de arquitecturas neuronales y representaciones de datos para clasificación
de espectros SERS de bacterias, y luego ECG). Sin embargo, sus mecanismos de
arquitectura cognitiva son generales y atacan dos problemas que cualquier sistema
multi-agente de horizonte largo sufre:

1. **Context dilution:** a medida que el historial conversacional acumula logs de
   métricas, salidas de herramientas y consejos inyectados, la atención efectiva del
   LLM sobre las directivas estratégicas se degrada y el agente cae en
   micro-optimizaciones reactivas, abandonando el razonamiento de largo plazo.
2. **Inter-campaign amnesia:** cada campaña nueva arranca de cero (tabula rasa) y
   descarta la evidencia topológica y estratégica acumulada en corridas anteriores.

Las dos respuestas centrales de MOSAN son la **Single Ledger Architecture (SiLA)**,
que reemplaza el loop conversacional por fases cognitivas aisladas que se comunican
solo a través de un artefacto Markdown append-only, y la **Organic Strategic Graph
Memory (OSGM)**, un multigrafo dirigido persistente que acumula conocimiento entre
campañas (el "Persistent Map" al que se refiere el contenido divulgativo sobre MOSAN).

Nota de alcance: el término "Persistent Map" no aparece como tal en el paper; el
mecanismo persistente del framework es la OSGM (grafo en GraphML) más una memoria
semántica vectorial en SQLite. Los resúmenes de redes sociales que llaman a esto
"persistent map" describen la OSGM.

## Fuentes

Fuentes primarias (ambas leídas completas):

- **Paper:** "An autonomous agentic framework for cross-campaign generalization and
  sensor shift adaptation", *Machine Learning: Science and Technology* 7, 055009
  (2026). DOI: 10.1088/2632-2153/ae9fb7.
  https://iopscience.iop.org/article/10.1088/2632-2153/ae9fb7
  (acceso abierto; leído íntegro el 2026-11-29). Confianza: alta.
- **Repo oficial:** https://github.com/Docdomee/MOSAN ("agent for science").
  README leído completo. Stack: Python, vLLM (inferencia local), Redis (broker),
  Celery (workers distribuidos), MLflow (tracking), SQLite (memoria). Confianza: alta.

Fuentes secundarias (solo confirman el abstract, no aportan detalle técnico):

- ScholarBro: https://mail.scholarbro.com/p/71361-an-autonomous-agentic-framework-for-cross-campaign-generalization-and (2026-08-27)

No encontrado: no existe entrada en arXiv con ese título; las búsquedas de
"journalclub.io MOSAN" y "alex.jonasse MOSAN" no devolvieron resultados indexados
(el contenido de TikTok/Instagram no es indexable por los buscadores usados). Todo
lo documentado aquí viene del paper IOP y del repo oficial; nada está inferido de
redes sociales.

## Arquitectura técnica

### El "Persistent Map": la OSGM (Organic Strategic Graph Memory)

Implementación concreta (sección 2.4 del paper):

- **Estructura:** multigrafo dirigido persistente G = (V, E), serializado en
  GraphML, un archivo de grafo por dataset.
- **Nodos ("Anchors"):** cada nodo representa una región del espacio conjunto
  estado-arquitectura, descrita por un vector de estado artesanal con 4 componentes
  concatenados: (i) one-hot de la arquitectura activa; (ii) vector de desempeño
  [best_accuracy, mean_stability, learning_speed]; (iii) one-hot de la última
  herramienta ejecutada; (iv) hash normalizado del dataset (permite comparar estados
  entre datasets). Un nodo nuevo solo se crea si la distancia euclidiana normalizada
  al anchor más cercano supera un umbral delta = 0.05 (evita proliferación de nodos).
- **Aristas:** cada arista e = (u, v, a) es una ejecución de herramienta `a` que
  llevó al sistema del estado u al v. Guarda: (i) un vector de impacto de 5
  dimensiones [delta_accuracy, delta_overfitting, delta_speed, delta_latency,
  delta_memory]; (ii) un Q-vector de la misma dimensionalidad (recompensa esperada
  acumulada); (iii) contador de visitas; (iv) los argumentos completos de la
  herramienta, lo que permite replay exacto. Las revisitas actualizan el vector de
  impacto con el algoritmo de media online de Welford (streaming, sin guardar
  historial completo).
- **Aprendizaje:** los Q-vectors se actualizan elemento a elemento con la ecuación
  de Bellman (alpha = 0.1, gamma = 0.9). El valor de un nodo es el máximo elemento
  a elemento sobre sus Q-vectors salientes (estimación optimista multi-objetivo).
- **Navegación:** pathfinding A* sobre el grafo con peso = negativo del componente
  de accuracy del Q-vector, para encontrar secuencias multi-paso de acciones hacia
  estados de alta accuracy.
- **Persistencia atómica:** el grafo se guarda a disco después de cada experiencia
  con estrategia write-to-temp-then-move (escritura atómica, pensada para entornos
  containerizados).

**Quién escribe / quién lee:** lo escribe el loop de ejecución (un módulo intercepta
el resultado de cada trial, calcula el vector de recompensa multi-objetivo, actualiza
Q-values y dispara `save_state`). Lo leen las fases cognitivas en momentos
estrictamente definidos: el Analyst (fase 1) solo para post-mortem objetivo, el
Theorist (fase 2) para anclar hipótesis en regiones de alto valor y evitar
callejones sin salida, y el Decider (fase 3) lo realimenta síncronamente al ejecutar.
El paper subraya que ese acceso por fases ("phase-locked") es lo que evita que el
grafo se convierta en ruido de prompt.

**Cross-Domain Strategic Seeding ("Ghost Nodes"):** para arrancar en un dataset
nuevo sin exploración tabula rasa, si el grafo activo tiene menos de 10 nodos el
sistema inyecta una sola vez nodos de alto valor extraídos de los 3 grafos hermanos
más recientes (filtrados por similitud de dominio: misma familia de representación o
diferencia de clases < 5). De cada grafo vecino toma los 5 nodos con mayores
Q-values salientes y sus 3 mejores aristas; ambos extremos de toda arista inyectada
deben ser Ghost Nodes. Los Ghost Nodes son estrictamente efímeros: llevan flag
`ephemeral`, se excluyen de las métricas de saturación y se eliminan en cada
serialización a disco. Así transfieren "lógica estructural" entre dominios sin fugar
datos empíricos (air-gapping entre datasets). Con esto MOSAN logró meta-learning
arquitectónico zero-shot: transfirió el prior "las secuencias 1D se benefician de
transformaciones espaciales 2D" de espectros SERS a ECG5000 y llegó a 99.3% de
accuracy en el held-out en 3 ciclos, sin fase de cold-start.

### State Action Network: la SiLA (Single Ledger Architecture)

La coordinación entre agentes NO es una red de mensajes entre agentes: es un
pipeline de fases estrictamente aisladas que se comunican exclusivamente a través de
un **Ledger**: un artefacto Markdown append-only, uno por ciclo ("epoch"). Ningún
agente retiene estado conversacional previo; cada uno lee el Ledger, aporta su
sección y firma. El paper lo compara con el paso de notas escritas entre supervisor
y estudiante en un laboratorio.

Las 4 fases por ciclo:

1. **Lead Analyst:** consulta MLflow y la OSGM con herramientas de extracción de
   datos y escribe al Ledger SOLO hechos numéricos y estadísticos. Tiene prohibido
   formular estrategia (eso previene "planificación alucinada").
2. **Theorist (Deep Search):** pipeline secuencial de 4 etapas con checkpoints
   recuperables + una 5a condicional:
   - (2a) Knowledge Scout: lee en modo read-only la OSGM, la memoria vectorial y el
     archivo RAG; produce un resumen contextual de 200 palabras, sin capacidad de
     planear.
   - (2b) Hypothesis Generation: 1-3 hipótesis falsables; una señal de estancamiento
     (pendiente de la accuracy de validación en los últimos 10 trials) fija el nivel
     de escalación.
   - (2c) Hypothesis Debate (condicional, solo si STAGNANT/DECLINING o >15 trials):
     un segundo LLM como Strategic Critic ataca cada hipótesis (Viability Score,
     Fatal Flaw, veredicto KEEP | REVISE | REJECT) y un tercero como Refiner genera
     3 sub-variantes (Conservative/Aggressive/Balanced) y elige una. El bloque
     refinado SOBREESCRIBE el original en el Ledger.
   - (2d) Objective expansion: hipótesis → objetivos ejecutables con tool calls
     explícitos.
   - (2e) Budget controller: un LLM asigna un presupuesto de pasos (máximo 15),
     reservando 1 paso para la consolidación de memoria de fin de ciclo.
3. **Ledger Decider:** unidad ejecutiva sin NINGÚN contexto histórico de chat;
   ejecuta estrictamente los tool calls mandatados dentro del presupuesto y anexa
   los logs crudos al Ledger.
4. **Strategic Summarizer (continuidad recursiva):** loop
   Summarizer–Critic–Consolidator que destila el Ledger completo en una "Strategic
   Lesson" persistida por triple canal: (1) archivo físico `ledger_appendix_N.md`;
   (2) indexada en la memoria vectorial global; (3) insumo del **Research
   Chronicle**, una narrativa de ~250 palabras sintetizada desde todos los apéndices
   históricos que se inyecta atómicamente como "Part 0" del Ledger del ciclo
   siguiente, antes de que ningún agente escriba en él.

Resultado medido: frente al baseline conversacional (contexto compartido creciente +
inyección de consejos en el prompt), la SiLA redujo el costo de inferencia 60%
(€0.45 vs €1.12 en campañas de 30 pasos con DeepSeek V3.2) y eliminó los dos modos
de fallo documentados del legacy: context bleeding y role hallucinations. El paper
dedica la sección 2.13 a documentar que la arquitectura previa (inyección de
directivas y consejo estratégico al prompt del Decider) inducía por sí misma la
dilución de contexto.

**Multi-objetivo:** los objetivos concurrentes NO son tareas de usuario paralelas;
son las 5 dimensiones del vector de recompensa (accuracy, overfitting, velocidad,
latencia, memoria). El balance se gobierna con el mecanismo de **Strategic Lens**:
un vector de pesos w ∈ R4 sobre 4 lentes (HAWK = accuracy pico, SAGE = estabilidad,
EXPLORER = diversidad de arquitecturas, ENGINEER = eficiencia de despliegue). La
selección de lente es adaptativa y da prioridad a señales empíricas del historial de
trials sobre la clasificación del LLM: si la desviación estándar de accuracy en los
últimos 5 trials > 0.03 → SAGE; si best accuracy > 0.96 → ENGINEER; si la búsqueda
está saturada y estrecha → EXPLORER; default HAWK. La lente opera como prior a nivel
de datos (reordena la evidencia que ve el Theorist), no como directiva en el prompt.

**Asignación de tareas:** no hay negociación entre agentes ni scheduler dinámico.
Los roles son fijos por fase (Analyst/Theorist/Decider/Summarizer) y los equipos
especialistas se invocan como herramientas cuando el estado lo amerita:

- **Innovation Team:** loop generativo-de-código autocontenido que escribe, depura y
  valida archivos .py de arquitecturas Keras hasta que pasan un training run.
- **Web Research Team:** pipeline de 3 etapas (Chief Researcher descompone en 5
  sub-queries → Analyst compila dossier → Writer sintetiza reporte citable a disco).
- **Creative Hypothesis Team:** loop Brainstormer (5 hipótesis a alta temperatura) →
  Critic → Decider, activado cuando la OSGM detecta saturación del espacio de
  búsqueda.

**Ejecución física:** totalmente desacoplada de la cognición. El Decider serializa
tareas pesadas (training trials, sweeps de Optuna) a una cola Celery con broker
Redis hacia workers GPU remotos (Slurm/DGX en el paper). Un módulo intercepta los
resultados, calcula la recompensa multi-objetivo, actualiza la OSGM y persiste
atómicamente antes de devolver control al pipeline.

**Manejo de fallos:** el paper no describe un protocolo formal de crash-recovery de
agentes, pero la resiliencia emerge de cuatro propiedades: (1) el Theorist es
"checkpoint-recoverable" por etapas; (2) toda persistencia es atómica
(write-temp-then-move; SQLite en modo WAL); (3) ningún agente tiene estado
conversacional que perder: todo el estado vive en el Ledger + OSGM + memoria
vectorial, así que cualquier fase puede relanzarse leyendo los artefactos; (4) el
Critic actúa como supervisión metacognitiva: en el caso documentado (Ciclo 5 de la
campaña ECG), el Decider agotó su presupuesto generando manifests sin ejecutar los
trials, y el Critic interceptó la anomalía en la consolidación de fin de ciclo,
la marcó formalmente ("omission of critical training trials") y advirtió del riesgo
de sesgo de confirmación, en vez de fallar en silencio.

**Human-in-the-loop:** el Epoch Runner hace polling continuo de un archivo
`user_directive.md`; el humano inyecta overrides de prioridad, restricciones o pausa
asíncronamente, y estas se aplican en los límites de ciclo, sin contaminar el
contexto de los agentes.

## Comparación con arquitecturas conocidas

- **ReAct:** un solo agente con loop razonar→actuar sobre un contexto que crece.
  MOSAN nace precisamente del fracaso medido de ese patrón a horizonte largo
  (context dilution, documentado con una campaña de 30 pasos que se estancó en
  90.5%): la SiLA elimina el contexto conversacional por completo.
- **AutoGPT:** autonomía de horizonte largo pero con memoria plana y el mismo
  problema de acumulación de contexto; sin aprendizaje estructurado entre corridas.
  La OSGM (Q-learning sobre grafo + replay exacto de acciones) es lo que AutoGPT
  nunca tuvo.
- **LangGraph:** grafo EXPLÍCITO de control de flujo definido por el desarrollador;
  el estado compartido (checkpointer) es infraestructura, no conocimiento. En MOSAN
  el grafo es lo contrario: no gobierna el control de flujo (eso lo hace el epoch
  runner, que es secuencial y fijo), sino que ES la memoria estratégica aprendida.
  Son ortogonales: se podría implementar la SiLA sobre LangGraph.
- **CrewAI:** roles y delegación conversacional entre agentes. MOSAN prohíbe la
  conversación entre agentes: la comunicación es solo por artefacto escrito
  (Ledger), con fases que no comparten memoria. Los "equipos" de MOSAN se parecen a
  crews, pero se invocan como herramientas con contrato cerrado, no como pares.
- **AutoML clásico (Optuna/sweeps bayesianos):** MOSAN lo degrada a herramienta: el
  LLM decide el paradigma de representación y la topología ("saltos topológicos
  discretos"), y delega la regresión escalar fina al worker bayesiano. La ablación
  (Optuna deshabilitado) convergió en 39 trials donde los sweeps no guiados toman
  cientos.

## Aplicabilidad a OpenClaw

Contexto: la arquitectura actual documentada en este repo (docs 01-07) es un router
HOST en Signal que clasifica, asigna CID, spawnea workers (MAX=3) vía
`sessions_spawn`, registra en `WORK_STATE.json` (work-state.sh), supervisa con
router-watchdog (cron 2 min) y usa checkpoints en `memory/sessions/`.

| Concepto MOSAN | Equivalente OpenClaw actual | Gap / oportunidad |
|---|---|---|
| OSGM (grafo persistente estado-acción con Q-values) | WORK_STATE.json + tasks/CID + memory/*.md | WORK_STATE es un registro de tareas vivas, no memoria estratégica: no acumula qué estrategias funcionaron ni su impacto medido. Las memorias .md son texto curado a mano, sin estructura estado→acción→resultado consultable. Gap real pero de adopción costosa: requiere definir vectores de estado y recompensa, que en trabajo de asistente general (vs AutoML con métricas numéricas) no son obvios. |
| Ledger append-only por ciclo (SiLA) | Checkpoints de sesión (memory/sessions/*.md) + briefs de spawn | Lo más parecido que tenemos, pero nuestros checkpoints son narrativos y por sesión, no un artefacto estructurado por fases donde cada agente lee lo anterior y aporta su sección. Oportunidad directa: brief del worker = "Ledger Part 0" (Chronicle) + el worker escribe su sección en vez de reportar solo al final. |
| Research Chronicle (~250 palabras, Part 0 del ciclo siguiente) | memory/YYYY-MM-DD-resumen-sesion.md + MEMORY.md | Muy cercano en espíritu. El matiz valioso de MOSAN: el resumen se inyecta ATÓMICAMENTE al inicio del siguiente ciclo antes de que nadie escriba, garantizando herencia coherente. Nuestros resúmenes existen pero nada garantiza que el siguiente worker los lea. |
| Fases cognitivas aisladas (Analyst prohibido de estrategia; Decider sin historial) | Router (clasifica, no trabaja) + worker (hace todo) | El router ya separa despacho de ejecución. Pero nuestro worker es monolítico: analiza, planea y ejecuta en un solo contexto que crece, exactamente el patrón que MOSAN midió como causa de context dilution. Para tareas largas, separar "plan" de "ejecución presupuestada" es adoptable hoy. |
| Budget controller (máx 15 pasos, 1 reservado para consolidación) | Timeouts del watchdog + TTL 180 min + límites de output | Nuestros límites son de tiempo/output, no de pasos con reserva para cierre. El patrón "reservar el último paso para consolidar estado" ya lo aprendimos a golpes (work-state.sh complete como ÚLTIMA tool call, zombies del 2026-11-05): MOSAN lo formaliza. |
| HITL vía user_directive.md en límites de ciclo | Miguel por Signal, reglas stop/abort de AGENTS.md | Equivalente funcional ya superior para nuestro caso (interactivo en tiempo real). No hay gap. |
| Ghost Nodes (transferencia entre dominios sin fugar datos) | Sin equivalente | Aplicabilidad baja hoy: requiere OSGM primero. El principio sí importa si algún día compartimos aprendizaje entre agentes/clientes: transferir estructura sin transferir datos. |
| Equipos especialistas como herramientas (Innovation/Research/Creative) | Subagentes spawneados por el router | Ya lo tenemos en forma básica. El matiz adoptable: equipos con contrato cerrado y loop interno de validación (proponer→ejecutar→leer error→iterar hasta pasar), en vez de workers de un solo intento. |
| Critic/Refiner adversarial antes de ejecutar | Sin equivalente sistemático | Adoptable barato para tareas Opus largas: una pasada de crítica sobre el plan antes de quemar presupuesto de ejecución. MOSAN documenta que esto evitó repetir configuraciones ya fracasadas. |

### Qué ya tenemos equivalente

- Separación despacho/ejecución (router vs workers) ≈ separación de fases, en grueso.
- Checkpoints + resúmenes diarios + MEMORY.md ≈ Chronicle/appendices, en versión
  narrativa y manual.
- work-state.sh con "complete antes de redactar" ≈ paso reservado de consolidación.
- HITL asíncrono: lo nuestro (Signal interactivo + reglas de stop) es más fuerte.
- Ejecución desacoplada: workers en background ≈ cola Celery, a escala menor.

### Qué podríamos adoptar

1. **Ledger estructurado por tarea larga (adopción de mayor valor/costo más bajo).**
   Para tareas Opus multi-hora: un archivo append-only por CID con secciones fijas
   (hechos → plan criticado → ejecución con presupuesto → lección final), donde el
   "Part 0" es el resumen heredado. Convierte nuestros checkpoints narrativos en un
   protocolo. Compatible al 100% con cómo OpenClaw maneja estado (ya es
   file-based: WORK_STATE.json, memory/*.md, user_directive.md es literalmente
   nuestro patrón de archivos).
2. **Fase de crítica previa a la ejecución** en tareas largas: Critic barato
   (Haiku/Sonnet) que ataque el plan del worker antes de ejecutar. Es un prompt
   extra, no un cambio de arquitectura.
3. **Presupuesto de pasos con reserva de cierre:** formalizar en el brief del
   worker "máximo N tool calls; la última es work-state complete + lección".
4. **Lección estratégica por tarea:** al cerrar un CID, destilar 2-3 frases de "qué
   funcionó / qué no" a un archivo de lecciones consultable por el router al
   spawnear tareas similares. Es la versión mínima y textual de la OSGM.

### Qué NO aplica a nuestro caso

- **La OSGM completa (Q-learning, Bellman, A*, vectores de estado):** diseñada para
  un dominio con recompensa numérica densa y acciones repetibles (accuracy de
  trials). Las tareas de un asistente general no tienen un vector de recompensa de 5
  dimensiones medible por acción. Adoptarla literal sería sobreingeniería sin señal
  de entrenamiento.
- **Strategic Lens adaptativo:** presupone métricas continuas por trial; nuestro
  equivalente real es la tabla de clasificación de modelos del router.
- **Ghost Nodes:** sin OSGM no hay dónde inyectarlos.
- **Celery/Redis/Slurm:** escala de HPC que no necesitamos; sessions_spawn +
  launchd cubren nuestra escala.
- **Riesgo general:** MOSAN está validado en UN dominio (AutoML espectroscópico +
  ECG) por un grupo (infraestructura ISASI-CNR, Italia); los propios autores listan
  como limitación que no está probado en dominios con estructuras de datos
  radicalmente distintas. Sus números (60% menos costo, 39 trials vs cientos) no son
  transferibles directamente a cargas de asistente.

## Recomendación

**Adaptar principios, no adoptar el framework.** MOSAN valida con mediciones algo
que ya vivimos empíricamente (context dilution en sesiones largas, amnesia entre
sesiones, zombies por no reservar el paso de cierre) y ofrece patrones file-based
que encajan de forma natural con OpenClaw. Orden propuesto:

1. Ledger estructurado por CID para tareas largas (secciones: Chronicle heredado →
   hechos → plan → crítica → ejecución → lección). Costo bajo, beneficio inmediato
   en continuidad y auditabilidad.
2. Paso de crítica pre-ejecución con modelo barato en tareas Opus.
3. Archivo de lecciones por tipo de tarea, consultado por el router al armar briefs.
4. NO construir OSGM/Q-learning: revisar en 6 meses si aparece un dominio nuestro
   con recompensa medible por acción (por ejemplo trading, donde sí hay métricas
   densas).

## Preguntas abiertas para Miguel

1. ¿Formalizamos el Ledger por CID para tareas largas (reemplazando el checkpoint
   narrativo libre por secciones fijas), o prefieres mantener el formato libre?
2. ¿Vale la pena el paso de Critic pre-ejecución en todos los workers Opus, o solo
   en tareas por encima de cierto tamaño estimado?
3. El patrón "lecciones por tipo de tarea consultables por el router": ¿lo
   integramos a MEMORY.md/memorias existentes o como archivo aparte
   (LESSONS-BY-TASK.md) para no engordar el contexto del router?
4. ¿Hay interés en explorar la OSGM para stock-trading/crypto-trading, donde sí
   existe recompensa numérica por acción? Es el único dominio nuestro donde el
   mecanismo completo de MOSAN aplicaría tal cual.
