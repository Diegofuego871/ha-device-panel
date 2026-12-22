// Späte Antworten und Getipptes (Review 2026-12): Kommt die Antwort auf einen Befehl erst, wenn der Benutzer schon weiter ist (anderes Gerät, anderer Zeitraum,
// anderes Formular), darf sie weder das neue Fenster schliessen noch Eingaben löschen noch fremde Daten zeigen.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };

// ev: Code im Rahmen des Panels, h = Panel, r = seine shadowRoot, sl(ms) = warten
async function open(query = "", path = "ha-sim.html?lang=de&theme=light") {
  const ctx = await b.newContext({ viewport: { width: 1400, height: 900 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(`http://127.0.0.1:8950/${path}${query}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(() => document.querySelector("device-panel")?.shadowRoot?.querySelectorAll(".dev").length > 1, null, { timeout: 15000 });
  const ev = (code) => f.evaluate(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; const sl = (n) => new Promise((x) => setTimeout(x, n)); return (async () => { ${code} })()`));
  const done = async (label) => { check(`${label}: keine Skriptfehler`, errors.length === 0, errors.join(" | ")); await ctx.close(); };
  return { ctx, p, f, ev, done };
}

// KI-Antwort zu Gerät A, während im Fenster von Gerät B getippt wird
{
  const { ev, done } = await open();
  const res = await ev(`h._openDevice(h._devices[0].id); await sl(300);
    const a = h._detailId; const call = h._hass.callWS;
    h._hass.callWS = async (m) => { if (/ai_(assess|ask)$/.test(m.type)) { await sl(400); return { title: "T", text: "Antwort", source: "s", at: 1, next: [] }; } return call(m); };
    const out = {};
    for (const [name, run] of [["assess", () => h._aiAssess(a)], ["ask", () => h._aiAsk(a, "Warum?")]]) {
      h._openDevice(a); await sl(150);
      const wait = run();
      h._closeDevice(); await sl(50); h._openDevice(h._devices[1].id); await sl(150); h._devForce = false;
      let forced = 0; const draw = h._renderDevice.bind(h);
      h._renderDevice = (...x) => { if (h._devForce) forced++; return draw(...x); };
      await wait; h._renderDevice = draw;
      out[name] = [forced, h._devForce, h._ai.get(a)?.state, h._ai.get(a)?.asks?.length || 0];
      h._devForce = false;
      h._closeDevice(); await sl(50);
    }
    h._hass.callWS = call; return out;`);
  check("KI-Einschätzung: das andere Gerät wird nicht neu aufgebaut, die Antwort ist gemerkt", JSON.stringify(res.assess) === '[0,false,"done",0]', JSON.stringify(res.assess));
  check("KI-Rückfrage: ebenso", JSON.stringify(res.ask) === '[0,false,"done",1]', JSON.stringify(res.ask));
  await done("KI");
}

// Umbenennen: die Antwort (Fehler oder Erfolg) kommt, wenn schon das nächste Gerät offen ist
for (const fails of [true, false]) {
  const { ev, done } = await open();
  const res = await ev(`const [a, z] = h._devices; h._openDevice(a.id); await sl(300); const call = h._hass.callWS;
    h._hass.callWS = async (m) => { if (m.type.endsWith("rename_device")) { await sl(400); if (${fails}) throw new Error("weg"); return { name: "Neu", name_custom: "Neu" }; } return call(m); };
    h._rename = { value: "Neu" }; const wait = h._renameSave("Neu"); await sl(50); h._closeDevice(); await sl(50);
    h._openDevice(z.id); await sl(150); h._rename = { value: "Entwurf" }; h._devForce = true; h._renderDevice();
    await wait; await sl(100); h._hass.callWS = call;
    return { value: h._rename?.value, busy: Boolean(h._rename?.busy), error: h._rename?.error || null, name: a.name, open: h._detailId === z.id, field: !!r.querySelector("dialog.device .dn-input") };`);
  check(`Umbenennen (${fails ? "gescheitert" : "gelungen"}): das nächste Gerät behält sein eigenes Feld`, res.value === "Entwurf" && !res.busy && !res.error && res.open && res.field, JSON.stringify(res));
  await done("Umbenennen");
}
{
  const { ev, done } = await open();
  const rename = await ev(`const [a, z] = h._devices; h._openDevice(a.id); await sl(300); const call = h._hass.callWS;
    h._hass.callWS = async (m) => { if (m.type.endsWith("rename_device")) { await sl(400); throw new Error("weg"); } return call(m); };
    h._rename = { value: "Neu" }; const wait = h._renameSave("Neu"); await sl(50); h._closeDevice(); await wait; h._hass.callWS = call; h._openDevice(z.id); await sl(200);
    return [h._rename, !!r.querySelector("dialog.device .dn-input")];`);
  check("Umbenennen gescheitert, danach ein anderes Gerät: kein leeres Namensfeld", rename[0] === null && rename[1] === false, JSON.stringify(rename));
  await done("Umbenennen danach");
}

// HealthCheck-Protokoll: Zeitraum hin und her, bevor die Antwort da ist
{
  const { ev, done } = await open();
  const res = await ev(`const u = h._hl; const call = h._hass.callWS; const wait = {};
    h._hass.callWS = (m) => (m.type.endsWith("healthcheck_history") ? new Promise((ok) => { wait[m.hours] = () => ok({ id: m.check_id, hours: m.hours }); }) : call(m));
    const draw = u.render; u.render = () => {}; u.id = "a"; u.range = 24; u.cache.clear();
    const tap = (hours) => u.onClick({ dataset: { hl: "range", hours: String(hours) } });
    const first = u.load(); wait[24](); await first;
    tap(168); tap(24); wait[168](); await sl(50);
    const out = { range: u.range, data: u.data?.hours, loading: u.loading, cached: u.cache.get("a|24")?.data.hours };
    u.render = draw; u.id = null; u.data = null; u.cache.clear(); h._hass.callWS = call; return out;`);
  check("HealthCheck-Protokoll: Zeitraum und Daten passen zusammen, nichts lädt mehr", res.range === 24 && res.data === 24 && res.loading === false && res.cached === 24, JSON.stringify(res));
  await done("HealthCheck-Protokoll");
}

// Speichern, schliessen, ein zweites Formular öffnen: die Antwort zum ersten lässt das zweite offen
{
  const { ev, done } = await open();
  const hc = await ev(`const u = h._hc; const call = h._hass.callWS; h._hass.callWS = async (m) => { if (m.type.endsWith("healthcheck_save")) { await sl(400); return { id: "x", items: [] }; } return call(m); };
    u.openForm(); Object.assign(u.form, { name: "Eins", url: "https://a.example/x" }); u.problems = () => ({}); u._apply = () => {}; u._changed = () => {};
    const wait = u.submit(); u.closeForm(); await sl(50); u.openForm(); u.form.name = "Zwei"; await wait; h._hass.callWS = call;
    const out = [u.form?.name || null, r.querySelector("dialog.hc-form-dlg").open]; u.closeForm();
    // Dasselbe Formular schliesst weiterhin
    h._hass.callWS = async (m) => (m.type.endsWith("healthcheck_save") ? { id: "x", items: [] } : call(m)); u.openForm(); Object.assign(u.form, { name: "Drei", url: "https://a.example/x" }); await u.submit(); h._hass.callWS = call;
    return [...out, u.form == null && !r.querySelector("dialog.hc-form-dlg").open];`);
  check("HealthCheck-Dienst: das zweite Formular bleibt, das eigene schliesst", JSON.stringify(hc) === '["Zwei",true,true]', JSON.stringify(hc));
  const rg = await ev(`const u = h._rg; const call = h._hass.callWS; h._hass.callWS = async (m) => { if (m.type.endsWith("recipient_group_add")) { await sl(400); return { own: [], ha: [] }; } return call(m); };
    u.problems = () => null; u._apply = () => {}; u._changed = () => {};
    u.openForm(); Object.assign(u.form, { name: "Eins", members: ["notify.a", "notify.b"] }); const wait = u.save(); u.closeForm(); await sl(50); u.openForm(); u.form.name = "Zwei"; await wait; h._hass.callWS = call;
    const out = [u.form?.name || null, r.querySelector("dialog.rg-form-dlg").open]; u.closeForm();
    h._hass.callWS = async (m) => (m.type.endsWith("recipient_group_add") ? { own: [], ha: [] } : call(m)); u.openForm(); Object.assign(u.form, { name: "Drei", members: ["notify.a", "notify.b"] }); await u.save(); h._hass.callWS = call;
    return [...out, u.form == null && !r.querySelector("dialog.rg-form-dlg").open];`);
  check("Empfängergruppe: ebenso", JSON.stringify(rg) === '["Zwei",true,true]', JSON.stringify(rg));
  await done("Formulare");
}
{
  // Dashboard-Karte: Pause für A senden, schliessen, für B öffnen
  const ctx = await b.newContext({ viewport: { width: 1200, height: 900 } });
  const p = await ctx.newPage();
  await p.goto("http://127.0.0.1:8950/card-sim.html");
  await p.waitForTimeout(1500);
  const card = await p.evaluate(async () => {
    const sl = (n) => new Promise((x) => setTimeout(x, n));
    const all = [];
    const walk = (root) => { for (const e of root.querySelectorAll("*")) { if (e._openPause) all.push(e); if (e.shadowRoot) walk(e.shadowRoot); } };
    walk(document);
    const k = all[0];
    if (!k) return null;
    k._canOpen = () => true;
    k._hass = { ...k._hass, callService: () => sl(400) };
    k._openPause("a", "A"); const wait = k._applyPause(); k._closePause(); await sl(50); k._openPause("b", "B"); await wait;
    const out = [k._dlg.open, k._pz?.id || null];
    await k._applyPause();
    return [...out, k._pz == null];
  });
  check("Karte: das Fenster für das zweite Gerät bleibt, das eigene schliesst", JSON.stringify(card) === '[true,"b",true]', JSON.stringify(card));
  await ctx.close();
}

// Protokoll "System": die stille Nachfrage überholt das sichtbare Laden nicht
{
  const { ev, done } = await open();
  const res = await ev(`const u = h._protocol; u.open({ kind: "system" }); await sl(600); u.stopPoll(); const same = JSON.stringify(u.s.data); const call = h._hass.callWS;
    h._hass.callWS = async (m) => { if (m.type.endsWith("protocol_get")) { await sl(300); return JSON.parse(same); } return call(m); };
    u.s.filter = "error"; u.load(); await sl(50); u.pollOnce(); await sl(900); const out = [u.s.loading, !!r.querySelector("dialog.proto-dlg .pl-ldwrap")]; h._hass.callWS = call; u.close(); return out;`);
  check("Protokoll: die Ladeanzeige verschwindet nach der Antwort", JSON.stringify(res) === "[false,false]", JSON.stringify(res));
  await done("Protokoll");
}

// Protokoll herunterladen und dabei den Reiter wechseln: die Datei bleibt bei der Ansicht vom Start
{
  const { ev, done } = await open();
  const res = await ev(`const u = h._protocol; u.open({ kind: "system" }); await sl(600); u.stopPoll(); const call = h._hass.callWS; const seen = []; let file = null;
    const save = h._downloadText; h._downloadText = (text, name) => { file = [text.split("\\n").length, text.split("\\n")[0].includes("[INFO]"), name.replace(/\\d{4}-\\d{2}-\\d{2}.*/, "DATUM")]; };
    h._hass.callWS = async (m) => { if (!m.type.endsWith("protocol_get")) return call(m); if (m.limit < 500) return { total: 0, entries: [], items: [] }; seen.push([m.kind, m.offset || 0, m.filter ?? null, m.q || ""]); await sl(150); return { total: 3, entries: [{ at: 1, level: "info", cat: "system", text: "z", title: "", name: "n" }] }; };
    const wait = u.download(); await sl(60); u.s.kind = "routine"; u.s.filter = "failed"; u.s.q = "x"; await wait; h._hass.callWS = call; h._downloadText = save; const err = u.s.error; u.close(); return { seen, file, err };`);
  check("Protokoll: alle Seiten fragen dieselbe Ansicht ab", res.seen.length === 3 && res.seen.every(([k, , fl, q], i) => k === "system" && fl === res.seen[0][2] && q === "" && res.seen[i][1] === i), JSON.stringify(res));
  check("Protokoll: Name und Zeilen der Datei gehören zum Reiter vom Start", JSON.stringify(res.file) === '[3,true,"device-panel-system-DATUM"]' && !res.err, JSON.stringify(res.file));
  await done("Protokoll herunterladen");
}

// Status-App: was während des Speicherns geändert wird, bleibt offen
{
  const { p, ev, done } = await open();
  await p.evaluate(() => { window.__wsDelay = { "device_panel/set_options": 500 }; });
  const res = await ev(`const u = h._status; await u.open(); await sl(600); u.resetDraft(); u.setDraft("status_notify", !u.cfg.values.status_notify); const want = !u.cfg.values.status_backup_alert;
    const wait = u.saveAll(); await sl(50); u.setDraft("status_backup_alert", want); await wait; const mid = [JSON.stringify(u.draft) === JSON.stringify({ status_backup_alert: want }), Boolean(u.ui.saved)];
    await u.saveAll(); return [...mid, Object.keys(u.draft).length, Boolean(u.ui.saved)];`);
  check("Status: die zweite Änderung bleibt offen und lässt sich danach speichern", JSON.stringify(res) === "[true,false,0,true]", JSON.stringify(res));
  await done("Status");
}

// Laden "Anstieg": das Popup zeichnet neu, während die Zahl getippt wird
{
  const { ev, done } = await open("&charge=1");
  const res = await ev(`h._openDevice("c"); await sl(300); r.querySelector('dialog.device [data-tab="set"]').click(); await sl(100); r.querySelector('dialog.device [data-stab="chg"]').click(); await sl(100);
    for (const [key, value] of [["dev-charge", "on"], ["dev-charge-rise", "own"]]) { const el = r.querySelector('select[data-dlg="' + key + '"]'); if (!el) return [key, r.querySelector("dialog.device").innerText.slice(0, 300)]; el.value = value; el.dispatchEvent(new Event("change", { bubbles: true })); await sl(150); }
    const field = () => r.querySelector('input[data-dlg="dev-charge-rise-val"]'); const start = field().value; const title = () => r.querySelector("dialog.device h2 span").textContent;
    const paint = () => { h._devices.find((x) => x.id === "c").name += "x"; h._devForce = false; const was = title(); h._renderDevice(); return title() !== was; };
    field().focus(); field().value = "33"; const drawn = paint(); const typed = field().value; field().value = start; return [drawn, typed, paint()];`);
  check("Laden: die getippte Zahl bleibt, unverändert zeichnet das Popup neu", JSON.stringify(res) === '[false,"33",true]', JSON.stringify(res));
  await done("Laden");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
