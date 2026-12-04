// model-select.js — selección de modelo y nivel de razonamiento para cid-dispatcher.
//
// Funciones puras, sin dependencias, probadas en test/model-select.test.mjs.
//
// Orden de decisión (selectModel):
//   1. Directiva explícita en CUALQUIER parte del texto: "usa opus 4.8", "procesalo con opus 4.8 medium",
//      "con fable", "en sonnet, rápido", "opus 5 high", "thinking alto"... La frase se quita del texto que
//      recibe el worker. Si la versión pedida no existe en el catálogo se usa la versión por defecto de esa
//      familia y se avisa (note). Si la familia no está permitida (p. ej. haiku) se usa `light` y se avisa.
//   2. Prefijo legado "opus: ..." / "sonnet: ..." / "fable: ..." (compatibilidad con v1.0).
//   3. Modelo heredado (continuación de un CID): mismo modelo que el worker original.
//   4. (Regla de Miguel, 2026-11-30, CID-78435149) Si el mensaje NO especifica un modelo y no es una
//      continuación que herede uno, el plugin NO adivina: devuelve { needsModel:true } para que el
//      dispatcher le pida a Miguel qué modelo usar, en vez de clasificar por reglas. La clasificación
//      determinista (classify) queda como fallback solo si cfg.requireExplicitModel === false.
//
// Razonamiento (regla de Miguel, 2026-11-30, CID-78435149): el nivel por defecto es `medium`
// (cfg.defaultThinking). NUNCA se usa high (ni extended/max) salvo que Miguel lo pida explícitamente
// con un nivel en el mensaje. Un modelo pedido sin nivel corre en `medium`.

export const THINKING_LEVELS = ["off", "minimal", "low", "medium", "high", "xhigh", "max", "ultra"];

// Nivel de razonamiento por defecto cuando el mensaje pide un modelo pero no un nivel (regla de Miguel).
export const DEFAULT_THINKING = "medium";

const LEVEL_WORDS = {
  off: "off",
  sin: "off",
  minimal: "minimal",
  minimo: "minimal",
  mínimo: "minimal",
  low: "low",
  bajo: "low",
  baja: "low",
  rapido: "low",
  rápido: "low",
  rapida: "low",
  rápida: "low",
  medium: "medium",
  médium: "medium",
  medio: "medium",
  médio: "medium",
  media: "medium",
  média: "medium",
  normal: "medium",
  high: "high",
  alto: "high",
  alta: "high",
  profundo: "high",
  profunda: "high",
  xhigh: "xhigh",
  "x-high": "xhigh",
  "extra high": "xhigh",
  "muy alto": "xhigh",
  max: "max",
  maximo: "max",
  máximo: "max",
  maxima: "max",
  máxima: "max",
  ultra: "ultra",
};

const LEVEL_ALT = Object.keys(LEVEL_WORDS)
  .sort((a, b) => b.length - a.length)
  .map((w) => w.replace(/[-\s]/g, "[\\s-]"))
  .join("|");

const FAMILIES = "opus|sonnet|fable|haiku";

// Verbo/preposición opcional + familia + versión opcional + nivel opcional.
// Ejemplos que casan: "usa opus 4.8", "procesalo con opus 4.8 medium", "con fable", "en sonnet, rápido",
// "utiliza el modelo opus 5 en modo high", "hazlo con opus4.8", "(opus 4.8 alto)".
const DIRECTIVE_RE = new RegExp(
  "(?:\\b(?:usa|usar|utiliza|utilizar|usando|procesa(?:lo|la|r)?|proc[eé]salo|hazlo|hacelo|c[oó]rrelo|ejec[uú]ta(?:lo)?|trab[aá]ja(?:lo)?|resu[eé]lve(?:lo)?|p[aá]salo|an[aá]l[ií]zalo|rev[ií]salo)\\s+)?" +
    "(?:\\b(?:con|en|usando|mediante|por)\\s+)?" +
    "(?:\\b(?:el\\s+)?modelo\\s+)?" +
    "\\b(" + FAMILIES + ")\\b" +
    "\\s*(\\d(?:[.\\-]\\d)?)?" +
    "(?:\\s*(?:,|;|\\s)\\s*(?:(?:en|con|a|y|nivel|modo|thinking|razonamiento|esfuerzo|effort|reasoning)\\s+)*(?:modo\\s+)?(" + LEVEL_ALT + ")\\b)?",
  "i",
);

// Nivel suelto sin modelo: "thinking alto", "razonamiento: medium", "effort high", "modo rápido".
const LEVEL_ONLY_RE = new RegExp(
  "\\b(?:thinking|razonamiento|esfuerzo|effort|reasoning|modo)\\s*[:=]?\\s*(?:en\\s+|a\\s+|nivel\\s+)?(" + LEVEL_ALT + ")\\b",
  "i",
);

// Compatibilidad con v1.0: prefijo "opus: ..." al inicio.
const LEGACY_PREFIX_RE = new RegExp("^\\s*(" + FAMILIES + ")\\s*:\\s*", "i");

export function normalizeLevel(word) {
  if (!word) return null;
  const w = String(word).toLowerCase().replace(/\s+/g, " ").trim();
  if (THINKING_LEVELS.includes(w)) return w;
  return LEVEL_WORDS[w] ?? LEVEL_WORDS[w.replace(/-/g, " ")] ?? null;
}

function normalizeVersion(v) {
  if (!v) return null;
  return String(v).replace("-", ".");
}

function cleanAfterRemoval(text, start, end) {
  let out = text.slice(0, start) + " " + text.slice(end);
  // Quita puntuación huérfana alrededor del hueco: "hola, , mundo" -> "hola, mundo"; "( )" -> "".
  out = out.replace(/\(\s*\)/g, " ").replace(/\[\s*\]/g, " ");
  out = out.replace(/([,;:])(\s*[,;:])+/g, "$1");
  out = out.replace(/\s*([,;:])\s*(?=[.!?])/g, "");
  out = out.replace(/^\s*[,;:.]\s*/, "");
  out = out.replace(/\s+([,;:.!?])/g, "$1");
  out = out.replace(/\s{2,}/g, " ").trim();
  return out;
}

/**
 * Resuelve familia+versión contra el catálogo.
 * catalog = { opus: { default: "4.8", versions: { "4.8": "anthropic/claude-opus-4-8", ... } }, ... }
 */
export function resolveFromCatalog(family, version, catalog) {
  const fam = catalog?.[family];
  if (!fam || !fam.versions || Object.keys(fam.versions).length === 0) {
    return { model: null, note: `no tengo ${family} permitido` };
  }
  if (version) {
    const exact = fam.versions[version];
    if (exact) return { model: exact, version, note: null };
    const def = fam.default && fam.versions[fam.default] ? fam.default : Object.keys(fam.versions)[0];
    return {
      model: fam.versions[def],
      version: def,
      note: `no tengo ${capitalize(family)} ${version}, uso ${capitalize(family)} ${def}`,
    };
  }
  const def = fam.default && fam.versions[fam.default] ? fam.default : Object.keys(fam.versions)[0];
  return { model: fam.versions[def], version: def, note: null };
}

function capitalize(s) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/**
 * Busca una directiva explícita en cualquier parte del texto.
 * Devuelve null si no hay, o { model, thinking, text, note, source: "directive" }.
 */
export function parseDirective(text, cfg) {
  const catalog = cfg.catalog || {};
  let out = text;
  let model = null;
  let thinking = null;
  let note = null;
  let found = false;

  const m = DIRECTIVE_RE.exec(out);
  if (m) {
    const family = m[1].toLowerCase();
    const version = normalizeVersion(m[2]);
    const level = normalizeLevel(m[3]);
    const r = resolveFromCatalog(family, version, catalog);
    found = true;
    if (r.model) {
      model = r.model;
      note = r.note;
    } else {
      note = r.note;
    }
    if (level) thinking = level;
    out = cleanAfterRemoval(out, m.index, m.index + m[0].length);
  }

  const l = LEVEL_ONLY_RE.exec(out);
  if (l) {
    const level = normalizeLevel(l[1]);
    if (level) {
      found = true;
      thinking = thinking ?? level;
      out = cleanAfterRemoval(out, l.index, l.index + l[0].length);
    }
  }

  if (!found) return null;
  return { model, thinking, text: out, note, source: "directive" };
}

export function parseLegacyPrefix(text, cfg) {
  const m = LEGACY_PREFIX_RE.exec(text);
  if (!m) return null;
  const r = resolveFromCatalog(m[1].toLowerCase(), null, cfg.catalog || {});
  if (!r.model) return null;
  return { model: r.model, thinking: null, text: text.slice(m[0].length), note: null, source: "prefix" };
}

export const DEFAULT_HEAVY_KEYWORDS = [
  "audit", "auditor", "analiz", "análisis", "analisis", "compar", "investig", "revis", "redact", "interpret",
  "resum", "sintetiz", "evalú", "evalu", "verific", "valid", "diagnos", "diseñ", "disen", "implement", "refactor",
  "depur", "debug", "estrateg", "propuesta", "informe", "reporte", "plan de", "documento", "pdf",
  "excel", "xlsx", "csv", "contrato", "carpeta", "teams", "outlook", "correo",
  "email", "todos los", "todas las", "exhaustiv", "detallad", "a fondo", "completo", "código", "codigo",
  "repo", "commit", "bug", "error", "falla", "migra", "despliega", "deploy", "configura",
];

export const DEFAULT_LIGHT_KEYWORDS = [
  "ping", "hola", "gracias", "ok", "qué hora", "que hora", "cuál era", "cual era", "cuál es", "cual es",
  "qué fue lo último", "que fue lo ultimo", "qué sigue", "que sigue", "qué pasó", "que paso", "estado", "status",
  "recuérdame", "recuerdame", "dime", "cuánto", "cuanto", "cuándo", "cuando", "dónde", "donde", "busca en la web",
  "noticias", "clima", "tiempo", "traduce", "define", "qué significa", "que significa", "lista", "muéstrame",
  "muestrame",
];

function countHits(lower, keywords) {
  let n = 0;
  for (const k of keywords) if (lower.includes(k)) n++;
  return n;
}

/**
 * Clasificación determinista. Devuelve { model, thinking, reason, source: "auto" }.
 */
export function classify(text, cfg, extra = {}) {
  const t = String(text || "");
  const lower = t.toLowerCase();
  const heavyKw = cfg.heavyKeywords || DEFAULT_HEAVY_KEYWORDS;
  const lightKw = cfg.lightKeywords || DEFAULT_LIGHT_KEYWORDS;
  const minChars = cfg.heavyMinChars ?? 350;
  const heavyHits = countHits(lower, heavyKw);
  const lightHits = countHits(lower, lightKw);
  const questions = (t.match(/\?/g) || []).length;
  const reasons = [];

  if (extra.hasAttachments) reasons.push("adjuntos");
  if (t.length > minChars) reasons.push(`texto largo (${t.length} chars)`);
  if (questions >= 2) reasons.push(`${questions} preguntas`);
  if (heavyHits >= 2) reasons.push(`${heavyHits} señales de análisis`);
  else if (heavyHits === 1 && lightHits === 0) reasons.push("1 señal de análisis");
  else if (heavyHits === 1 && lightHits > 0 && t.length > 160) reasons.push("análisis + consulta, texto medio");

  const heavy = reasons.length > 0;
  const pick = heavy ? cfg.heavy : cfg.light;
  return {
    model: pick.model,
    thinking: pick.thinking ?? null,
    reason: heavy ? reasons.join(", ") : lightHits > 0 ? "consulta simple" : "sin señales de análisis",
    heavy,
    source: "auto",
  };
}

/**
 * Punto de entrada. cfg = { catalog, heavy:{model,thinking}, light:{model,thinking}, heavyMinChars,
 * heavyKeywords, lightKeywords, requireExplicitModel, defaultThinking }.
 * inherited = { model, thinking } del CID original (continuación) o null.
 *
 * Reglas de Miguel (2026-11-30, CID-78435149):
 *  - Razonamiento por defecto = cfg.defaultThinking ("medium"); nunca high salvo nivel explícito.
 *  - requireExplicitModel (default true): si el mensaje no dice qué modelo usar y no hereda uno,
 *    devuelve { needsModel:true } en vez de clasificar por reglas, para que el dispatcher lo pida.
 */
export function selectModel(text, cfg, { inherited = null, hasAttachments = false } = {}) {
  const requireExplicit = cfg.requireExplicitModel !== false; // default: true
  const defaultThinking = cfg.defaultThinking || DEFAULT_THINKING;

  const legacy = parseLegacyPrefix(text, cfg);
  if (legacy) {
    const thinking =
      inherited && inherited.model === legacy.model && inherited.thinking ? inherited.thinking : defaultThinking;
    return { model: legacy.model, thinking, text: legacy.text, source: "prefix", note: null, reason: "prefijo" };
  }

  const directive = parseDirective(text, cfg);
  if (directive) {
    let model = directive.model;
    let thinking = directive.thinking; // nivel explícito si lo dio
    const note = directive.note;
    if (!model) {
      // Dio un nivel sin modelo, o una familia no disponible (p. ej. haiku).
      if (inherited?.model) {
        // Continuación: mantiene el modelo heredado y aplica el nivel nuevo si lo hay.
        model = inherited.model;
        thinking = thinking ?? inherited.thinking ?? defaultThinking;
      } else if (requireExplicit) {
        // Regla de Miguel: no hay modelo que usar, lo pido en vez de adivinar.
        return {
          needsModel: true,
          model: null,
          thinking: thinking ?? null,
          text: directive.text,
          source: "needs-model",
          note,
          reason: note ? "modelo no disponible" : "el mensaje no especifica el modelo",
        };
      } else {
        model = cfg.light.model;
        thinking = thinking ?? cfg.light.thinking ?? defaultThinking;
      }
    } else if (!thinking) {
      // Modelo pedido sin nivel -> medium (regla de Miguel), salvo herencia del mismo modelo.
      thinking =
        inherited && inherited.model === model && inherited.thinking ? inherited.thinking : defaultThinking;
    }
    if (model) return { model, thinking, text: directive.text, source: "directive", note, reason: "pedido en el mensaje" };
  }

  if (inherited?.model) {
    return {
      model: inherited.model,
      thinking: inherited.thinking ?? defaultThinking,
      text,
      source: "inherited",
      note: null,
      reason: "mismo modelo del CID original",
    };
  }

  if (requireExplicit) {
    // Regla de Miguel: no acepto prompts que no digan qué modelo usar; lo pido.
    return {
      needsModel: true,
      model: null,
      thinking: null,
      text,
      source: "needs-model",
      note: null,
      reason: "el mensaje no especifica el modelo",
    };
  }

  const auto = classify(text, cfg, { hasAttachments });
  return { model: auto.model, thinking: auto.thinking, text, source: "auto", note: null, reason: auto.reason };
}

export function shortModelName(model) {
  const id = String(model || "").split("/").pop() || String(model || "");
  const m = id.match(/claude-([a-z]+)-(\d+)(?:-(\d+))?/i);
  if (!m) return id;
  const family = m[1].charAt(0).toUpperCase() + m[1].slice(1);
  return m[3] ? `${family} ${m[2]}.${m[3]}` : `${family} ${m[2]}`;
}

/** Texto para el ACK: "Opus 4.8 (high, auto: 2 señales de análisis)" */
export function describeSelection(sel) {
  if (sel?.needsModel) return "sin modelo (hay que especificarlo)";
  const name = shortModelName(sel.model);
  const how =
    sel.source === "directive" ? "pedido" : sel.source === "prefix" ? "prefijo" : sel.source === "inherited" ? "heredado" : "auto";
  const parts = [];
  if (sel.thinking) parts.push(sel.thinking);
  parts.push(sel.source === "auto" ? `${how}: ${sel.reason}` : how);
  let s = `${name} (${parts.join(", ")})`;
  if (sel.note) s += ` — ${sel.note}`;
  return s;
}
