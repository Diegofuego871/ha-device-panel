// Empfängergruppen (2.248.0): Kapitel ganz oben im Reiter "Allgemein" von "Überwachung und Meldungen" (zwei Knöpfe nebeneinander), ein Fenster für Liste
// (Suche, Filter Alle / Eigene / Home Assistant, Gruppen von Home Assistant nur lesbar) und Formular (Name mit Vorschau des Dienstnamens, Mitglieder),
// Fehler des Servers (Name vergeben), Bearbeiten (Name fest), Entfernen mit Rückfrage und im Einrichtungsassistenten (Schritt "Meldungen") eine Zeile, die
// dasselbe Fenster öffnet. Deutsch und Englisch, Desktop und Handy, echte Klicks und Tipps. Nur erfundene Daten.
import { chromium } from "playwright-core";
import { launchOptions, outDir } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const T = {
  de: { grp: "Empfängergruppen", target: "Ziel der Meldungen", none: "Keine Gruppen", one: "1 Gruppe", add: "Gruppe anlegen", all: "Alle Gruppen", more: "und 2 weitere von Home Assistant", titleAdd: "Gruppe anlegen", titleEdit: "Gruppe bearbeiten", taken: "Diesen Namen gibt es schon", delTitle: "Gruppe entfernen?", ha: "Home Assistant", wz: "Gruppen verwalten", blocks: ["Gruppen", "Dienste", "Entitäten"] },
  en: { grp: "Recipient groups", target: "Where notifications go", none: "No groups", one: "1 group", add: "Add group", all: "All groups", more: "and 2 more from Home Assistant", titleAdd: "Add group", titleEdit: "Edit group", taken: "This name already exists", delTitle: "Remove group?", ha: "Home Assistant", wz: "Manage groups", blocks: ["Groups", "Services", "Entities"] },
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
    const type = async (sel, value) => { const h = await handle(sel); await h.scrollIntoViewIfNeeded(); await h.fill(value); };
    const calls = () => p.evaluate(() => (window.__rgCalls || []).filter((m) => m.type !== "device_panel/recipient_groups").map((m) => m.type.replace("device_panel/", "")));
    const FORM = "dialog.rg-form-dlg";
    const LIST = "dialog.rg-dlg";
    await p.evaluate(() => { window.__rg = { own: [], ha: [], candidates: ["notify.mobile_app_handy_anna", "notify.mobile_app_handy_ben", "notify.mobile_app_ipad_kueche", "notify.fernseher"] }; window.__rgCalls = []; });

    // --- Kapitel ganz oben im Reiter "Allgemein"
    await tap(".gear-btn");
    await wait(`return !!r.querySelector("dialog.settings .set-sec")`);
    await tap('[data-set="section"][data-id="monitor"]');
    check(`[${tag}] Kapitel "${L.grp}" steht ganz oben im Reiter "Allgemein", vor "${L.target}"`, await wait(`return !!r.querySelector('[data-set="rg-open"]')`) && await ev(`const g = [...r.querySelectorAll(".mon-body > .mon-grp")]; return g[0]?.textContent.trim() === ${JSON.stringify(L.grp)} && g[1]?.textContent.trim() === ${JSON.stringify(L.target)}`), await ev(`return [...r.querySelectorAll(".mon-body > .mon-grp")].map((g) => g.textContent.trim()).slice(0, 3).join(" | ")`));
    check(`[${tag}] ohne Gruppen: "${L.none}", Knöpfe "${L.add}" und "${L.all}"`, (await text(".rg-sum")).includes(L.none) && (await text('[data-set="rg-add"]')).includes(L.add) && (await text('[data-set="rg-open"]')).includes(L.all));
    check(`[${tag}] beide Knöpfe nebeneinander (eine Zeile), Text nicht abgeschnitten`, await ev(`const a = r.querySelector('[data-set="rg-add"]').getBoundingClientRect(), c = r.querySelector('[data-set="rg-open"]').getBoundingClientRect(); const ok = (el) => el.scrollWidth <= el.clientWidth + 1; return Math.abs(a.top - c.top) < 4 && c.left >= a.right - 1 && c.right <= r.querySelector(".rg-sum").getBoundingClientRect().right + 1 && ok(r.querySelector('[data-set="rg-add"]')) && ok(r.querySelector('[data-set="rg-open"]'))`));
    await ev(`r.querySelector(".rg-sum").scrollIntoView({ block: "center" })`);
    await p.screenshot({ path: `${outDir}/rg-chapter-${tag.replace("/", "-")}.png` });

    // --- Formular: Name mit Vorschau, Mitglieder
    await tap('[data-set="rg-add"]');
    check(`[${tag}] Formular "${L.titleAdd}" öffnet, Speichern gesperrt ohne Namen`, await wait(`return r.querySelector('${FORM}')?.open`) && (await text(`${FORM} h2`)) === L.titleAdd && await ev(`return r.querySelector('${FORM} [data-rg="save"]').disabled`));
    await type(`${FORM} [data-rg="f-name"]`, "Mama & Papa");
    check(`[${tag}] Vorschau des Dienstnamens: notify.mama_papa, Speichern frei`, (await text(`${FORM} [data-rg-prev]`)).includes("notify.mama_papa") && await ev(`return !r.querySelector('${FORM} [data-rg="save"]').disabled`), await text(`${FORM} [data-rg-prev]`));
    await type(`${FORM} [data-rg="f-name"]`, "!!!");
    check(`[${tag}] Name ohne Buchstabe oder Ziffer: keine Vorschau, Speichern gesperrt`, await ev(`return r.querySelector('${FORM} [data-rg="save"]').disabled && !r.querySelector('${FORM} [data-rg-prev]').textContent.includes("notify.")`));
    await type(`${FORM} [data-rg="f-name"]`, "Nachtwache");
    await ev(`const s = r.querySelector('${FORM} [data-rg="f-add"]'); s.value = "notify.mobile_app_handy_anna"; s.dispatchEvent(new Event("change", { bubbles: true }))`);
    await ev(`const s = r.querySelector('${FORM} [data-rg="f-add"]'); s.value = "notify.mobile_app_handy_ben"; s.dispatchEvent(new Event("change", { bubbles: true }))`);
    check(`[${tag}] zwei Mitglieder als Marken mit x, die Auswahl bietet sie nicht mehr an`, await ev(`const pills = [...r.querySelectorAll('${FORM} .rg-chosen .rg-pill')].map((x) => x.textContent.trim()); const opts = [...r.querySelectorAll('${FORM} [data-rg="f-add"] option')].map((o) => o.value); return pills.join() === "Handy Anna,Handy Ben" && !opts.includes("notify.mobile_app_handy_anna") && opts.includes("notify.fernseher")`));
    check(`[${tag}] Auswahl der Mitglieder: nur der Name, keine Kennung in Klammern (Tooltip mit der Kennung)`, await ev(`const o = [...r.querySelectorAll('${FORM} [data-rg="f-add"] option')].filter((x) => x.value); return o.length >= 2 && o.every((x) => !x.textContent.includes("(") && x.title === x.value) && o.some((x) => x.textContent === "Ipad Kueche")`));
    check(`[${tag}] Name bleibt beim Wählen der Mitglieder stehen`, await ev(`return r.querySelector('${FORM} [data-rg="f-name"]').value === "Nachtwache"`));
    await p.screenshot({ path: `${outDir}/rg-form-${tag.replace("/", "-")}.png` });
    await tap(`${FORM} [data-rg="save"]`);
    check(`[${tag}] gespeichert: Fenster zu, Aufruf recipient_group_add, Kapitel zeigt "${L.one}"`, await wait(`return !r.querySelector('${FORM}').open`) && (await calls()).join() === "recipient_group_add" && await wait(`return r.querySelector(".rg-sum")?.textContent.includes(${JSON.stringify(L.one)})`));

    check(`[${tag}] die neue Gruppe steht sofort in der Auswahl "Ziel" (ohne die Einstellungen neu zu öffnen)`, await wait(`const s = r.querySelector('dialog.settings select[data-opt="notify_service"]'); return !!s && [...s.options].some((o) => o.value === "notify.nachtwache")`));

    check(`[${tag}] Auswahl "Ziel": Einträge ohne Vorsatz "notify.", Blöcke ${L.blocks.join(" / ")}, die eigene Gruppe zuoberst (Tooltip mit voller Kennung)`, await ev(`const s = r.querySelector('dialog.settings select[data-opt="notify_service"]'); const blocks = [...s.querySelectorAll("optgroup")].map((g) => g.label); const first = s.querySelector("optgroup option"); return [...s.options].length > 3 && [...s.options].every((o) => !o.textContent.startsWith("notify.")) && JSON.stringify(blocks) === JSON.stringify(${JSON.stringify(L.blocks)}) && first.value === "notify.nachtwache" && first.textContent === "nachtwache" && first.title === "notify.nachtwache"`), await ev(`return [...r.querySelectorAll('dialog.settings select[data-opt="notify_service"] optgroup')].map((g) => g.label + ":" + g.children.length).join()`));

    // --- Doppelter Name: der Server lehnt ab, das Formular bleibt offen und nennt den Grund
    await tap('[data-set="rg-add"]');
    await wait(`return r.querySelector('${FORM}')?.open`);
    await type(`${FORM} [data-rg="f-name"]`, "nachtwache");
    await tap(`${FORM} [data-rg="save"]`);
    check(`[${tag}] Name vergeben: Fehlertext, Formular bleibt offen, Eingabe bleibt`, await wait(`return r.querySelector('${FORM} [data-rg-err]')?.textContent.includes(${JSON.stringify(L.taken)})`) && await ev(`return r.querySelector('${FORM}').open && r.querySelector('${FORM} [data-rg="f-name"]').value === "nachtwache"`));
    await tap(`${FORM} [data-rg="f-close"]`);
    await wait(`return !r.querySelector('${FORM}').open`);

    // --- Liste: eigene Gruppe, Gruppen von Home Assistant nur lesbar, Filter, Suche
    await p.evaluate(() => { window.__rg.ha = [{ name: "alle_handys", service: "notify.alle_handys", members: ["notify.mobile_app_handy_anna", "notify.mobile_app_handy_ben", "notify.fernseher"] }, { name: "wohnzimmer", service: "notify.wohnzimmer", members: ["notify.fernseher"] }]; });
    await tap('[data-set="rg-open"]');
    check(`[${tag}] Liste öffnet mit Titel "${L.grp}", drei Zeilen (1 eigene, 2 von Home Assistant)`, await wait(`return r.querySelector('${LIST}')?.open && r.querySelectorAll('${LIST} .rg-row:not(.rg-head)').length === 3`) && (await text(`${LIST} h2`)) === L.grp);
    check(`[${tag}] Kapitel dahinter: "${L.more}"`, (await text(".rg-sum")).includes(L.more), await text(".rg-sum"));
    check(`[${tag}] eigene Gruppe: Dienst notify.nachtwache, Marken Handy Anna und Handy Ben, Knöpfe Bearbeiten und Entfernen`, await ev(`const row = r.querySelector('${LIST} .rg-row[data-rg-row]:not(.ha)'); return row.querySelector(".rg-svc").textContent.trim() === "notify.nachtwache" && [...row.querySelectorAll(".rg-pill")].map((x) => x.textContent.trim()).join() === "Handy Anna,Handy Ben" && !!row.querySelector('[data-rg="edit"]') && !!row.querySelector('[data-rg="delete"]')`));
    check(`[${tag}] Gruppen von Home Assistant: Marke "${L.ha}", Schloss, keine Knöpfe zum Ändern`, await ev(`const rows = [...r.querySelectorAll('${LIST} .rg-row.ha')]; return rows.length === 2 && rows.every((x) => x.querySelector(".rg-brand")?.textContent.includes(${JSON.stringify(L.ha)}) && !!x.querySelector(".rg-lock") && !x.querySelector('[data-rg="edit"], [data-rg="delete"]'))`));
    check(`[${tag}] Filter mit Zahlen (Alle 3, Eigene 1, Home Assistant 2) als Reiterleiste mit Kapsel`, await ev(`const t = [...r.querySelectorAll('${LIST} .rg-filter .sub-tab')]; return t.map((x) => x.querySelector(".rg-t2").textContent).join() === "3,1,2" && !!r.querySelector('${LIST} .rg-filter .seg-pill')`));
    await tap(`${LIST} .rg-filter .sub-tab:nth-child(2)`);
    check(`[${tag}] Wechsel des Filters: die Kapsel gleitet zum neuen Reiter (Klasse "go"), springt nicht`, await wait(`const pill = r.querySelector('${LIST} .rg-filter .seg-pill'); return !!pill && pill.classList.contains("go")`, 600));
    check(`[${tag}] Filter "Eigene": nur die eigene Gruppe`, await ev(`return r.querySelectorAll('${LIST} .rg-row:not(.rg-head)').length === 1 && !r.querySelector('${LIST} .rg-row.ha')`));
    await tap(`${LIST} .rg-filter .sub-tab:nth-child(3)`);
    check(`[${tag}] Filter "Home Assistant": nur die zwei`, await ev(`return r.querySelectorAll('${LIST} .rg-row.ha').length === 2 && r.querySelectorAll('${LIST} .rg-row:not(.ha):not(.rg-head)').length === 0`));
    await tap(`${LIST} .rg-filter .sub-tab:nth-child(1)`);
    await type(`${LIST} [data-rg="search"]`, "wohnzimmer");
    check(`[${tag}] Suche "wohnzimmer": eine Zeile`, await ev(`return r.querySelectorAll('${LIST} .rg-row:not(.rg-head)').length === 1 && r.querySelector('${LIST} .rg-row .rg-svc').textContent.trim() === "notify.wohnzimmer"`));
    await type(`${LIST} [data-rg="search"]`, "Handy Ben");
    check(`[${tag}] Suche nach einem Mitglied findet auch Gruppen, die es enthalten (2 Zeilen)`, await ev(`return r.querySelectorAll('${LIST} .rg-row:not(.rg-head)').length === 2`));
    await type(`${LIST} [data-rg="search"]`, "");
    await p.screenshot({ path: `${outDir}/rg-list-${tag.replace("/", "-")}.png` });

    // --- Bearbeiten: der Name ist fest, ein Mitglied weg, gespeichert (update mit group_id)
    await tap(`${LIST} .rg-row:not(.ha) [data-rg="edit"]`);
    check(`[${tag}] Bearbeiten: Titel "${L.titleEdit}", Name gesperrt (schreibgeschützt), Mitglieder da`, await wait(`return r.querySelector('${FORM}')?.open`) && (await text(`${FORM} h2`)) === L.titleEdit && await ev(`return r.querySelector('${FORM} [data-rg="f-name"]').readOnly && r.querySelectorAll('${FORM} .rg-chosen .rg-pill').length === 2`));
    await tap(`${FORM} .rg-chosen .rg-pill:nth-child(1) [data-rg="rm"]`);
    check(`[${tag}] ein Mitglied entfernt: eine Marke`, await ev(`return r.querySelectorAll('${FORM} .rg-chosen .rg-pill').length === 1`));
    await tap(`${FORM} [data-rg="save"]`);
    await wait(`return !r.querySelector('${FORM}').open`);
    const saved = await p.evaluate(() => window.__rgCalls.filter((m) => m.type === "device_panel/recipient_group_update").at(-1));
    check(`[${tag}] Aufruf recipient_group_update mit Kennung und einem Mitglied`, saved && saved.group_id && JSON.stringify(saved.members) === JSON.stringify(["notify.mobile_app_handy_ben"]), JSON.stringify(saved));

    // --- Entfernen mit Rückfrage
    await tap(`${LIST} .rg-row:not(.ha) [data-rg="delete"]`);
    check(`[${tag}] Rückfrage "${L.delTitle}" vor dem Entfernen`, await wait(`return !!r.querySelector('dialog.dd-dlg, .dd-card')`) && (await text(".dd-card b")) === L.delTitle, await text(".dd-card b"));
    await ev(`r.querySelector(".dd-card .dlg-btn.primary, .dd-card [data-dd='yes'], .dd-card button:last-of-type").click()`);
    check(`[${tag}] nach dem Entfernen fehlt sie auch in der Auswahl "Ziel"`, await wait(`const s = r.querySelector('dialog.settings select[data-opt="notify_service"]'); return !!s && ![...s.options].some((o) => o.value === "notify.nachtwache")`));
    check(`[${tag}] entfernt: in der Liste nur noch die zwei von Home Assistant`, await wait(`return r.querySelectorAll('${LIST} .rg-row:not(.rg-head)').length === 2 && r.querySelectorAll('${LIST} .rg-row.ha').length === 2`) && (await calls()).includes("recipient_group_remove"));
    await ev(`for (const d of r.querySelectorAll("dialog[open]")) if (!d.classList.contains("settings")) d.close()`);

    // --- Einrichtungsassistent: Schritt "Meldungen" mit der Zeile ganz oben; dasselbe Fenster, die Auswahl des Ziels bekommt neue Gruppen
    await ev(`r.querySelector("dialog.settings").close()`);
    await p.evaluate(() => { window.__rg.own = []; });
    await ev(`r.host._wizard.open("settings")`);
    await wait(`return !!r.host._wizard.s && !r.host._wizard.s.loading && r.host._wizard.s.step === "welcome"`);
    await tap('dialog.wizard-dlg [data-wz="start"]');
    for (const st of ["types", "devices", "messages"]) {
      await tap('dialog.wizard-dlg [data-wz="next"]');
      await wait(`return r.host._wizard.s.step === ${JSON.stringify(st)}`);
    }
    check(`[${tag}] Schritt "Meldungen": ganz oben die Zeile "${L.grp}" mit Knopf "${L.wz}", noch vor der Überschrift`, await ev(`const body = r.querySelector("dialog.wizard-dlg [data-wz-body]"); const first = body.firstElementChild; return first.classList.contains("wz-rg") && first.querySelector('[data-wz="rgroups"]').textContent.includes(${JSON.stringify(L.wz)}) && first.textContent.includes(${JSON.stringify(L.grp)})`));
    await p.screenshot({ path: `${outDir}/rg-wizard-row-${tag.replace("/", "-")}.png` });
    await tap('dialog.wizard-dlg [data-wz="rgroups"]');
    check(`[${tag}] der Knopf öffnet dasselbe Fenster wie die Einstellungen (Liste "${L.grp}")`, await wait(`return r.querySelector('${LIST}')?.open`) && (await text(`${LIST} h2`)) === L.grp);
    await tap(`${LIST} [data-rg="add"], ${LIST} .dlg-actions [data-rg="add"]`);
    await wait(`return r.querySelector('${FORM}')?.open`);
    await type(`${FORM} [data-rg="f-name"]`, "Eltern");
    await ev(`const s = r.querySelector('${FORM} [data-rg="f-add"]'); s.value = "notify.mobile_app_handy_anna"; s.dispatchEvent(new Event("change", { bubbles: true }))`);
    await tap(`${FORM} [data-rg="save"]`);
    check(`[${tag}] neue Gruppe: die Auswahl "Ziel" im Assistenten bietet notify.eltern an`, await wait(`return [...r.querySelectorAll('dialog.wizard-dlg select[data-wz-target] option')].some((o) => o.value === "notify.eltern")`));
    await p.screenshot({ path: `${outDir}/rg-wizard-${tag.replace("/", "-")}.png` });
    await ev(`for (const d of r.querySelectorAll("dialog[open]")) if (!d.classList.contains("wizard-dlg")) d.close()`);
    check(`[${tag}] nach dem Schliessen steht der Assistent noch auf "Meldungen"`, await ev(`return r.host._wizard.s.step === "messages" && r.querySelector("dialog.wizard-dlg").open`));
    check(`[${tag}] keine JS-Fehler`, errors.length === 0, errors.join(" | "));
    await ctx.close();
  }
}
await b.close();
console.log(ok ? "ALL PASS" : "SOME FAILED");
process.exit(ok ? 0 : 1);
