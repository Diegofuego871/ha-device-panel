// Mockups "Netzwerk-Karte" (Wunsch des Nutzers, 2026-11-30): Karte "Netzwerk" ganz unten im Reiter System der Status-App, eine Kurve mit
// zwei Linien (Eingang, Ausgang) in Mbit/s. Im echten Panel (Nachbau aus tests/panel), erfundene Daten; Karte, Reiterleiste, Zeitstrahl
// und Kurve sind die echten Bausteine (plotHtml der Status-App), nur mit neuem Inhalt.
// Aufruf: CHROMIUM_PATH=... node docs/mockups/network-v1/src/render.mjs
import { chromium } from "../../../../tests/panel/node_modules/playwright-core/index.mjs";
import { startServer } from "../../../../tests/panel/server.mjs";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("../", import.meta.url));
const server = await startServer(8963);
const b = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
const R = `document.querySelector("device-panel").shadowRoot`;

const CSS = `
.nw-in { --nw: var(--dp-primary); }
.nw-out { --nw: #a78bfa; }
.st-sys-plot .bh-line.nw-l-out { stroke: #a78bfa; }
.st-sys-plot .bh-line.nw-l-in { stroke: var(--dp-primary); }
.st-sys-plot .bh-area.nw-a-in { fill: color-mix(in srgb, var(--dp-primary) 16%, transparent); }
.nw-vals { display: flex; gap: 14px; align-items: baseline; }
.nw-val { font-size: 22px; font-weight: 500; font-variant-numeric: tabular-nums; line-height: 1.1; text-align: right; }
.nw-val small { font-size: 12.5px; margin-left: 2px; color: var(--dp-text2); }
.nw-val i { display: block; font-style: normal; font-size: 11px; color: var(--nw); margin-bottom: 1px; letter-spacing: .03em; }
.nw-leg { display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 8px 0 0; font-size: 12.5px; color: var(--dp-text2); font-variant-numeric: tabular-nums; }
.nw-leg span { display: inline-flex; align-items: center; gap: 6px; }
.nw-leg b { display: inline-block; width: 14px; height: 3px; border-radius: 2px; background: var(--nw); }
.nw-leg em { font-style: normal; color: var(--dp-text); }
.nw-sum { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 10px 0 0; }
.nw-sum div { padding: 8px 10px; border-radius: 12px; background: var(--dp-bg); font-size: 12px; color: var(--dp-text2); }
.nw-sum div b { display: block; font-size: 15px; font-weight: 500; color: var(--dp-text); font-variant-numeric: tabular-nums; margin-top: 1px; }
.nw-sum div i { font-style: normal; color: var(--nw); }
.nw-badge { position: fixed; top: 6px; left: 8px; z-index: 99; padding: 3px 10px; border-radius: 99px; background: #00a7a0; color: #fff; font-size: 12px; font-weight: 600; }
`;

async function page(mobile, theme) {
  const ctx = await b.newContext(mobile
    ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
    : { viewport: { width: 1000, height: 900 }, deviceScaleFactor: 1.5 });
  const p = await ctx.newPage();
  await p.goto(`http://127.0.0.1:8963/ha-sim.html?lang=de&theme=${theme}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`));
  const ev = (code, arg) => f.evaluate(new Function("arg", `const r=${R};` + code), arg);
  await ev(`const s=document.createElement("style"); s.textContent=arg; r.appendChild(s);`, CSS);
  await ev(`r.host._status.open()`);
  await p.waitForTimeout(500);
  await ev(`r.querySelector('dialog.status-dlg [data-st-tab="system"]').click()`);
  await p.waitForTimeout(900);
  return { ctx, p, ev };
}

// Erfundene Kurven: Eingang mit Spitzen (Streaming am Abend, Updates nachts), Ausgang klein
const SERIES = `
  const now = Date.now() / 1000, d = 1, n = 288;
  const at = (i) => now - d * 86400 + (i / (n - 1)) * d * 86400;
  const inn = Array.from({ length: n }, (_, i) => { const x = i / (n - 1); return [at(i), Math.max(0.4, 3 + 2 * Math.sin(x * 20) + (x > 0.18 && x < 0.2 ? 38 : 0) + (x > 0.58 && x < 0.64 ? 22 + 8 * Math.sin(x * 90) : 0) + (x > 0.78 && x < 0.9 ? 58 + 14 * Math.sin(x * 70) : 0))]; });
  const outt = Array.from({ length: n }, (_, i) => { const x = i / (n - 1); return [at(i), Math.max(0.2, 1.2 + 0.8 * Math.sin(x * 33) + (x > 0.18 && x < 0.2 ? 5 : 0) + (x > 0.8 && x < 0.85 ? 11 : 0))]; });
  const mk = (id, pts) => ({ id, mode: "absolute", unit: "Mbit/s", axis_max: 100, start: now - d * 86400, end: now, days: d, points: pts });
`;
// Kurve mit zwei Linien: plotHtml der Status-App für den Eingang (Fläche + Linie), die Linie des Ausgangs kommt in dieselbe Grafik
const PLOT = `
  ${SERIES}
  const ui = r.host._status;
  const a = document.createElement("div"); a.innerHTML = ui.plotHtml(mk("net", inn));
  const bb = document.createElement("div"); bb.innerHTML = ui.plotHtml(mk("net", outt));
  const svg = a.querySelector("svg");
  svg.querySelector(".bh-line").classList.add("nw-l-in"); svg.querySelector(".bh-area").classList.add("nw-a-in");
  const l2 = bb.querySelector(".bh-line"); l2.classList.add("nw-l-out"); svg.appendChild(l2);
  const plot = a.innerHTML;
`;

async function card(variant, mobile, theme) {
  const { ctx, p, ev } = await page(mobile, theme);
  const tabs = `<div class="sub-tabs" role="tablist">${["24 Std.", "7 Tage", "30 Tage", "3 Monate", "6 Monate", "12 Monate"].map((l, i) => `<button type="button" role="tab" class="sub-tab${i ? "" : " on"}" data-st-range="x${i}" data-st-kind="net" aria-selected="${!i}">${l}</button>`).join("")}</div>`;
  const head = {
    A: `<div class="st-sys-head"><span class="st-sys-t"><b>Netzwerk</b><small>Host · end0</small></span>
      <span class="nw-vals"><span class="nw-val nw-in"><i>EINGANG</i>12,4<small>Mbit/s</small></span><span class="nw-val nw-out"><i>AUSGANG</i>1,8<small>Mbit/s</small></span></span></div>`,
    B: `<div class="st-sys-head"><span class="st-sys-t"><b>Netzwerk</b><small>Host · end0</small></span></div>
      <div class="nw-leg"><span class="nw-in"><b></b>Eingang <em>12,4 Mbit/s</em></span><span class="nw-out"><b></b>Ausgang <em>1,8 Mbit/s</em></span></div>`,
  }[variant];
  const foot = {
    A: `<div class="st-sys-foot"><span>vor 24 Std.</span><span class="mid">↓ Ø 6 · Spitze 72 &nbsp;·&nbsp; ↑ Ø 2 · Spitze 12 Mbit/s</span></div>
      <div class="nw-sum"><div class="nw-in">Eingang, 24 Std.<b>18,4 GB</b></div><div class="nw-out">Ausgang, 24 Std.<b>2,1 GB</b></div></div>`,
    B: `<div class="st-sys-foot"><span>vor 24 Std.</span><span class="mid">Ø 6 / 2 · Spitze 72 / 12 Mbit/s</span></div>`,
  }[variant];
  await ev(`
    ${PLOT}
    const html = '<div class="st-sys" data-nw>' + arg.head + arg.tabs + '' + plot + '' + arg.foot + '</div>';
    const cards = [...r.querySelectorAll('dialog.status-dlg [data-st-metric-card]')]; const last = cards[cards.length - 1];
    last.insertAdjacentHTML("afterend", html);
    const nw = r.querySelector("[data-nw]");
    // y-Achse in Mbit/s: Beschriftung 0 / 50 / 100 (wie die anderen Karten)
    nw.scrollIntoView({ block: "center" });
    const b = document.createElement("div"); b.className = "nw-badge"; b.textContent = arg.badge; r.appendChild(b);
  `, { head, tabs, foot, badge: `${variant}${variant === "A" ? " (Empfehlung)" : ""}` });
  await p.waitForTimeout(500);
  const name = `${variant.toLowerCase()}-${mobile ? "handy" : "desktop"}-${theme === "dark" ? "dunkel" : "hell"}`;
  await p.screenshot({ path: `${out}${name}.png` });
  console.log("ok", name);
  await ctx.close();
}

// Auswahl der Schnittstelle in den Status-Einstellungen: eine weitere Zeile "Netzwerk" in "Quelle der Werte"
async function source() {
  const { ctx, p, ev } = await page(true, "dark");
  await ev(`r.querySelector('dialog.status-dlg [data-st-tab="settings"]').click()`);
  await p.waitForTimeout(700);
  await ev(`
    const lines = [...r.querySelectorAll("dialog.status-dlg .opt")].filter((o) => o.querySelector("[data-st-pick]"));
    const last = lines[lines.length - 1];
    const nu = last.cloneNode(true);
    nu.querySelector(".opt-label").textContent = "Netzwerk";
    nu.querySelector("[data-st-pick] span").textContent = "Automatisch (end0)";
    nu.querySelector("[data-st-pick]").setAttribute("data-st-pick", "net");
    last.after(nu);
    nu.scrollIntoView({ block: "center" });
    const b = document.createElement("div"); b.className = "nw-badge"; b.textContent = "Quelle der Werte"; r.appendChild(b);
  `);
  await p.waitForTimeout(400);
  await p.screenshot({ path: `${out}c-quelle-handy-dunkel.png` });
  console.log("ok c-quelle-handy-dunkel");
  await ctx.close();
}

// Nichts gefunden: dieselben Hinweise wie bei CPU, Arbeitsspeicher und Festplatte (Texte der Status-App), je nach Lage
async function empty(kind) {
  const { ctx, p, ev } = await page(true, "dark");
  const tabs = `<div class="sub-tabs" role="tablist">${["24 Std.", "7 Tage", "30 Tage", "3 Monate", "6 Monate", "12 Monate"].map((l, i) => `<button type="button" role="tab" class="sub-tab${i ? "" : " on"}" aria-selected="${!i}">${l}</button>`).join("")}</div>`;
  const body = {
    nointeg: `<p class="st-sys-note">Kein Sensor gefunden: Die Integration "System Monitor" ist nicht eingerichtet. Sie gehört zu Home Assistant, ist aber nicht von Anfang an dabei. Sie ist nicht zwingend: Im Reiter "Einstellungen" lässt sich auch ein eigener Sensor wählen.</p>
      <div class="st-sys-act"><button type="button" class="dlg-btn" data-x>__PLUS__System Monitor hinzufügen</button></div>`,
    off: `<p class="st-sys-note">Die Sensoren gibt es, sie sind aber ausgeschaltet (Integration "System Monitor" legt sie so an):</p>
      <ul class="st-sys-list"><li>Netzwerkeingang end0 <small>(sensor.system_monitor_netzwerkeingang_end0)</small></li><li>Netzwerkausgang end0 <small>(sensor.system_monitor_netzwerkausgang_end0)</small></li></ul>
      <div class="st-sys-act"><button type="button" class="dlg-btn" data-x>__POWER__Sensoren einschalten</button></div>`,
  }[kind];
  const badge = { nointeg: "D: System Monitor fehlt", off: "E: Sensoren ausgeschaltet" }[kind];
  await ev(`
    const plus = r.querySelector('[data-st-add] svg, .dlg-btn svg')?.outerHTML || "";
    const html = '<div class="st-sys" data-nw><div class="st-sys-head"><span class="st-sys-t"><b>Netzwerk</b></span></div>' + arg.tabs + arg.body.replace("__PLUS__", plus).replace("__POWER__", plus) + '</div>';
    const cards = [...r.querySelectorAll('dialog.status-dlg [data-st-metric-card]')]; cards[cards.length - 1].insertAdjacentHTML("afterend", html);
    r.querySelector("[data-nw]").scrollIntoView({ block: "center" });
    const b = document.createElement("div"); b.className = "nw-badge"; b.textContent = arg.badge; r.appendChild(b);
  `, { tabs, body, badge });
  await p.waitForTimeout(400);
  await p.screenshot({ path: `${out}${kind === "nointeg" ? "d-fehlt" : "e-ausgeschaltet"}-handy-dunkel.png` });
  console.log("ok", kind);
  await ctx.close();
}

try {
  await card("A", true, "dark");
  await card("B", true, "dark");
  await card("A", false, "light");
  await source();
  await empty("nointeg");
  await empty("off");
} finally {
  await b.close();
  server.close?.();
}
