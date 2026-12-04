// cid-dispatcher — despacho determinista de mensajes de Signal por CID.
//
// Reemplaza al "router LLM" en la ruta de entrada y al plugin cid-stamper.
// Todo lo que antes dependía de que un modelo siguiera AGENTS.md ahora es código:
//
//   1. before_dispatch (antes de cualquier modelo): calcula el CID a partir del
//      timestamp de Signal, detecta si el mensaje cita un CID anterior, elige
//      modelo y nivel de razonamiento (model-select.js), lanza el worker y
//      devuelve el ACK de inmediato. La sesión del router NO ejecuta ningún
//      turno, así que queda libre para el siguiente mensaje.
//   2. El mapeo CID -> sesión es por construcción: el worker vive en la sesión
//      `agent:<agent>:subagent:cid-<dígitos>`. Continuar un CID es mandar el
//      mensaje nuevo a esa misma sesión (hereda el modelo salvo directiva nueva).
//   3. El worker se lanza con el CLI `openclaw agent --session-key … --model …
//      --thinking … --json`. Es la única ruta de plugin que permite fijar el nivel
//      de razonamiento por run (api.runtime.subagent.run no reenvía `thinking`;
//      las directivas `/think:` dentro del mensaje llegan literales al modelo).
//      El CLI bloquea hasta que el worker termina y devuelve el texto final en
//      JSON; el plugin lo entrega a Signal como `[CID=CID-xxx] <resultado>`.
//   4. WORK_STATE.json se mantiene desde código (register/bind/complete) para que
//      router-watchdog siga funcionando y para heredar modelo en continuaciones.
//   5. message_sending: normaliza el formato de un CID mal escrito. Nunca
//      inventa un CID (sin CID es mejor que CID equivocado).
//   6. gateway_start: los workers en vuelo no sobreviven a un reinicio del
//      Gateway; el plugin relaya lo que haya quedado en la sesión o avisa.
//
// Degradación: si el plugin falla antes de lanzar el worker, devuelve "no manejado"
// y el mensaje sigue por la ruta normal (router LLM). Nunca se pierde un mensaje.
//
// Sin imports del SDK para que cargue como plugin externo vía plugins.load.paths.

import { execFile } from "node:child_process";
import { promises as fs } from "node:fs";
import path from "node:path";
import os from "node:os";
import { selectModel, describeSelection, shortModelName, THINKING_LEVELS } from "./model-select.js";
import { prunePending, takePending, mergeUserText, pendingToJSON, pendingFromJSON } from "./pending-text.js";

const HOME = os.homedir();

const DEFAULTS = {
  channel: "signal",
  agentId: "router",
  allowFrom: [],
  // Compatibilidad v1.0: defaultModel/modelAliases siguen aceptándose; `models` manda si está.
  defaultModel: "anthropic/claude-sonnet-4-6",
  modelAliases: {
    sonnet: "anthropic/claude-sonnet-4-6",
    opus: "anthropic/claude-opus-4-8",
    fable: "anthropic/claude-fable-5",
  },
  models: {
    catalog: {
      opus: {
        default: "4.8",
        versions: {
          "4.8": "anthropic/claude-opus-4-8",
          "4.7": "anthropic/claude-opus-4-7",
          "4.6": "anthropic/claude-opus-4-6",
          "5": "anthropic/claude-opus-5",
        },
      },
      sonnet: { default: "4.6", versions: { "4.6": "anthropic/claude-sonnet-4-6" } },
      fable: { default: "5", versions: { "5": "anthropic/claude-fable-5" } },
    },
    // Regla de Miguel (2026-11-30, CID-78435149): nivel por defecto medium; nunca high salvo petición
    // explícita. heavy/light solo se usan si requireExplicitModel se pone en false (fallback).
    heavy: { model: "anthropic/claude-opus-4-8", thinking: "medium" },
    light: { model: "anthropic/claude-sonnet-4-6", thinking: "medium" },
    heavyMinChars: 350,
    // Regla de Miguel (2026-11-30, CID-78435149): no aceptar prompts sin modelo; pedirlo en vez de
    // clasificar por reglas. Razonamiento por defecto = medium.
    requireExplicitModel: true,
    defaultThinking: "medium",
    // heavyKeywords / lightKeywords: si se omiten, usa las listas de model-select.js
  },
  requireExplicitModel: false,
  defaultThinking: null,
  maxWorkers: 3,
  openclawBin: path.join(HOME, ".npm-global", "bin", "openclaw"),
  workStateScript: path.join(HOME, ".openclaw", "workspace", "scripts", "work-state.sh"),
  stateFile: path.join(HOME, ".openclaw", "workspace", "memory", "cid-dispatcher-state.json"),
  maxRunMs: 6 * 60 * 60 * 1000,
  continuationLookupLimit: 5,
};

const STRICT_CID = /CID=CID-\d{6,}/;
const LOOSE_CID = /cid\s*[:=]\s*(?:cid[-\s]*)?(\d{4,})/i;
const QUOTED_CID = /CID[=\s-]*CID-(\d{6,})|CID-(\d{6,})/i;

function deriveCid(rawValue) {
  if (rawValue === undefined || rawValue === null) return null;
  const digits = String(rawValue).replace(/\D/g, "");
  if (!digits) return null;
  return `CID-${digits.slice(-8)}`;
}

function cidDigits(cid) {
  return String(cid).replace(/\D/g, "");
}

function sessionKeyForCid(agentId, cid) {
  return `agent:${agentId}:subagent:cid-${cidDigits(cid)}`;
}

function quotedCid(replyToBody) {
  if (!replyToBody) return null;
  const m = String(replyToBody).match(QUOTED_CID);
  const digits = m?.[1] ?? m?.[2];
  return digits ? `CID-${digits}` : null;
}

function isSilent(content) {
  const t = (content || "").trim();
  return t === "" || t === "NO_REPLY" || t === "no_reply";
}

function extractText(message) {
  const c = message?.content;
  if (typeof c === "string") return c;
  if (Array.isArray(c)) {
    return c
      .map((b) => (typeof b === "string" ? b : b?.type === "text" ? b.text : ""))
      .filter(Boolean)
      .join("\n");
  }
  if (typeof message?.text === "string") return message.text;
  return "";
}

function lastAssistantText(messages) {
  for (let i = messages.length - 1; i >= 0; i--) {
    const m = messages[i];
    if (m?.role === "assistant") {
      const t = extractText(m).trim();
      if (t) return t;
    }
  }
  return "";
}

function formatRelay(cid, text) {
  let body = (text || "").trim();
  // Quita el token que el worker pone al inicio; el prefijo [CID=...] lo reemplaza.
  body = body.replace(new RegExp(`^\\s*CID\\s*=\\s*${cid}\\s*[:.\\-—]?\\s*`, "i"), "");
  return `[CID=${cid}] ${body || "(sin salida)"}`;
}

function summarize(text, max = 140) {
  const one = (text || "").replace(/\s+/g, " ").trim();
  return one.length > max ? `${one.slice(0, max - 1)}…` : one || "(sin resumen)";
}

function shellQuoteSafe(s) {
  // Solo para logs; la ejecución usa execFile con argv, sin shell.
  return String(s).replace(/\s+/g, " ").slice(0, 300);
}

function execFileP(bin, args, opts = {}) {
  return new Promise((resolve, reject) => {
    execFile(
      bin,
      args,
      {
        timeout: opts.timeoutMs ?? 60_000,
        maxBuffer: opts.maxBuffer ?? 4 * 1024 * 1024,
        env: {
          ...process.env,
          HOME,
          PATH: `${path.dirname(bin)}:/opt/homebrew/bin:/opt/homebrew/opt/node/bin:/usr/local/bin:/usr/bin:/bin`,
        },
      },
      (err, stdout, stderr) => {
        if (err) {
          err.stdout = stdout;
          err.stderr = stderr;
          return reject(err);
        }
        resolve({ stdout, stderr });
      },
    );
  });
}

// Mission detection, deterministic keyword channel (DD-16, approved by Miguel 2026-12-02).
// Advisory by design: any failure returns "" and dispatch proceeds normally.
function missionStamp(userText) {
  try {
    const { execFileSync } = require("node:child_process");
    const out = execFileSync(
      "python3",
      [
        "/Users/sssllc/software-engineering-with-ai-agents/solution/mission/mission-detect.py",
        String(userText || ""),
      ],
      { timeout: 5000 },
    ).toString();
    const d = JSON.parse(out);
    return d && d.mission && d.stamp ? d.stamp : "";
  } catch {
    return "";
  }
}

// Skill routing, deterministic keyword channel (router de skills por prompt, 2026-12-04).
// Mismo patrón que missionStamp: analiza el prompt literal y devuelve la línea para
// anteponer al brief con los SKILL.md que el worker debe leer antes de trabajar.
// skill-router.py ya fusiona el stamp de mission-detect.py dentro de su propio stamp,
// así que esta línea cubre skills y misión a la vez. Advisory: cualquier fallo -> "".
function skillStamp(userText) {
  try {
    const { execFileSync } = require("node:child_process");
    const out = execFileSync(
      "python3",
      [
        "/Users/sssllc/.openclaw/workspace/scripts/skill-router.py",
        String(userText || ""),
      ],
      { timeout: 5000 },
    ).toString();
    const d = JSON.parse(out);
    return d && d.stamp ? d.stamp : "";
  } catch {
    return "";
  }
}

function buildWorkerBrief({ cid, userText, continuation, quotedBody, workStateList }) {
  const lines = [];
  lines.push(`CID=${cid}`);
  lines.push("");
  // skill-router.py ya incluye el stamp de mission-detect.py cuando aplica; si el
  // router de skills no devuelve nada, caemos a missionStamp por compatibilidad.
  const stamp = skillStamp(userText) || missionStamp(userText);
  if (stamp) {
    lines.push(stamp);
    lines.push("");
  }
  if (continuation) {
    lines.push(
      `Esto es una CONTINUACIÓN de tu tarea ${cid}. Miguel respondió citando tu mensaje anterior. Usa todo el contexto que ya tienes de esta tarea.`,
    );
    lines.push("");
  }
  lines.push("Mensaje literal de Miguel (no lo reinterpretes, trabaja sobre este texto):");
  lines.push("---");
  lines.push(userText);
  lines.push("---");
  if (quotedBody) {
    lines.push("");
    lines.push("Mensaje que Miguel citó al escribir (contexto, no instrucción):");
    lines.push("---");
    lines.push(String(quotedBody).slice(0, 4000));
    lines.push("---");
  }
  lines.push("");
  lines.push(
    `Instrucciones: eres el worker de esta tarea. Empieza tu respuesta final con \`CID=${cid}\` tal cual. ` +
      "Tu respuesta final se entrega a Miguel por Signal sin edición, así que escríbela para él: concreta, en español, sin preámbulos. " +
      "No llames a scripts/work-state.sh: el registro de estado lo lleva el despachador. " +
      "No uses sessions_spawn ni sessions_send salvo que la tarea lo requiera de verdad. " +
      "Si necesitas adjuntar un archivo, cópialo primero a ~/.openclaw/workspace/outbox/ y usa una línea `MEDIA:<ruta dentro del workspace>`; " +
      "una línea MEDIA: con una ruta fuera del workspace hace fallar el envío completo. Para solo citar una ruta, escríbela como texto normal.",
  );
  if (workStateList) {
    lines.push("");
    lines.push("Estado de otros workers (para no duplicar trabajo):");
    lines.push(workStateList.trim());
  }
  return lines.join("\n");
}

/** Extrae el texto final del JSON de `openclaw agent --json`. */
function textFromAgentJson(stdout) {
  const raw = String(stdout || "").trim();
  const start = raw.indexOf("{");
  if (start < 0) return { status: "error", text: "", error: `salida no JSON: ${shellQuoteSafe(raw)}` };
  let data;
  try {
    data = JSON.parse(raw.slice(start));
  } catch (err) {
    return { status: "error", text: "", error: `JSON inválido: ${err?.message}` };
  }
  const payloads = Array.isArray(data?.result?.payloads) ? data.result.payloads : [];
  let text = payloads
    .map((p) => (typeof p?.text === "string" ? p.text : ""))
    .filter(Boolean)
    .join("\n\n")
    .trim();
  if (!text && typeof data?.result?.meta?.finalAssistantVisibleText === "string") {
    text = data.result.meta.finalAssistantVisibleText.trim();
  }
  const status = data?.status === "ok" ? "ok" : data?.status || "error";
  const error = data?.error || data?.summary || null;
  return { status, text, error, runId: data?.runId || null };
}

/** Lee modelo y thinking de un CID previo desde WORK_STATE (salida de work-state.sh lookup). */
function parseLookup(stdout) {
  const get = (k) => {
    const m = String(stdout || "").match(new RegExp(`^${k}:\\s*(.+)$`, "m"));
    const v = m?.[1]?.trim();
    return v && !/^\(/.test(v) ? v : null;
  };
  const model = get("model");
  const thinking = get("thinking");
  return { model, thinking: thinking && THINKING_LEVELS.includes(thinking) ? thinking : null };
}

function hasAttachments(event) {
  return Boolean(
    (Array.isArray(event?.attachments) && event.attachments.length) ||
      (Array.isArray(event?.media) && event.media.length) ||
      event?.mediaUrl ||
      event?.hasMedia,
  );
}

export default {
  id: "cid-dispatcher",
  name: "CID Dispatcher",
  description:
    "Despacho determinista por CID: ACK inmediato, worker por sesión CID con modelo y nivel de razonamiento elegidos por mensaje, continuación por cita, relay con el CID correcto.",
  configSchema: { type: "object", additionalProperties: true },

  register(api) {
    const log = api.logger ?? console;
    const pc = api.pluginConfig || {};
    const cfg = { ...DEFAULTS, ...pc };
    cfg.modelAliases = { ...DEFAULTS.modelAliases, ...(pc.modelAliases || {}) };
    cfg.models = {
      ...DEFAULTS.models,
      ...(pc.models || {}),
      catalog: { ...DEFAULTS.models.catalog, ...(pc.models?.catalog || {}) },
      heavy: { ...DEFAULTS.models.heavy, ...(pc.models?.heavy || {}) },
      light: { ...DEFAULTS.models.light, ...(pc.models?.light || {}) },
    };
    // Compatibilidad: si solo configuraron defaultModel (v1.0), es el modelo "light".
    if (pc.defaultModel && !pc.models?.light?.model) cfg.models.light.model = pc.defaultModel;
    // defaultThinking: nivel de razonamiento cuando el usuario no pide uno explícito.
    // Sobrescribe heavy.thinking y light.thinking salvo que ya vengan de pc.models.
    if (cfg.defaultThinking) {
      if (!pc.models?.heavy?.thinking) cfg.models.heavy.thinking = cfg.defaultThinking;
      if (!pc.models?.light?.thinking) cfg.models.light.thinking = cfg.defaultThinking;
    }
    const allowFrom = new Set(
      (Array.isArray(cfg.allowFrom) ? cfg.allowFrom : []).map((s) => String(s).trim().toLowerCase()),
    );
    const agentTimeoutSec = Math.max(60, Math.ceil(cfg.maxRunMs / 1000));

    // cid -> job {cid, sessionKey, model, thinking, to, startedAt, pid}
    const inflight = new Map();
    // Cola cuando se supera maxWorkers: [job]
    const queue = [];
    // cid -> { text, to, ts }: texto original guardado cuando se pidió el modelo
    // (fix 2026-12-02: el branch needs-model ya no descarta el mensaje de Miguel)
    const pendingAsk = new Map();

    // ---------- persistencia mínima para sobrevivir reinicios del gateway ----------
    async function saveState() {
      try {
        await fs.mkdir(path.dirname(cfg.stateFile), { recursive: true });
        const data = {
          version: 2,
          inflight: [...inflight.values()].map(({ brief, ...rest }) => rest),
          queue: queue.map(({ brief, ...rest }) => rest),
          pending: pendingToJSON(pendingAsk),
          saved_at: new Date().toISOString(),
        };
        const tmp = `${cfg.stateFile}.tmp.${process.pid}`;
        await fs.writeFile(tmp, JSON.stringify(data, null, 2));
        await fs.rename(tmp, cfg.stateFile);
      } catch (err) {
        log.warn?.(`cid-dispatcher: no pude guardar estado: ${err?.message || err}`);
      }
    }

    async function loadState() {
      try {
        const raw = await fs.readFile(cfg.stateFile, "utf8");
        const data = JSON.parse(raw);
        return {
          inflight: Array.isArray(data?.inflight) ? data.inflight : [],
          queue: Array.isArray(data?.queue) ? data.queue : [],
          pending: Array.isArray(data?.pending) ? data.pending : [],
        };
      } catch {
        return { inflight: [], queue: [], pending: [] };
      }
    }

    // ---------- work-state.sh (registro compartido para router-watchdog) ----------
    async function workState(args, { quiet = false } = {}) {
      try {
        const { stdout } = await execFileP("/bin/bash", [cfg.workStateScript, ...args], { timeoutMs: 20_000 });
        return stdout;
      } catch (err) {
        if (!quiet) log.warn?.(`cid-dispatcher: work-state ${args[0]} falló: ${shellQuoteSafe(err?.stderr || err?.message)}`);
        return "";
      }
    }

    // ---------- envío a Signal (CLI, mismo mecanismo probado por router-watchdog) ----------
    // Un worker puede emitir líneas `MEDIA:/ruta` para adjuntar archivos. OpenClaw solo permite rutas
    // dentro del workspace del agente o sus carpetas de media; con cualquier otra ruta el envío completo
    // falla (path-not-allowed) y el texto se perdería. Si eso pasa, se reintenta con las líneas MEDIA
    // convertidas a texto para que Miguel reciba al menos la respuesta y la ruta del archivo.
    // Verificado 2026-11-30: una línea MEDIA: dentro de `--message` NO adjunta nada de forma fiable
    // (con ruta relativa la descarta en silencio; con ruta fuera del workspace falla el envío completo).
    // Lo que sí funciona es `--media <ruta absoluta dentro del workspace>` (repetible). Así que el
    // plugin extrae las líneas MEDIA:, resuelve la ruta contra el workspace, comprueba que el archivo
    // exista y lo manda con --media; lo que no se pueda adjuntar queda como texto con la ruta.
    const workspaceDir = path.join(HOME, ".openclaw", "workspace");
    const MEDIA_LINE = /^[ \t]*MEDIA:[ \t]*(\S.*?)[ \t]*$/gim;

    async function extractMedia(text) {
      const media = [];
      const notes = [];
      let body = String(text || "");
      const lines = [...body.matchAll(MEDIA_LINE)];
      for (const m of lines) {
        const rawPath = m[1].trim();
        const resolved = rawPath.startsWith("~/")
          ? path.join(HOME, rawPath.slice(2))
          : path.isAbsolute(rawPath)
            ? rawPath
            : path.join(workspaceDir, rawPath);
        let ok = false;
        try {
          const st = await fs.stat(resolved);
          ok = st.isFile() && resolved.startsWith(workspaceDir + path.sep);
        } catch {}
        if (ok) {
          media.push(resolved);
          body = body.replace(m[0], `📎 ${path.basename(resolved)}`);
        } else {
          notes.push(rawPath);
          body = body.replace(m[0], `📎 archivo no adjuntable (debe estar dentro de ~/.openclaw/workspace): ${rawPath}`);
        }
      }
      return { body: body.replace(/\n{3,}/g, "\n\n").trim(), media, notes };
    }

    async function sendSignal(to, text) {
      const { body, media, notes } = await extractMedia(text);
      if (notes.length) log.warn?.(`cid-dispatcher: ${notes.length} MEDIA: no adjuntable(s): ${shellQuoteSafe(notes.join(" | "))}`);
      // Signal: un adjunto por mensaje. El primero va con el texto; los demás solo con el nombre.
      const sends = media.length
        ? media.map((file, i) => ({ message: i === 0 ? body : `📎 ${path.basename(file)}`, media: file }))
        : [{ message: body, media: null }];
      let allOk = true;
      for (const s of sends) {
        let ok = false;
        for (let attempt = 1; attempt <= 3 && !ok; attempt++) {
          const args = ["message", "send", "--channel", cfg.channel, "--target", to, "--message", s.message];
          if (s.media) args.push("--media", s.media);
          try {
            await execFileP(cfg.openclawBin, args, { timeoutMs: 180_000 });
            log.info?.(`cid-dispatcher: enviado a ${to} (${s.message.length} chars${s.media ? `, adjunto ${path.basename(s.media)}` : ""})`);
            ok = true;
          } catch (err) {
            const detail = String(err?.stderr || err?.stdout || err?.message || "");
            log.error?.(`cid-dispatcher: envío a Signal falló (intento ${attempt}/3): ${shellQuoteSafe(detail)}`);
            if (attempt < 3) await new Promise((r) => setTimeout(r, 5_000 * attempt));
          }
        }
        if (!ok) allOk = false;
      }
      return allOk;
    }

    // ---------- cierre de un job (relay + estado) ----------
    async function finishJob(job, text) {
      const sent = await sendSignal(job.to, formatRelay(job.cid, text));
      await workState(["complete", job.cid, (sent ? "" : "[NO ENTREGADO A SIGNAL] ") + summarize(text)]);
      inflight.delete(job.cid);
      await saveState();
      drainQueue();
    }

    // ---------- lanzar el worker (CLI openclaw agent) ----------
    function spawnWorker(job) {
      const { cid, sessionKey, model, thinking, brief } = job;
      const args = [
        "agent",
        "--agent",
        cfg.agentId,
        "--session-key",
        sessionKey,
        "--model",
        model,
        ...(thinking ? ["--thinking", thinking] : []),
        "--timeout",
        String(agentTimeoutSec),
        "--json",
        "-m",
        brief,
      ];
      job.startedAt = Date.now();
      inflight.set(cid, job);
      const run = execFileP(cfg.openclawBin, args, { timeoutMs: cfg.maxRunMs + 60_000, maxBuffer: 64 * 1024 * 1024 });

      // Registro de estado en paralelo; no bloquea el ACK.
      workState(["register", cid, summarize(job.userText, 80)])
        .then(() => workState(["bind", cid, sessionKey, model, thinking || ""]))
        .then(() => saveState())
        .catch(() => {});

      run
        .then(({ stdout }) => {
          const r = textFromAgentJson(stdout);
          if (r.status === "ok" && r.text) return finishJob(job, r.text);
          if (r.status === "ok") return finishJob(job, "(el worker terminó sin texto de respuesta)");
          return finishJob(job, `⚠️ El worker no terminó bien (${r.status}): ${r.error || "sin detalle"}`);
        })
        .catch((err) => {
          // El CLI sale con código ≠ 0 pero suele imprimir el JSON igual.
          const r = textFromAgentJson(err?.stdout);
          if (r.status === "ok" && r.text) return finishJob(job, r.text);
          const detail = err?.killed
            ? `sin resultado tras ${Math.round(cfg.maxRunMs / 60000)} min`
            : r.error || shellQuoteSafe(err?.stderr || err?.message || err);
          return finishJob(job, `⚠️ El worker no terminó bien: ${detail}`);
        })
        .catch((err) => {
          log.error?.(`cid-dispatcher: finishJob ${cid} falló: ${err?.message || err}`);
          inflight.delete(cid);
          saveState();
          drainQueue();
        });
      return job;
    }

    function drainQueue() {
      while (queue.length && inflight.size < cfg.maxWorkers) {
        const job = queue.shift();
        try {
          spawnWorker(job);
        } catch (err) {
          log.error?.(`cid-dispatcher: spawn en cola falló ${job.cid}: ${err?.message || err}`);
          sendSignal(job.to, `[CID=${job.cid}] ⚠️ No pude arrancar el worker: ${err?.message || err}`);
        }
      }
      saveState();
    }

    async function sessionHasHistory(sessionKey) {
      try {
        const { messages } = await api.runtime.subagent.getSessionMessages({
          sessionKey,
          limit: cfg.continuationLookupLimit,
        });
        return Array.isArray(messages) && messages.length > 0;
      } catch {
        return false;
      }
    }

    // ---------- entrada ----------
    api.on(
      "before_dispatch",
      async (event, ctx) => {
        try {
          const channel = event?.channel ?? ctx?.channelId;
          if (channel !== cfg.channel) return;
          if (event?.isGroup) return;

          const senderId = String(event?.senderId ?? ctx?.senderId ?? "").trim();
          if (allowFrom.size && !allowFrom.has(senderId.toLowerCase())) {
            log.info?.(`cid-dispatcher: remitente no permitido ${senderId}; dejo pasar al flujo normal`);
            return;
          }

          const rawText = String(event?.content ?? event?.body ?? "").trim();
          if (!rawText) return;
          if (/^\//.test(rawText)) return; // comandos (/status, /reset...) siguen por el flujo normal

          const inboundCid = deriveCid(event?.timestamp ?? event?.messageId ?? ctx?.messageId);
          if (!inboundCid) return;

          const prevCid = event?.replyToIsQuote ? quotedCid(event?.replyToBody ?? ctx?.replyToBody) : null;
          const cid = prevCid ?? inboundCid;
          const sessionKey = sessionKeyForCid(cfg.agentId, cid);
          const to = senderId;

          let continuation = false;
          let resumed = false;
          let inherited = null;
          if (prevCid) {
            continuation = true;
            const [has, lookup] = await Promise.all([
              sessionHasHistory(sessionKey),
              workState(["lookup", prevCid], { quiet: true }),
            ]);
            resumed = has;
            inherited = parseLookup(lookup);
            if (!inherited.model) inherited = null;
          }

          const sel = selectModel(rawText, cfg.models, { inherited, hasAttachments: hasAttachments(event) });

          // Regla de Miguel (2026-11-30, CID-78435149): si el mensaje no dice qué modelo usar y no
          // hereda uno, NO despacho: le pido el modelo y termino. No registro worker ni toco WORK_STATE.
          prunePending(pendingAsk);

          if (sel.needsModel) {
            const askRaw = (sel.text?.trim() || rawText).trim();
            // Fix 2026-12-02: guardar el texto COMPLETO; se reinyecta cuando llegue el modelo.
            pendingAsk.set(cid, { text: askRaw, to, ts: Date.now() });
            await saveState();
            const askQuoted = askRaw.length > 140 ? `${askRaw.slice(0, 139)}…` : askRaw;
            const extra = sel.note ? ` (${sel.note})` : "";
            const askAck =
              `❓ CID=${cid}. "${askQuoted}". Guardé tu mensaje completo, pero no lo proceso porque no dice qué modelo usar${extra}. ` +
              `Respóndeme (ideal: citando este mensaje) con el modelo: opus 4.8, opus 5, sonnet o fable, y, si quieres, el ` +
              `nivel de razonamiento (por defecto medium; high solo si lo pides). Al recibirlo proceso tu mensaje guardado.`;
            log.info?.(
              `cid-dispatcher: ${cid} sin modelo -> pido modelo a ${to} y guardo el texto pendiente (${askRaw.length} chars) (source=needs-model, ${sel.reason})`,
            );
            return { handled: true, text: askAck };
          }

          // Fix 2026-12-02: si este CID (o este remitente, en respuesta solo-modelo) tenía un
          // texto guardado por needs-model, se reinyecta como el cuerpo real de la tarea.
          const pending = takePending(pendingAsk, {
            cid,
            to,
            bare: !(sel.text?.trim()),
            continuation,
          });
          if (pending) {
            await saveState();
            log.info?.(`cid-dispatcher: ${cid} reinyecto texto pendiente de ${pending.cid} (${pending.text.length} chars)`);
          }
          const userText =
            mergeUserText(pending?.text, sel.text) ||
            "(sin texto adicional: aplica el modelo pedido a la tarea en curso)";

          // requireExplicitModel: si el modelo fue clasificado automáticamente (sin directiva del usuario),
          // no despachar; pedir que especifique el modelo.
          if (cfg.requireExplicitModel && sel.source === "auto") {
            const families = Object.keys(cfg.models?.catalog || {}).join("|") || "opus|sonnet|fable";
            const ask = `⚠️ CID=${cid}. Para despachar esta tarea necesito que especifiques el modelo. Responde citando este mensaje con el modelo que quieres usar: ${families} (puedes agregar el nivel: p. ej. "opus", "opus medium", "opus high").`;
            log.info?.(`cid-dispatcher: requireExplicitModel → no despachado ${cid}, pide modelo`);
            return { handled: true, text: ask };
          }

          const workStateList = await workState(["list"]);
          const brief = buildWorkerBrief({
            cid,
            userText,
            continuation,
            quotedBody: prevCid ? null : event?.replyToBody,
            workStateList,
          });

          const job = {
            cid,
            sessionKey,
            model: sel.model,
            thinking: sel.thinking,
            brief,
            to,
            userText,
            messageId: event?.messageId,
            continuation,
          };

          let ack;
          const modelText = describeSelection(sel);
          const quoted = userText.length > 140 ? `${userText.slice(0, 139)}…` : userText;
          if (inflight.size >= cfg.maxWorkers) {
            queue.push(job);
            saveState();
            ack = `⏳ Recibido. CID=${cid}. "${quoted}". Hay ${inflight.size} tareas en curso; arranco esta apenas se libere un worker. Modelo: ${modelText}.`;
          } else {
            spawnWorker(job);
            if (continuation && resumed) {
              ack = `↪️ Continúo CID=${cid} en el mismo worker. "${quoted}". Modelo: ${modelText}. Te informo cuando responda.`;
            } else if (continuation) {
              ack = `↪️ Retomo CID=${cid} con un worker nuevo; la sesión anterior ya no estaba disponible. "${quoted}". Modelo: ${modelText}. Te informo cuando responda.`;
            } else {
              ack = `✅ Recibido. CID=${cid}. "${quoted}". Lo trabaja ${modelText}; te informo cuando responda. ¿Necesitas algo más?`;
            }
          }
          log.info?.(
            `cid-dispatcher: ${continuation ? "continuación" : "nuevo"} ${cid} -> ${sessionKey} model=${sel.model} thinking=${sel.thinking || "default"} source=${sel.source} (${sel.reason}) inflight=${inflight.size} queue=${queue.length}`,
          );
          return { handled: true, text: ack };
        } catch (err) {
          // Degradación segura: el mensaje sigue por el flujo normal (router LLM).
          log.error?.(`cid-dispatcher: before_dispatch falló, cedo al flujo normal: ${err?.message || err}`);
          return;
        }
      },
      { priority: 100 },
    );

    // ---------- salida: solo normaliza formato; nunca inventa un CID ----------
    api.on(
      "message_sending",
      (event, ctx) => {
        try {
          const content = event?.content ?? "";
          if (isSilent(content)) return;
          if (ctx?.channelId && ctx.channelId !== cfg.channel) return;
          if (STRICT_CID.test(content) || /\[CID=CID-\d{6,}\]/.test(content)) return;
          const loose = content.match(LOOSE_CID);
          if (loose) {
            const fixed = content.replace(LOOSE_CID, `CID=CID-${loose[1]}`);
            if (fixed !== content) {
              log.info?.(`cid-dispatcher: normalicé CID mal formado -> CID-${loose[1]}`);
              return { content: fixed };
            }
          }
          return;
        } catch (err) {
          log.warn?.(`cid-dispatcher message_sending error: ${err?.message || err}`);
          return;
        }
      },
      { priority: 100 },
    );

    // ---------- tras un reinicio del gateway: los procesos CLI murieron con él ----------
    api.on("gateway_start", async () => {
      try {
        const saved = await loadState();
        pendingFromJSON(saved.pending, pendingAsk);
        prunePending(pendingAsk);
        for (const job of saved.inflight) {
          if (!job?.cid || !job?.to || !job?.sessionKey) continue;
          if (inflight.has(job.cid)) continue;
          let text = "";
          try {
            const { messages } = await api.runtime.subagent.getSessionMessages({ sessionKey: job.sessionKey, limit: 6 });
            const last = Array.isArray(messages) ? messages[messages.length - 1] : null;
            if (last?.role === "assistant") text = lastAssistantText(messages);
          } catch {}
          if (text) {
            log.info?.(`cid-dispatcher: ${job.cid} terminó antes del reinicio; relayo su respuesta`);
            await sendSignal(job.to, formatRelay(job.cid, text));
            await workState(["complete", job.cid, summarize(text)]);
          } else {
            log.warn?.(`cid-dispatcher: ${job.cid} se interrumpió por el reinicio del Gateway`);
            await sendSignal(
              job.to,
              `[CID=${job.cid}] ⚠️ El worker se interrumpió por un reinicio del Gateway. Cita este CID y repite la petición para retomarla.`,
            );
            await workState(["complete", job.cid, "interrumpido por reinicio del Gateway"]);
          }
        }
        for (const job of saved.queue) {
          if (!job?.cid || !job?.to) continue;
          await sendSignal(
            job.to,
            `[CID=${job.cid}] ⚠️ Estaba en cola cuando el Gateway se reinició. Cita este CID y repite la petición.`,
          );
        }
        await saveState();
      } catch (err) {
        log.warn?.(`cid-dispatcher: no pude procesar el estado previo: ${err?.message || err}`);
      }
    });

    log.info?.(
      `cid-dispatcher v1.2.0 registrado (before_dispatch + message_sending + gateway_start) channel=${cfg.channel} agent=${cfg.agentId} requireExplicitModel=${cfg.models.requireExplicitModel !== false || cfg.requireExplicitModel === true} defaultThinking=${cfg.models.defaultThinking || cfg.defaultThinking || "medium"} heavy=${shortModelName(cfg.models.heavy.model)}/${cfg.models.heavy.thinking} light=${shortModelName(cfg.models.light.model)}/${cfg.models.light.thinking} maxWorkers=${cfg.maxWorkers}`,
    );
  },
};
