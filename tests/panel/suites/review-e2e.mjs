// Kleinere Befunde des Reviews im Panel (2.268.0): je Befund ein Fall, der mit der früheren Fassung scheiterte. Anzeige nach einem Neustart, Filter,
// Zeitformat und Zeitzone, Formulare, die sich nachführen, Fehler, die stehen bleiben, lange Verläufe.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const js = (x) => JSON.stringify(x);

// ev: Code im Rahmen des Panels, h = Panel, r = seine shadowRoot, sl(ms) = warten, ws(typ, antwort) = einen Befehl ersetzen
async function open(query = "", { lang = "de", zone = "Europe/Zurich", clock = null } = {}) {
  const ctx = await b.newContext({ viewport: { width: 1400, height: 900 }, timezoneId: zone });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  if (clock) await p.clock.setFixedTime(new Date(clock));
  await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=${lang}&theme=light${query}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(() => document.querySelector("device-panel")?.shadowRoot?.querySelectorAll(".dev").length > 1, null, { timeout: 15000 });
  const ev = (code) => f.evaluate(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; const sl = (n) => new Promise((x) => setTimeout(x, n));
    const ws = (type, fn) => { const call = h._hass.callWS; h._hass.callWS = async (m) => (m.type === "device_panel/" + type ? fn(m, call) : call(m)); return () => { h._hass.callWS = call; }; };
    return (async () => { ${code} })()`));
  const done = async (label) => { check(`${label}: keine Skriptfehler`, errors.length === 0, errors.join(" | ")); await ctx.close(); };
  return { ctx, p, f, ev, done };
}

// Liste, Filter, Kopf
{
  const { p, ev, done } = await open();
  const restart = await ev(`const back = ws("list_devices", () => { throw { code: "unknown_command", message: "Unknown command." }; }); await h._fetch(); await sl(50);
    const out = [r.querySelectorAll(".dev").length > 1, h._offline, h._error]; back(); await h._fetch(); await sl(50); return [...out, h._offline];`);
  check("Neustart von Home Assistant: Liste bleibt, Hinweis statt Fehlertext", js(restart) === js([true, true, null, false]), js(restart));
  const gone = await ev(`const back = ws("list_devices", () => { throw { code: "unknown_command", message: "Unknown command." }; }); h._retries = 99; await h._fetch(); await sl(50); const e = h._error; back(); await h._fetch(); return e;`);
  check("Integration wirklich entfernt: nach vielen Versuchen der Fehler", /Unknown command/.test(gone || ""), js(gone));
  const chip = await ev(`const key = ["usb", "zwave", "thread", "zigbee"].find((k) => !h._devices.some((d) => h._connOf(d) === k)); h._conn = key; h._render(); await sl(50); const c = [...r.querySelectorAll(".chips .chip.on")].map((x) => x.textContent.trim()); h._conn = "all"; h._render(); return [key, c];`);
  check("Verbindungs-Filter ohne passendes Gerät: sein Chip bleibt sichtbar und aktiv", Boolean(chip[0]) && chip[1].length === 1 && / 0$/.test(chip[1][0]), js(chip));
  const drop = await ev(`h._openDevice("d"); await sl(200); let go; const gate = new Promise((x) => (go = x)); const back = ws("list_devices", async (m, call) => { const x = await call(m); await gate; return x; });
    const run = h._fetch(); await sl(20); h._devEdit("d", { battery: 33 }); h._render(); h._devDiscard(); h._fetch(true); go(); await run; back(); await sl(300); return h._skipRender;`);
  check("Verworfene Änderung: die Liste zeichnet sich gleich neu", drop === false, js(drop));
  const wh = await ev(`h._chargeWhError = { value: "99999", message: "x" }; h._resetDevice(); return h._chargeWhError;`);
  check("Fehler der Akku-Kapazität gehört nur zu seinem Gerät", wh === null);
  const scope = await ev(`h._devices[0].labels = ["l1"]; h._labels = [{ id: "l1", name: "Winter" }]; h._devices = [...h._devices]; h._setView({ labels: ["l1"] }); const t = h._scopeText(); h._setView({ labels: [] }); return t;`);
  check("Kopf nennt den Filter Label", /Winter/.test(scope), js(scope));
  const own = await ev(`const n = () => r.querySelector('[data-hint="override"] .n')?.textContent || "0"; h._render(); const a = Number(n()); const d = h._devices.find((x) => !Object.keys(x).some((k) => k.endsWith("_setting") && x[k] != null) && !x.notify_off && !x.connection_manual);
    d.charge_full_setting = 90; h._render(); const b1 = Number(n()); d.charge_full_setting = null; d.battery_type_setting = "AA"; h._render(); const b2 = Number(n()); d.battery_type_setting = null; h._render(); return [a, b1, b2];`);
  check("Chip Eigene Einstellung zählt Laden und Batterietyp", own[1] === own[0] + 1 && own[2] === own[0] + 1, js(own));
  await done("Liste");
  void p;
}

// Menüpunkt für Mitteilungen: die vollständige Liste nach dem Wiederverbinden ersetzt die alte
{
  const { p, ev, done } = await open("&sidebar=always_hidden");
  const before = await ev(`return r.querySelector(".menubtn")?.classList.contains("has")`);
  await p.evaluate(() => { for (const cb of window.__noteSubs) cb({ type: "current", notifications: { x: { notification_id: "x" } } }); });
  const mid = await ev(`return r.querySelector(".menubtn").classList.contains("has")`);
  await p.evaluate(() => { for (const cb of window.__noteSubs) cb({ type: "current", notifications: {} }); });
  const after = await ev(`return r.querySelector(".menubtn").classList.contains("has")`);
  check("Punkt am Menüknopf verschwindet mit der neuen vollständigen Liste", mid === true && after === false, js([before, mid, after]));
  await done("Mitteilungen");
}

// Sprache der Fehler, Zeitformat, Zeitzone
{
  const { ev, done } = await open("", { lang: "en" });
  const texts = await ev(`const e = h._hc.h.errText; return [e(3), e({ code: 9 }), e({}), e({ message: "Der Zeitpunkt liegt in der Vergangenheit" }), e(new Error("Höchstens 5 Routinen pro Gerät")), e(new Error("Text der Integration"))];`);
  check("Englisches Panel: Fehlertexte auf Englisch, fremde Texte unverändert", js(texts) === js(["Connection lost", "Error 9", "unknown error", "The time is in the past", "At most 5 routines per device", "Text der Integration"]), js(texts));
  const at = Date.UTC(2026, 6, 1, 20, 5) / 1000;
  const times = await ev(`const at = ${at}; const set = (locale, config = {}) => { h.hass = { ...h._hass, locale: { ...h._hass.locale, ...locale }, config: { ...h._hass.config, ...config } }; }; const out = [];
    set({ time_format: "24" }); out.push(h._fmtTime(at)); set({ time_format: "12" }); out.push(h._fmtTime(at)); set({ time_format: "24", time_zone: "server" }, { time_zone: "Asia/Tokyo" }); out.push(h._fmtTime(at), h._localInput(at)); set({ time_zone: "local" }); out.push(h._fmtTime(at)); return out;`);
  check("Zeitformat und Zeitzone aus dem Profil", times[0] === "22:05" && /10:05\s?PM/i.test(times[1]) && times[2] === "05:05" && times[3] === "2026-07-02T05:05" && times[4] === "22:05", js(times));
  await done("Zeiten");
}
{
  const { ev, done } = await open("", { zone: "America/New_York", clock: "2026-01-31T18:00:00Z" });
  const month = await ev(`const d = new Date(h._devicePausePreset("month") * 1000); return [d.getMonth() + 1, d.getDate()];`);
  check("Pause 1 Monat am 31. Januar endet am 28. Februar", js(month) === js([2, 28]), js(month));
  await done("Monatsende");
}
{
  const { ev, done } = await open("", { zone: "Europe/Zurich" });
  const span = await ev(`h._protocol.open({ kind: "all" }); await sl(200); const s = h._protocol.s; s.range = "own"; const len = (day) => { s.own = { from: day, to: day }; const x = h._protocol.span(); return Math.round(x.until - x.since + 1) / 3600; };
    return [len("2026-03-29"), len("2026-10-25"), len("2026-06-01")];`);
  check("Eigener Zeitraum: Tage der Zeitumstellung haben 23 und 25 Stunden", js(span) === js([23, 25, 24]), js(span));
  const err = await ev(`const back = ws("set_log", () => { throw new Error("kein Zugriff"); }); await h._protocol.setDebug(true); await sl(400); const t = r.querySelector("dialog.proto-dlg").textContent.includes("kein Zugriff"); back(); return t;`);
  check("Protokoll: Fehler einer Aktion bleibt nach dem Laden stehen", err === true);
  await done("Protokoll");
}

// Lange Verläufe: höchstens so viele Teile wie Bildpunkte, gleiches Ergebnis nicht nochmals gebaut
{
  const { ev, done } = await open();
  const res = await ev(`const now = 1.8e9; const segs = [], outages = []; const span = 365 * 86400; const n = 20000; for (let i = 0; i < n; i++) { const a = now - span + (i * span) / n; const m = a + (span / n) * 0.8; const e = a + span / n; segs.push([a, m, 1], [m, e, 0]); outages.push([m, e]); }
    const data = { start: now - span, end: now, segments: segs, outages, summary: { pct: 80 }, days: [] }; const t0 = performance.now(); const html = h._historyChartHtml(data, "365d"); const ms = performance.now() - t0; h._detailId = "d"; h._statRange = "365d"; h._hist = { key: h._histKey("365d"), data };
    const one = h._historyHtml("365d"); const t1 = performance.now(); const two = h._historyHtml("365d"); const again = performance.now() - t1; const few = h._historyChartHtml({ ...data, segments: segs.slice(-40), outages: outages.slice(-20) }, "365d");
    return { parts: html.split('class="seg ').length - 1, red: html.includes('class="seg off"'), ms: Math.round(ms), same: one === two, again, few: few.split('class="seg ').length - 1 };`);
  check("40000 Abschnitte werden zu höchstens 3000 Teilen", res.parts > 500 && res.parts <= 3000 && res.red && res.few === 40, js(res));
  check("Gleiche Daten: der Verlauf wird nicht nochmals gebaut", res.same && res.again < 5, js(res));
  await done("Verlauf");
}

// Formulare: nachführen, abwählen, Fehler nach dem Schliessen
{
  const { p, ev, done } = await open();
  const rg = await ev(`const own = [], cand = ["notify.mobile_app_a"]; const back = ws("recipient_groups", async () => { await sl(150); return { own, ha: [], candidates: cand.slice(), max: 20, max_members: 20, name_max: 40 }; }); await h._rg.load(); let calls = 0; h._wizard.refreshTargets = () => { calls += 1; };
    h._rg.openForm(); await sl(30); cand.push("notify.mobile_app_neu"); await sl(300); const opts = [...r.querySelectorAll('dialog.rg-form-dlg select option')].map((o) => o.value); const n = calls; back(); h._rg.closeForm(); return [opts.includes("notify.mobile_app_neu"), n];`);
  check("Empfängergruppe: ein neues Handy erscheint im offenen Formular, der Assistent lädt nichts neu", js(rg) === js([true, 0]), js(rg));
  const late = await ev(`const notes = []; h._toast = (x) => notes.push(x); let no; const back = ws("recipient_group_add", () => new Promise((_, x) => (no = x))); h._rg.openForm(); h._rg.form.name = "Familie"; h._rg.form.members = ["notify.mobile_app_a"]; const run = h._rg.save(); await sl(50); h._rg.closeForm(); no(new Error("weg")); await run; back(); return notes;`);
  check("Empfängergruppe: ein Fehler nach dem Schliessen kommt als Hinweis", late.length === 1 && /Familie.*weg/.test(late[0]), js(late));
  const hc = await ev(`await h._hc.load(); h._hc.openForm(); await sl(200); h._hc.form.cases = ["backup"]; h._hc.available = { ...h._hc.available, backup: false, outage: false }; h._hc.refreshForm(); const box = (k) => r.querySelector('dialog.hc-form-dlg [data-kind="' + k + '"]'); const a = [box("backup").checked, box("backup").disabled];
    box("backup").click(); await sl(50); const out = [...a, h._hc.form.cases.length, box("backup").disabled]; h._hc.closeForm(); return out;`);
  check("HealthCheck: ein angekreuzter Fall lässt sich ohne die Meldung abwählen", js(hc) === js([true, false, 0, true]), js(hc));
  const upd = await ev(`const app = h._updApp; let fail = true; const back = ws("updates_list", (m, call) => { if (fail) throw { code: 3, message: "Connection lost" }; return { available: [{ entity_id: "update.a", title: "A", platform: "x", kind: "hacs", restart: false, features: 13 }], queue: [], restart_needed: [] }; });
    await app.open(); fail = false; await app.load(); const sel = [...app.ui.sel]; const b2 = ws("updates_start", () => { throw new Error("abgelehnt"); }); await app.start(["update.a"]); await app.load(); const shown = r.querySelector("dialog.updapp-dlg").textContent.includes("abgelehnt"); b2(); back(); return [sel, shown];`);
  check("Updates: nach gescheitertem ersten Laden ist alles vorgewählt, ein Fehler beim Start bleibt stehen", js(upd) === js([["update.a"], true]), js(upd));
  await done("Formulare");
  void p;
}

// Magic Push und Routinen
{
  const { ev, done } = await open();
  const res = await ev(`const m = h._magic; const out = {}; out.text = m.condText({ kind: "is", value: "on" }, null); h._openDevice("d"); await sl(300);
    m.wiz = { step: 2, draft: { kind: "below", for_s: 2700, forOwn: { text: "", unit: 60 }, reset_for_s: 0, resetForOwn: { text: "-5", unit: 60 }, repeat_s: 0, repeatOwn: { text: "0", unit: 60 }, conditions: null } };
    m.syncNav = m.paintZones = m.requestHistory = m.requestPreview = m.markPresets = () => {}; m.applyOwnFor(); out.forS = m.wiz.draft.for_s; out.reset = m.resetForError(); out.repeat = m.repeatError(); m.wiz = null;
    const rt = h._routines; rt.wiz = { step: 2, pvError: "", draft: { kind: "once", dateOn: true, date: "", time: "10:00", entity_id: "" } }; rt.entity = () => null; out.noDate = rt.canNext(2); rt.wiz.draft.date = "2027-01-01"; out.date = rt.canNext(2); rt.wiz.draft.dateOn = false; rt.wiz.draft.date = ""; out.off = rt.canNext(2); rt.wiz = null; return out;`);
  check("Magic Push: fehlende Entität ohne NaN", !/NaN/.test(res.text) && /on/.test(res.text), js(res.text));
  check("Magic Push: geleerte Zeit = Vorgabe, negative Zeit und 0 sind Fehler", res.forS === 600 && res.reset === true && res.repeat === true, js(res));
  check("Routine: Bestimmtes Datum ohne Datum sperrt Weiter", res.noDate === false && res.date === true && res.off === true, js(res));
  await done("Magic Push und Routinen");
}

// Einrichtungsassistent: am fehlerhaften Schritt führt kein Weg vorbei, vorher ist nichts gespeichert
{
  const { p, ev, done } = await open();
  const res = await ev(`const w = h._wizard; await w.open(); await sl(300); w.go("messages"); w.s.d.v.battery_low = ""; w.go(w.steps()[0]); const list = w.steps(); w.go(list[list.length - 1]); await w.finish(); return w.s?.step;`);
  const saved = await p.evaluate(() => (window.__wsCalls || []).filter((m) => /set_device/.test(m.type) || (m.type === "device_panel/set_options" && m.values.wizard_state === "done")).length);
  check("Assistent: Fertigstellen mit ungültigem Wert springt zum Schritt, nichts gespeichert", res === "messages" && saved === 0, js([res, saved]));
  const search = await ev(`const w = h._wizard; w.go("integrations"); await sl(100); const i = r.querySelector("[data-wz-q]"); return i ? Boolean(i.closest("label").querySelector("[data-fc]")) : "kein Suchfeld";`);
  check("Assistent: Suchfeld mit Knopf zum Leeren", search === true || search === "kein Suchfeld", js(search));
  await done("Assistent");
}

// Empfang: die Stufe folgt der eigenen Schwelle
{
  const { ev, done } = await open();
  const res = await ev(`const d = { ...h._devices[0], id: "d", signal: { kind: "dbm", value: -85 }, signal_setting: -90 }; const now = 1.8e9; h._detailId = "d"; h._statRange = "24h"; const data = { kind: "dbm", unit: "dBm", start: now - 86400, end: now, points: [[now - 80000, -85], [now - 100, -85]], source: "history" };
    const weak = (own) => { h._hist = { key: h._histKey("24h"), data }; return /sg-tile now weak/.test(h._signalHistHtml("24h", { ...d, signal_setting: own })); }; return [weak(-90), weak(-80), weak(null), weak("off")];`);
  check("Empfang-Verlauf: schwach nach der eigenen Schwelle", js(res) === js([false, true, true, false]), js(res));
  await done("Empfang");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
