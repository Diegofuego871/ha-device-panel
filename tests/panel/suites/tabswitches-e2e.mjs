// Reiter "Schalter" im Geräte-Fenster einstellbar (2.251.0, Wunsch des Nutzers): standardmässig aus (auch bei bestehenden Installationen), ein einfacher Schalter
// unter "Deaktivierte Geräte anzeigen" in Einstellungen › Geräte im Panel › Was das Panel zeigt, ohne Unter-Schalter (anders als bei Routinen und Magic Push);
// an: der Reiter erscheint bei Geräten mit Schaltbarem, nie bei Geräten ohne. Deutsch und Englisch, Desktop und Handy.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const TEXT = {
  de: { label: "Reiter Schalter im Geräte-Fenster", disabled: "Deaktivierte Geräte anzeigen", tab: "Schalter" },
  en: { label: "Tab Switches in the device window", disabled: "Show disabled devices", tab: "Switches" },
};

for (const lang of ["de", "en"]) {
  const T = TEXT[lang];
  for (const mobile of [false, true]) {
    const tag = `${lang}/${mobile ? "mobile" : "desktop"}`;
    const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1400, height: 900 } });
    const p = await ctx.newPage();
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=${lang}&theme=${mobile ? "dark" : "light"}`);
    const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
    const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
    const handle = async (sel) => (await f.evaluateHandle(new Function(`return ${R}.querySelector(${JSON.stringify(sel)})`))).asElement();
    const tap = async (sel) => {
      for (let n = 1; ; n++) {
        const h = await handle(sel);
        if (!h) throw new Error("fehlt: " + sel);
        try { await h.scrollIntoViewIfNeeded(); if (mobile) await h.tap(); else await h.click(); return; } catch (err) { if (n >= 3 || !/not attached|not stable/.test(String(err))) throw err; await p.waitForTimeout(200); }
      }
    };
    const wait = (code) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: 5000 }).then(() => true, () => false);
    const calls = (type) => p.evaluate((ty) => window.__wsCalls.filter((m) => m.type === ty), type);
    const tabs = () => ev(`return [...r.querySelectorAll("dialog.device .dev-tabs .sub-tab")].map((e) => e.dataset.tab).join()`);
    const openDev = async (name) => {
      await ev(`[...r.querySelectorAll(".dev")].find((e) => e.textContent.includes(${JSON.stringify(name)})).click()`);
      await wait(`return r.querySelector("dialog.device")?.open && !!r.querySelector("dialog.device .dev-tabs .sub-tab")`);
      await p.waitForTimeout(400);
    };
    const closeDev = async () => { await tap("dialog.device .dlg-close"); await wait(`return !r.querySelector("dialog.device").open`); };
    await p.evaluate(() => {
      window.__detailExtra = { g: [{ entity_id: "light.deckenlicht_spot", name: "Spot", state: "off", unit: null, category: null, liveness: false }] };
    });

    // Standard: aus, auch für Geräte mit Schaltbarem
    await openDev("Deckenlicht Wohnzimmer");
    check(`[${tag}] Standard: kein Reiter "${T.tab}", auch beim Gerät mit Schaltbarem`, (await tabs()) === "ov,set,ent,magic,routine", await tabs());
    await closeDev();

    // Einstellungen: Abschnitt "Geräte im Panel", der Schalter steht unter "Deaktivierte Geräte anzeigen" und vor der Reiterleiste
    await tap(".gear-btn");
    await wait(`return !!r.querySelector("dialog.settings .set-sec")`);
    await tap('[data-set="section"][data-id="devices"]');
    await wait(`return !!r.querySelector('dialog.settings input[data-opt="show_tab_switches"]')`);
    check(`[${tag}] Schalter "${T.label}", standardmässig aus`, await ev(`const i = r.querySelector('dialog.settings input[data-opt="show_tab_switches"]'); const row = i.closest(".opt"); return !i.checked && row.textContent.includes(${JSON.stringify(T.label)})`));
    check(`[${tag}] Lage: direkt unter "${T.disabled}", vor der Reiterleiste (Integrationen, Typen, Geräte, Pro Gerät)`, await ev(`const q = (o) => r.querySelector('dialog.settings input[data-opt="' + o + '"]').closest(".opt"); const dis = q("show_disabled_devices"), sw = q("show_tab_switches"); const bar = r.querySelector("dialog.settings .sub-tabs"); return dis.nextElementSibling === sw && !!(sw.compareDocumentPosition(bar) & Node.DOCUMENT_POSITION_FOLLOWING)`));
    check(`[${tag}] einfacher Schalter: keine Zeile mit Unter-Schalter (Klasse "sub") darunter, anders als bei Routinen und Magic Push`, await ev(`const sw = r.querySelector('dialog.settings input[data-opt="show_tab_switches"]').closest(".opt"); return !sw.classList.contains("sub") && !sw.nextElementSibling?.classList.contains("sub")`));
    await tap('dialog.settings input[data-opt="show_tab_switches"]');
    check(`[${tag}] umgeschaltet: Entwurf an, noch nichts gespeichert`, await wait(`return r.querySelector('dialog.settings input[data-opt="show_tab_switches"]').checked`) && (await calls("device_panel/set_options")).length === 0);
    await p.evaluate(() => { window.__wsCalls = []; });
    await tap('dialog.settings [data-set="save"]');
    await wait(`return r.querySelector("dialog.settings .set-count.saved")`);
    const saved = await (async () => { for (let i = 0; i < 25; i++) { const o = (await calls("device_panel/set_options")).at(-1); if (o) return o.values; await p.waitForTimeout(200); } return null; })();
    check(`[${tag}] Speichern schickt show_tab_switches true`, saved && saved.show_tab_switches === true, JSON.stringify(saved));
    await tap('dialog.settings .dlg-actions [data-set="close"]');
    await wait(`return !r.querySelector("dialog.settings").open`);

    // An: Reiter an zweiter Stelle beim Gerät mit Schaltbarem, nicht beim Gerät ohne
    await ev(`return r.host._fetch().then(() => true)`);
    await openDev("Deckenlicht Wohnzimmer");
    check(`[${tag}] an: "${T.tab}" an zweiter Stelle beim Gerät mit Schaltbarem`, (await tabs()) === "ov,sw,set,ent,magic,routine", await tabs());
    await closeDev();
    await openDev("Temperatur Keller");
    check(`[${tag}] an: Gerät ohne Schaltbares bekommt keinen Reiter`, (await tabs()) === "ov,set,ent,magic,routine", await tabs());
    await closeDev();

    // Wieder aus: Reiter weg; ein Sprung in den verborgenen Reiter landet auf der Übersicht
    await p.evaluate(() => { window.__opts.show_tab_switches = false; });
    await ev(`return r.host._fetch().then(() => true)`);
    await ev(`r.host._devTab = "sw"`);
    await openDev("Deckenlicht Wohnzimmer");
    check(`[${tag}] wieder aus: kein Reiter, die Übersicht ist gewählt (verborgener Reiter "sw")`, (await tabs()) === "ov,set,ent,magic,routine" && (await ev(`return r.querySelector('dialog.device [data-tab="ov"]').classList.contains("on")`)));
    check(`[${tag}] keine JS-Fehler`, errors.length === 0, errors.join(" | "));
    await ctx.close();
  }
}
await b.close();
console.log(ok ? "ALL PASS" : "SOME FAILED");
process.exit(ok ? 0 : 1);
