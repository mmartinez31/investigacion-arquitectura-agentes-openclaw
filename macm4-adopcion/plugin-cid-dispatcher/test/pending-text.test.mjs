// Tests del fix 2026-12-02: el texto original no se pierde cuando el dispatcher pide el modelo.
import test from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_TTL_MS,
  prunePending,
  takePending,
  mergeUserText,
  pendingToJSON,
  pendingFromJSON,
} from "../pending-text.js";

const MIGUEL = "+1XXXXXXXXXX";

function mapWith(entries) {
  return new Map(Object.entries(entries));
}

test("escenario del incidente CID-23370884: cita del ask recupera el texto completo", () => {
  const m = mapWith({ "CID-23370884": { text: "Revisa el contrato de X y dime la cláusula Y", to: MIGUEL, ts: Date.now() } });
  // Miguel cita el "❓ CID=..." → prevCid re-mapea cid al original, llega solo el modelo
  const p = takePending(m, { cid: "CID-23370884", to: MIGUEL, bare: true, continuation: true });
  assert.equal(p.text, "Revisa el contrato de X y dime la cláusula Y");
  assert.equal(m.size, 0, "la entrada se consume");
  const userText = mergeUserText(p.text, "");
  assert.equal(userText, "Revisa el contrato de X y dime la cláusula Y");
});

test("respuesta sin cita, solo-modelo, con UN pendiente del remitente: lo recupera", () => {
  const m = mapWith({ "CID-11111111": { text: "tarea original", to: MIGUEL, ts: Date.now() } });
  const p = takePending(m, { cid: "CID-22222222", to: MIGUEL, bare: true, continuation: false });
  assert.equal(p.cid, "CID-11111111");
  assert.equal(p.text, "tarea original");
});

test("sin cita y DOS pendientes del remitente: no adivina", () => {
  const m = mapWith({
    "CID-1": { text: "a", to: MIGUEL, ts: Date.now() },
    "CID-2": { text: "b", to: MIGUEL, ts: Date.now() },
  });
  const p = takePending(m, { cid: "CID-3", to: MIGUEL, bare: true, continuation: false });
  assert.equal(p, null);
  assert.equal(m.size, 2);
});

test("mensaje nuevo con texto propio (no bare) y sin match por CID: no roba el pendiente", () => {
  const m = mapWith({ "CID-1": { text: "a", to: MIGUEL, ts: Date.now() } });
  const p = takePending(m, { cid: "CID-9", to: MIGUEL, bare: false, continuation: false });
  assert.equal(p, null);
});

test("pendiente de otro remitente no se entrega", () => {
  const m = mapWith({ "CID-1": { text: "a", to: "+10000000000", ts: Date.now() } });
  const p = takePending(m, { cid: "CID-9", to: MIGUEL, bare: true, continuation: false });
  assert.equal(p, null);
});

test("mergeUserText combina pendiente + texto nuevo", () => {
  const out = mergeUserText("tarea original", "y hazlo con prioridad");
  assert.match(out, /^tarea original\n\n\[Texto adicional enviado junto con el modelo\]: y hazlo con prioridad$/);
  assert.equal(mergeUserText("", "solo nuevo"), "solo nuevo");
  assert.equal(mergeUserText("solo pendiente", ""), "solo pendiente");
  assert.equal(mergeUserText("", ""), "");
});

test("prunePending borra vencidos y conserva frescos", () => {
  const now = Date.now();
  const m = mapWith({
    "CID-viejo": { text: "a", to: MIGUEL, ts: now - DEFAULT_TTL_MS - 1000 },
    "CID-fresco": { text: "b", to: MIGUEL, ts: now },
    "CID-roto": { text: "c", to: MIGUEL }, // sin ts
  });
  const removed = prunePending(m, now);
  assert.equal(removed, 2);
  assert.deepEqual([...m.keys()], ["CID-fresco"]);
});

test("round-trip de persistencia (saveState/loadState)", () => {
  const m = mapWith({ "CID-1": { text: "a", to: MIGUEL, ts: 123 } });
  const json = pendingToJSON(m);
  const restored = pendingFromJSON(json, new Map());
  assert.deepEqual(restored.get("CID-1"), { text: "a", to: MIGUEL, ts: 123 });
  // entradas corruptas se ignoran
  const r2 = pendingFromJSON([{ cid: 5 }, null, { cid: "CID-2", text: "ok", to: MIGUEL, ts: 1 }], new Map());
  assert.equal(r2.size, 1);
});
