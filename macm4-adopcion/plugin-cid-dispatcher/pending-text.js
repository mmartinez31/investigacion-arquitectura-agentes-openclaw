// Fix 2026-12-02 (feedback de Miguel): cuando requireExplicitModel hace que el dispatcher
// pida el modelo, el texto original del mensaje NO se puede perder. Antes de este fix, el
// branch needs-model descartaba el texto: al responder Miguel solo con el modelo, el worker
// arrancaba con el placeholder "(sin texto adicional...)" sobre una sesión vacía y terminaba
// sin respuesta. Este módulo guarda el texto pendiente por CID y lo reinyecta cuando llega
// la respuesta con el modelo.

const DEFAULT_TTL_MS = 6 * 60 * 60 * 1000; // 6 h: después de eso el pendiente caduca

/** Borra pendientes vencidos. Muta el map; devuelve cuántos borró. */
function prunePending(map, now = Date.now(), ttlMs = DEFAULT_TTL_MS) {
  let removed = 0;
  for (const [cid, v] of map) {
    if (!v || typeof v.ts !== "number" || now - v.ts > ttlMs) {
      map.delete(cid);
      removed++;
    }
  }
  return removed;
}

/**
 * Busca y consume el texto pendiente que corresponde a este mensaje.
 * Orden de resolución:
 *   1. Match exacto por CID (Miguel citó el mensaje "❓ CID=...": prevCid ya re-mapeó el cid).
 *   2. Sin cita: el mensaje trae SOLO el modelo (bare) y existe exactamente UN pendiente de
 *      ese remitente; se asume que responde a ese. Con 0 o >1 pendientes no se adivina.
 * Devuelve { cid, text, to, ts } o null. Consume (borra) la entrada que devuelve.
 */
function takePending(map, { cid, to, bare, continuation }) {
  const direct = map.get(cid);
  if (direct) {
    map.delete(cid);
    return { cid, ...direct };
  }
  if (bare && !continuation) {
    const mine = [...map.entries()].filter(([, v]) => v && v.to === to);
    if (mine.length === 1) {
      const [pcid, v] = mine[0];
      map.delete(pcid);
      return { cid: pcid, ...v };
    }
  }
  return null;
}

/** Combina el texto pendiente con el texto nuevo (si Miguel agregó algo junto al modelo). */
function mergeUserText(pendingText, newText) {
  const p = (pendingText || "").trim();
  const n = (newText || "").trim();
  if (p && n) return `${p}\n\n[Texto adicional enviado junto con el modelo]: ${n}`;
  return p || n || "";
}

/** Serializa el map para saveState. */
function pendingToJSON(map) {
  return [...map.entries()].map(([cid, v]) => ({ cid, ...v }));
}

/** Restaura el map desde loadState. */
function pendingFromJSON(arr, map) {
  if (!Array.isArray(arr)) return map;
  for (const e of arr) {
    if (e && typeof e.cid === "string" && typeof e.text === "string") {
      map.set(e.cid, { text: e.text, to: e.to, ts: typeof e.ts === "number" ? e.ts : Date.now() });
    }
  }
  return map;
}

export { DEFAULT_TTL_MS, prunePending, takePending, mergeUserText, pendingToJSON, pendingFromJSON };
