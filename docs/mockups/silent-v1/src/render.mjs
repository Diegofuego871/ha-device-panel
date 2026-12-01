// Mockups "Offline bei Stille" (Issue #9, Wunsch des Nutzers, 2026-12-01): ein Gerät gilt als ausgefallen, wenn keine seiner Lebenszeichen-Entitäten
// länger als X etwas gemeldet hat (last_reported). Auf allen Ebenen im Reiter "Ausfall": Schalter (bzw. Auswahl "wie darüber / an / aus"), bei "an"
// ein Feld mit Wert und Einheit (Minuten, Stunden, Tage, Monate). Im echten Panel (Nachbau aus tests/panel), erfundene Daten; die Zeilen sind
// Klone der echten Zeilen ("Verbindungssensor zählt", "Anlaufphase nach dem Start"), die Reiterleiste der Einheit die echte Reiterleiste.
// Aufruf: CHROMIUM_PATH=... node docs/mockups/silent-v1/src/render.mjs
import { chromium } from "../../../../tests/panel/node_modules/playwright-core/index.mjs";
import { startServer } from "../../../../tests/panel/server.mjs";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("../", import.meta.url));
const server = await startServer(8968);
const b = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
const R = `document.querySelector("device-panel").shadowRoot`;

const CSS = `
.sl-unit { margin: 0; flex: none; }
.sl-unit.sub-tabs { display: inline-flex; width: auto; min-width: 0; }
.sl-unit .sub-tab { padding: 6px 10px; font-size: 13px; }
.sl-sub { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 8px 0 4px 14px; border-left: 3px solid var(--dp-primary-soft, #cfe6d6); margin: 6px 0 0 4px; }
.sl-sub .opt-label { font-size: 13.5px; }
.sl-sub .sl-ctl { display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.sl-badge { position: fixed; top: 6px; left: 8px; z-index: 99; padding: 3px 10px; border-radius: 99px; background: #00a7a0; color: #fff; font-size: 12px; font-weight: 600; }
.sl-tile-new { outline: 0; }
`;
const UNITS = ["Minuten", "Stunden", "Tage", "Monate"];
// Wert + Einheit als Unterzeile: "Still seit" [6] [Minuten | Stunden | Tage | Monate]
const subRow = (value, unit, label = "Ausfall bei Stille ab") => `<div class="sl-sub"><span class="opt-label">${label}</span><span class="sl-ctl"><span class="opt-input"><input type="number" inputmode="numeric" step="1" min="1" value="${value}" aria-label="${label}"></span><div class="sub-tabs sl-unit" role="tablist">${UNITS.map((u) => `<button type="button" role="tab" class="sub-tab${u === unit ? " on" : ""}" data-sl="${u}" aria-selected="${u === unit}">${u}</button>`).join("")}</div></span></div>`;
const SHORT = "Gilt ein Gerät als ausgefallen, wenn keines seiner Lebenszeichen länger so lange etwas gemeldet hat (auch wenn der Wert unverändert blieb und nichts \"nicht verfügbar\" ist). Für Batterie-Sensoren, die ihren letzten Wert einfach behalten.";

async function page(mobile, theme = "light") {
  const ctx = await b.newContext(mobile
    ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
    : { viewport: { width: 1100, height: 900 }, deviceScaleFactor: 1.5 });
  const p = await ctx.newPage();
  await p.goto(`http://127.0.0.1:8968/ha-sim.html?lang=de&theme=${theme}&tabsw=1`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`));
  const ev = (code, arg) => f.evaluate(new Function("arg", `const r=${R};` + code), arg);
  await ev(`const s=document.createElement("style"); s.textContent=arg; r.appendChild(s);`, CSS);
  const click = async (sel, wait = 500) => { await ev(`r.querySelector(${JSON.stringify(sel)}).click()`); await p.waitForTimeout(wait); };
  return { ctx, p, ev, click };
}
const badge = (ev, text) => ev(`const e=document.createElement("div"); e.className="sl-badge"; e.textContent=arg; r.appendChild(e);`, text);

// 1: global, Einstellungen › Meldungen und Überwachung › Ausfall › Erkennung; neue Zeile unter "Verbindungssensor zählt"
async function global(mobile, on) {
  const { ctx, p, ev, click } = await page(mobile);
  await click(".gear-btn", 700);
  await click('[data-set="section"][data-id="monitor"]');
  await click('[data-set="tab"][data-key="outage"]', 700);
  await ev(`
    const row = r.querySelector('dialog.settings input[data-opt="liveness_connectivity"]').closest(".opt");
    const nu = row.cloneNode(true);
    nu.querySelector(".opt-label").firstChild.textContent = "Ausfall bei Stille";
    const input = nu.querySelector('input[data-opt]'); input.dataset.opt = "silent_on"; input.checked = arg.on; input.setAttribute("aria-label", "Ausfall bei Stille");
    nu.querySelector(".info-btn").dataset.key = "silent_on";
    const short = nu.querySelector(".opt-short"); short.textContent = arg.short; short.dataset.short = arg.short;
    if (arg.on) short.insertAdjacentHTML("afterend", arg.sub);
    row.after(nu);
    nu.scrollIntoView({ block: "center" });
  `, { on, short: SHORT, sub: subRow(6, "Stunden") });
  await p.waitForTimeout(400);
  await badge(ev, `1: global, ${on ? "an (6 Stunden)" : "aus (Standard)"}`);
  await p.screenshot({ path: `${out}1${on ? "b" : "a"}-global-${on ? "an" : "aus"}-${mobile ? "handy" : "desktop"}.png` });
  console.log("ok global", on, mobile);
  await ctx.close();
}

// 2: Integration (und Label: dieselbe Seite), Reiter "Ausfall"; Auswahl "Standard (aus) / An / Aus" wie bei "Verbindungssensor zählt"
async function integration(mobile) {
  const { ctx, p, ev, click } = await page(mobile);
  await click(".gear-btn", 700);
  await click('[data-set="section"][data-id="monitor"]');
  await click('[data-set="tab"][data-key="integ"]', 600);
  await click('[data-set="integ"][data-key="zha"]', 800);
  await ev(`
    const row = [...r.querySelectorAll("dialog.settings .opt")].find((e) => e.textContent.includes("Verbindungssensor zählt"));
    const nu = row.cloneNode(true);
    nu.querySelector(".opt-label").textContent = "Ausfall bei Stille";
    const sel = nu.querySelector("select"); sel.removeAttribute("data-live-mode"); [...sel.attributes].filter((a) => a.name.startsWith("data-")).forEach((a) => sel.removeAttribute(a.name));
    sel.innerHTML = '<option>Standard (aus)</option><option selected>An</option><option>Aus</option>';
    const short = nu.querySelector(".opt-short"); short.textContent = arg.short;
    const origin = nu.querySelector(".opt-origin"); if (origin) origin.innerHTML = '<span class="origin own">Eigener Wert dieser Integration</span>';
    short.insertAdjacentHTML("beforebegin", arg.sub);
    row.after(nu);
    nu.scrollIntoView({ block: "center" });
  `, { short: "Gilt für alle Geräte dieser Integration, sofern ein Label oder das Gerät nichts anderes wählt. Zigbee-Geräte, die ihren letzten Wert behalten, gelten nach dieser Zeit ohne Meldung als ausgefallen.", sub: subRow(12, "Stunden") });
  await p.waitForTimeout(400);
  await badge(ev, "2: Integration (Label: gleiche Zeile)");
  await p.screenshot({ path: `${out}2-integration-${mobile ? "handy" : "desktop"}.png` });
  console.log("ok integration", mobile);
  await ctx.close();
}

// 3: Geräte-Popup › Einstellungen; Auswahl "Globaler Wert (aus) / An (für dieses Gerät) / Aus (für dieses Gerät)" wie bei "Verbindungssensor zählt"
async function device(mobile) {
  const { ctx, p, ev, click } = await page(mobile);
  await ev(`[...r.querySelectorAll(".dev")].find((e) => e.textContent.includes("Deckenlicht Wohnzimmer")).click()`);
  await p.waitForTimeout(900);
  await click('dialog.device [data-tab="set"]', 700);
  await ev(`
    const row = [...r.querySelectorAll("dialog.device .opt")].find((e) => e.textContent.includes("Verbindungssensor zählt"));
    const nu = row.cloneNode(true);
    nu.querySelector(".opt-label").textContent = "Ausfall bei Stille";
    const sel = nu.querySelector("select"); [...sel.attributes].filter((a) => a.name.startsWith("data-")).forEach((a) => sel.removeAttribute(a.name));
    sel.innerHTML = '<option>Globaler Wert (aus)</option><option selected>An (für dieses Gerät)</option><option>Aus (für dieses Gerät)</option>';
    const short = nu.querySelector(".opt-short"); short.textContent = arg.short;
    const origin = nu.querySelector(".opt-origin"); if (origin) origin.innerHTML = '<span class="origin own">Eigener Wert (Gerät)</span><span class="origin std">Standard: aus</span>';
    short.insertAdjacentHTML("beforebegin", arg.sub);
    row.after(nu);
    nu.scrollIntoView({ block: "center" });
  `, { short: "Für dieses Gerät: Es gilt als ausgefallen, wenn es so lange nichts gemeldet hat. Zuletzt gemeldet: vor 5 Std. (Zeile in der Übersicht).", sub: subRow(8, "Stunden") });
  await p.waitForTimeout(400);
  await badge(ev, "3: Geräte-Popup › Einstellungen");
  await p.screenshot({ path: `${out}3-geraet-einstellungen-${mobile ? "handy" : "desktop"}.png` });
  console.log("ok device", mobile);
  await ctx.close();
}

// 4: Geräte-Popup › Übersicht: Kachel "Zuletzt gemeldet" in der Gruppe "Gerät", unter "Hinzugefügt" (Markierung des Nutzers)
async function overview(mobile) {
  const { ctx, p, ev } = await page(mobile);
  await ev(`[...r.querySelectorAll(".dev")].find((e) => e.textContent.includes("Deckenlicht Wohnzimmer")).click()`);
  await p.waitForTimeout(1000);
  await ev(`
    const label = [...r.querySelectorAll("dialog.device .tile-k")].find((e) => e.textContent.trim() === "Hinzugefügt");
    const tile = label.parentElement;
    const nu = tile.cloneNode(true);
    nu.querySelector(".tile-k").textContent = "Zuletzt gemeldet";
    nu.querySelector(".tile-v").innerHTML = 'vor 5 Std.<small>Fr., 15.5.2026, 02:07</small>';
    tile.after(nu);
    nu.scrollIntoView({ block: "center" });
  `);
  await p.waitForTimeout(400);
  await badge(ev, "4: Geräte-Popup › Übersicht, Kachel \"Zuletzt gemeldet\"");
  await p.screenshot({ path: `${out}4-geraet-uebersicht-${mobile ? "handy" : "desktop"}.png` });
  console.log("ok overview", mobile);
  await ctx.close();
}

try {
  await global(false, false);
  await global(false, true);
  await global(true, true);
  await integration(true);
  await integration(false);
  await device(false);
  await device(true);
  await overview(false);
  await overview(true);
} finally {
  await b.close();
  server.close?.();
}
