// Status-App, Auffrischung im Reiter "System" (2.250.0): alle 3 Sekunden die aktuellen Werte der Karten (CPU, RAM, Festplatte, Netzwerk) an Ort
// und Stelle, alle 30 Sekunden die Kurven mit 24 Std., alle 5 Minuten die mit längerem Zeitraum; die Einstellungen und der Reiter "Dienste" holen
// keine Kurven; verdecktes Panel holt nichts; ein Aussetzer lässt die Zahlen stehen. Die Zeit läuft über die Uhr von Playwright (ein Takt = 3 Sekunden).
import { chromium } from "playwright-core";
import { launchOptions, outDir } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;

for (const mobile of [false, true]) {
  const tag = `de/${mobile ? "mobile" : "desktop"}`;
  const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1400, height: 900 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.clock.install();
  await p.goto("http://127.0.0.1:8950/ha-sim.html?lang=de&theme=light");
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
  const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
  const handle = async (sel) => (await f.evaluateHandle(new Function(`return ${R}.querySelector(${JSON.stringify(sel)})`))).asElement();
  const tap = async (sel) => {
    for (let n = 1; ; n++) {
      const h = await handle(sel);
      if (!h) throw new Error("fehlt: " + sel);
      try { await h.scrollIntoViewIfNeeded(); if (mobile) await h.tap(); else await h.click(); return; } catch (err) { if (n >= 3 || !/not attached|not stable/.test(String(err))) throw err; await p.waitForTimeout(100); }
    }
  };
  const wait = (code) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: 5000 }).then(() => true, () => false);
  const calls = (type) => p.evaluate((ty) => window.__wsCalls.filter((m) => m.type === ty), type);
  const reset = () => p.evaluate(() => { window.__wsCalls = []; });
  // n Takte à 3 Sekunden; jeweils kurz warten, damit die Antworten verarbeitet sind
  const ticks = async (n) => { for (let i = 0; i < n; i++) { await p.clock.fastForward(3000); await p.waitForTimeout(15); } await p.waitForTimeout(120); };
  const win = "dialog.status-dlg";
  const card = (id) => `${win} [data-st-metric-card="${id}"]`;
  const val = (id) => ev(`return (r.querySelector('${card(id)} .st-sys-val')?.textContent || "").replace(/\\s+/g, "")`);
  const netVals = () => ev(`return [...r.querySelectorAll('${card("net")} .nw-val')].map((x) => x.textContent.replace(/\\s+/g, " ").trim())`);

  await ev(`r.host._status.open("system")`);
  await wait(`return r.querySelectorAll("${win} .st-sys").length === 4 && r.querySelector('${card("net")} .st-sys-plot')`);
  check(`[${tag}] Ausgangslage: CPU 17 %, RAM 54 %, Festplatte 60 %, Netzwerk 12,4 Mbit/s und 1,8 Mbit/s`, (await val("cpu")) === "17%" && (await val("ram")) === "54%" && (await val("disk")) === "60%" && await (async () => { const v = await netVals(); return /12[.,]4\s*Mbit\/s/.test(v[0]) && /1[.,]8\s*Mbit\/s/.test(v[1]); })());

  // Ein Takt (3 Sekunden): nur die aktuellen Werte, an Ort und Stelle (die Kurve bleibt dasselbe Element, nichts wird neu gezeichnet)
  // Erst wenn auch die Teile und die Einstellungen geladen sind: deren Antwort zeichnet das Fenster einmal neu, das gehört nicht zum Takt
  await wait(`return !!r.host._status.data && !!r.host._status.cfg`);
  await p.waitForTimeout(250);
  await ev(`const el = r.querySelector('${card("cpu")} .st-sys-plot'); el.dataset.keep = "1"; r.querySelector('${card("net")} .st-sys-plot').dataset.keep = "1"`);
  await reset();
  await p.evaluate(() => { window.__now = { cpu: 41, ram: 62, disk: 63, netIn: 3.7, netOut: 0.09 }; });
  await ticks(1);
  check(`[${tag}] nach 3 Sekunden: CPU 41 %, RAM 62 %, Festplatte 63 %`, await wait(`return true`) && (await val("cpu")) === "41%" && (await val("ram")) === "62%" && (await val("disk")) === "63%", `${await val("cpu")} ${await val("ram")} ${await val("disk")}`);
  check(`[${tag}] Netzwerk im Kopf: 3,7 Mbit/s und 90 kbit/s (Einheit passt sich an)`, await (async () => { const v = await netVals(); return /3[.,]7\s*Mbit\/s/.test(v[0]) && /90\s*kbit\/s/.test(v[1]); })());
  check(`[${tag}] genau eine Abfrage status_system_now, keine Kurven geholt, keine Listen`, (await calls("device_panel/status_system_now")).length === 1 && (await calls("device_panel/status_system")).length === 0);
  check(`[${tag}] nichts neu gezeichnet: die Kurven sind dieselben Elemente wie vorher`, await ev(`return r.querySelector('${card("cpu")} .st-sys-plot').dataset.keep === "1" && r.querySelector('${card("net")} .st-sys-plot').dataset.keep === "1"`));

  // 30 Sekunden: die Kurven mit 24 Std. kommen neu (alle vier Karten), ohne Listen; der sechste Takt braucht keine eigene Abfrage der Werte
  await reset();
  await ticks(9);
  const sys30 = await calls("device_panel/status_system");
  const now30 = await calls("device_panel/status_system_now");
  check(`[${tag}] nach 30 Sekunden: eine Abfrage der Kurven für cpu, ram, disk, net ohne Listen (lists=false); die Werte bei jedem der neun Takte (auch am Takt der Kurven)`, sys30.length === 1 && JSON.stringify([...sys30[0].kinds].sort()) === JSON.stringify(["cpu", "disk", "net", "ram"]) && sys30[0].lists === false && now30.length === 9, `${sys30.length} Kurven, ${now30.length} Werte`);
  check(`[${tag}] die Karten sind nach dem Auffrischen vollständig (vier Karten, Zeitraumleisten)`, await ev(`return r.querySelectorAll("${win} .st-sys").length === 4 && r.querySelectorAll("${win} .st-sys [data-st-range]").length === 24`));

  // Zeitraum der Festplatte auf 30 Tage: sie wird nur noch alle 5 Minuten aufgefrischt, die Werte aber weiter alle 5 Sekunden
  await tap(`${card("disk")} [data-st-range="30d"]`);
  await wait(`return r.querySelector('${card("disk")} .st-sys-foot span')?.textContent.includes("30 Tagen") && !r.querySelector('${card("disk")} .pl-ld')`);
  await reset();
  await p.evaluate(() => { window.__now = { cpu: 44, ram: 62, disk: 64, netIn: 3.7, netOut: 0.09 }; });
  await ticks(10);
  const sys2 = await calls("device_panel/status_system");
  check(`[${tag}] nach weiteren 30 Sekunden: Kurven nur für cpu, ram, net (die Festplatte steht auf 30 Tage)`, sys2.length === 1 && JSON.stringify([...sys2[0].kinds].sort()) === JSON.stringify(["cpu", "net", "ram"]) && sys2[0].ranges.disk === "30d");
  check(`[${tag}] der Wert der Festplatte läuft trotzdem mit (64 %), der Zeitraum bleibt "30 Tage"`, (await val("disk")) === "64%" && (await ev(`return r.querySelector('${card("disk")} .st-sys-foot span').textContent.includes("30 Tagen")`)));
  await reset();
  await ticks(80);
  const sys5 = await calls("device_panel/status_system");
  const all5 = sys5.filter((m) => m.kinds.length === 4);
  check(`[${tag}] nach insgesamt 5 Minuten: eine Abfrage mit allen vier Karten (auch die Festplatte mit 30 Tagen)`, all5.length === 1 && all5[0].ranges.disk === "30d", `${sys5.length} Abfragen, davon ${all5.length} mit vier Karten`);

  // Aktuelle Werte in jedem Zeitraum (seit 2.252.0): CPU bleibt auf 24 Std., RAM 6 Monate, Netzwerk 12 Monate, Festplatte 30 Tage. Am Takt, an dem die
  // Kurve der CPU fällig ist, bekommen auch die Karten mit längerem Zeitraum ihren neuen Wert (vorher fiel dieser Takt für sie aus).
  await tap(`${card("ram")} [data-st-range="180d"]`);
  await wait(`return r.querySelector('${card("ram")} .st-sys-foot span')?.textContent.includes("6 Monaten") && !r.querySelector('${card("ram")} .pl-ld')`);
  await tap(`${card("net")} [data-st-range="365d"]`);
  await wait(`return r.querySelector('${card("net")} .st-sys-foot span')?.textContent.includes("12 Monaten") && !r.querySelector('${card("net")} .pl-ld')`);
  for (let i = 0; i < 12 && ((await ev(`return r.host._status._ticks`)) + 1) % 10 !== 0; i++) await ticks(1);
  await reset();
  await p.evaluate(() => { window.__now = { cpu: 46, ram: 71, disk: 66, netIn: 8.5, netOut: 0.4 }; });
  await ticks(1);
  check(`[${tag}] Takt mit fälliger Kurve (CPU): eine Abfrage der Kurve nur für cpu und eine der Werte`, (await calls("device_panel/status_system")).some((m) => JSON.stringify(m.kinds) === '["cpu"]') && (await calls("device_panel/status_system_now")).length === 1);
  check(`[${tag}] ... und die Werte aller Karten sind neu: CPU 46 % (24 Std.), RAM 71 % (6 Monate), Festplatte 66 % (30 Tage), Netzwerk 8,5 Mbit/s (12 Monate)`, await wait(`const v = (k) => r.querySelector('${card("' + k + '")} .st-sys-val')?.textContent.replace(/\\s+/g, ""); return v("cpu") === "46%" && v("ram") === "71%" && v("disk") === "66%" && /8[.,]5/.test(r.querySelector('${card("net")} .nw-val')?.textContent || "")`), `${await val("cpu")} ${await val("ram")} ${await val("disk")} ${(await netVals()).join("|")}`);
  check(`[${tag}] die Zeiträume bleiben stehen (6 Monate, 30 Tage, 12 Monate)`, await ev(`const f = (k) => r.querySelector('${card("' + k + '")} .st-sys-foot span').textContent; return f("ram").includes("6 Monaten") && f("disk").includes("30 Tagen") && f("net").includes("12 Monaten")`));
  // Zurück auf einen eben gesehenen Zeitraum (Kurve aus dem Zwischenspeicher): der Wert der Karte bleibt der aktuelle, nicht der gespeicherte
  await tap(`${card("ram")} [data-st-range="24h"]`);
  await wait(`return r.querySelector('${card("ram")} .st-sys-foot span')?.textContent.includes("24 Std") && !r.querySelector('${card("ram")} .pl-ld')`);
  await p.evaluate(() => { window.__now = { cpu: 46, ram: 77, disk: 66, netIn: 8.5, netOut: 0.4 }; });
  await ticks(1);
  await reset();
  await tap(`${card("ram")} [data-st-range="180d"]`);
  check(`[${tag}] Zeitraum aus dem Zwischenspeicher (keine Abfrage): RAM zeigt weiter den aktuellen Wert 77 %, nicht den gespeicherten`, await wait(`return r.querySelector('${card("ram")} .st-sys-foot span').textContent.includes("6 Monaten")`) && (await val("ram")) === "77%" && (await calls("device_panel/status_system")).length === 0, await val("ram"));
  await tap(`${card("ram")} [data-st-range="24h"]`);
  await tap(`${card("net")} [data-st-range="24h"]`);
  await wait(`return !r.querySelector('${win} .pl-ld')`);

  // Der Sensor einer Karte hat sich geändert (hier: Schnittstelle): die Karte holt sich die Kurve neu, die anderen bleiben
  await reset();
  await p.evaluate(() => { window.__opts.status_net_interface = "wlan0"; });
  await ticks(1);
  check(`[${tag}] andere Schnittstelle: eine Abfrage der Kurve nur für net, die Karte zeigt wlan0`, (await calls("device_panel/status_system")).some((m) => JSON.stringify(m.kinds) === '["net"]') && (await wait(`return r.querySelector('${card("net")} .st-sys-t small')?.textContent.trim() === "wlan0"`)));
  await p.evaluate(() => { window.__opts.status_net_interface = ""; });
  await ticks(1);

  // Aussetzer: die Zahlen bleiben stehen, keine Fehlermeldung; danach geht es weiter
  await p.evaluate(() => { window.__now = { cpu: 55, ram: 77, disk: 66, netIn: 8.5, netOut: 0.4 }; window.__nowFails = "boom"; });
  await ticks(1);
  check(`[${tag}] Aussetzer bei status_system_now: Zahlen bleiben, keine Fehlermeldung`, (await val("cpu")) === "46%" && !(await ev(`return !!r.querySelector("${win} .dlg-error")`)));
  await p.evaluate(() => { window.__nowFails = null; });
  await ticks(1);
  check(`[${tag}] danach wieder aktuell: CPU 55 %`, await wait(`return r.querySelector('${card("cpu")} .st-sys-val').textContent.replace(/\\s+/g, "") === "55%"`));

  // Verdecktes Panel holt nichts
  await ev(`Object.defineProperty(document, "visibilityState", { get: () => "hidden", configurable: true })`);
  await reset();
  await ticks(6);
  check(`[${tag}] Panel verdeckt (sechs Takte): keine einzige Abfrage`, (await p.evaluate(() => window.__wsCalls.filter((m) => /status_/.test(m.type)).length)) === 0);
  await ev(`delete document.visibilityState`);

  // Einstellungen und Dienste: keine Kurven, keine Werte der Karten (die Teile im Reiter "Dienste" alle 9 Sekunden)
  await tap(`${win} [data-st-tab="settings"]`);
  await reset();
  await ticks(12);
  check(`[${tag}] Reiter "Einstellungen" (zwölf Takte): weder Kurven noch aktuelle Werte`, (await calls("device_panel/status_system")).length === 0 && (await calls("device_panel/status_system_now")).length === 0);
  await tap(`${win} [data-st-tab="services"]`);
  await reset();
  await ticks(6);
  check(`[${tag}] Reiter "Dienste" (sechs Takte, 18 Sekunden): die Teile werden neu gelesen (status_get), keine Kurven, keine Werte`, (await calls("device_panel/status_get")).length >= 2 && (await calls("device_panel/status_system")).length === 0 && (await calls("device_panel/status_system_now")).length === 0, `${(await calls("device_panel/status_get")).length} status_get`);

  // Zurück im Reiter "System": die Werte laufen wieder, Fenster schliessen stoppt alles
  await tap(`${win} [data-st-tab="system"]`);
  await wait(`return r.querySelectorAll("${win} .st-sys").length === 4`);
  await reset();
  await ticks(1);
  check(`[${tag}] Reiter "System" wieder offen: nach 3 Sekunden eine Abfrage der Werte`, (await calls("device_panel/status_system_now")).length === 1);
  await ev(`r.host._status.close()`);
  await reset();
  await ticks(12);
  check(`[${tag}] Fenster geschlossen: keine Abfrage mehr`, (await p.evaluate(() => window.__wsCalls.filter((m) => /status_/.test(m.type)).length)) === 0);
  check(`[${tag}] keine JS-Fehler`, errors.length === 0, errors.join(" | "));
  await ctx.close();
}
await b.close();
console.log(ok ? "ALL PASS" : "SOME FAILED");
process.exit(ok ? 0 : 1);
