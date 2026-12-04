---
name: "mission-orchestration"
description: "Long or multi-unit tasks (document/evidence hunts, building systems against the KB): instantiate a mission scaffold with phases, rules slice and executable gates; fresh worker per phase; the directory carries the memory, not the agent."
---

# Mission orchestration

## When this skill applies

Any of these makes the task a mission. Do NOT start working; instantiate the scaffold first.

- More than ~5 subjects to process (records, documents, people, screens, endpoints).
- Expected effort over ~15 minutes or multiple workers/sessions.
- Building or changing a system that must satisfy the knowledge base.
- Finishing requires landing steps beyond the work itself (commit, deploy, data regen, upload).

If none apply, work normally. Forcing a mission onto a 2-minute task is overhead without a
failure mode to prevent.

## Why (one paragraph, the rest is in the repo)

Agents forget; that is attention mechanics and cannot be fixed by firmer prose. Missions make
forgetting detectable and recoverable: the task state lives on disk, every phase runs in a fresh
context, and progress is gated by scripts that fail closed. Full rationale and evidence:
`/Users/sssllc/software-engineering-with-ai-agents/docs/00-case-study.md`.

## Step 1 - Classify and instantiate

Tool: `/Users/sssllc/software-engineering-with-ai-agents/solution/mission/mission.sh`
Working root: run from the project's directory; missions land in `./missions/<slug>/`.

| Task shape | Type | Init |
|---|---|---|
| Find/extract/verify N things from sources | `evidence` | `mission.sh init <slug> --type evidence --cid <CID> --sources "<ordered,list>" --done "<value + named evidence>" --landing "<steps>" --units-hint N` |
| Build/change a system against the standards | `build` | `mission.sh init <slug> --type build --cid <CID> --repo <path> --tags "<see below>" --landing "<steps>"` |

Build tags (pick all that apply; they select the RULES.md slice from
`solution/kb-manifest/manifest.json`): `new-system, api, write-endpoint, business-rule, auth,
login, modal, form, list-page, ui-action, deploy, refactor, migration`.

Missing information for a flag = ask Miguel ONE consolidated question before init, not during.

**Domain gap (DD-19).** If the contract echo includes a `DOMAIN GAP` block, the slice of the
standard for this mission's declared domain is below the minimum, so the architecture has not
been tuned for this domain. Send that block to Miguel verbatim and wait for his choice before
starting P2: either onboard the domain first (Domain Onboarding playbook,
`docs/05-domain-onboarding.md`, 5 steps) or proceed UNGOVERNED for this domain with his explicit
okay. Do not run P2 on a domain-gap mission without his answer. `--min-rules N` overrides the
default minimum of 3.

## Step 2 - Drive the phases

You are the orchestrator. You do not do phase work in your own context.

1. `mission.sh next <slug>` gives the next phase brief. Spawn a worker with
   `context: isolated`; the brief file IS the task text (plus the mission dir path).
2. Evidence P2 runs in batches of at most 5 units per worker, fresh worker per batch
   (`ledger.sh open <slug> | head -5` is the batch). A worker past 5 units has a diluted
   context; that is by design, replace it.
   **Large missions (more than 25 open units), or when Miguel asks:** use Claude Dynamic
   Workflows as the execution engine instead of the batch loop. Each workflow subagent records
   its own work directly through ledger.sh (checked/close/block); script variables are scratch,
   never the record; and phase-done still judges the result with `ledger verify` afterwards.
   Design and invariants: DD-10 in the repo's docs/03-design-decisions.md. First use is a
   validation run: watch for ledger lock contention and confirm the workflow runtime is
   reachable from the worker session before fanning out.
3. P3 verification always goes to a DIFFERENT worker than the one that executed; it opens the
   cited evidence itself. The executing agent never certifies its own work.
4. A phase only advances via `mission.sh phase-done <slug> <phase> --evidence "..."`. It refuses
   out-of-order phases, refuses evidence-gate failures (open units, unsearched sources), and
   refuses build P2 while `run-gates.py` fails on the repo. When it refuses, fix the state, not
   the phase.
5. Build P1-spec ends with STOP: present the spec to Miguel and wait for approval before P2.
6. `mission.sh close <slug> --lessons "..."` is mandatory; lessons feed the next mission's first
   brief automatically.

## Hard rules

- Never invent or approximate a value to close a unit; block it with a reason. An invented value
  is the most expensive defect we have recorded.
- A busy resource (screen lock, file being edited) blocks units with a next action; it never
  silently drops scope.
- Progress reports are numbers from `mission.sh status`, not impressions.
