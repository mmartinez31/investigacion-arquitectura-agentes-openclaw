#!/usr/bin/env node
// remote-debugging-autoclick.mjs
//
// Watcher PERMANENTE a nivel de maquina. Cada 1 segundo revisa si
// CUALQUIER proceso con UI (no solo "Google Chrome": puede haber una segunda
// instancia de Chrome con otro nombre efectivo, o el dialogo puede colgar de
// otra ventana) tiene algun sheet llamado "Allow remote debugging?" en
// CUALQUIER ventana (de cualquier Space) y, si existe, hace AXPress en el
// boton "Allow". No toca ningun otro dialogo.
// Ajuste 2026-12-03 (feedback de Miguel): intervalo 2s -> 1s y barrido de
// todos los procesos visibles, porque el prompt se recrea con CADA attach CDP
// y puede aparecer en cualquier pantalla/ventana.
//
// TCC: este proceso lo lanza launchd ejecutando el node autorizado
// (/opt/homebrew/Cellar/node/26.13.1_4/bin/node). Los osascript que este
// node lanza como HIJOS heredan la responsabilidad TCC de Accesibilidad y
// por eso pueden operar System Events. Un osascript lanzado por otro camino
// (bash directo desde launchd) daria -25211.
//
// Log: solo arranque, clics y errores. Sin heartbeat por ciclo.

import { execFile } from 'node:child_process';
import { appendFileSync } from 'node:fs';

const LOG = '/Users/sssllc/.openclaw/workspace/memory/remote-debugging-autoclick.log';
const SHEET_NAME = 'Allow remote debugging?';
const BUTTON_NAME = 'Allow';
const NORMAL_INTERVAL_MS = 1000;   // ritmo normal de polling
const BACKOFF_INTERVAL_MS = 60000; // tras un -25211 (permiso), bajamos el ritmo

function ts() {
  return new Date().toISOString();
}

function log(line) {
  try {
    appendFileSync(LOG, `[${ts()}] ${line}\n`);
  } catch (e) {
    // si ni siquiera podemos loguear, no hay mucho que hacer; no morimos
  }
}

// AppleScript: busca el sheet por name y presiona Allow. Clava la busqueda
// SOLO en el sheet cuyo name es exactamente "Allow remote debugging?".
//
// El boton "Allow" NO es hijo directo del sheet: esta anidado dentro de grupos
// (el dialogo es un web-view de Chrome). Hay que recorrer `entire contents` y
// presionar el elemento cuyo title es exactamente "Allow". IMPORTANTE: se debe
// asignar `entire contents of sh` a una variable ANTES de iterar; si se itera
// `entire contents of sh` inline, las referencias no resuelven y la lectura de
// `title` falla silenciosamente (verificado 2026-12-03). El title "Allow" es
// unico en ese sheet (los headings dicen "Allow remote debugging?", no "Allow"),
// asi que no toca ni Cancel ni "Turn off in settings" ni ningun otro dialogo.
// Imprime:
//   CLICKED           -> encontro el sheet y presiono Allow
//   CLICKED_NOBTN     -> habia sheet pero no se encontro el boton Allow
//   NONE              -> no hay sheet objetivo
//   NOCHROME          -> Google Chrome no esta corriendo
const APPLESCRIPT = `
set didClick to false
set sawSheet to false
tell application "System Events"
  set procs to every application process whose background only is false
end tell
repeat with p in procs
  tell application "System Events"
    try
      repeat with w in (windows of p)
        try
          if (exists sheet 1 of w) then
            set sh to sheet 1 of w
            if (name of sh is "${SHEET_NAME}") then
              set sawSheet to true
              set ec to entire contents of sh
              repeat with el in ec
                try
                  if ((title of el) as text is "${BUTTON_NAME}") then
                    perform action "AXPress" of el
                    set didClick to true
                    exit repeat
                  end if
                end try
              end repeat
            end if
          end if
        end try
      end repeat
    end try
  end tell
  if didClick then exit repeat
end repeat
if didClick then
  return "CLICKED"
else if sawSheet then
  return "CLICKED_NOBTN"
else
  return "NONE"
end if
`;

function runCheck() {
  return new Promise((resolve) => {
    execFile('/usr/bin/osascript', ['-e', APPLESCRIPT], { timeout: 15000 }, (err, stdout, stderr) => {
      const out = (stdout || '').trim();
      const errMsg = (stderr || '').trim() || (err && err.message) || '';
      resolve({ out, errMsg });
    });
  });
}

let interval = NORMAL_INTERVAL_MS;
let running = true;

process.on('SIGTERM', () => { log('SIGTERM: apagando watcher'); running = false; process.exit(0); });
process.on('SIGINT', () => { log('SIGINT: apagando watcher'); running = false; process.exit(0); });

log(`ARRANQUE watcher pid=${process.pid} intervalo=${NORMAL_INTERVAL_MS}ms node=${process.version}`);

async function loop() {
  while (running) {
    const { out, errMsg } = await runCheck();
    if (out === 'CLICKED') {
      log('CLICKED: sheet "Allow remote debugging?" detectado y boton Allow presionado');
      interval = NORMAL_INTERVAL_MS;
    } else if (out === 'CLICKED_NOBTN') {
      log('WARN: sheet "Allow remote debugging?" presente pero no se hallo el boton Allow');
      interval = NORMAL_INTERVAL_MS;
    } else if (out === 'NONE' || out === 'NOCHROME') {
      // silencio: sin heartbeat
      interval = NORMAL_INTERVAL_MS;
    } else if (errMsg) {
      if (errMsg.includes('-25211') || errMsg.includes('assistive access')) {
        log(`ERROR permiso Accesibilidad (-25211): ${errMsg} | backoff ${BACKOFF_INTERVAL_MS}ms`);
        interval = BACKOFF_INTERVAL_MS;
      } else {
        log(`ERROR osascript: ${errMsg}`);
        interval = NORMAL_INTERVAL_MS;
      }
    }
    await new Promise((r) => setTimeout(r, interval));
  }
}

loop();
