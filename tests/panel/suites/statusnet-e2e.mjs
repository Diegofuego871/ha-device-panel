// Status-App, Karte "Netzwerk" (2.249.0, docs/mockups/network-v1, A): eine Kurve mit zwei Linien (Eingang, Ausgang) ganz unten im Reiter "System",
// Werte im Kopf, Ø und Spitze, Summen je Zeitraum; Schnittstelle im Reiter "Einstellungen"; Hinweise, wenn die Zähler fehlen, ausgeschaltet
// sind oder System Monitor nicht eingerichtet ist. Deutsch und Englisch, Desktop und Handy.
import { chromium } from "playwright-core";
import { launchOptions, outDir } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const TEXT = {
  de: { net: "Netzwerk", inn: "Eingang", out: "Ausgang", ago7: "vor 7 Tagen", ago30: "vor 30 Tagen", r7: "7 Tage", r30: "30 Tage", auto: "Automatisch (end0)", off: "ausgeschaltet", missing: "gibt es nicht mehr", none: "Kein Zähler gefunden", noInteg: "nicht eingerichtet", add: "System Monitor hinzufügen", enable: "Sensoren einschalten", avg: "Ø" },
  en: { net: "Network", inn: "Inbound", out: "Outbound", ago7: "7 days ago", ago30: "30 days ago", r7: "7 days", r30: "30 days", auto: "Automatic (end0)", off: "switched off", missing: "no longer exists", none: "No counter found", noInteg: "not set up", add: "Add System Monitor", enable: "Switch on sensors", avg: "avg" },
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
    const win = "dialog.status-dlg";
    const net = `${win} [data-st-metric-card="net"]`;
    const text = (sel) => ev(`return (r.querySelector(${JSON.stringify(sel)})?.textContent || "").replace(/\\s+/g, " ").trim()`);

    await ev(`r.host._status.open("system")`);
    await wait(`return r.querySelectorAll("${win} .st-sys").length === 4 && r.querySelector('${net} .st-sys-plot')`);
    check(`[${tag}] vier Karten, die Karte "${T.net}" steht ganz unten`, await ev(`const c = [...r.querySelectorAll("${win} .st-sys")]; return c.at(-1).dataset.stMetricCard === "net" && c.at(-1).querySelector(".st-sys-t b").textContent.trim() === ${JSON.stringify(T.net)}`));
    check(`[${tag}] Kopf: Schnittstelle end0, ${T.inn} 12,4 und ${T.out} 1,8 Mbit/s`, await ev(`const c = r.querySelector('${net}'); const v = [...c.querySelectorAll(".nw-val")].map((x) => x.textContent.replace(/\\s+/g, " ").trim()); return c.querySelector(".st-sys-t small").textContent.includes("end0") && /12[.,]4\\s*Mbit\\/s/.test(v[0]) && /1[.,]8\\s*Mbit\\/s/.test(v[1]) && v[0].toLowerCase().includes(${JSON.stringify(T.inn.toLowerCase())}) && v[1].toLowerCase().includes(${JSON.stringify(T.out.toLowerCase())})`));
    check(`[${tag}] Kurve: zwei Linien in verschiedenen Farben, Fläche nur beim Eingang, Achse 0 / 50 / 100`, await ev(`const c = r.querySelector('${net}'); const l = (k) => getComputedStyle(c.querySelector(".bh-line.nw-l-" + k)).stroke; const y = [...c.querySelectorAll(".st-sys-y")].map((x) => x.textContent.trim()); return l("in") !== l("out") && !!c.querySelector(".bh-area.nw-a-in") && c.querySelectorAll(".bh-area").length === 1 && JSON.stringify(y) === '["100","50","0"]'`));
    // Ø und Spitze stehen seit 2.253.0 in den Kacheln je Richtung (Spitze = höchste Minute); der Fuss trägt nur noch den Zeitraum
    check(`[${tag}] Zeitstrahl mit Uhrzeiten; Ø und Spitze je Richtung in den Kacheln, mit Einheit`, await ev(`const c = r.querySelector('${net}'); const k = [...c.querySelectorAll("[data-st-net-sum] > div")]; const a = k.map((x) => x.querySelector("[data-st-net-avg]")?.textContent || ""); const p = k.map((x) => x.querySelector("[data-st-net-peak]")?.textContent || ""); return c.querySelectorAll("[data-st-ticks] span").length > 3 && c.querySelector(".st-sys-foot .mid").textContent === "" && /6[.,]2 Mbit\\/s/.test(a[0]) && /1[.,]9 Mbit\\/s/.test(a[1]) && /72[.,]4 Mbit\\/s/.test(p[0]) && /12[.,]1 Mbit\\/s/.test(p[1]) && a[0].toLowerCase().includes(${JSON.stringify(T.avg.toLowerCase())})`));
    check(`[${tag}] 24 Std.: kein Datum an der Spitze, Hinweis "höchste Rate über 1 Minute"`, await ev(`const c = r.querySelector('${net}'); return !c.querySelector("[data-st-net-since]") && /1 Min/i.test(c.querySelector("[data-st-net-note]")?.textContent || "")`));
    check(`[${tag}] nichts läuft über (Kacheln bleiben in der Karte)`, await ev(`const c = r.querySelector('${net}'); const cr = c.getBoundingClientRect(); return [...c.querySelectorAll("[data-st-net-sum] > div")].every((x) => { const b = x.getBoundingClientRect(); return b.left >= cr.left - 0.5 && b.right <= cr.right + 0.5 && x.scrollWidth <= x.clientWidth + 1; })`));
    check(`[${tag}] Summen: zwei Kacheln mit 18,4 GB und 2,1 GB (24 Std.)`, await ev(`const t = [...r.querySelectorAll('${net} [data-st-net-sum] > div')].map((x) => x.textContent.replace(/\\s+/g, " ").trim()); return t.length === 2 && /18[.,]4 GB/.test(t[0]) && /2[.,]1 GB/.test(t[1]) && t[0].startsWith(${JSON.stringify(T.inn)}) && t[1].startsWith(${JSON.stringify(T.out)})`));
    check(`[${tag}] Zeitraumleiste: sechs Knöpfe mit gleitender Kapsel, "24 Std." gewählt`, await wait(`const c = r.querySelector('${net}'); return c.querySelectorAll("[data-st-range]").length === 6 && c.querySelector("[data-st-range].on, .sub-tab.on") && !!c.querySelector(".seg-pill")`));
    await p.screenshot({ path: `${outDir}/statusnet-${tag.replace("/", "-")}-0.png` });

    // Zeitraum: nur diese Karte wird neu geholt, die Summe wächst mit
    await p.evaluate(() => { window.__wsCalls = []; });
    await tap(`${net} [data-st-range="7d"]`);
    check(`[${tag}] "${T.r7}": status_system nur für net (kinds, ranges.net), Fuss "${T.ago7}", Summe 129 GB`, await wait(`const c = r.querySelector('${net}'); return c.querySelector(".st-sys-foot span").textContent.includes(${JSON.stringify(T.ago7)}) && /129 GB/.test(c.querySelector("[data-st-net-sum]")?.textContent || "")`) && (await calls("device_panel/status_system")).some((m) => JSON.stringify(m.kinds) === '["net"]' && m.ranges.net === "7d" && m.ranges.cpu === "24h"));
    await tap(`${net} [data-st-range="30d"]`);
    check(`[${tag}] "${T.r30}": Fuss "${T.ago30}", Quelle Statistik (kein Hinweis auf fehlende Statistik)`, await wait(`const c = r.querySelector('${net}'); return c.querySelector(".st-sys-foot span").textContent.includes(${JSON.stringify(T.ago30)}) && !c.querySelector(".st-sys-note:not(.nw-note)")`));
    check(`[${tag}] "${T.r30}": die Spitze nennt, seit wann sie gemessen wird`, await ev(`const c = r.querySelector('${net}'); const e = [...c.querySelectorAll("[data-st-net-since]")]; return e.length === 2 && /\\d/.test(e[0].textContent) && e[0].textContent.includes(${JSON.stringify(lang === "de" ? "seit" : "since")})`), await ev(`return r.querySelector('${net} [data-st-net-peak]')?.textContent || ""`));
    check(`[${tag}] die anderen Karten bleiben bei 24 Std.`, await ev(`return ["cpu", "ram", "disk"].every((k) => r.querySelector('${win} [data-st-metric-card="' + k + '"] [data-st-range].on, ${win} [data-st-metric-card="' + k + '"] .sub-tab.on').dataset.stRange === "24h")`));
    await tap(`${net} [data-st-range="24h"]`);

    // Einstellungen: vierte Zeile "Netzwerk" in der Quelle der Werte, Auswahl der Schnittstelle
    await tap(`${win} [data-st-tab="settings"]`);
    check(`[${tag}] Einstellungen › Quelle der Werte: Zeile "${T.net}" mit "${T.auto}"`, await wait(`const b = [...r.querySelectorAll('${win} .st-pickbtn')]; return b.length === 4 && b[3].dataset.stPick === "net" && b[3].textContent.trim() === ${JSON.stringify(T.auto)}`));
    await tap(`${win} [data-st-pick="net"]`);
    check(`[${tag}] Auswahl: "Automatisch" oben, dann end0, wlan0, docker0 (nur Namen, keine sensor.-Kennung)`, await wait(`const rows = [...r.querySelectorAll("${win} .st-pick-list .st-opt")]; const n = rows.map((x) => x.querySelector("b").textContent.trim()); return JSON.stringify(n) === JSON.stringify([${JSON.stringify(T.auto)}, "end0", "wlan0", "docker0"]) && rows.every((x) => !x.querySelector("small"))`));
    await p.evaluate(() => { window.__wsCalls = []; });
    await tap(`${win} .st-pick-list [data-st-choose="wlan0"]`);
    check(`[${tag}] Wahl ist ein Entwurf (Knopf nennt wlan0, Speichern aktiv), noch nichts geschickt`, await wait(`const d = r.querySelector("${win}"); return d.querySelector('[data-st-pick="net"]').textContent.trim() === "wlan0" && !!d.querySelector("[data-st-save]:not([disabled])")`) && (await calls("device_panel/set_options")).length === 0);
    await tap(`${win} [data-st-save]`);
    const saved = await (async () => { for (let i = 0; i < 25; i++) { const o = (await calls("device_panel/set_options")).at(-1); if (o) return o.values.status_net_interface === "wlan0"; await p.waitForTimeout(200); } return false; })();
    check(`[${tag}] Speichern schickt status_net_interface "wlan0"`, saved);
    await tap(`${win} [data-st-tab="system"]`);
    check(`[${tag}] Karte zeigt wlan0 (eigene Wahl, ohne "Host")`, await wait(`const s = r.querySelector('${net} .st-sys-t small'); return !!s && s.textContent.trim() === "wlan0"`));

    // Gewählte Schnittstelle gibt es nicht mehr
    await p.evaluate(() => { window.__opts.status_net_interface = "weg0"; });
    await ev(`r.host._status.loadSystem()`);
    check(`[${tag}] gewählte Schnittstelle fehlt: Hinweis "${T.missing}", keine Kurve`, await wait(`const c = r.querySelector('${net}'); return c.querySelector(".st-sys-note.warn")?.textContent.includes(${JSON.stringify(T.missing)}) && !c.querySelector(".st-sys-plot") && !c.querySelector(".nw-vals")`));
    await p.evaluate(() => { window.__opts.status_net_interface = ""; });

    // Zähler nur ausgeschaltet: Hinweis mit Namen und Knopf zum Einschalten (auf Knopfdruck)
    await p.evaluate(() => { window.__systemOff = true; window.__wsCalls = []; });
    await ev(`r.host._status.loadSystem()`);
    check(`[${tag}] Zähler ausgeschaltet: Hinweis mit "Netzwerkeingang end0" und Knopf "${T.enable}"`, await wait(`const c = r.querySelector('${net}'); return c.textContent.includes("end0") && c.querySelector("[data-st-enable-ask]")?.textContent.trim() === ${JSON.stringify(T.enable)} && !c.querySelector(".st-sys-plot")`));
    await tap(`${net} [data-st-enable-ask]`);
    await tap(`${net} [data-st-enable]`);
    check(`[${tag}] Einschalten schickt status_system_enable mit kind net`, await wait(`return !!r.querySelector('${net} .st-sys-note.ok')`) && (await calls("device_panel/status_system_enable")).some((m) => m.kind === "net"));
    await p.evaluate(() => { window.__systemOff = false; });

    // Nichts gefunden, System Monitor da: Hinweis; nicht eingerichtet: Hinweis mit Knopf
    await p.evaluate(() => { window.__systemNone = true; });
    await ev(`r.host._status.loadSystem()`);
    check(`[${tag}] nichts gefunden: Hinweis "${T.none}", keine Kurve, kein Knopf`, await wait(`const c = r.querySelector('${net}'); return c.querySelector(".st-sys-note")?.textContent.includes(${JSON.stringify(T.none)}) && !c.querySelector(".st-sys-plot") && !c.querySelector("[data-st-add]")`));
    await p.evaluate(() => { window.__systemNoInteg = true; });
    await ev(`r.host._status.loadSystem()`);
    check(`[${tag}] System Monitor ${T.noInteg}: Hinweis und Knopf "${T.add}"`, await wait(`const c = r.querySelector('${net}'); return c.querySelector(".st-sys-note")?.textContent.includes(${JSON.stringify(T.noInteg)}) && c.querySelector("[data-st-add]")?.textContent.trim() === ${JSON.stringify(T.add)}`));
    await p.evaluate(() => { window.__systemNone = false; window.__systemNoInteg = false; });
    await p.screenshot({ path: `${outDir}/statusnet-${tag.replace("/", "-")}-1.png` });

    // Fehler beim Lesen: Meldung, die Karte bleibt
    await p.evaluate(() => { window.__systemFails = "boom"; });
    await ev(`r.host._status.loadSystem()`);
    check(`[${tag}] Fehler beim Lesen: Meldung "boom", vier Karten bleiben`, await wait(`return !!r.querySelector("${win} .dlg-error")?.textContent.includes("boom") && r.querySelectorAll("${win} .st-sys").length === 4`));
    await p.evaluate(() => { window.__systemFails = null; });
    check(`[${tag}] keine JS-Fehler`, errors.length === 0, errors.join(" | "));
    await ctx.close();
  }
}
await b.close();
console.log(ok ? "ALL PASS" : "SOME FAILED");
process.exit(ok ? 0 : 1);
