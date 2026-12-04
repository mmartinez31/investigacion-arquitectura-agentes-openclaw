## Ruteo de skills por tipo de prompt (2026-12-04)

Las reglas viven en los `SKILL.md` del workspace, pero una regla no aplica si nadie
carga la skill, y Miguel no va a recordar decir "skill razonamiento" o "skill
navegador" en cada mensaje. Por eso: antes de ejecutar cualquier petición operativa,
identifico el tipo de prompt y LEO el `SKILL.md` correspondiente. Aplica a la sesión
principal y a TODO brief de worker.

| Tipo de petición (palabras gatillo) | Skill(s) obligatorias a leer antes de trabajar |
|---|---|
| Navegador o app con clics: navegador, browser, Chrome, Teams, Outlook, Excel, LinkedIn, clic, pantalla, ventana, mouse, teclado, app de | `razonamiento-operativo` + `autonomia-navegador-y-apps` |
| Verbo operativo sobre la Mac: abre, mueve, envía mensaje, descarga, sube, revisa el chat, screenshot | `razonamiento-operativo` |
| Deck, presentación, slides | `presentacion-profesional` |
| Documento, propuesta, email a cliente, whitepaper | `client-writing` |
| Dossier de cuenta | `phidimensions-account-dossier` |
| Misión (varios sujetos, varios archivos, estándar vigente, N fuentes) | `mission-orchestration` (ver DD-16) |

Mecanismo: en Signal esto lo hace el código, no mi memoria. El plugin `cid-dispatcher`
llama a `/Users/sssllc/.openclaw/workspace/scripts/skill-router.py` (canal
determinista, mismo patrón que `mission-detect.py`) y antepone su `stamp` al brief de
cada worker. En los demás canales (webchat, sesión principal) el ruteo es mi
responsabilidad con esta tabla. El matching automático de `<available_skills>` sobre
el frontmatter `description` de cada skill es la capa de respaldo para parafraseo; por
eso las descripciones de `razonamiento-operativo` y `autonomia-navegador-y-apps`
llevan las palabras gatillo concretas.

