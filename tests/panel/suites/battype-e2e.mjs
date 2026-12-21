// Batterietyp (2.263.0, Issue #10): Spalte bzw. Kartenfeld standardmässig aus; der Filter-Chip erscheint erst mit der Spalte; Filter nach Typ;
// Kachel in der Übersicht mit Herkunft; eigenes Feld im Reiter Einstellungen › Batterie (Battery-Notes-Wert als Platzhalter, eigener Wert gilt zuerst,
// leer = zurück); Kachel "Zuletzt gemeldet" kommt gleich mit Inhalt (sonst wächst sie nachträglich, WebKit hinterlässt Linien). Deutsch und Englisch, Desktop und Handy.
import { chromium } from "playwright-core";
import { launchOptions, savePending } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const T = {
  de: { tile: "Batterietyp", own: "eigener Wert", bn: "aus Battery Notes", seen: "Zuletzt gemeldet", col: "Batterietyp", lib: "aus der öffentlichen Bibliothek", libPill: "Öffentliche Bibliothek", akku: "2× Akku", akkuOne: "Akku", libBtn: "Bibliothek durchsuchen", sw: "Öffentliche Bibliothek", stale: "Letzter Abruf fehlgeschlagen (HTTP 404); es gilt der Stand vom", off: "Aus: kein Abruf" },
  en: { tile: "Battery type", own: "own value", bn: "from Battery Notes", seen: "Last reported", col: "Battery type", lib: "from the public library", libPill: "Public library", akku: "2× Rechargeable", akkuOne: "Rechargeable", libBtn: "Search the library", sw: "Public library", stale: "Last download failed (HTTP 404); the version of", off: "Off: nothing is downloaded" },
};
for (const lang of ["de", "en"]) {
  const L = T[lang];
  for (const mobile of [false, true]) {
    const tag = `${lang}/${mobile ? "mobile" : "desktop"}`;
    const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1400, height: 900 } });
    const p = await ctx.newPage();
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=${lang}&theme=dark`);
    const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
    const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
    const handle = async (sel) => (await f.evaluateHandle(new Function(`return ${R}.querySelector(${JSON.stringify(sel)})`))).asElement();
    const tap = async (sel) => { const h = await handle(sel); if (!h) throw new Error("fehlt: " + sel); await h.scrollIntoViewIfNeeded(); if (mobile) await h.tap(); else await h.click(); };
    const wait = (code, ms = 5000) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: ms }).then(() => true, () => false);
    const text = (s) => ev(`return (r.querySelector(${JSON.stringify(s)})?.innerText || "").replace(/\\s+/g," ").trim()`);
    const calls = async () => { await savePending(f, R); return p.evaluate(() => window.__wsCalls.filter((m) => m.type === "device_panel/set_device_settings").map(({ type, id, ...rest }) => rest)); };
    const total = await ev(`return r.querySelectorAll(".dev").length`);

    // Standard: keine Spalte, kein Chip
    check(`[${tag}] Standard: kein Filter-Chip "Batterietyp"`, !(await ev(`return !!r.querySelector(".chips [data-bt-open]")`)));
    if (!mobile) check(`[${tag}] Standard: keine Spalte "${L.col}"`, !(await ev(`return [...r.querySelectorAll("thead th")].some((t) => t.textContent.trim() === ${JSON.stringify(L.col)})`)));
    // Spalte bzw. Kartenfeld einschalten (Dialog "Anpassen" bzw. Blatt "Ansicht")
    const S = "dialog.settings";
    await tap(mobile ? ".sort-btn" : ".view-btn");
    await wait(`return r.querySelector("${S}").open`);
    await tap(`${S} [data-vtoggle="${mobile ? "fields" : "cols"}"][data-key="battype"]`);
    await tap(`${S} [data-set="save"]`);
    await wait(`return r.querySelector("${S} .set-count.saved")`);
    await tap(`${S} .dlg-actions [data-set="close"]`);
    await wait(`return !r.querySelector("${S}").open`);
    check(`[${tag}] mit ${mobile ? "Kartenfeld" : "Spalte"}: Chip "Batterietyp" erscheint`, await wait(`return !!r.querySelector(".chips [data-bt-open]")`));
    if (!mobile) {
      check(`[${tag}] Spalte "${L.col}" zeigt den Typ (b: CR2032, i: 4× AA)`, await wait(`const h = [...r.querySelectorAll("thead th")].findIndex((t) => t.textContent.trim() === ${JSON.stringify(L.col)}); if (h < 0) return false; const cell = (id) => r.querySelector('tr.dev[data-open="' + id + '"]')?.children[h]?.textContent.trim(); return cell("b") === "CR2032" && cell("i") === "4× AA"`));
    } else {
      check(`[${tag}] Karte zeigt den Typ`, await wait(`return [...r.querySelectorAll('.dev[data-open="i"] *')].some((x) => x.children.length === 0 && x.textContent.includes("4× AA"))`));
    }
    // Filter: CR2032
    await tap(".chips [data-bt-open]");
    check(`[${tag}] Auswahl der Batterietypen offen, mit CR2032 und 4× AA`, await wait(`return !!r.querySelector('[data-area="CR2032"]') && !!r.querySelector('[data-area="4× AA"]')`));
    await tap('[data-area="CR2032"]');
    await ev(`r.host._closeAreas()`);
    check(`[${tag}] gefiltert: nur Geräte mit CR2032 (b, e)`, await wait(`const ids = [...r.querySelectorAll(".dev")].map((x) => x.dataset.open).sort().join(); return ids === "b,e"`), await ev(`return [...r.querySelectorAll(".dev")].map((x) => x.dataset.open).join()`));
    check(`[${tag}] Chip zeigt den Typ und die Zahl`, /CR2032\s*2/.test(await text(".chips .chip.bt.on")), await text(".chips .chip.bt.on"));
    await tap(".chips [data-bt-clear]");
    check(`[${tag}] Filter aufgehoben: alle Geräte wieder da`, await wait(`return r.querySelectorAll(".dev").length === ${total}`));

    // Gerät b: Kachel "Batterietyp" (Battery Notes), "Zuletzt gemeldet" sofort mit Inhalt
    const D = "dialog.device";
    await ev(`r.host._openDevice("b")`);
    await wait(`return r.querySelector('${D} [data-tab="set"]')`);
    const tile = (k) => `const t = [...r.querySelectorAll("${D} .tiles .tile")].find((x) => x.querySelector(".tile-k")?.textContent === ${JSON.stringify(k)});`;
    check(`[${tag}] Kachel "${L.tile}": CR2032, ${L.bn}`, await wait(`${tile(L.tile)} return !!t && t.textContent.includes("CR2032") && t.textContent.includes(${JSON.stringify(L.bn)})`));
    check(`[${tag}] Kachel "${L.seen}" mit Inhalt im ersten HTML`, await ev(`${tile(L.seen)} return !!t && t.querySelector("[data-seen-v]").textContent.trim().length > 0`));
    // Feld im Reiter Einstellungen › Batterie
    await tap(`${D} [data-tab="set"]`);
    await tap(`${D} [data-stab="bat"]`);
    const F = `${D} input[data-dlg="dev-bat-type"]`;
    check(`[${tag}] Feld: leer, Platzhalter CR2032 (Battery Notes), Herkunft "Battery Notes"`, (await wait(`const i = r.querySelector('${F}'); return !!i && i.value === "" && i.placeholder === "CR2032"`)) && (await text(`${D} .opt:has(input[data-dlg=dev-bat-type]) .opt-origin`)).includes("Battery Notes"));
    await (await handle(F)).fill("  CR2450 ");
    await (await handle(F)).press("Tab");
    const c1 = await calls();
    check(`[${tag}] eigener Wert gespeichert (ohne Leerzeichen)`, c1.some((x) => x.battery_type === "CR2450"), JSON.stringify(c1));
    check(`[${tag}] Herkunft: Pille "Gerät" (eigener Wert), daneben der Wert von Battery Notes`, await wait(`const o = r.querySelector("${D} .opt:has(input[data-dlg=dev-bat-type]) .opt-origin"); return !!o?.querySelector(".origin.own") && o.textContent.includes("CR2032")`));
    await tap(`${D} [data-tab="ov"]`);
    check(`[${tag}] Kachel: CR2450, ${L.own}`, await wait(`${tile(L.tile)} return !!t && t.textContent.includes("CR2450") && t.textContent.includes(${JSON.stringify(L.own)})`));
    // Leer: zurück zu Battery Notes
    await tap(`${D} [data-tab="set"]`);
    await tap(`${D} [data-stab="bat"]`);
    await (await handle(F)).fill("");
    await (await handle(F)).press("Tab");
    check(`[${tag}] leeres Feld: null gesendet, Kachel wieder CR2032 aus Battery Notes`, (await calls()).some((x) => x.battery_type === null) && (await (async () => { await tap(`${D} [data-tab="ov"]`); return wait(`${tile(L.tile)} return !!t && t.textContent.includes("CR2032") && t.textContent.includes(${JSON.stringify(L.bn)})`); })()));
    await ev(`r.host._closeDevice?.()`);

    // Bibliothek von Battery Notes (2.264.0): dritte Quelle, nur ohne Battery Notes; "Rechargeable" heisst "Akku"
    await p.evaluate(() => { window.__batTypeLib = { a: "2× Rechargeable", b: "CR2450" }; });
    await ev(`return r.host._fetch(true)`);
    await ev(`r.host._openDevice("a")`);
    await wait(`return r.querySelector('${D} [data-tab="set"]')`);
    check(`[${tag}] Kachel aus der Bibliothek: "${L.akku}", ${L.lib}`, await wait(`${tile(L.tile)} return !!t && t.textContent.includes(${JSON.stringify(L.akku)}) && t.textContent.includes(${JSON.stringify(L.lib)})`));
    await tap(`${D} [data-tab="set"]`);
    await tap(`${D} [data-stab="bat"]`);
    check(`[${tag}] Feld: Platzhalter aus der Bibliothek, Pille "${L.libPill}"`, (await wait(`const i = r.querySelector('${F}'); return !!i && i.value === "" && i.placeholder === ${JSON.stringify(L.akku)}`)) && (await text(`${D} .opt:has(input[data-dlg=dev-bat-type]) .opt-origin`)).startsWith(L.libPill));
    await ev(`r.host._closeDevice?.()`);
    // Battery Notes geht vor (Gerät b: CR2032 aus Battery Notes, CR2450 in der Bibliothek)
    await ev(`r.host._openDevice("b")`);
    check(`[${tag}] Battery Notes vor der Bibliothek`, await wait(`${tile(L.tile)} return !!t && t.textContent.includes("CR2032") && t.textContent.includes(${JSON.stringify(L.bn)})`));
    await ev(`r.host._closeDevice?.()`);
    // Bibliothek durchsuchen (2.267.0): Dropdown unter dem Feld, vorbelegt mit dem Hersteller, Auswahl setzt den eigenen Wert
    await ev(`r.host._openDevice("a")`);
    await wait(`return r.querySelector('${D} [data-tab="set"]')`);
    await tap(`${D} [data-tab="set"]`);
    await tap(`${D} [data-stab="bat"]`);
    const Q = `${D} input[data-dlg="bt-lib-q"]`;
    const rows = () => ev(`return [...r.querySelectorAll("${D} .bt-lib-row")].map((x) => x.textContent.replace(/\\s+/g, " ").trim())`);
    check(`[${tag}] Knopf "${L.libBtn}" unter dem Feld, zu`, (await text(`${D} [data-dlg="bt-lib-toggle"]`)) === L.libBtn && !(await ev(`return !!r.querySelector('${Q}')`)));
    await tap(`${D} [data-dlg="bt-lib-toggle"]`);
    check(`[${tag}] aufgeklappt: Suchfeld mit Hersteller "Beispiel AG", Treffer des Herstellers`, (await wait(`return r.querySelector('${Q}')?.value === "Beispiel AG" && r.querySelectorAll("${D} .bt-lib-row").length === 2`)), JSON.stringify(await rows()));
    check(`[${tag}] Suchfeld nach Regel (list-search, X zum Leeren)`, await ev(`const l = r.querySelector('${Q}').closest("label"); return l.classList.contains("list-search") && !!l.querySelector("[data-fc]") && !l.querySelector("[data-fc]").hidden`));
    await (await handle(Q)).fill("thermo");
    check(`[${tag}] Suche "thermo": ein Treffer, 2× AA, Modell-ID und Hardware`, await wait(`const x = [...r.querySelectorAll("${D} .bt-lib-row")]; return x.length === 1 && x[0].textContent.includes("2× AA") && x[0].textContent.includes("BT-T2")`), JSON.stringify(await rows()));
    await (await handle(Q)).fill("gibtsnicht");
    check(`[${tag}] nichts gefunden: Hinweis`, await wait(`return !r.querySelector("${D} .bt-lib-row") && !!r.querySelector("${D} .bt-lib-note")`));
    await (await handle(Q)).fill("saugroboter");
    check(`[${tag}] Akku-Eintrag zeigt "${L.akkuOne}"`, await wait(`return (r.querySelector("${D} .bt-lib-type")?.textContent || "") === ${JSON.stringify(L.akkuOne)}`));
    await (await handle(Q)).fill("thermo");
    await wait(`return r.querySelectorAll("${D} .bt-lib-row").length === 1 && r.querySelector("${D} .bt-lib-row").textContent.includes("2× AA")`);
    await tap(`${D} .bt-lib-row`);
    const c2 = await calls();
    check(`[${tag}] Auswahl: eigener Wert "2× AA" gespeichert, Dropdown zu, Feld zeigt ihn`, c2.some((x) => x.battery_type === "2× AA") && (await wait(`return !r.querySelector('${Q}') && r.querySelector('${F}')?.value === "2× AA"`)), JSON.stringify(c2.slice(-2)));
    await ev(`r.host._closeDevice?.()`);
    // Schalter in Überwachung und Meldungen › Batterie, über "Meldung"
    await tap(".gear-btn");
    await wait(`return !!r.querySelector("dialog.settings .set-sec")`);
    await tap('[data-set="section"][data-id="monitor"]');
    await tap('[data-set="tab"][data-key="battery"]');
    const SW = 'dialog.settings input[data-opt="battery_library"]';
    const short = () => ev(`return (r.querySelector('${SW}')?.closest(".opt")?.querySelector(".opt-short")?.textContent || "").replace(/\\s+/g, " ")`);
    check(`[${tag}] Schalter "${L.sw}" an (Standard), mit Stand der Bibliothek`, (await wait(`return r.querySelector('${SW}')?.checked === true`)) && /2[’',. ]?425/.test(await short()), await short());
    check(`[${tag}] Name des Schalters "${L.sw}"`, (await ev(`return r.querySelector('${SW}').closest(".opt").querySelector(".opt-label")?.textContent.trim()`)) === L.sw);
    check(`[${tag}] Schalter steht vor "Meldung"`, await ev(`const grps = [...r.querySelectorAll("dialog.settings .mon-grp")].map((g) => g.textContent); const o = r.querySelector('${SW}').closest(".opt"); const next = [...r.querySelectorAll("dialog.settings .mon-grp")].find((g) => o.compareDocumentPosition(g) & Node.DOCUMENT_POSITION_FOLLOWING); return grps.length > 1 && !!next && next.previousElementSibling === o`));
    // Störung mit altem Stand: Fehler und Datum, das weiter gilt (Einstellungen neu öffnen, damit der Stand neu kommt)
    await p.evaluate(() => { window.__batLib = { enabled: true, bn_installed: false, count: 2425, fetched: Date.now() / 1000 - 5 * 86400, error: "HTTP 404", failed_at: Date.now() / 1000 - 600 }; });
    await tap('dialog.settings .dlg-actions [data-set="close"]');
    await wait(`return !r.querySelector("dialog.settings").open`);
    await tap(".gear-btn");
    await wait(`return !!r.querySelector("dialog.settings .set-sec")`);
    if (!(await ev(`return r.querySelector('[data-set="section"][data-id="monitor"]').getAttribute("aria-expanded") === "true"`))) await tap('[data-set="section"][data-id="monitor"]');
    await tap('[data-set="tab"][data-key="battery"]');
    check(`[${tag}] Störung: "${L.stale} …"`, await wait(`return (r.querySelector('${SW}')?.closest(".opt")?.querySelector(".opt-short")?.textContent || "").includes(${JSON.stringify(L.stale)})`), await short());
    await p.evaluate(() => { window.__batLib = undefined; });
    await tap(SW);
    check(`[${tag}] ausgeschaltet: Hinweis "${L.off}"`, (await short()).startsWith(L.off), await short());
    await tap('dialog.settings [data-set="save"]');
    check(`[${tag}] gespeichert: battery_library false`, await (async () => { for (let i = 0; i < 30; i++) { const c = await p.evaluate(() => window.__wsCalls.filter((m) => m.type === "device_panel/set_options").map((m) => m.values.battery_library)); if (c.includes(false)) return true; await p.waitForTimeout(100); } return false; })());
    await tap('dialog.settings .dlg-actions [data-set="close"]');
    await ev(`return r.host._fetch(true)`);
    await ev(`r.host._openDevice("a")`);
    check(`[${tag}] ohne Bibliothek: Kachel "nicht angegeben"`, await wait(`${tile(L.tile)} return !!t && !t.textContent.includes(${JSON.stringify(L.akku)})`));
    check(`[${tag}] keine Fehler`, errors.length === 0, errors.join("|"));
    await ctx.close();
  }
}
await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
