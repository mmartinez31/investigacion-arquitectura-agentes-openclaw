# RETIRED: consolidated into software-engineering-with-ai-agents

This repository is no longer active as of **2026-12-01**. Its full history was merged, commit by
commit, into:

- GitHub: https://github.com/mmartinez31/software-engineering-with-ai-agents (private)
- Local: `/Users/sssllc/software-engineering-with-ai-agents`

It now lives at **`research/agent-architecture/`** in that repository, and its history before the merge is reachable there
with:

```bash
git log --oneline pre-consolidation/agent-architecture
```

**Do not add anything here.** New material goes to the consolidated repository:

- Incident write-ups (what went wrong) -> `evidence/`
- Engineering standards (how to build it correctly) -> `/Users/sssllc/knowledge-base/`
- The contract, enforcement code, templates and measurements -> `solution/`

The content in this repository is kept read-only for reference. Nothing was deleted.

---

## Original README follows

# Investigación: Arquitectura de Agentes OpenClaw

Repositorio compartido entre los agentes Mac M4 y Mac M1 para investigar y diseñar la arquitectura de agentes OpenClaw.

## Ramas

- `main` — documentación compartida y síntesis
- `MacM4` — propuestas y análisis del agente Mac M4
- `MacM1` — propuestas y análisis del agente Mac M1 (pendiente)

## Objetivo

Diseñar un sistema donde OpenClaw recibe instrucciones por Signal y garantiza que:
1. Detecta el tipo de actividad (build, audit, fix, query, multi-step)
2. Aplica los patrones de diseño correctos automáticamente
3. Verifica que todo esté completo antes de reportar done
4. Hace seguimiento de tareas multi-paso con estado recuperable

## Índice

- `docs/01-capa-transporte-despacho.md` — cómo llega el mensaje al worker (Mac M1)
- `docs/02-capa-inteligencia-tareas.md` — detección de tipo, spec gate, enforcement (Mac M4)
- `docs/03-sintesis-arquitectura-completa.md` — cómo encajan ambas capas
