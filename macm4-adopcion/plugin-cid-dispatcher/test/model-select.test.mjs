// node --test test/
import { test } from "node:test";
import assert from "node:assert/strict";
import { selectModel, parseDirective, classify, describeSelection, normalizeLevel } from "../model-select.js";

const OPUS48 = "anthropic/claude-opus-4-8";
const OPUS5 = "anthropic/claude-opus-5";
const SONNET46 = "anthropic/claude-sonnet-4-6";
const FABLE5 = "anthropic/claude-fable-5";

const cfg = {
  catalog: {
    opus: { default: "4.8", versions: { "4.8": OPUS48, "4.7": "anthropic/claude-opus-4-7", "5": OPUS5 } },
    sonnet: { default: "4.6", versions: { "4.6": SONNET46 } },
    fable: { default: "5", versions: { "5": FABLE5 } },
  },
  heavy: { model: OPUS48, thinking: "high" },
  light: { model: SONNET46, thinking: "low" },
  heavyMinChars: 350,
};

test("directiva al inicio sin nivel: 'usa opus 4.8' -> medium (regla de Miguel 2026-11-30)", () => {
  const s = selectModel("usa opus 4.8 para revisar el contrato de Clarien", cfg);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "medium"); // modelo pedido sin nivel -> medium, nunca high por defecto
  assert.equal(s.source, "directive");
  assert.equal(s.text, "para revisar el contrato de Clarien");
});

test("high solo con petición explícita: 'usa opus 4.8 high'", () => {
  const s = selectModel("usa opus 4.8 high para auditar", cfg);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "high");
  assert.equal(s.source, "directive");
});

test("directiva en medio con nivel: 'procesalo con opus 4.8 medium'", () => {
  const s = selectModel("Revisa el proyecto TTP, procesalo con opus 4.8 medium, y dime qué falta.", cfg);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "medium");
  assert.equal(s.text, "Revisa el proyecto TTP, y dime qué falta.");
});

test("directiva al final: '... con fable'", () => {
  const s = selectModel("Dame las 3 noticias de Colombia con fable", cfg);
  assert.equal(s.model, FABLE5);
  assert.equal(s.text, "Dame las 3 noticias de Colombia");
});

test("nivel en español y versión con guion: 'opus 4-8 alto'", () => {
  const s = selectModel("Audita las fechas (opus 4-8 alto)", cfg);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "high");
  assert.equal(s.text, "Audita las fechas");
});

test("versión inexistente cae al default de la familia y avisa", () => {
  const s = selectModel("hazlo con opus 5.1 y resume", cfg);
  assert.equal(s.model, OPUS48);
  assert.match(s.note, /no tengo Opus 5.1, uso Opus 4.8/);
  assert.equal(s.text, "y resume");
});

test("familia no permitida (haiku): pide modelo (regla de Miguel 2026-11-30)", () => {
  const s = selectModel("ping con haiku", cfg);
  assert.equal(s.needsModel, true);
  assert.equal(s.source, "needs-model");
  assert.match(s.note, /no tengo haiku/);
});

test("nivel suelto sin modelo: 'thinking alto' pide modelo y conserva el nivel", () => {
  const s = selectModel("Qué hora es en Bogotá? thinking alto", cfg);
  assert.equal(s.needsModel, true);
  assert.equal(s.source, "needs-model");
  assert.equal(s.thinking, "high"); // el nivel pedido se conserva por si lo reusa
  assert.equal(s.text, "Qué hora es en Bogotá?");
});

test("'opus 5 high' y 'sonnet, rápido'", () => {
  assert.deepEqual(
    (({ model, thinking }) => ({ model, thinking }))(selectModel("Compara los dos planes, opus 5 high", cfg)),
    { model: OPUS5, thinking: "high" },
  );
  const s = selectModel("Qué sigue en Clarien? en sonnet, rápido", cfg);
  assert.equal(s.model, SONNET46);
  assert.equal(s.thinking, "low");
  assert.equal(s.text, "Qué sigue en Clarien?");
});

test("prefijo legado 'opus: ...' sigue funcionando", () => {
  const s = selectModel("opus: revisa mi salud", cfg);
  assert.equal(s.model, OPUS48);
  assert.equal(s.source, "prefix");
  assert.equal(s.text, "revisa mi salud");
});

test("sin directiva: continuación hereda el modelo del CID", () => {
  const s = selectModel("gracias, ¿algo más que agregar?", cfg, { inherited: { model: OPUS48, thinking: "medium" } });
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "medium");
  assert.equal(s.source, "inherited");
});

test("continuación con directiva nueva gana sobre lo heredado", () => {
  const s = selectModel("ahora hazlo con fable", cfg, { inherited: { model: SONNET46, thinking: "low" } });
  assert.equal(s.model, FABLE5);
});

test("sin modelo (consulta simple): pide modelo, no despacha (regla de Miguel 2026-11-30)", () => {
  for (const t of [
    "ping",
    "Qué hora es en Bogotá?",
    "Cuál era el proyecto donde estábamos viendo contratos de onboarding con Clarien Bank?",
    "Dame las 3 noticias mas importantes de Colombia busca en la web",
    "Que es lo que sigue aquí?",
  ]) {
    const s = selectModel(t, cfg);
    assert.equal(s.needsModel, true, t);
    assert.equal(s.source, "needs-model", t);
    assert.equal(s.model, null, t);
  }
});

test("sin modelo (análisis / documentos): pide modelo, no despacha", () => {
  for (const t of [
    "Audita exhaustivamente las fechas de inicio y fin de los consultores de TTP buscando en Teams y Outlook",
    "Analiza los contratos de la carpeta RETIROS y compara las fechas con el Excel",
    "Revisa el repo y diagnostica por qué falla el deploy; propón un fix",
    "Redacta un informe detallado del estado del proyecto Clarien para el cliente",
  ]) {
    const s = selectModel(t, cfg);
    assert.equal(s.needsModel, true, t);
    assert.equal(s.source, "needs-model", t);
  }
});

test("sin modelo (texto largo / adjuntos / varias preguntas): pide modelo", () => {
  const long = "x".repeat(400);
  assert.equal(selectModel(long, cfg).needsModel, true);
  assert.equal(selectModel("Qué pasó ayer? Y qué sigue hoy?", cfg).needsModel, true);
  assert.equal(selectModel("hola", cfg, { hasAttachments: true }).needsModel, true);
});

test("fallback requireExplicitModel=false: vuelve a clasificar por reglas", () => {
  const cfgAuto = { ...cfg, requireExplicitModel: false, heavy: { model: OPUS48, thinking: "high" }, light: { model: SONNET46, thinking: "low" } };
  assert.equal(selectModel("ping", cfgAuto).model, SONNET46);
  assert.equal(selectModel("Audita exhaustivamente los contratos de la carpeta y compara", cfgAuto).model, OPUS48);
});

test("palabras que contienen una familia no disparan directiva ('opuso', 'fábula')", () => {
  assert.equal(parseDirective("se opuso a la fabula", cfg), null);
});

test("normalizeLevel", () => {
  assert.equal(normalizeLevel("alto"), "high");
  assert.equal(normalizeLevel("extra high"), "xhigh");
  assert.equal(normalizeLevel("x-high"), "xhigh");
  assert.equal(normalizeLevel("máximo"), "max");
  assert.equal(normalizeLevel("big"), null);
});

test("describeSelection", () => {
  const s = selectModel("usa opus 4.8 medium: audita", cfg);
  assert.equal(describeSelection(s), "Opus 4.8 (medium, pedido)");
  const a = classify("ping", { ...cfg, light: { model: SONNET46, thinking: "low" } });
  assert.match(describeSelection({ ...a }), /^Sonnet 4.6 \(low, auto: /);
  assert.equal(describeSelection({ needsModel: true }), "sin modelo (hay que especificarlo)");
});

// --- v1.2.0: defaultThinking y requireExplicitModel ---

test("defaultThinking: auto-heavy usa medium si cfg.models.heavy.thinking='medium'", () => {
  const cfgMedium = { ...cfg, heavy: { ...cfg.heavy, thinking: "medium" }, light: { ...cfg.light, thinking: "medium" } };
  const s = classify("implementa el módulo de reportes de Siigo con logging completo", cfgMedium);
  assert.equal(s.thinking, "medium");
  assert.equal(s.heavy, true);
});

test("defaultThinking: explícito high sobrepasa el default medium", () => {
  const cfgMedium = { ...cfg, heavy: { ...cfg.heavy, thinking: "medium" }, light: { ...cfg.light, thinking: "medium" } };
  // Con versión numérica el nivel sí se captura en DIRECTIVE_RE
  const s = selectModel("audita el contrato con opus 4.8 high", cfgMedium);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "high");
  assert.equal(s.source, "directive");
});

test("defaultThinking: opus 5 médium (con acento) funciona", () => {
  const cfgMedium = { ...cfg, heavy: { ...cfg.heavy, thinking: "medium" }, light: { ...cfg.light, thinking: "medium" } };
  const s = selectModel("Usa el modelo opus 5 médium para revisar los docs", cfgMedium);
  assert.equal(s.model, OPUS5);
  assert.equal(s.thinking, "medium");
  assert.equal(s.source, "directive");
});

test("defaultThinking: opus sin nivel usa medium cuando heavy.thinking='medium'", () => {
  const cfgMedium = { ...cfg, heavy: { ...cfg.heavy, thinking: "medium" }, light: { ...cfg.light, thinking: "medium" } };
  const s = selectModel("revisa este archivo con opus", cfgMedium);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "medium");
  assert.equal(s.source, "directive");
});

test("defaultThinking: opus medium explícito da medium", () => {
  const cfgMedium = { ...cfg, heavy: { ...cfg.heavy, thinking: "medium" }, light: { ...cfg.light, thinking: "medium" } };
  const s = selectModel("procesa con opus 4.8 medium: lista de pendientes", cfgMedium);
  assert.equal(s.model, OPUS48);
  assert.equal(s.thinking, "medium");
});

test("sin directiva con requireExplicitModel por defecto (true) retorna needs-model", () => {
  const s = selectModel("hola, qué hora es?", cfg);
  assert.equal(s.needsModel, true);
  assert.equal(s.source, "needs-model");
});

test("sin directiva con requireExplicitModel=false retorna source=auto (fallback clásico)", () => {
  const s = selectModel("hola, qué hora es?", { ...cfg, requireExplicitModel: false });
  assert.equal(s.source, "auto");
});

test("directiva explícita retorna source=directive (pasa requireExplicitModel)", () => {
  const s = selectModel("sonnet: qué hora es?", cfg);
  assert.equal(s.source, "prefix");
  const s2 = selectModel("usa opus para este análisis", cfg);
  assert.equal(s2.source, "directive");
});
