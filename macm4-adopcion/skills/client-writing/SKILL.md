---
name: "client-writing"
description: "Writing/QA for client deliverables: pick the right style guide by type (whitepaper, doc/tutorial, deck, email); no fluff, correct orthography, self-contained."
---

# Client Writing

Process for producing or revising ANY client-facing or published deliverable: whitepapers and educational papers, technical docs, tutorials, blog posts, presentation decks, fill-in templates, instruction sheets, and client emails. The same standard applies to every piece of writing (emails, chat, docs, code comments), in Spanish and English: fluid, natural, professional, concise; an email that proposes something stays focused on that and does not repeat what an attachment already covers.

## 1. Pick the right guide by deliverable type, and load it BEFORE writing

Writing guides live in `~/writing_style_guides/`; presentation and proposal guides live in the sibling `~/presentations_style_guides/` repo (decks are a separate category). Start with the day-to-day rules and the master index, then load the guide that matches what you are writing.

1. `~/writing_style_guides/AGENTS.md` — the always-on day-to-day rules; `~/writing_style_guides/WRITING_STYLE_MASTER.md` — master index and universal principles (self-contained documents; position with facts; no empty phrases; no em/en dashes; credit ideas to the field, not to a competitor). Read these first, every time.
2. Then load the format guide for the deliverable:

| Writing this | Load this guide |
|---|---|
| Whitepaper, educational paper, technical position paper, long-form article | `style-educational-papers-whitepapers.md` (builds on the docs/tutorials guide) |
| Tutorial, technical doc, runbook, blog post, training material, design/strategy doc | `style-blogs-training-documentation.md` |
| Presentation deck, commercial proposal | `../presentations_style_guides/style-presentations-proposals.md` (PART 1 universal, PART 3 visual, PART 3B language/tone for Mexico-LATAM, PART 4 checklist) |
| Email, LinkedIn/DM, outreach, follow-up | `style-emails-messages.md` (incl. 1.9 Naming People) |
| Quality/security findings to a client (audit, incident) | `style-incident-communication.md` |
| Contract, service agreement, legal instrument | `style-contracts-legal.md` |
| Discovery meeting, status, escalation, timecard | `style-verbal-meetings-discovery.md` |

3. `~/.openclaw/workspace/fragua_presentacion/log/lecciones-y-recomendaciones.md` — shared, append-only lessons log from real client feedback. If a lessons-log entry contradicts a normative guide, the newer lessons-log entry wins; flag the contradiction and consolidate.

The canonical guides are the copies in `~/writing_style_guides/`. Copies elsewhere (in project repos) are local references that may lag; edit the canonical file.

## 2. Non-negotiable rules that have already cost feedback rounds

- **No marketing fluff, "X, not Y" rhetorical contrast, or colloquial metaphors:** titles AND body state facts, never slogans. Say it literally. Quick test: if a sentence's job is to sound impressive rather than convey a fact, cut it.
- **Write for a first-time reader with no context of the task.** Every deliverable must be self-contained: understandable by someone who was not in the brief and has not read the other documents. Do not assume the reader knows what you were asked to do.
- **Explain jargon; do not drop it.** Define every term of art in plain words at its first use (a one-line gloss). Phrases like "a higher level of source" or "context engineering" get explained where they first appear. For a whitepaper, also add a short glossary of the foundational terms the argument rests on (for example brownfield/greenfield), in addition to the in-place definitions, not instead of them.
- **Introduce an authority with a credential.** The first time you cite a person (Martin Fowler, Robert C. Martin, etc.), give the reader a one-clause reason their view carries weight (the canonical book they wrote, the standard they authored, the role they hold), then state the idea.
- **Credit ideas to the field, not to a competitor.** When a concept is industry-wide (context engineering, spec-driven development), credit the standard, the primary paper, or the person who coined it, not a consulting firm or vendor you compete with. Name a specific firm only when the idea genuinely originated with it, and then once. Over-naming a competitor sells that competitor to the client.
- **Chronological order:** any list, table, slide, gantt, or timeline with a natural time order goes in ascending temporal order; never interleave a later item before an earlier one.
- **Correct Spanish orthography (mandatory):** every Spanish deliverable MUST carry all tildes (á é í ó ú), the ñ, and opening marks ¿ ¡, including all-caps titles and the string literals inside any `build_*.py` script (source strings render verbatim). Mind word-final `-ción`/`-sión`/`-ación`, ñ words, and accent-carrying common words (más, según, también, además, así, aquí, número, último, crítico, técnico).
- **Reader's terms, no estimation jargon; no meta-instructions / no stating the obvious;** name sections by what they ARE. An instruction stays only if following it changes the outcome.
- **Vocabulary:** formal Mexico/LATAM register; standard English IT terms over forced Spanish (overlap, rollback, cutover, sign-off).
- **Decks:** no personal names, no committed operational dates/times, client decisions stay with the client, client infra vendors not named. **Personalized emails:** may name people, but only when you have confirmed who they are (style-emails-messages 1.9).

## 3. Build discipline

- The Python build script (`build_*.py`) is the single source of truth for generated decks/templates; never hand-edit the generated .xlsx/.pptx. New client revision = new versioned script + new versioned output; prior versions the client is reviewing stay untouched.
- Write the Spanish in the script with full, correct orthography from the start; source strings render verbatim.
- For fill-in templates: Arial, inline dropdown lists (<256 chars, no commas in values) so files survive Google Sheets/Slides import.

## 4. Clarity pass (explicit stage before publishing)

Re-read EVERY deliverable of the kit (not just the one that changed) asking two questions: **"Does a reader with no context of consulting, and no knowledge of the task we were asked to do, understand this on the first read?"** and **"Is any term used before it is defined?"** Jargon and hidden context survive multiple reviews when each review looks at something else; this pass looks only at reader comprehension. In the same pass, confirm any time-ordered list is chronological.

For whitepapers and long-form pieces, run the multi-persona final read from the whitepaper guide (Business Analyst, Solutions Architect who teaches, junior developer) and the critical contradiction pass.

## 5. Verify by code before any upload

Run a python check (openpyxl + python-pptx for generated files; plain text scan for docs/emails):
- **Prohibited-phrase list** with word boundaries, plus any words the client rejected this engagement.
- **Marketing-fluff / colloquial list:** flag slogan phrasing, "X, no Y" contrast, and colloquial metaphors. Any hit = not green; rewrite as the plain fact.
- **Orthography check (Spanish):** flag any singular word ending `-cion`/`-sion`/`-acion` without a tilde and a stem list of common unaccented misses; confirm extracted text contains ñ and tildes.
- **Em/en dash check:** zero U+2014 and U+2013.
- **Chronological order:** for every ordered list/table/gantt, confirm temporal labels are monotonic.
- For decks: zero personal names. For personalized emails: named people resolved to the correct organization/role.
Zero prohibited + zero fluff + zero orthography residuals + zero dashes + chronological + all expected wording = green to upload. Record the check and any Drive file IDs in the project `log/`.

## 6. After client feedback

Append the lesson to `~/.openclaw/workspace/fragua_presentacion/log/lecciones-y-recomendaciones.md` (numbered, with the concrete correction that triggered it), and when it generalizes, add or extend the rule in the matching normative guide (`style-educational-papers-whitepapers.md`, `style-blogs-training-documentation.md`, `style-presentations-proposals.md` PART 3B, or `style-emails-messages.md`) with a change-log row. Update both in the same turn as the fix.

## 7. Commercial deliverables (sales decks/emails)

For commercial presentations and emails, add a technical-commercial review: a solutions-architect-with-sales lens applying the persuasion principles under `/Users/sssllc/phidimensions_ventas` (lead with value, neutralize the implicit objection without pressure, anchor a free offer in value before naming the price, ask for the action then stop, close every free offer with an explicit no-commitment exit clause). Persuasion comes from concrete facts, not slogans: never use marketing fluff, rhetorical contrast, or colloquial metaphors. Keep sales emails short; the deck carries the detail. Do not invent prices or credentials.
