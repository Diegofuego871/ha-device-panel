// Neustart bei laufendem Update (2.254.3, Wunsch des Nutzers): Läuft ein Update (Warteschlange der App "Updates" oder eine Update-Entität mit
// "in_progress"), sagt die Rückfrage vor dem Neustart "Es läuft noch ein Update", nennt es und bietet "Warten" an (sichere Antwort, Fokus);
// "Trotzdem neu starten" startet. Ohne Update bleibt die gewohnte Rückfrage. Gilt für den Knopf der App "Updates" und den des Launchers.
// Deutsch und Englisch, Desktop und Handy.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const T = {
  de: { plain: "Home Assistant neu starten?", busy: "Es läuft noch ein Update", wait: "Warten", anyway: "Trotzdem neu starten" },
  en: { plain: "Restart Home Assistant?", busy: "An update is still running", wait: "Wait", anyway: "Restart anyway" },
};

for (const lang of ["de", "en"]) {
  const L = T[lang];
  for (const mobile of [false, true]) {
    const tag = `${lang}/${mobile ? "mobile" : "desktop"}`;
    const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1400, height: 900 } });
    const errors = [];
    const p = await ctx.newPage();
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=${lang}&theme=dark&updapp=1`);
    const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
    const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
    const handle = async (sel) => (await f.evaluateHandle(new Function(`return ${R}.querySelector(${JSON.stringify(sel)})`))).asElement();
    const tap = async (sel) => { const h = await handle(sel); if (!h) throw new Error("fehlt: " + sel); await h.scrollIntoViewIfNeeded(); if (mobile) await h.tap(); else await h.click(); };
    const wait = (code) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: 5000 }).then(() => true, () => false);
    const restarts = () => p.evaluate(() => window.__services.filter((s) => s.domain === "homeassistant" && s.service === "restart").length);
    const title = () => ev(`return r.querySelector("#dd-t")?.textContent || ""`);
    await ev(`r.host._updApp.open()`);
    await wait(`return r.querySelector("dialog[open] .ua-pw")`);

    // --- nichts läuft: die gewohnte Rückfrage
    await tap(".ua-pw");
    check(`[${tag}] nichts läuft: Rückfrage "${L.plain}"`, await wait(`return r.querySelector("dialog.discard-dlg")?.open && r.querySelector("#dd-t")?.textContent === ${JSON.stringify(L.plain)}`), await title());
    await tap('dialog.discard-dlg [data-dd="no"]');

    // --- Warteschlange: ein Update läuft
    await p.evaluate(() => { window.__uq = [{ entity_id: "update.alarmageddon", device_id: null, platform: "marketplace", kind: "hacs", restart: false, status: "running", error: null, installed: "1.154.0", latest: "1.156.0", title: "Alarmageddon", settling: false }]; });
    await ev(`return r.host._updApp.load().then(() => true)`);
    check(`[${tag}] die Warteschlange meldet das laufende Update`, (await ev(`return r.host._updatesRunning().join()`)) === "Alarmageddon");
    await tap(".ua-pw");
    check(`[${tag}] Update läuft: Rückfrage "${L.busy}" mit dem Namen "Alarmageddon"`, (await wait(`return r.querySelector("#dd-t")?.textContent === ${JSON.stringify(L.busy)}`)) && (await ev(`return r.querySelector("dialog.discard-dlg small").textContent.includes("Alarmageddon")`)), await title());
    check(`[${tag}] "${L.wait}" hat den Fokus, "${L.anyway}" ist die andere Antwort`, await ev(`const d = r.querySelector("dialog.discard-dlg"); return d.querySelector('[data-dd="no"]').textContent.trim() === ${JSON.stringify(L.wait)} && d.querySelector('[data-dd="yes"]').textContent.trim() === ${JSON.stringify(L.anyway)} && d.getRootNode().activeElement === d.querySelector('[data-dd="no"]')`));
    await tap('dialog.discard-dlg [data-dd="no"]');
    check(`[${tag}] "${L.wait}": kein Neustart, Fenster bleibt`, (await wait(`return !r.querySelector("dialog.discard-dlg").open`)) && (await restarts()) === 0 && await ev(`return !!r.querySelector("dialog.updapp-dlg")?.open`));

    // --- auch der Knopf im Hinweis "Neustart nötig" und der Launcher fragen so
    await p.evaluate(() => { window.__restartNeeded = [{ domain: "alarm", name: "Alarmageddon", running: "1.154.0", installed: "1.156.0" }]; });
    await ev(`return r.host._updApp.load().then(() => { r.host._updApp.render(); return true; })`);
    if (await wait(`return !!r.querySelector(".ua-rst [data-ua='restart']")`)) {
      await tap(".ua-rst [data-ua='restart']");
      check(`[${tag}] Knopf im Hinweis: dieselbe Rückfrage "${L.busy}"`, await wait(`return r.querySelector("#dd-t")?.textContent === ${JSON.stringify(L.busy)}`), await title());
      await tap('dialog.discard-dlg [data-dd="no"]');
    }
    await p.evaluate(() => { window.__restartNeeded = []; });
    await ev(`r.host._askRestart(() => 0); return 1`);
    check(`[${tag}] Launcher (gleiche Funktion): Rückfrage "${L.busy}"`, await wait(`return r.querySelector("#dd-t")?.textContent === ${JSON.stringify(L.busy)}`), await title());
    await tap('dialog.discard-dlg [data-dd="no"]');

    // --- "Trotzdem neu starten" startet genau einmal
    await tap(".ua-pw");
    await wait(`return r.querySelector("#dd-t")?.textContent === ${JSON.stringify(L.busy)}`);
    await tap('dialog.discard-dlg [data-dd="yes"]');
    check(`[${tag}] "${L.anyway}": homeassistant.restart genau einmal`, await p.waitForFunction(() => window.__services.filter((s) => s.service === "restart").length === 1, null, { timeout: 4000 }).then(() => true, () => false));

    // --- Update-Entität mit "in_progress" (Marketplace schreibt gerade Dateien), Warteschlange leer
    await p.evaluate(() => { window.__uq = []; });
    await ev(`return r.host._updApp.load().then(() => true)`);
    await ev(`const h = r.host._hass; h.states = { ...h.states, "update.alarmageddon": { entity_id: "update.alarmageddon", state: "on", attributes: { in_progress: 50, title: "Alarmageddon" } } }; return 1`);
    check(`[${tag}] Update-Entität mit in_progress: erkannt`, (await ev(`return r.host._updatesRunning().join()`)) === "Alarmageddon");
    await ev(`const h = r.host._hass; const s = { ...h.states }; s["update.alarmageddon"] = { ...s["update.alarmageddon"], attributes: { in_progress: false, title: "Alarmageddon" } }; h.states = s; return 1`);
    check(`[${tag}] nach dem Ende (in_progress false): nichts mehr`, (await ev(`return r.host._updatesRunning().length`)) === 0);
    check(`[${tag}] keine Seitenfehler`, errors.length === 0, errors.join("; "));
    await ctx.close();
  }
}
await b.close();
process.exit(ok ? 0 : 1);
