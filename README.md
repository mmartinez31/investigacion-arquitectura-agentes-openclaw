# RETIRED: consolidated into software-engineering-with-ai-agents

(Aviso añadido a la rama MacM1 en el paso A7 de la misión CID-CONV-EXEC, 2026-12-04. El hallazgo M4-01 corregido vive en software-engineering-with-ai-agents/evidence/hallazgos/2026-12-04-stamp-silencioso-require-en-esm.md, commit 0882078.)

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

### Propuestas Mac M1

- `docs/M1-01-protocolo-router.md` — protocolo de despacho del router
- `docs/M1-02-work-state-registry.md` — registro de estado compartido entre workers
- `docs/M1-03-visibilidad-y-control.md` — reglas de control y visibilidad del trabajo en curso
- `docs/M1-04-autonomia-navegador-y-dialogos.md` — autonomía acotada en diálogos de permiso del navegador y apps
- `docs/M1-05-skill-router-por-prompt.md` — router que analiza el prompt y carga las skills necesarias sin que el usuario las invoque
- `docs/M1-06-paquete-adopcion-macm4.md` — cómo trasladar la implementación completa de la MacM1 a la MacM4 (paquete de artefactos + orden de instalación + verificaciones)

### Paquete de adopción MacM4

- `macm4-adopcion/` — copias literales de los artefactos vivos de la MacM1 (skills, scripts, plugin, LaunchAgent, extractos de AGENTS.md) más `PROMPT-MACM4.md` para que la MacM4 opere igual que la MacM1. Rutas a adaptar y sanitización en `macm4-adopcion/README.md`.
