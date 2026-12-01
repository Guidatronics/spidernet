// Capturas del README en alta resolución (2x, PNG) con marco de ventana.
//
// Usa Google Chrome sin ventana (DevTools Protocol) y los paneles en modo simulado (datos de demostración):
//   SN_ASUS=http://127.0.0.1:8878   python3 spidernet.py --simulado   (config con modo "asus")
//   SN_UNI=http://127.0.0.1:8880    python3 spidernet.py --simulado   (config con modo "universal")
//   node tools/capturas.mjs [nombre…]          → docs/<nombre>_<es|en>.png
//
// Sin dependencias: Node 22+ trae WebSocket y fetch.
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..");
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const ASUS = process.env.SN_ASUS || "http://127.0.0.1:8878";
const UNI = process.env.SN_UNI || "http://127.0.0.1:8880";
const ANCHO = 1280, ALTO = 800, ESCALA = 2, PUERTO = 9333;
const espera = ms => new Promise(r => setTimeout(r, ms));

// Cada captura: panel, qué hacer en la página (JS, con await) y título del marco.
const ARRIBA = `window.scrollTo(0, 0); document.querySelector("main").scrollTop = 0;`;
const tarjeta = prefijo => `{ const c = [...document.querySelectorAll('.card')].find(e => (e.dataset.t || '').startsWith('${prefijo}')); c.scrollIntoView({block: 'start'}); window.scrollBy(0, -14); }`;
const CAPTURAS = {
  panel:     { url: ASUS, js: `ir("inicio"); await espera(900); ${ARRIBA}` },
  equipos:   { url: ASUS, js: `ir("router"); await cargarRouter(); await espera(600); ${ARRIBA}` },
  consejos:  { url: UNI,  js: `ir("optimizar"); await cargarConsejos(); await espera(800); filtroConsejo = "todos"; pintarConsejos(); await espera(400); ${ARRIBA}` },
  cgnat:     { url: UNI,  js: `ir("optimizar"); await cargarConsejos(); await espera(800); filtroConsejo = "proveedor"; pintarConsejos(); await espera(400); ${ARRIBA}` },
  red:       { url: UNI,  js: `ir.equiposCargados = true; ir("router"); await cargarEquipos(); await espera(800); ${ARRIBA}` },
  ping:      { url: UNI,  js: `ir("ping"); await espera(600);
                 $("#p-hosts").value = "Cloudflare DNS = 1.1.1.1\\nGoogle DNS = 8.8.8.8\\nQuad9 = 9.9.9.9\\ngoogle.com\\nGitHub HTTPS = github.com:443\\n" + (LANG === "en" ? "Camera (off)" : "Cámara (apagada)") + " = 203.0.113.50";
                 $("#p-hosts").dataset.editado = "1"; $("#p-int").value = 1;
                 if (pingDatos && pingDatos.activo) await togglePing(); await reiniciarPing(); await togglePing(); await espera(17000);
                 ${ARRIBA}`, alto: 1010 },
  monitoreo: { url: ASUS, js: `await cargarMonitoreo({aip: true}); await espera(900);
                 // solo las tarjetas de monitoreo, con el encabezado del panel arriba
                 document.querySelectorAll("#v-inicio > .grid, #v-inicio > #aviso-config, #v-inicio > #aviso-version").forEach(e => e.style.display = "none");
                 document.querySelectorAll("#v-inicio > .card").forEach(e => { if (!/^(MICRO|SALUD_DEL|SEGURIDAD)/.test(e["__es_data-t"] || e.dataset.t || "")) e.style.display = "none"; });
                 ${ARRIBA}`, alto: 1010 },
  cobertura: { url: ASUS, js: `ir("cobertura"); await cargarCobertura(); await espera(700); ${ARRIBA}` },
  ayuda:     { url: UNI,  js: `ir("ayuda"); await espera(500); document.querySelector("#ay-bajada").open = true; ${ARRIBA}`, alto: 1180 },
};

// ── DevTools Protocol mínimo
class Pestana {
  constructor(ws) { this.ws = ws; this.id = 0; this.pend = new Map(); this.eventos = [];
    ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && this.pend.has(d.id)) { this.pend.get(d.id)(d); this.pend.delete(d.id); } else this.eventos.push(d); }; }
  static async abrir(url) { const ws = new WebSocket(url); await new Promise((ok, mal) => { ws.onopen = ok; ws.onerror = mal; }); return new Pestana(ws); }
  cmd(method, params = {}) { const id = ++this.id; this.ws.send(JSON.stringify({id, method, params}));
    return new Promise((ok, mal) => this.pend.set(id, d => d.error ? mal(new Error(method + ": " + d.error.message)) : ok(d.result))); }
  async evaluar(js) {
    const r = await this.cmd("Runtime.evaluate", {expression: `(async () => { const espera = ms => new Promise(r => setTimeout(r, ms)); ${js} })()`, awaitPromise: true, returnByValue: true});
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  }
  async ir(url) { await this.cmd("Page.navigate", {url}); await espera(1500); }
  async tamano(w, h) { await this.cmd("Emulation.setDeviceMetricsOverride", {width: w, height: h, deviceScaleFactor: ESCALA, mobile: false}); }
  async foto() { return (await this.cmd("Page.captureScreenshot", {format: "png", fromSurface: true})).data; }
}

function marco(png, titulo, alto = ALTO) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>
  html,body{margin:0;background:#020604}
  body{width:${ANCHO + 112}px;height:${alto + 38 + 112}px;display:grid;place-items:center;
    background:radial-gradient(1200px 700px at 30% 20%,#0c2a16 0%,#04100a 55%,#020604 100%)}
  .ventana{width:${ANCHO}px;border-radius:12px;overflow:hidden;border:1px solid #1c6b37;
    box-shadow:0 30px 70px rgba(0,0,0,.65),0 0 0 1px rgba(0,255,102,.06),0 0 60px rgba(0,255,102,.08)}
  .barra{height:38px;background:linear-gradient(#0f1f14,#09140d);border-bottom:1px solid #12301c;display:flex;align-items:center;position:relative}
  .barra i{width:12px;height:12px;border-radius:50%;margin-left:9px;display:inline-block}
  .barra i:first-child{margin-left:16px;background:#ff5f57}.barra i:nth-child(2){background:#febc2e}.barra i:nth-child(3){background:#28c840}
  .barra span{position:absolute;left:0;right:0;text-align:center;font:600 13px -apple-system,BlinkMacSystemFont,"SF Pro Text",sans-serif;color:#7fbf95;letter-spacing:.02em}
  img{display:block;width:${ANCHO}px;height:${alto}px}
  </style></head><body><div class="ventana"><div class="barra"><i></i><i></i><i></i><span>${titulo}</span></div>
  <img src="data:image/png;base64,${png}"></div></body></html>`;
}

async function main() {
  const nombres = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(CAPTURAS);
  const perfil = mkdtempSync(join(tmpdir(), "sn-chrome-"));
  const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PUERTO}`, `--user-data-dir=${perfil}`, "--hide-scrollbars",
    "--force-color-profile=srgb", "--no-first-run", "--no-default-browser-check", "--font-render-hinting=none", "about:blank"], {stdio: "ignore"});
  try {
    let version;
    for (let i = 0; i < 40 && !version; i++) { try { version = await (await fetch(`http://127.0.0.1:${PUERTO}/json/version`)).json(); } catch { await espera(250); } }
    const objetivo = await (await fetch(`http://127.0.0.1:${PUERTO}/json/new?about:blank`, {method: "PUT"})).json();
    const p = await Pestana.abrir(objetivo.webSocketDebuggerUrl);
    await p.cmd("Page.enable"); await p.cmd("Runtime.enable");
    for (const nombre of nombres) {
      const c = CAPTURAS[nombre];
      if (!c) { console.error("no existe:", nombre); continue; }
      const alto = c.alto || ALTO;
      for (const lang of ["es", "en"]) {
        await p.tamano(ANCHO, alto);
        await p.ir(c.url + "/");
        await p.evaluar(`localStorage.setItem("spidernet_lang", "${lang}");`);
        await p.ir(c.url + "/");
        await espera(2200);
        await p.evaluar(`cerrarBoot(); if (LANG !== "${lang}") await cambiarIdioma("${lang}"); await espera(400); ${c.js}; await espera(700);`);
        const png = await p.foto();
        await p.tamano(ANCHO + 112, alto + 38 + 112);
        await p.ir("about:blank");
        const {frameTree} = await p.cmd("Page.getFrameTree");
        await p.cmd("Page.setDocumentContent", {frameId: frameTree.frame.id, html: marco(png, "SPIDERNET — net-ops", alto)});
        await espera(700);
        const final = await p.foto();
        const destino = join(RAIZ, "docs", `${nombre}_${lang}.png`);
        writeFileSync(destino, Buffer.from(final, "base64"));
        console.log("✔", destino.replace(RAIZ + "/", ""));
      }
    }
    // dejar los paneles de demostración en español
    for (const url of [ASUS, UNI]) { try { await p.ir(url + "/"); await espera(1800); await p.evaluar(`cerrarBoot(); if (LANG !== "es") await cambiarIdioma("es");`); } catch {} }
  } finally {
    chrome.kill();
    await espera(500);
    rmSync(perfil, {recursive: true, force: true});
  }
}
main().catch(e => { console.error(e); process.exit(1); });
