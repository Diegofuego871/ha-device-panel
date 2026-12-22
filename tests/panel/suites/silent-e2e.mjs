// "Ausfall bei Stille" auf allen vier Ebenen (2.252.0, Issue #9): Gerät > Label > Integration > global, dazu die Kachel und die Spalte
// "Zuletzt gemeldet". Geräte-Popup (Standard/An/Aus, Zahl und Einheit, Bereich), global (Schalter), Integrationsdetail, Übersicht der eigenen
// Werte und Zurücksetzen. Echte Klicks und Tastatur; DE/EN, Desktop/Handy. Simulator: Gerät e (zha).
import { chromium } from "playwright-core";
import { launchOptions, savePending } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;

const TEXT = {
  de: { glob: "Globaler Wert (aus)", integ: "Wie Integration (12 Stunden)", label: "Ausfall bei Stille", day: "Tage", range: "Erlaubt: 10 Minuten bis 12 Monate", ago: "vor", tile: "Zuletzt gemeldet", diff: "Stille 2 Tage", std: "Standard (2 Monate)", ovr: "3 Stunden" },
  en: { glob: "Global value (off)", integ: "Same as integration (12 hours)", label: "Offline when silent", day: "Days", range: "Allowed: 10 minutes to 12 months", ago: "ago", tile: "Last reported", diff: "Silence 2 days", std: "Default (2 months)", ovr: "3 hours" },
};

for (const lang of ["de", "en"]) {
  const T = TEXT[lang];
  for (const mobile of [false, true]) {
    const tag = `${lang}/${mobile ? "mobile" : "desktop"}`;
    const ctx = await b.newContext(mobile
      ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
      : { viewport: { width: 1400, height: 900 } });
    const p = await ctx.newPage();
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=${lang}&theme=light`);
    const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`));
    const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
    const handle = async (sel) => (await f.evaluateHandle(new Function(`return ${R}.querySelector(${JSON.stringify(sel)})`))).asElement();
    const wait = (code) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: 5000 }).then(() => true, () => false);
    const tap = async (sel) => { const h = await handle(sel); if (!h) throw new Error("fehlt: " + sel); await h.scrollIntoViewIfNeeded(); if (mobile) await h.tap(); else await h.click(); };
    const calls = async () => { await savePending(f, R); return p.evaluate(() => window.__wsCalls.filter((m) => m.type === "device_panel/set_device_settings").map(({ type, ...rest }) => rest)); };
    const dev = (id) => `r.host._devices.find((d) => d.id === ${JSON.stringify(id)})`;
    const openDev = async (id, settings = true) => {
      await ev(`r.host._openDevice(${JSON.stringify(id)})`);
      await wait(`return r.querySelector("dialog.device")?.open && r.querySelector('dialog.device [data-tab="set"]')`);
      if (!settings) return;
      await tap('dialog.device [data-tab="set"]');
      await wait(`return r.querySelector('select[data-dlg="dev-silent"]')`);
    };
    const closeDev = async () => { await tap('dialog.device [data-dlg="close"]'); await wait(`return !r.querySelector("dialog.device").open`); };
    const refetch = async () => { await ev(`r.host._fetch(true)`); await wait(`return !!${dev("e")}`); };
    const optText = () => ev(`const s=r.querySelector('select[data-dlg="dev-silent"]'); return s.value + "|" + s.options[s.selectedIndex].textContent`);
    // Zahl ins Feld tippen (echte Tastatur), ohne das Feld zu verlassen
    const type = async (scope, text) => {
      await ev(`const i=r.querySelector('input[data-silent-n="${scope}"]'); i.scrollIntoView({block:"center"}); i.focus(); i.select()`);
      await p.keyboard.type(text);
    };
    const sub = (scope) => `r.querySelector('input[data-silent-n="${scope}"]')`;
    const unitOn = (scope) => ev(`return ${sub(scope)}?.closest(".sl-sub").querySelector(".sub-tab.on")?.dataset.key || null`);
    const errShown = (scope) => ev(`const e=${sub(scope)}?.closest(".sl-sub").nextElementSibling; return !!e && !e.hidden && getComputedStyle(e).display !== "none" ? e.textContent : ""`);

    // --- Kachel "Zuletzt gemeldet" in der Übersicht des Geräts (immer sichtbar)
    await p.evaluate(() => { window.__seen = { e: 5 * 3600 + 60 }; });
    await refetch();
    await openDev("e", false);
    const tile = await ev(`const t=r.querySelector("dialog.device .seen-tile"); return t ? t.querySelector(".tile-k").textContent + "|" + t.querySelector(".tile-v").textContent : ""`);
    check(`[${tag}] Kachel "${T.tile}" mit "${T.ago}" und genauer Zeit`, tile.startsWith(`${T.tile}|`) && tile.includes(T.ago) && tile.includes("5") && await ev(`return !!r.querySelector("dialog.device .seen-tile small")`), tile);
    // 2.254.2 (Bilder des Nutzers vom iPhone): der Fuss des Fensters hat keine Unschärfe mehr (vermutet wurde sie als Ursache der dunklen Linie; es war der Schatten der Reiterleiste, 2.267.1)
    // (Seit 2.261.1 am Handy ganz ohne Glas: der Fuss ist deckend, ohne Verlauf)
    check(`[${tag}] Fuss des Fensters ohne Unschärfe`, await ev(`const cs = getComputedStyle(r.querySelector("dialog.device .dlg-actions")); return (cs.backdropFilter === "none" || !cs.backdropFilter) && (cs.webkitBackdropFilter === "none" || !cs.webkitBackdropFilter)`));
    // 2.256.1: ändert sich nur die Zeit der letzten Meldung, baut sich das Fenster nicht neu auf; nur die Kachel wird nachgeführt
    await ev(`r.querySelector("dialog.device .dlg-head").__keep = 1`);
    await p.evaluate(() => { window.__seen = { e: 2 * 3600 + 60 }; });
    await refetch();
    await wait(`return /2/.test(r.querySelector("dialog.device .seen-tile .tile-v")?.textContent || "") && !/5/.test(r.querySelector("dialog.device .seen-tile .tile-v").firstChild?.textContent || "")`);
    const kept = await ev(`return { head: r.querySelector("dialog.device .dlg-head").__keep === 1, text: r.querySelector("dialog.device .seen-tile .tile-v").textContent }`);
    check(`[${tag}] neue Zeit: nur die Kachel wird nachgeführt, das Fenster bleibt stehen`, kept.head && kept.text.includes(lang === "de" ? "2 Std." : "2 h"), JSON.stringify(kept));
    // 2.261.2: auch ein echter Neuaufbau (Reiter "Einstellungen": "Zuletzt gemeldet: vor …" steht im Fenster) ersetzt nicht mehr alles; die Zeilen bleiben
    // dieselben Elemente, nur der Text ändert sich (Fokus und Scrollposition bleiben)
    await ev(`r.host._devTab = "set"; r.host._renderDevice()`);
    await wait(`return !!r.querySelector("dialog.device .dev-set")`);
    await ev(`r.querySelector("dialog.device .dev-set").__keep = 1; r.querySelector("dialog.device .dlg-body").__keep = 1`);
    await p.evaluate(() => { window.__seen = { e: 3 * 3600 + 60 }; });
    await refetch();
    const morphOk = await wait(`return /3/.test(r.querySelector("dialog.device .dlg-body")?.textContent || "") && r.querySelector("dialog.device .dev-set")?.__keep === 1 && r.querySelector("dialog.device .dlg-body")?.__keep === 1`);
    check(`[${tag}] Einstellungen: neue Zeit ändert nur den Text, Zeilen und Körper bleiben dieselben Elemente`, morphOk);
    await ev(`r.host._devTab = "ov"; r.host._renderDevice()`);
    await wait(`return !!r.querySelector("dialog.device .seen-tile")`);
    // 2.256.0: die Kachel nennt die Entität nicht mehr (zwei Zeilen statt drei); ein Tipp führt zum Reiter "Entitäten", wo sie ruhig aufleuchtet
    const seenBtn = await ev(`const t = r.querySelector("dialog.device .seen-tile"); return { tag: t.tagName, by: !!t.querySelector(".seen-by"), smalls: t.querySelectorAll("small").length, arrow: !!t.querySelector(".cbtn"), entity: t.dataset.entity, text: t.querySelector(".tile-v").textContent }`);
    check(`[${tag}] Kachel ohne Namen der Entität, als Knopf mit Pfeil`, seenBtn.tag === "BUTTON" && !seenBtn.by && seenBtn.smalls === 1 && seenBtn.arrow && !/Batter/.test(seenBtn.text), JSON.stringify(seenBtn));
    await tap("dialog.device .seen-tile");
    await wait(`return !!r.querySelector("dialog.device li.entity.flash")`);
    const flash = await ev(`const rows = [...r.querySelectorAll("dialog.device li.entity.flash")]; const x = rows[0]; if (!x) return null; const b = x.getBoundingClientRect(), d = r.querySelector("dialog.device").getBoundingClientRect(); return { n: rows.length, entity: x.dataset.entity, anim: getComputedStyle(x).animationName, tab: r.host._devTab, visible: b.top >= d.top && b.bottom <= d.bottom }`);
    check(`[${tag}] Tipp: Reiter "Entitäten", die Entität leuchtet auf und ist im Bild`, flash && flash.n === 1 && flash.entity === seenBtn.entity && flash.anim === "ent-flash" && flash.tab === "ent" && flash.visible, JSON.stringify(flash));
    await p.waitForTimeout(3000);
    check(`[${tag}] das Aufleuchten endet von selbst`, await ev(`return !r.querySelector("dialog.device li.entity.flash")`));
    await closeDev();

    // --- Gerät: Standard global (aus), An beginnt bei einem Tag, Einheit als Reiterleiste mit Kapsel
    await openDev("e");
    check(`[${tag}] Standard: globaler Wert (aus)`, (await optText()) === `default|${T.glob}`, await optText());
    check(`[${tag}] Beschriftung "${T.label}"`, (await ev(`return r.querySelector('select[data-dlg="dev-silent"]').closest(".opt").querySelector(".opt-label").textContent`)) === T.label);
    check(`[${tag}] aus: keine Unterzeile`, await ev(`return !${sub("dev")}`));
    await (await handle('select[data-dlg="dev-silent"]')).selectOption("on");
    check(`[${tag}] An: Unterzeile mit 1 Tag`, await wait(`return ${sub("dev")}?.value === "1"`) && (await unitOn("dev")) === "day");
    check(`[${tag}] Einheit ist eine Reiterleiste mit Kapsel, Text "${T.day}"`, await wait(`return !!r.querySelector("dialog.device .sl-unit.sub-tabs > .seg-pill")`) && (await ev(`return r.querySelector('dialog.device .sl-unit .sub-tab.on').textContent`)) === T.day);
    check(`[${tag}] gesendet: 1440 Minuten`, (await calls()).at(-1).silent === 1440, JSON.stringify((await calls()).at(-1)));
    // 6 tippen, dann echte Wahl der Einheit "Stunden": der Klick geht nicht verloren, die Zahl bleibt
    await type("dev", "6");
    await tap('dialog.device .sl-unit [data-key="hour"]');
    check(`[${tag}] 6 Stunden: Entwurf 360, Feld 6, Einheit Stunden`, await wait(`return ${dev("e")}.silent_setting === 360 && ${sub("dev")}?.value === "6"`) && (await unitOn("dev")) === "hour");
    check(`[${tag}] gesendet: 360`, (await calls()).at(-1).silent === 360);
    check(`[${tag}] Herkunft "Gerät"`, await ev(`return !!r.querySelector('select[data-dlg="dev-silent"]').closest(".opt").querySelector(".origin.own")`));
    // Unter 10 Minuten: Fehler am Feld, der Entwurf bleibt beim letzten gültigen Wert
    await tap('dialog.device .sl-unit [data-key="min"]');
    check(`[${tag}] 6 Minuten sind zu kurz: Fehler, Entwurf bleibt 360`, (await errShown("dev")).startsWith(T.range) && await ev(`return ${dev("e")}.silent_setting === 360`), await errShown("dev"));
    const n0 = (await calls()).length;
    await type("dev", "45");
    check(`[${tag}] 45 Minuten: Fehler weg, Entwurf 45 (ohne Neuaufbau, Fokus bleibt)`, (await errShown("dev")) === "" && await ev(`return ${dev("e")}.silent_setting === 45 && r.activeElement === ${sub("dev")}`));
    check(`[${tag}] gesendet: 45`, (await calls()).length === n0 + 1 && (await calls()).at(-1).silent === 45, JSON.stringify((await calls()).at(-1)));
    // Aus für dieses Gerät, dann zurück auf Standard
    await (await handle('select[data-dlg="dev-silent"]')).selectOption("off");
    check(`[${tag}] Aus: 0 gesendet, keine Unterzeile`, (await calls()).at(-1).silent === 0 && await ev(`return !${sub("dev")}`));
    await (await handle('select[data-dlg="dev-silent"]')).selectOption("default");
    check(`[${tag}] Standard: null gesendet`, (await calls()).at(-1).silent === null && await wait(`return ${dev("e")}.silent_setting === null`));
    await closeDev();

    // --- Integration und Label: zha = 12 Stunden; Label "aus" geht vor
    await p.evaluate(() => { window.__opts.silent_after_integrations = { zha: 720 }; });
    await refetch();
    await wait(`return ${dev("e")}.silent_default.integration === "zha"`);
    await openDev("e");
    check(`[${tag}] Popup: "${T.integ}"`, (await optText()) === `default|${T.integ}`, await optText());
    await closeDev();
    await p.evaluate(() => {
      window.__labels = [{ id: "garage", name: "Garage" }];
      window.__devLabels = { e: ["garage"] };
      window.__opts.labels = ["garage"];
      window.__opts.silent_after_integrations = { zha: 720, "label:garage": 0 };
    });
    await refetch();
    check(`[${tag}] Label "aus" geht vor Integration`, await wait(`return ${dev("e")}.silent_default.integration === "label:garage" && ${dev("e")}.silent_after === 0`));
    await p.evaluate(() => { window.__devSettings.silent = { e: 180 }; window.__opts.silent_after_integrations = {}; window.__devLabels = {}; window.__opts.labels = []; });
    await refetch();
    check(`[${tag}] Gerät geht vor: 180`, await ev(`return ${dev("e")}.silent_after === 180`));

    // --- Global: Schalter (aus = Standard), an mit Zeit und Einheit; Bereich sperrt "Speichern"
    await tap(".gear-btn");
    await wait(`return !!r.querySelector("dialog.settings .set-sec")`);
    await tap('[data-set="section"][data-id="monitor"]');
    await tap('[data-set="tab"][data-key="outage"]');
    await wait(`return !!r.querySelector('input[data-silent-sw="global"]')`);
    check(`[${tag}] global: Schalter aus, keine Unterzeile`, await ev(`return !r.querySelector('input[data-silent-sw="global"]').checked && !${sub("global")}`));
    await ev(`r.querySelector('input[data-silent-sw="global"]').scrollIntoView({block:"center"})`);
    await tap('label.switch:has(input[data-silent-sw="global"])');
    check(`[${tag}] global an: 1 Tag im Entwurf`, await wait(`return r.host._settings.draft.silent_after === 1440 && ${sub("global")}?.value === "1"`) && (await unitOn("global")) === "day");
    await type("global", "13");
    await tap('dialog.settings .sl-unit [data-key="month"]');
    check(`[${tag}] 13 Monate: Fehler, Speichern gesperrt`, (await errShown("global")).startsWith(T.range) && await ev(`return r.querySelector('dialog.settings [data-set="save"]').disabled`));
    await type("global", "2");
    check(`[${tag}] 2 Monate: Entwurf 86400, Speichern frei`, await wait(`return r.host._settings.draft.silent_after === 86400 && !r.querySelector('dialog.settings [data-set="save"]').disabled`) && (await errShown("global")) === "");
    // Übersicht der eigenen Werte: Gerät e mit 3 Stunden, zurücksetzen
    const ovr = await ev(`const row=[...r.querySelectorAll('dialog.settings .ovr-row')].find((x) => x.querySelector('[data-key="silent:e"]')); return row ? row.querySelector(".ovr-val").textContent : ""`);
    check(`[${tag}] Übersicht nennt e mit "${T.ovr}"`, ovr.includes(T.ovr), ovr);
    await tap('dialog.settings [data-set="ovr-one"][data-key="silent:e"]');
    check(`[${tag}] zum Zurücksetzen vorgemerkt`, await wait(`return r.host._settings.resets.silent.has("e")`));

    // --- Integrationsdetail: Standard (2 Monate) / An / Aus, An beginnt beim globalen Wert
    await tap('[data-set="tab"][data-key="integ"]');
    await wait(`return !!r.querySelector(".ilist")`);
    await tap('[data-set="integ"][data-key="zha"]');
    await wait(`return !!r.querySelector('select[data-silent-mode="zha"]')`);
    const s0 = await ev(`const s=r.querySelector('select[data-silent-mode="zha"]'); return s.value + "|" + s.options[0].textContent`);
    check(`[${tag}] Integration: "${T.std}"`, s0 === `default|${T.std}`, s0);
    await (await handle('select[data-silent-mode="zha"]')).selectOption("on");
    check(`[${tag}] An: beginnt beim globalen Wert (2 Monate)`, await wait(`return r.host._settings.draft.silent_after_integrations?.zha === 86400 && ${sub("integ:zha")}?.value === "2"`) && (await unitOn("integ:zha")) === "month");
    await tap('dialog.settings .sl-unit [data-key="day"]');
    check(`[${tag}] 2 Tage: Entwurf 2880`, await wait(`return r.host._settings.draft.silent_after_integrations?.zha === 2880`) && (await unitOn("integ:zha")) === "day");
    check(`[${tag}] Herkunft "Eigene"`, await ev(`return !!r.querySelector('select[data-silent-mode="zha"]').closest(".opt").querySelector(".origin.own")`));
    await tap('[data-set="integ"][data-key=""]');
    await wait(`return !!r.querySelector(".ilist")`);
    const diff = await ev(`return (r.querySelector('.ilist-row[data-key="zha"] .ilist-diff')?.textContent || "").trim()`);
    check(`[${tag}] Liste nennt "${T.diff}"`, diff.includes(T.diff), diff);
    await tap('dialog.settings [data-set="save"]');
    await wait(`return r.querySelector(".set-count")?.classList.contains("saved")`);
    const so = await p.evaluate(() => window.__wsCalls.filter((m) => m.type === "device_panel/set_options").at(-1)?.values);
    check(`[${tag}] gespeichert: global 86400, zha 2880`, so?.silent_after === 86400 && so?.silent_after_integrations?.zha === 2880, JSON.stringify(so));
    const rs = await p.evaluate(() => window.__wsCalls.filter((m) => m.type === "device_panel/reset_device_settings").at(-1));
    check(`[${tag}] Gerät e zurückgesetzt`, JSON.stringify(rs?.silent) === '["e"]' && await p.evaluate(() => !("e" in window.__devSettings.silent)), JSON.stringify(rs));
    await tap('dialog.settings [data-set="close"]');
    await wait(`return !r.querySelector("dialog.settings").open`);

    // --- Spalte "Zuletzt gemeldet": als Standard ausgeblendet, einblendbar, sortierbar (Desktop: Tabelle)
    check(`[${tag}] Spalte ist als Standard ausgeblendet`, await ev(`return r.host._view.cols.some(([k, on]) => k === "seen" && on === false)`));
    if (!mobile) {
      await ev(`r.host._setView({ cols: r.host._view.cols.map(([k, on]) => [k, k === "seen" ? true : on]) })`);
      check(`[${tag}] eingeblendet: Spaltenkopf "${T.tile}"`, await wait(`return r.querySelector('th [data-sort="seen"]')?.textContent.trim() === ${JSON.stringify(T.tile)}`));
      await tap('th [data-sort="seen"]');
      await wait(`return r.host._view.sort === "seen"`);
      // Die Tabelle ist gruppiert (ausgefallen, instabil, online): die Sortierung gilt je Gruppe
      const order = await ev(`const t=(id) => { const d=r.host._devices.find((x) => x.id === id); return d.last_seen ? Date.parse(d.last_seen) : null; }; const groups=[]; for (const tr of r.querySelectorAll("tbody tr")) { if (tr.classList.contains("grp")) groups.push([]); else if (tr.classList.contains("dev")) (groups.at(-1) || groups[groups.push([]) - 1]).push(t(tr.dataset.open)); } const good=(ts) => { const known=ts.filter((x) => x !== null); const i=ts.indexOf(null); return known.every((x, k) => k === 0 || known[k - 1] <= x) && (i === -1 || ts.slice(i).every((x) => x === null)); }; return JSON.stringify({ sorted: groups.every(good), n: groups.flat().filter((x) => x !== null).length, big: Math.max(...groups.map((g) => g.length)) })`);
      check(`[${tag}] sortiert: je Gruppe am längsten still zuoberst, ohne Angabe am Ende`, JSON.parse(order).sorted && JSON.parse(order).n > 3 && JSON.parse(order).big > 2, order);
      const cell = await ev(`const i=[...r.querySelectorAll("thead th")].findIndex((x) => x.querySelector('[data-sort="seen"]')); return r.querySelector("tr.dev").children[i].textContent`);
      check(`[${tag}] Zelle zeigt "${T.ago}"`, cell.includes(T.ago), cell);
    }
    check(`[${tag}] keine Seitenfehler`, errors.length === 0, errors.join("; "));
    await ctx.close();
  }
}
await b.close();
process.exit(ok ? 0 : 1);
