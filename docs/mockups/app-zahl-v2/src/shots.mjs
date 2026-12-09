// Mockups (kein Test): alle Zusatzangaben an den Kacheln des Launchers grösser (Entscheid des Nutzers 2026-12-09: "A passt ... Kannst du alle zusammentragen
// und ebenfalls vergrössert darstellen?"). Gezeichnet im echten Panel des Nachbaus mit erfundenen Daten; ein Hilfsaufruf setzt alle Zustände zugleich
// (Debug, Einrichtung offen, Neustart, Fehler, Störung, Zahl, Link, Aktion), die Variante stellt nur CSS um.
// Aufruf in tests/panel: node ../../docs/mockups/app-zahl-v2/src/shots.mjs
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
  // A: wie im ersten Mockup (runde Zahl am Symbol), dazu alle Textmarken in einem Streifen oben in der Kachel (12 px fett, 20 px hoch, Kachel 6 px höher),
  // Link- und Aktionszeichen als runde Marke 22 px mit Symbol 15 px
  a: `.ap-tile { min-height: 90px; }
    .ap-tile > .ap-main { padding-top: 26px; }
    .ap-badge { top: 4px; padding: 0 9px; line-height: 20px; font-size: 12px; font-weight: 700; }
    .ap-tile .ap-badge.info { top: 19px; left: calc(50% + 8px); transform: none; min-width: 22px; padding: 0 6px; text-align: center; font-size: 13px; line-height: 22px;
      background: var(--dp-primary); color: var(--dp-on-primary, #fff); box-shadow: 0 0 0 2px var(--dp-subtle); }
    .ap-tile .ap-ext { right: 6px; top: 6px; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; background: var(--dp-card); color: var(--dp-text); }
    .ap-tile .ap-ext svg { width: 15px; height: 15px; }
    .ap-row .ap-badge, .ap-t b .ap-badge { padding: 0 9px; line-height: 20px; font-size: 12px; font-weight: 700; }
    .ap-row .ap-badge.info { min-width: 22px; padding: 0 6px; text-align: center; font-size: 13px; line-height: 22px; background: var(--dp-primary); color: var(--dp-on-primary, #fff); }
    .ap-row .ap-ext.in svg { width: 18px; height: 18px; }`,
};

// Alle Zustände auf einmal (nur für das Bild)
const PREP = `
  const a = r.host._apps;
  const T = { log: ["", "Debug"], wizard: ["", "Offen"], updates: ["bad", "Neustart · 8"], routine: ["bad", "Fehler"], status: ["bad", "Störung"], settings: ["bad", "Neustart"], zahl: ["info", "8"] };
  a._badge = (x) => T[x.id] ? '<span class="ap-badge ' + T[x.id][0] + '">' + T[x.id][1] + '</span>' : "";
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
