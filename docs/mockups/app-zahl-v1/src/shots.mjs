// Mockups (kein Test): die Zahl der offenen Updates an der Kachel "Updates" im Launcher ist heute eine winzige Pille (9,5 px Schrift, oben in der Mitte,
// 14 px hoch; Meldung des Nutzers 2026-12-09: "Wir haben so viel Platz hier, wieso ist zum Beispiel die Anzahl Updates so klein?"). Gezeichnet im echten
// Panel des Nachbaus mit erfundenen Daten (Debug-Modus an, damit auch die Textpillen zu sehen sind); die Varianten stellen nur CSS um.
// Aufruf in tests/panel: node ../../docs/mockups/app-zahl-v1/src/shots.mjs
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
  // A: runde Marke oben rechts am Symbol (wie bei Apps auf dem Handy), Zahl 14 px fett; Textpillen grösser (12 px) und nur wenig höher
  a: `.ap-tile > .ap-main { padding-top: 14px; }
    .ap-badge { top: 6px; left: auto; right: auto; transform: none; padding: 0 9px; line-height: 20px; font-size: 12px; font-weight: 700; }
    .ap-tile .ap-badge:not(.txt) { left: calc(50% + 6px); top: 8px; transform: none; }
    .ap-badge.info { min-width: 20px; padding: 0 6px; text-align: center; font-size: 13px; background: var(--dp-primary); color: var(--dp-on-primary, #fff); }
    .ap-badge.bad, .ap-badge { box-shadow: 0 0 0 2px var(--dp-subtle); }`,
  // B: dieselbe Mitte oben, aber gross: Pille 24 px hoch, Zahl 16 px fett, Textpillen 12,5 px; die Kachel wird dafür 8 px höher
  b: `.ap-tile { min-height: 92px; }
    .ap-tile > .ap-main { padding-top: 30px; }
    .ap-badge { top: 6px; padding: 0 10px; line-height: 22px; font-size: 12.5px; font-weight: 700; }
    .ap-badge.info { font-size: 16px; min-width: 30px; text-align: center; padding: 0 8px; }`,
};

for (const [mobile, dev] of [[true, "handy"], [false, "computer"]]) {
  for (const [name, css] of Object.entries(VARIANTS)) {
    const ctx = await b.newContext(mobile
      ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
      : { viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1.5 });
    const p = await ctx.newPage();
    await p.goto("http://127.0.0.1:8950/ha-sim.html?lang=de&theme=dark&nobrands=1&updapp=1");
    const fe = await p.waitForSelector("#panel-frame");
    const f = await fe.contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
    await f.evaluate(new Function("css", `const r=${R}; r.host._debugOn = true; r.host._gearRestart = true; r.host._apps.paintDots?.(); const st=document.createElement("style"); st.textContent=css; r.appendChild(st);`), css);
    await f.evaluate(new Function(`${R}.querySelector(".apps-btn").click()`));
    await f.waitForFunction(new Function(`return ${R}.querySelector("dialog.apps-dlg, dialog[open] .ap-tile")`), null, { timeout: 8000 });
    await p.waitForTimeout(700);
    const dlg = await f.evaluateHandle(new Function(`return ${R}.querySelector("dialog[open]")`));
    await dlg.asElement().screenshot({ path: join(out, `${name}-${dev}.png`) });
    await ctx.close();
  }
}
await b.close();
server.close();
