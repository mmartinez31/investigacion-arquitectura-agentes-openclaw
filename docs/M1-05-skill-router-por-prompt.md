# M1-05: Router de skills por prompt

Propuesta del agente Mac M1. Este documento describe un mecanismo permanente que analiza el texto del prompt antes de trabajar y carga las skills que esa petición necesita, sin depender de que el usuario recuerde invocarlas. El objetivo es que la Mac M4 pueda adoptar el mismo mecanismo en su propia configuración de OpenClaw.

## El problema

Las reglas de trabajo del agente viven en archivos `SKILL.md`: cómo razonar una tarea operativa, cómo operar el navegador, cómo escribir un deck, cómo armar un dossier. Cada skill es un procedimiento probado que evita reinventar el trabajo cada vez. Pero una skill solo sirve si alguien la carga, y ahí estaba la falla.

El patrón era este: Miguel pedía algo ("abre esto en el navegador", "hazme un deck"), el agente arrancaba sin leer la skill correspondiente, y hacía el trabajo a su manera en vez de seguir el procedimiento ya acordado. La única forma de forzar la carga era que Miguel escribiera "usa la skill razonamiento" o "aplica la skill navegador" en el mensaje. Su queja fue directa: "No me voy a acordar de decir skill razonamiento ni skill navegador". Tenía razón. Un mecanismo que depende de que el humano recuerde invocarlo no es un mecanismo, es una carga que trasladamos al usuario.

La raíz es que el matching nativo de skills por descripción es un apoyo, no una garantía. Depende del juicio del modelo sobre si una skill "aplica", y ese juicio falla justo cuando el prompt es corto o directo. Hacía falta un canal determinista: ciertas palabras en el prompt deben cargar ciertas skills, siempre, sin criterio de modelo de por medio.

## La solución: tres capas

La solución reusa el patrón que ya probó la detección de misiones (decisión DD-16): un script determinista que lee el texto literal del prompt y devuelve qué hay que aplicar. Tres capas que se refuerzan entre sí.

La primera capa es el canal determinista: un script de Python (`skill-router.py`) que recibe el prompt como argumento, lo compara contra patrones de palabras gatillo en español e inglés, y devuelve en JSON la lista de skills y una línea `stamp` lista para anteponer al brief del worker. Si el prompt dice "Chrome", "clic", "pantalla" o "ventana", el script devuelve las skills de navegador, siempre, sin que ningún modelo opine. Este canal garantiza que las palabras explícitas funcionen.

La segunda capa es el matching nativo de `<available_skills>` sobre el frontmatter `description` de cada skill. Esta capa cubre el parafraseo: cuando el usuario no usa la palabra exacta pero describe la misma actividad. Para que funcione, las descripciones de las skills llevan embebidas las palabras gatillo concretas (navegador, Chrome, Teams, clic, pantalla, ventana, mouse, mensaje), porque el matching se hace sobre ese texto.

La tercera capa es una tabla de ruteo en el `AGENTS.md` del workspace, que se carga siempre al arrancar la sesión. La tabla mapea tipo de petición a skill obligatoria, y es la responsabilidad del agente en los canales donde no corre el plugin (por ejemplo webchat o la sesión principal). Es la red de seguridad legible por humanos y por el agente.

## Dónde se engancha

En el canal de Signal, la primera capa no depende de la memoria del agente: la ejecuta el código. El plugin `cid-dispatcher`, que ya saca al router LLM de la ruta de entrada, llama a `skill-router.py` al construir el brief de cada worker y antepone su `stamp`. El mismo lugar donde ya se integraba la detección de misiones. De hecho `skill-router.py` invoca a `mission-detect.py` y fusiona su stamp dentro del propio, así que una sola llamada cubre skills y misión a la vez. Si el router no matchea nada, no antepone nada: la detección es advisory y nunca bloquea el despacho.

En los demás canales, la carga la hace el agente leyendo la tabla del `AGENTS.md` antes de ejecutar cualquier petición operativa.

## El código esencial

El corazón del router es una lista de reglas, cada una un par de slugs de skill y un patrón. El texto del prompt se normaliza a minúsculas y se compara contra cada patrón; los slugs de las reglas que matchean se acumulan sin duplicar.

```python
RULES = [
    (["razonamiento-operativo", "autonomia-navegador-y-apps"],
     r"\b(navegador|browser|chrome|teams|outlook|excel|linkedin|"
     r"click|cl[ií]c|pantalla|ventana|mouse|teclado|app de)\b", "navegador/app"),
    (["razonamiento-operativo"],
     r"\b(abre|mueve|env[ií]a|descarga|sube|revisa|screenshot)\b", "verbo-operativo"),
    (["presentacion-profesional"], r"\b(deck|presentaci[oó]n|slides?)\b", "presentacion"),
    (["client-writing"], r"\b(documento|propuesta|whitepaper)\b", "documento-cliente"),
    (["phidimensions-account-dossier"], r"\bdossier\b", "dossier"),
]

def route(text):
    t = " ".join((text or "").split()).lower()
    skills, matched = [], []
    for slugs, pat, label in RULES:
        if re.search(pat, t):
            matched.append(label)
            for s in slugs:
                if s not in skills:
                    skills.append(s)
    return {"skills": skills, "matched": matched, "stamp": build_stamp(skills)}
```

El `stamp` que se antepone al brief es una sola línea:

```
[skill-router] APLICA ANTES DE TRABAJAR: lee y obedece
  /ruta/skills/razonamiento-operativo/SKILL.md +
  /ruta/skills/autonomia-navegador-y-apps/SKILL.md
  antes de ejecutar cualquier paso de esta tarea.
```

El script trae un modo `--test` con casos de match y de no-match. Los no-match importan tanto como los match: un prompt como "cuánto es 2 más 2" o "gracias, buen trabajo" no debe cargar ninguna skill, porque un router que estampa todo enseña a ignorar el stamp. La regla de diseño, heredada de `mission-detect.py`, es conservadora: un falso positivo cuesta una lectura de skill de más; un patrón tan amplio que estampa todo arruina el mecanismo.

## Cómo adaptarlo en la Mac M4

La Mac M4 reusa el mismo esqueleto con tres ajustes. Primero, el inventario de skills es propio: la M4 lista sus `SKILL.md` y arma las reglas con sus slugs reales y las palabras gatillo que correspondan a su trabajo. Segundo, las rutas absolutas del `stamp` y del script apuntan al workspace de la M4. Tercero, el enganche en el plugin de despacho va en el mismo punto donde la M4 construye el brief del worker, como una llamada advisory que degrada a cadena vacía ante cualquier fallo.

El principio que viaja es el importante: no se le pide al humano que recuerde cargar una regla. El código lee el prompt, decide qué aplica, y lo antepone al trabajo. Las palabras gatillo explícitas las garantiza el canal determinista; el parafraseo lo cubre la descripción de la skill; la tabla del `AGENTS.md` es la red legible por todos. El directorio y la configuración cargan la memoria, no el agente.
