#!/usr/bin/env python3
"""skill-router.py - canal determinista del router de skills por prompt (2026-12-04).

El problema (pedido de Miguel, 2026-12-04): las reglas viven en los SKILL.md del
workspace, pero una regla no aplica si nadie carga la skill. Miguel no va a recordar
decir "skill razonamiento" ni "skill navegador" en cada mensaje. La solución es el
mismo patrón de mission-detect.py (DD-16): analizar el texto literal del prompt con
patrones deterministas y devolver qué skills hay que leer antes de trabajar, mas un
`stamp` listo para anteponer al brief del worker.

Tres capas de la arquitectura:
  1. Este script (canal determinista): palabras gatillo explícitas, siempre ganan.
  2. El matching de <available_skills> sobre el frontmatter `description` de cada
     skill (cubre parafraseo; por eso las descripciones llevan las palabras gatillo).
  3. La tabla de ruteo en AGENTS.md (responsabilidad del agente en canales sin plugin).

Uso:
    python3 skill-router.py "<prompt literal>"
    echo "<prompt>" | python3 skill-router.py
    python3 skill-router.py --test      # corre los casos y sale 0 si todos pasan

Salida (stdout): un objeto JSON.
    {"skills": ["razonamiento-operativo", "autonomia-navegador-y-apps"],
     "matched": ["navegador"], "stamp": "<linea para prepend>", "mission": {...}}
    {"skills": [], "matched": [], "stamp": null, "mission": {...}}

El bloque `mission` reproduce la salida de mission-detect.py cuando ese script existe
(se fusiona su stamp al final). Si no existe o falla, `mission` queda en null y el
ruteo de skills sigue funcionando: la deteccion es advisory, nunca bloquea el despacho.

Exit code: 0 siempre en modo normal; en --test, 0 si todo pasa, 1 si algo falla.
"""

import json
import os
import re
import subprocess
import sys

SKILLS_DIR = "/Users/sssllc/.openclaw/workspace/skills"
MISSION_DETECT = (
    "/Users/sssllc/software-engineering-with-ai-agents/solution/mission/mission-detect.py"
)

# Cada regla: (slugs a cargar, patron case-insensitive, etiqueta del match).
# El orden importa solo para la etiqueta; los slugs se deduplican conservando orden.
RULES = [
    # Navegador / apps con clics -> razonamiento + autonomia navegador (ambas).
    (
        ["razonamiento-operativo", "autonomia-navegador-y-apps"],
        r"\b(navegador|browser|chrome|safari|teams|outlook|excel|word|linkedin|"
        r"click|cl[ií]c|clica\w*|pantalla|ventana|mouse|rat[oó]n|teclado|"
        r"app de|aplicaci[oó]n de)\b",
        "navegador/app",
    ),
    # Verbos operativos sobre la Mac -> razonamiento operativo.
    (
        ["razonamiento-operativo"],
        r"\b(abre|abrir|abri|mueve|mover|mov[eé]|env[ií]a(?:r|me)?|manda\w*|mandar|"
        r"descarga\w*|descargar|sube|subir|revisa\w*|revisar|busca\w* el chat|"
        r"screenshot|captura\w* de pantalla|opera\w*|operar|dale clic|haz clic)\b",
        "verbo-operativo",
    ),
    # Decks / presentaciones.
    (
        ["presentacion-profesional"],
        r"\b(deck|presentaci[oó]n|slides?|diapositivas?|pptx?)\b",
        "presentacion",
    ),
    # Documentos / propuestas / email a cliente / whitepaper.
    (
        ["client-writing"],
        r"\b(documento|propuesta|whitepaper|white paper|tutorial|"
        r"(email|correo|mail)\s+(a|para|al)\s+(cliente|clientes|el cliente))\b",
        "documento-cliente",
    ),
    # Dossier de cuenta.
    (
        ["phidimensions-account-dossier"],
        r"\bdossier\b",
        "dossier",
    ),
]

COMPILED = [(slugs, re.compile(pat), label) for slugs, pat, label in RULES]


def mission_block(text):
    """Invoca mission-detect.py si existe; devuelve su dict o None. Nunca lanza."""
    if not os.path.exists(MISSION_DETECT):
        return None
    try:
        out = subprocess.run(
            ["python3", MISSION_DETECT, text],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
        return json.loads(out)
    except Exception:
        return None


def build_stamp(skills, mission):
    """Arma la linea para anteponer al brief. Fusiona el stamp de mision al final."""
    parts = []
    if skills:
        paths = " + ".join("%s/%s/SKILL.md" % (SKILLS_DIR, s) for s in skills)
        parts.append(
            "[skill-router] APLICA ANTES DE TRABAJAR: lee y obedece %s "
            "antes de ejecutar cualquier paso de esta tarea." % paths
        )
    if mission and mission.get("mission") and mission.get("stamp"):
        parts.append(mission["stamp"])
    return "\n".join(parts) if parts else None


def route(text):
    t = " ".join((text or "").split()).lower()
    skills = []
    matched = []
    for slugs, pat, label in COMPILED:
        if pat.search(t):
            matched.append(label)
            for s in slugs:
                if s not in skills:
                    skills.append(s)
    mission = mission_block(text)
    return {
        "skills": skills,
        "matched": matched,
        "stamp": build_stamp(skills, mission),
        "mission": mission,
    }


# ---------------------------------------------------------------------------
# Self-test: casos de match y de no-match. Correr con `--test`.
# No dependemos de mission-detect.py para los asserts (puede o no existir).
# ---------------------------------------------------------------------------
TEST_CASES = [
    # (prompt, skills esperadas como set)
    (
        "Abre Chrome y entra a mi correo",
        {"razonamiento-operativo", "autonomia-navegador-y-apps"},
    ),
    (
        "Dale clic al boton azul en la ventana de Teams",
        {"razonamiento-operativo", "autonomia-navegador-y-apps"},
    ),
    (
        "Descarga el estado de cuenta de Chase",
        {"razonamiento-operativo"},
    ),
    (
        "Abre el navegador y descarga el estado de cuenta",
        {"razonamiento-operativo", "autonomia-navegador-y-apps"},
    ),
    (
        "Envia un mensaje por Signal a Juan",
        {"razonamiento-operativo"},
    ),
    (
        "Hazme un deck para la junta del lunes",
        {"presentacion-profesional"},
    ),
    (
        "Redacta una propuesta para el cliente de banca",
        {"client-writing"},
    ),
    (
        "Genera el dossier de la cuenta Clarien",
        {"phidimensions-account-dossier"},
    ),
    (
        "Escribe un email a cliente resumiendo el avance",
        {"client-writing"},
    ),
    # No-match: no debe cargar ninguna skill.
    (
        "Cuanto es 2 mas 2",
        set(),
    ),
    (
        "Que hora es en Bogota",
        set(),
    ),
    (
        "Gracias, buen trabajo",
        set(),
    ),
]


def run_tests():
    failures = 0
    for i, (prompt, expected) in enumerate(TEST_CASES, 1):
        got = set(route(prompt)["skills"])
        ok = got == expected
        if not ok:
            failures += 1
        print(
            "%s caso %d: %r\n    esperado=%s\n    obtenido=%s"
            % ("PASS" if ok else "FAIL", i, prompt, sorted(expected), sorted(got))
        )
    # Un caso extra: el stamp debe existir cuando hay skills y ser None cuando no.
    s_with = route("Abre Chrome")["stamp"]
    s_without = route("gracias")["stamp"]
    for cond, name in [
        (isinstance(s_with, str) and "SKILL.md" in s_with, "stamp presente con skills"),
        (s_without is None, "stamp None sin skills"),
    ]:
        if cond:
            print("PASS %s" % name)
        else:
            failures += 1
            print("FAIL %s" % name)
    total = len(TEST_CASES) + 2
    print("\n%d/%d casos OK" % (total - failures, total))
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        sys.exit(run_tests())
    text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
    print(json.dumps(route(text), ensure_ascii=False, indent=2))
