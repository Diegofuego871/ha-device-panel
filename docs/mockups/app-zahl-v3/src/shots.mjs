// Mockups (kein Test): alle Zusatzangaben an den Kacheln des Launchers grösser, die Zahl immer oben rechts in der Kachel, ein Text oben links (Entscheid des
// Nutzers 2026-12-09 nach app-zahl-v2: "die Anzahl soll immer oben rechts in der Kachel stehen, und falls es einen Text gibt, ist der oben links"). Gezeichnet im echten Panel des Nachbaus mit erfundenen Daten; ein Hilfsaufruf setzt alle Zustände zugleich
// (Debug, Einrichtung offen, Neustart, Fehler, Störung, Zahl, Link, Aktion), die Variante stellt nur CSS um.
// Aufruf in tests/panel: node ../../docs/mockups/app-zahl-v3/src/shots.mjs
import { chromium } from "../../../../tests/panel/node_modules/playwright-core/index.mjs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { launchOptions } from "../../../../tests/panel/lib.mjs";
import { startServer } from "../../../../tests/panel/server.mjs";

const out = join(dirname(fileURLToPath(import.meta.url)), "..");
const server = await startServer(8950);
const b = await chromium.launch(launchOptions);
const R = `document.querySelector("device-panel").shadowRoot`;

const VARIANTS = {
  heute: "",
  // A: Text oben links, Zahl oben rechts in der Ecke der Kachel (runde Marke, 24 px), Link- und Blitz-Zeichen ebenfalls oben rechts; Textmarke 12 px fett, 22 px hoch;
  // das Symbol rückt 8 px nach unten, die Kachel wird 8 px höher (92 statt 84 px)
  a: `.ap-tile { min-height: 92px; }
    .ap-tile > .ap-main { padding-top: 30px; }
    .ap-tile .ap-badge { top: 6px; left: 6px; right: auto; transform: none; max-width: calc(100% - 12px); overflow: hidden; text-overflow: ellipsis; padding: 0 8px; line-height: 22px; font-size: 12px; font-weight: 700; }
    .ap-tile .ap-badge:has(+ .ap-count) { max-width: calc(100% - 42px); }
    .ap-tile .ap-count, .ap-tile .ap-ext { position: absolute; top: 6px; right: 6px; width: 24px; height: 24px; box-sizing: border-box; border-radius: 50%; display: grid; place-items: center; font-size: 13px; font-weight: 700; line-height: 1; }
    .ap-tile .ap-count { background: var(--dp-primary); color: var(--dp-on-primary, #fff); }
    .ap-tile .ap-ext { background: var(--dp-card); color: var(--dp-text); }
    .ap-tile .ap-ext svg { width: 15px; height: 15px; }
    .ap-row .ap-badge { position: static; transform: none; margin-left: 8px; flex: none; padding: 0 9px; line-height: 22px; font-size: 12px; font-weight: 700; }
    .ap-row .ap-t b { display: flex; align-items: center; }
    .ap-row .ap-count { margin-left: auto; min-width: 24px; height: 24px; box-sizing: border-box; border-radius: 12px; padding: 0 7px; display: grid; place-items: center; font-size: 13px; font-weight: 700; background: var(--dp-primary); color: var(--dp-on-primary, #fff); }
    .ap-row .ap-ext.in svg { width: 18px; height: 18px; }`,
  // B: wie A, aber kompakter: Textmarke 11,5 px fett, 20 px hoch, Zahl 22 px, Kachel 88 px
  b: `.ap-tile { min-height: 88px; }
    .ap-tile > .ap-main { padding-top: 26px; }
    .ap-tile .ap-badge { top: 5px; left: 5px; right: auto; transform: none; max-width: calc(100% - 10px); overflow: hidden; text-overflow: ellipsis; padding: 0 7px; line-height: 20px; font-size: 11px; font-weight: 700; }
    .ap-tile .ap-badge:has(+ .ap-count) { max-width: calc(100% - 36px); }
    .ap-tile .ap-count, .ap-tile .ap-ext { position: absolute; top: 5px; right: 5px; width: 22px; height: 22px; box-sizing: border-box; border-radius: 50%; display: grid; place-items: center; font-size: 12.5px; font-weight: 700; line-height: 1; }
    .ap-tile .ap-count { background: var(--dp-primary); color: var(--dp-on-primary, #fff); }
    .ap-tile .ap-ext { background: var(--dp-card); color: var(--dp-text); }
    .ap-tile .ap-ext svg { width: 14px; height: 14px; }
    .ap-row .ap-badge { position: static; transform: none; margin-left: 8px; flex: none; padding: 0 8px; line-height: 20px; font-size: 11.5px; font-weight: 700; }
    .ap-row .ap-t b { display: flex; align-items: center; }
    .ap-row .ap-count { margin-left: auto; min-width: 22px; height: 22px; box-sizing: border-box; border-radius: 11px; padding: 0 6px; display: grid; place-items: center; font-size: 12.5px; font-weight: 700; background: var(--dp-primary); color: var(--dp-on-primary, #fff); }
    .ap-row .ap-ext.in svg { width: 16px; height: 16px; }`,
};

// Alle Zustände auf einmal (nur für das Bild)
const PREP = `
  const a = r.host._apps;
  const T = { log: '<span class="ap-badge">Debug</span>', wizard: '<span class="ap-badge">Offen</span>', updates: '<span class="ap-badge bad">Neustart</span><span class="ap-count">8</span>',
    routine: '<span class="ap-badge bad">Fehler</span>', status: '<span class="ap-badge bad">Störung</span>', settings: '<span class="ap-badge bad">Neustart</span>', zahl: '<span class="ap-count">8</span>' };
  a._badge = (x) => T[x.id] || "";
  a.data.custom.push({ id: "zahl", name: "Updates (nur Zahl)", icon: "update", url: "/config/updates", ext: false, svc: null }, { id: "ext1", name: "GitHub", icon: "web", url: "https://github.com", ext: true, svc: null },
    { id: "act1", name: "Update starten", icon: "update", url: "", ext: false, svc: { service: "button.press", data: {} } });
  a.render();`;

for (const [mobile, dev] of [[true, "handy"], [false, "computer"]]) {
  for (const layout of ["raster", "liste"]) {
    if (layout === "liste" && !mobile) continue;
    for (const [name, css] of Object.entries(VARIANTS)) {
      const ctx = await b.newContext(mobile
        ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
        : { viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1.5 });
      const p = await ctx.newPage();
      await p.goto("http://127.0.0.1:8950/ha-sim.html?lang=de&theme=dark&nobrands=1&updapp=1&wizard=open");
      const fe = await p.waitForSelector("#panel-frame");
      const f = await fe.contentFrame();
      await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
      await f.evaluate(new Function(`const r=${R}; const st=document.createElement("style"); st.textContent=${JSON.stringify(css)}; r.appendChild(st); r.querySelector(".apps-btn").click();`));
      await f.waitForFunction(new Function(`return ${R}.querySelector("dialog[open] .ap-tile")`), null, { timeout: 8000 });
      await f.evaluate(new Function(`const r=${R}; ${PREP} if (${JSON.stringify(layout)} === "liste") { a.data.layout[a.layoutKey()] = "list"; a.render(); }`));
      await p.waitForTimeout(700);
      const dlg = await f.evaluateHandle(new Function(`return ${R}.querySelector("dialog[open]")`));
      await dlg.asElement().evaluate((d) => { d.scrollTop = 0; });
      await dlg.asElement().screenshot({ path: join(out, `${name}-${layout}-${dev}.png`) });
      // Der Abschnitt "Eigene" (Zahl, Link, Aktion) steht unten
      await dlg.asElement().evaluate((d) => { d.scrollTop = d.scrollHeight; });
      await p.waitForTimeout(300);
      await dlg.asElement().screenshot({ path: join(out, `${name}-${layout}-${dev}-eigene.png`) });
      await ctx.close();
    }
  }
}
await b.close();
server.close();
