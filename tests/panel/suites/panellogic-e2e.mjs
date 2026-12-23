// Rechnungen der Panel-Module, die man im Fenster nicht sieht (Review 2026-12): was an den Server geht, was ein Entwurf behält, und dass eine schnellere
// Fassung dasselbe Ergebnis liefert wie die einfache.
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

// Link der Integration zu den Release Notes: nur Adressen, die der Browser öffnet, nie Code
{
  const { ev, done } = await open();
  const res = await ev(`const out = {}; const st = h._updState.bind(h);
    for (const url of ["https://example.org/r", "/local/notes.html", "homeassistant://navigate/x", "javascript:alert(1)", " java\\tscript:alert(1)", "JAVASCRIPT:alert(1)", "data:text/html,x", "vbscript:x", "http://[kaputt", ""]) {
      h._upd = { entity: "update.x", name: "X", step: "info", backup: true }; h._updState = () => ({ a: { release_url: url, installed_version: "1", latest_version: "2" }, features: 5, running: false, percent: null, gone: false, st: { state: "on" } });
      h._renderUpdate(); out[url] = r.querySelector("dialog.upd-dlg a.rn-gh")?.getAttribute("href") ?? null;
    }
    h._updState = st; h._upd = null; return out;`);
  const kept = ["https://example.org/r", "/local/notes.html", "homeassistant://navigate/x", "http://[kaputt"];
  check("Release-Link: gewöhnliche Adressen unverändert", kept.every((u) => res[u] === u) && res[""] === null, JSON.stringify(res));
  check("Release-Link: javascript:, data: und vbscript: ergeben keinen Link", Object.entries(res).every(([u, href]) => kept.includes(u) || href === null), JSON.stringify(res));
  await done("Release-Link");
}

// Routine mit Auslöser: was an den Server geht
{
  const { ev, done } = await open();
  const res = await ev(`const T = await import("/device_panel/panel/routine-trigger.js");
    const tree = (kind, value) => ({ op: "and", items: [{ uid: "1", entity_id: "sensor.t", kind, value }] }); const sent = (kind, value) => T.treeToServer(tree(kind, value)).items[0].value; const num = (kind, value) => T.treeToServer(tree(kind, value), () => true).items[0].value;
    return { valid: T.treeValid(tree("above", "21,5")), above: sent("above", "21,5"), below: sent("below", "5.5"), minus: sent("below", "-3"), is: sent("is", "21,5"), text: sent("is", "an"), change: sent("change", ""),
      num: num("is", "21,5"), numPoint: num("is", "21.5"), numStep: num("is", 21.5), numWord: num("is", "voll"), payload: T.triggerPayload({ ...T.triggerDefaults(), kind: "trigger", conds: tree("is", "21,5"), backKind: "trigger", backConds: tree("is", "4,5") }, () => true) };`);
  check("Bedingung über/unter mit Komma: gültig und als Zahl gesendet", res.valid && res.above === 21.5 && res.below === 5.5 && res.minus === -3, JSON.stringify(res));
  check("Bedingung \"ist\" mit Text bleibt, wie getippt", res.is === "21,5" && res.text === "an" && res.change === null, JSON.stringify(res));
  check("Bedingung \"ist\" mit Zahl: Komma gilt als Dezimalzeichen, auch beim Zurückschalten", res.num === "21.5" && res.numPoint === "21.5" && res.numStep === 21.5 && res.numWord === "voll" && res.payload.conditions.items[0].value === "21.5" && res.payload.back_conditions.items[0].value === "4.5", JSON.stringify(res));
  await done("Bedingungen");
}

// Eine ungültige Pause im Reiter "Auslöser" hält eine Routine zu einer Zeit nicht auf
{
  const { ev, done } = await open();
  const res = await ev(`const T = await import("/device_panel/panel/routine-trigger.js"); const pay = (kind, pauseS) => T.triggerPayload({ ...T.triggerDefaults(), kind, pauseS }).pause_s; return [pay("repeat", NaN), pay("repeat", 300), pay("trigger", 300), Number.isNaN(pay("trigger", NaN))];`);
  check("Pause: ausserhalb des Auslösers nur gültige Werte, sonst der Standard", JSON.stringify(res) === "[60,300,300,true]", JSON.stringify(res));
  await done("Pause");
}

// Assistent der Routinen ohne Fenster: zwei Lampen und eine Szene, jeweils an einem eigenen Gerät
const ROUTINE = `const ent = (id, domain, actions) => ({ entity_id: id, name: id, domain, actions, options: [], available: true, state: "off" });
  const ents = { A: [ent("light.a", "light", ["on", "off"])], B: [ent("light.b", "light", ["on", "off"])], S: [ent("scene.s", "scene", ["activate"])] };
  const call = h._hass.callWS; h._hass.callWS = async (m) => (m.type.endsWith("routine_devices") ? { devices: [{ id: "A", entities: 1 }, { id: "B", entities: 1 }, { id: "S", entities: 1 }] } : m.type.endsWith("routine_get") ? { entities: ents[m.device_id], routines: [], targets: [], limits: {} } : /routine_(preview|save)$/.test(m.type) ? {} : call(m));
  const u = h._routines; u.paint = () => {}; u.inScope = () => true; const click = (ds) => u.onClick({ target: { closest: () => ({ dataset: ds }) } });
  const choose = async (device, entity) => { click({ rt: "dev", id: device }); await u.chooseDevice(); click({ rt: "pick", id: entity }); await sl(20); };
  await u.startNewFromAll(); await choose("A", "light.a");`;

// Ziel entfernen, das sich zurückschalten liess: übrig bleibt eine Szene
{
  const { ev, done } = await open();
  const res = await ev(`${ROUTINE} Object.assign(u.wiz.draft, { backKind: "duration", back_s: 600 }); await u.addTarget(); await choose("S", "scene.s"); const before = u.wiz.draft.backKind;
    click({ rt: "tg-del", i: "0" }); await sl(20); return [before, u.targets().map((x) => x.entity_id).join(), u.wiz.draft.backKind, u.wiz.draft.back_s, u.payload().back_kind];`);
  check("Routine: nur noch eine Szene, kein Zurückschalten mehr", JSON.stringify(res) === '["duration","scene.s","none",0,"none"]', JSON.stringify(res));
  const keep = await ev(`${ROUTINE} Object.assign(u.wiz.draft, { backKind: "duration", back_s: 600 }); await u.addTarget(); await choose("B", "light.b"); click({ rt: "tg-del", i: "0" }); await sl(20); return [u.targets().map((x) => x.entity_id).join(), u.wiz.draft.backKind, u.wiz.draft.back_s];`);
  check("Routine: bleibt eine Lampe, bleibt das Zurückschalten", JSON.stringify(keep) === '["light.b","duration",600]', JSON.stringify(keep));
  await done("Ziel entfernen");
}

// Ein zweites Ziel begonnen und ohne Entität verlassen: wieder die Einzelseite
{
  const { ev, done } = await open();
  const res = await ev(`${ROUTINE} await u.addTarget(); click({ rt: "tg-edit", i: "0" }); await sl(50); const one = [u.wiz.draft.tg.length, u.targets().map((x) => x.entity_id).join(), u.wiz.step];
    await u.addTarget(); await choose("B", "light.b"); click({ rt: "tg-edit", i: "0" }); await sl(50); return [...one, u.wiz.draft.tg.length, u.targets().map((x) => x.entity_id).join(), u.wiz.cur, u.wiz.draft.entity_id];`);
  check("Routine: unfertiges zweites Ziel fällt ganz weg, zwei fertige bleiben bearbeitbar", JSON.stringify(res) === '[0,"light.a",1,2,"light.a,light.b",0,"light.a"]', JSON.stringify(res));
  await done("Zweites Ziel");
}

// Einrichtungsassistent fortsetzen: Ausschlüsse von Integrationen und Geräten, die gerade nicht in der Liste stehen (deaktiviert), bleiben
{
  const { ev, done } = await open();
  const res = await ev(`const w = h._wizard; const base = { exclude_integrations: ["hue", "alt"], exclude_types: [], exclude_devices: ["d1", "deaktiviert"], updates_kinds: ["devices"], charge_integrations: [], wizard_draft: null, offline_after: 5 };
    const fresh = () => { w.s = { step: "messages", base, d: null, opts: { limits: {}, notify_targets: [], catalog: { updates: [] }, overrides: {} }, data: { integrations: [{ domain: "hue", name: "Hue", devices: 1 }, { domain: "shelly", name: "S", devices: 1 }], devices: [{ id: "d1", domain: "hue", type: "x", name: "1" }, { id: "s1", domain: "shelly", type: "x", name: "2" }], labels: [] }, q: {} }; w.s.d = w.draftFrom(base); };
    fresh(); const saved = JSON.parse(JSON.stringify({ step: "messages", d: w.serialize(w.s.d) }));
    fresh(); w.restore(saved); const same = [[...w.s.d.exI].sort().join(), [...w.s.d.exD].sort().join()];
    // Wieder eingeschaltet und unbekannt Gewordenes: bleibt weg
    fresh(); w.restore({ ...saved, d: { ...saved.d, exI: ["hue", "nie_gesehen"], exD: ["d1"] } }); const less = [[...w.s.d.exI].join(), [...w.s.d.exD].join()]; w.s = null; return [...same, ...less];`);
  check("Assistent: Ausschlüsse nach dem Fortsetzen vollständig", res[0] === "alt,hue" && res[1] === "d1,deaktiviert", JSON.stringify(res));
  check("Assistent: Abgewähltes und Unbekanntes kommt nicht dazu", res[2] === "hue" && res[3] === "d1", JSON.stringify(res));
  await done("Assistent");
}

// Einstellungen: ungültige Zeit von "Ausfall bei Stille", danach zurückgesetzt: "Speichern" darf nicht gesperrt bleiben
{
  const { ev, done } = await open();
  const res = await ev(`await h._openSettings(); await sl(500); const [a, z] = Object.keys(h._integrations); const bad = () => Object.keys(h._settingsErrors()).filter((k) => k.startsWith("silent")).join();
    const set = (...scopes) => { h._silentUi = {}; for (const s of scopes) h._silentUi[s] = { unit: "min", raw: "5", error: true }; };
    set("integ:" + a); const out = [bad()]; h._resetScope(a); out.push(bad());
    set("integ:" + a, "integ:" + z); h._resetScope(a); out.push(bad());
    const all = document.createElement("button"); all.dataset.set = "integ-reset-all"; r.querySelector("dialog.settings").appendChild(all);
    set("integ:" + a, "integ:" + z); all.click(); await sl(50); out.push(bad());
    // Labels und der globale Wert haben ihren eigenen Abschnitt: ihr Fehler bleibt
    set("integ:label:x", "global"); all.click(); await sl(50); out.push(bad()); h._silentUi = {}; return out;`);
  check("Stille: Fehler fällt mit dem Zurücksetzen weg, nur für das Zurückgesetzte", JSON.stringify(res) === '["silent_after_integrations","","silent_after_integrations","","silent_after_integrations,silent_after"]' || JSON.stringify(res) === '["silent_after_integrations","","silent_after_integrations","","silent_after,silent_after_integrations"]', JSON.stringify(res));
  await done("Stille");
}

// Sortieren nach einer Spalte und nach Namen: ein Vergleicher für alle statt eines neuen je Vergleich, gleiche Reihenfolge
{
  const { ev, done } = await open();
  const res = await ev(`let n = 7; const rnd = (k) => (n = (n * 48271) % 2147483647) % k; const chars = [..."aAäÄbBzZé0129 -_🙂"]; const word = () => Array.from({ length: 1 + rnd(6) }, () => chars[rnd(chars.length)]).join("");
    const list = Array.from({ length: 400 }, (_, i) => ({ id: String(i), name: word(), model: word(), online: true }));
    const native = String.prototype.localeCompare; let slow = 0; String.prototype.localeCompare = function (...a) { if (a.length > 1) slow++; return native.apply(this, a); };
    const view = h._view; const value = h._sortValue.bind(h); Object.defineProperty(h, "_view", { value: { ...view, sort: "model", dir: "asc" }, configurable: true }); h._sortValue = (d, key) => (key === "model" ? d.model : value(d, key));
    const got = [...list].sort(h._sortCmp()).map((d) => d.id).join(); const fast = slow; delete h._view; h._sortValue = value;
    const want = [...list].sort((a, b) => native.call(a.model, b.model, undefined, { numeric: true }) || native.call(a.name, b.name)).map((d) => d.id).join();
    slow = 0; const devices = h._devices; h._devices = list; h._magic.wiz = { devQuery: "" }; const rows = h._magic.deviceRows().map((d) => d.id).join(); const magic = slow; h._devices = devices; h._magic.wiz = null; String.prototype.localeCompare = native;
    const wantRows = [...list].sort((a, b) => native.call(a.name, b.name, h._locale() || undefined, { sensitivity: "base" })).map((d) => d.id).join();
    return { same: got === want, fast, rows: rows === wantRows, magic };`);
  check("Sortieren: gleiche Reihenfolge wie einzeln verglichen", res.same && res.rows, JSON.stringify(res));
  check("Sortieren: kein neuer Vergleicher je Vergleich", res.fast === 0 && res.magic === 0, JSON.stringify(res));
  await done("Sortieren");
}

// Zeitangaben im Protokoll: ein gemerkter Formatierer statt eines neuen je Zeile, gleicher Text
for (const lang of ["de", "en"]) {
  const { ev, done } = await open("", `ha-sim.html?lang=${lang}&theme=light`);
  const res = await ev(`const u = h._protocol; const loc = h._locale(); const at = Array.from({ length: 300 }, (_, i) => 1.7e9 + i * 654321.5); at.push(NaN);
    const want = at.map((x) => { const d = new Date(x * 1000); return [d.toLocaleDateString(loc, { day: "2-digit", month: "2-digit", year: "numeric" }) + " · " + d.toLocaleTimeString(loc, { hour: "2-digit", minute: "2-digit", second: "2-digit" }), d.toLocaleTimeString(loc, { hour: "2-digit", minute: "2-digit", second: "2-digit" }), d.toLocaleDateString(loc, { weekday: "short", day: "numeric", month: "numeric", year: "numeric" })]; });
    let slow = 0; const keep = {}; for (const k of ["toLocaleDateString", "toLocaleTimeString"]) { keep[k] = Date.prototype[k]; Date.prototype[k] = function (...a) { slow++; return keep[k].apply(this, a); }; }
    const got = at.map((x) => [u.fmtStamp(x), h._logTime({ at: x }), h._logDay({ at: x })]); Object.assign(Date.prototype, keep);
    const bad = want.findIndex((w, i) => w.join("|") !== got[i].join("|")); return { bad, slow, first: got[0], want: want[bad] || null, got: got[bad] || null };`);
  check(`Zeitangaben (${lang}): gleicher Text wie einzeln formatiert`, res.bad === -1, JSON.stringify(res));
  check(`Zeitangaben (${lang}): kein neuer Formatierer je Zeile`, res.slow === 0, String(res.slow));
  await done("Zeitangaben");
}

// Verlauf der Verfügbarkeit: jeder rote Abschnitt nennt den ganzen Ausfall, auch über Lücken ohne Daten; ohne für jeden Abschnitt alle Ausfälle abzusuchen
{
  const { ev, done } = await open();
  const res = await ev(`let n = 11; const rnd = (k) => (n = (n * 48271) % 2147483647) % k; let bad = null, searches = 0, tips = 0; h._detailId = h._devices[0].id; h._statKind = "avail";
    const find = Array.prototype.find;
    for (let run = 0; run < 150 && !bad; run++) {
      const segs = [], outages = []; let t = 1.7e9; const start = t; let open = null;
      for (let i = 0, count = 1 + rnd(run % 10 ? 40 : 1500); i < count; i++) {
        const state = [1, 0, 0, null][rnd(4)]; const len = [1, 2, 60, 900, 7200][rnd(5)] + rnd(3) / 2;
        if (state === 0) { if (!open) outages.push((open = [t, t + len])); else open[1] = t + len; } else if (state === 1) open = null;
        segs.push([t, t + len, state]); t += len;
      }
      if (rnd(5) === 0) outages.splice(rnd(outages.length || 1), 1); // ein Abschnitt ohne passenden Ausfall
      h._hist = { key: h._histKey("30d"), loading: false, data: { start, end: t, segments: segs, outages, summary: null } };
      Array.prototype.find = function (...a) { if (this.length > 100 && this === this && Array.isArray(this[0]) && this[0].length === 3 && this[0][2] === 0) searches++; return find.apply(this, a); };
      let html; try { html = h._historyHtml("30d"); } finally { Array.prototype.find = find; }
      const box = document.createElement("div"); box.innerHTML = html; const got = [...box.querySelectorAll(".seg[data-dur]")].map((e) => e.dataset.dur + "|" + e.dataset.tip.split("–")[0]);
      const first = segs.find((s) => s[2] != null); const view = first && t - first[0] < (t - start) * 0.1 ? first[0] : start;
      const want = segs.filter((s) => s[1] > view && s[2] === 0).map((s) => { const o = outages.find((x) => x[0] <= s[0] + 1 && s[1] <= x[1] + 1) || s; return h._fmtSeconds(o[1] - o[0]) + "|" + h._fmtTime(o[0], true); });
      tips += want.length; if (got.length !== want.length || got.some((x, i) => x !== want[i])) bad = { run, got: got.length, want: want.length, at: got.findIndex((x, i) => x !== want[i]) };
    }
    h._hist = null; h._detailId = null; return { bad, searches, tips };`);
  check("Verlauf: jeder Abschnitt nennt denselben Ausfall wie die einfache Suche", res.bad === null && res.tips > 1000, JSON.stringify(res));
  // Früher rund 5300 (je Abschnitt eine); es bleibt je Verlauf höchstens eine über die Abschnitte (Beginn der Daten)
  check("Verlauf: keine Suche über alle Ausfälle je Abschnitt", res.searches <= 20, String(res.searches));
  await done("Verlauf");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
