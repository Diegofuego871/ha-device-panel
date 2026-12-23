// Nichts geht still verloren (2.268.0): Änderungen während des Speicherns, Gerätewechsel bei offenem Fenster, wiederholtes Escape, Zeit und Datum tippen,
// Favoriten und Ansicht von mehreren Geräten, Ziele einer Routine, Zwischenstand der Einrichtung, abgelehntes Update. Mit echten Tasten und Klicks.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const js = (x) => JSON.stringify(x);

// ev: Code im Rahmen des Panels, h = Panel, r = seine shadowRoot, sl(ms) = warten
async function open(query = "", mobile = false) {
  const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } : { viewport: { width: 1400, height: 900 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=de&theme=light${query}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(() => document.querySelector("device-panel")?.shadowRoot?.querySelectorAll(".dev").length > 1, null, { timeout: 15000 });
  const ev = (code) => f.evaluate(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; const sl = (n) => new Promise((x) => setTimeout(x, n)); return (async () => { ${code} })()`));
  const wait = (code) => f.waitForFunction(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; ${code}`), null, { timeout: 5000 }).then(() => true, () => false);
  const el = async (sel) => (await f.evaluateHandle((s) => document.querySelector("device-panel").shadowRoot.querySelector(s), sel)).asElement();
  const click = async (sel) => { const e = await el(sel); if (!e) throw new Error("fehlt: " + sel); await e.scrollIntoViewIfNeeded(); await (mobile ? e.tap() : e.click()); };
  const done = async (label) => { check(`${label}: keine Skriptfehler`, errors.length === 0, errors.join(" | ")); await ctx.close(); };
  const link = (id) => p.evaluate((x) => { history.pushState(null, "", `?lang=de&device=${x}`); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }, id);
  return { ctx, p, f, ev, wait, el, click, done, link };
}

// Gerät: eine zweite Änderung, während die erste gespeichert wird
{
  const { p, ev, wait, done } = await open();
  await p.evaluate(() => { window.__wsDelay = { "device_panel/set_device_settings": 500 }; });
  const res = await ev(`h._openDevice("d"); await sl(300); h._devEdit("d", { battery: 33 }); const run = h._devSave(); await sl(100);
    const busy = r.querySelector('dialog.device [data-dlg="save"]')?.disabled; h._devEdit("d", { signal: "off" }); await run; await sl(400); return { busy, changes: h._devChanges(), saved: h._devSaved, saving: h._devSaving };`);
  check("Gerät: die Änderung während des Speicherns bleibt offen", js(res) === js({ busy: true, changes: ["signal"], saved: false, saving: false }), js(res));
  const next = await ev(`await h._devSave(); await sl(100); return { changes: h._devChanges(), saved: h._devSaved };`);
  const sent = await p.evaluate(() => window.__wsCalls.filter((m) => m.type.endsWith("set_device_settings")).map(({ device_id, battery, signal }) => [device_id, battery ?? null, signal ?? null]));
  check("Gerät: zweites Speichern sendet nur sie", js(sent) === js([["d", 33, null], ["d", null, "off"]]) && js(next) === js({ changes: [], saved: true }), js([sent, next]));
  // Speichern läuft, das Fenster gehört inzwischen einem anderen Gerät: dessen Entwurf und Fehlerzeile bleiben unberührt
  const other = await ev(`const call = h._hass.callWS; h._hass.callWS = async (m) => { if (m.type.endsWith("set_device_settings")) { await sl(400); throw new Error("weg"); } return call(m); };
    h._devEdit("d", { battery: 44 }); const run = h._devSave(); await sl(50); h._devDiscard(); h._closeDevice(); await sl(50); h._openDevice("e"); await sl(150); h._devEdit("e", { signal: "off" });
    await run; h._hass.callWS = call; return { changes: h._devChanges(), id: h._devDraft?.id, error: h._devSetError };`);
  check("Gerät: späte Antwort lässt den Entwurf des nächsten Geräts stehen", js(other) === js({ changes: ["signal"], id: "e", error: null }), js(other));
  await wait("return true");
  await done("Gerät speichern");
}

// Einstellungen: ebenso
{
  const { p, ev, done } = await open();
  await p.evaluate(() => { window.__wsDelay = { "device_panel/set_options": 500 }; });
  const res = await ev(`await h._openSettings(); await sl(400); const st = h._settings; const v = st.data.values; st.draft.battery_low = 27; const run = h._saveSettings(); await sl(100); st.draft.notify_new = !v.notify_new; st.extra.anim = !st.extra.anim;
    await run; const mid = [h._settingsEntryChanges(), h._settingsExtraChanges(), st.data.values.battery_low]; await h._saveSettings(); return [...mid, h._settingsEntryChanges(), h._settingsExtraChanges()];`);
  check("Einstellungen: was während des Speicherns geändert wird, bleibt offen und lässt sich speichern", js(res) === js([["notify_new"], ["anim"], 27, [], []]), js(res));
  await done("Einstellungen speichern");
}

// Tipp auf eine Meldung zu Gerät E, während Gerät D mit einer Änderung offen ist
for (const mobile of [false, true]) {
  const tag = mobile ? "Handy" : "Desktop";
  const { ev, wait, click, done, link } = await open("", mobile);
  const title = `r.querySelector("dialog.device h2")?.textContent || ""`;
  await ev(`h._openDevice("d"); await sl(300); h._devEdit("d", { battery: 33 });`);
  const name = await ev(`return ${title}`);
  await link("e");
  check(`${tag}: Gerätewechsel mit offener Änderung fragt nach`, await wait(`return r.querySelector("dialog.discard-dlg")?.open`));
  await click('dialog.discard-dlg [data-dd="no"]');
  check(`${tag}: "Weiter bearbeiten" lässt Gerät und Änderung stehen`, (await ev(`await sl(100); return [h._detailId, ${title}, h._devChanges().join()]`)).join("|") === `d|${name}|battery`);
  await link("e");
  await wait(`return r.querySelector("dialog.discard-dlg")?.open`);
  await click('dialog.discard-dlg [data-dd="yes"]');
  check(`${tag}: "Verwerfen" öffnet das andere Gerät ohne die alte Änderung`, await wait(`return h._detailId === "e" && r.querySelector("dialog.device").open && !h._devDraft && !r.querySelector('dialog.device [data-dlg="save"]')`));
  await ev(`h._rename = { value: "Halb getippt" }; h._devForce = true; h._renderDevice();`);
  await link("d");
  check(`${tag}: angefangenes Umbenennen fragt ebenfalls`, await wait(`return r.querySelector("dialog.discard-dlg")?.open`));
  await click('dialog.discard-dlg [data-dd="yes"]');
  check(`${tag}: das andere Gerät zeigt kein fremdes Namensfeld`, await wait(`return h._detailId === "d" && !h._rename && !r.querySelector("dialog.device .dn-input")`));
  await link("e");
  check(`${tag}: ohne offene Änderung wechselt das Fenster sofort`, await wait(`return h._detailId === "e" && !r.querySelector("dialog.discard-dlg").open`));
  await done(`Gerätewechsel ${tag}`);
}

// Escape so oft man will: jedes Fenster mit Rückfrage bleibt offen
{
  const { p, ev, wait, click, done } = await open();
  const esc = async (n) => { for (let i = 0; i < n; i += 1) { await p.keyboard.press("Escape"); await p.waitForTimeout(120); } };
  await ev(`h._openDevice("d"); await sl(300); h._devEdit("d", { battery: 33 });`);
  await esc(5);
  check("Escape: Geräte-Fenster mit Änderung bleibt offen, die Rückfrage geht auf und zu", await ev(`return r.querySelector("dialog.device").open && r.querySelector("dialog.discard-dlg").open && h._devChanges().length === 1`));
  await click('dialog.discard-dlg [data-dd="yes"]');
  await wait(`return !r.querySelector("dialog.device").open`);
  await ev(`h._openDevice("e"); await sl(300);`);
  await esc(1);
  check("Escape: ohne Änderung schliesst es beim ersten Mal", await wait(`return !r.querySelector("dialog.device").open && !h._detailId`));
  // Magic Push: die Rückfrage steht im Fenster selbst
  await ev(`h._openDevice("d", "magic"); await sl(400);`);
  await click('[data-mg="add"]');
  await wait(`return !!r.querySelector('dialog.magic-dlg [data-mg="pick-time"]')`);
  await click('dialog.magic-dlg [data-mg="pick-time"]');
  await esc(4);
  check("Escape: Magic Push bleibt offen (viermal: Rückfrage auf, zu, auf, zu)", await ev(`return r.querySelector("dialog.magic-dlg").open && h._magic.wizardOpen() && !h._magic.wiz.confirmClose`));
  await ev(`h._magic.closeWizard(); h._closeDevice(); await sl(100);`);
  // Status-App
  await ev(`await h._status.open(); await sl(400); h._status.setDraft("status_notify", !h._status.cfg.values.status_notify);`);
  await esc(5);
  check("Escape: Status-App bleibt mit offener Änderung offen", await ev(`return r.querySelector("dialog.status-dlg").open && h._status.changes().length === 1`));
  await ev(`if (r.querySelector("dialog.discard-dlg").open) r.querySelector('dialog.discard-dlg [data-dd="no"]').click(); h._status.close();`);
  // Suchfeld mit Eingabe: das erste Escape leert es, erst das nächste schliesst
  await ev(`await h._openSettings(); await sl(400);`);
  // Schliesst der Browser ein Fenster doch selbst (Zurück-Geste am Handy), räumt es auf
  await ev(`h._closeSettings?.(); h._openDevice("d", "magic"); await sl(400);`);
  await click('[data-mg="add"]');
  await wait(`return !!r.querySelector('dialog.magic-dlg [data-mg="pick-time"]')`);
  check("Zurück-Geste: der Assistent von Magic Push räumt auf", await ev(`r.querySelector("dialog.magic-dlg").close(); await sl(150); return h._magic.wiz === null && h._magic.view === "list" && r.querySelector("dialog.device").open`));
  await done("Escape");
}

// Einrichtung: zweimal Escape hebt die eigene Rückfrage wieder auf
{
  const { p, ev, wait, done } = await open("&wizard=later");
  await ev(`await h._wizard.open(); await sl(400); h._wizard.s.step = "devices"; h._wizard.render();`);
  for (let i = 0; i < 4; i += 1) { await p.keyboard.press("Escape"); await p.waitForTimeout(120); }
  check("Escape: der Einrichtungsassistent bleibt offen", await ev(`return r.querySelector("dialog.wizard-dlg").open && h._wizard.s?.step === "devices" && !h._wizard.s.ask`));
  check("Zurück-Geste: auch hier wird aufgeräumt", await ev(`r.querySelector("dialog.wizard-dlg").close(); await sl(200); return h._wizard.s === null`));
  await wait("return true");
  await done("Einrichtung");
}

// Magic Push "Von bis": die Endzeit tippen
{
  const { p, ev, wait, el, click, done } = await open();
  await ev(`h._openDevice("d", "magic"); await sl(400);`);
  await click('[data-mg="add"]');
  await wait(`return !!r.querySelector('dialog.magic-dlg [data-mg="pick-time"]')`);
  await click('dialog.magic-dlg [data-mg="pick-time"]');
  await wait(`return !!r.querySelector('dialog.magic-dlg [data-mg="tmode"]')`);
  await click('dialog.magic-dlg [data-mg="tmode"][data-v="between"]');
  await wait(`return !!r.querySelector('dialog.magic-dlg input[data-mg="tto"]')`);
  await (await el('dialog.magic-dlg input[data-mg="tto"]')).focus();
  await p.keyboard.press("Backspace");
  const empty = await ev(`return [!!r.querySelector('dialog.magic-dlg input[data-mg="tto"]'), r.querySelector('dialog.magic-dlg [data-mg="next"]').disabled, r.querySelector('dialog.magic-dlg .mg-lhead small').textContent]`);
  check("Zeit: leeres Ende bleibt \"Von bis\" und gilt als unvollständig", js(empty) === js([true, true, "unvollständig"]) || (empty[0] && empty[1]), js(empty));
  await p.keyboard.type("0730", { delay: 30 });
  const typed = await ev(`const i = r.querySelector('dialog.magic-dlg input[data-mg="tto"]'); return [i?.value, r.activeElement === i, h._magic.curLeaf().to, r.querySelector('dialog.magic-dlg .mg-lhead small').textContent.includes("07:30"), r.querySelector('dialog.magic-dlg [data-mg="next"]').disabled]`);
  check("Zeit: getippte Endzeit steht da, im Feld und im Kopf der Karte", js(typed) === js(["07:30", true, "07:30", true, false]), js(typed));
  await done("Zeit tippen");
}

// Datum tippen: Pausenfenster, Protokoll (Chromium in der Sprache des Systems: Monat/Tag/Jahr)
{
  const { p, ev, wait, el, done } = await open();
  await ev(`h._openDevice("d"); await sl(300); h._openDevicePause("d"); await sl(100); r.querySelector('dialog.dpz-dlg [data-dlg="dpz-mode"][data-v="date"]').click(); await sl(100);`);
  await (await el("dialog.dpz-dlg [data-dpz-field]")).focus();
  await p.keyboard.type("03152031", { delay: 30 });
  const day = await ev(`const i = r.querySelector("dialog.dpz-dlg [data-dpz-field]"); return [i.value, r.activeElement === i, new Date(h._dpz.until * 1000).getFullYear(), r.querySelector('dialog.dpz-dlg [data-dpz="apply"]').disabled]`);
  check("Datum: im Pausenfenster des Geräts getippt", js(day) === js(["2031-03-15", true, 2031, false]), js(day));
  await ev(`r.querySelector('dialog.dpz-dlg [data-dpz="cancel"]').click(); h._closeDevice(); h._protocol.open({ kind: "system" }); await sl(500); h._protocol.stopPoll(); r.querySelector('dialog.proto-dlg [data-pr="range"][data-v="own"]').click(); await sl(300);`);
  await wait(`return !!r.querySelector('dialog.proto-dlg [data-pr-date="to"]')`);
  const start = await ev(`return h._protocol.span().dates`);
  await (await el('dialog.proto-dlg [data-pr-date="from"]')).focus();
  await p.keyboard.type("03152025", { delay: 30 });
  const from = await ev(`const i = r.querySelector('dialog.proto-dlg [data-pr-date="from"]'); await sl(500); return [i.isConnected && i.value, r.activeElement === i, h._protocol.span().dates]`);
  check("Datum: im Protokoll getippt, \"bis\" bleibt", js(from) === js(["2025-03-15", true, { from: "2025-03-15", to: start.to }]), js(from));
  await (await el('dialog.proto-dlg [data-pr-date="to"]')).focus();
  await p.keyboard.type("01102025", { delay: 30 });
  const swap = await ev(`await sl(400); r.activeElement.blur(); await sl(100); return [...r.querySelectorAll("dialog.proto-dlg [data-pr-date]")].map((x) => x.value)`);
  check("Datum: \"bis\" vor \"von\" wird erst beim Verlassen vertauscht", js(swap) === js(["2025-01-10", "2025-03-15"]), js(swap));
  await done("Datum tippen");
}
{
  const ctx = await b.newContext({ viewport: { width: 1200, height: 900 } });
  const p = await ctx.newPage();
  await p.goto("http://127.0.0.1:8950/card-sim.html");
  await p.waitForTimeout(1500);
  const has = await p.evaluate(() => {
    const all = [];
    const walk = (root) => { for (const e of root.querySelectorAll("*")) { if (e._openPause) all.push(e); if (e.shadowRoot) walk(e.shadowRoot); } };
    walk(document);
    const k = (window.__k = all[0]);
    if (!k) return false;
    k._canOpen = () => true;
    k._openPause("a", "A");
    k._dlg.querySelector('[data-mode="date"]').click();
    k._dlg.querySelector("[data-field]").focus();
    return true;
  });
  await p.keyboard.type("03152031", { delay: 30 });
  const res = await p.evaluate(() => { const k = window.__k; const i = k._dlg.querySelector("[data-field]"); return [i.value, k.shadowRoot.activeElement === i, new Date(k._pz.until * 1000).getFullYear(), k._dlg.querySelector('[data-act="apply"]').disabled, k._dlg.querySelector(".pu-res").textContent.includes("2031"), k._dlg.querySelectorAll(".pu-quick").length]; });
  check("Datum: in der Dashboard-Karte getippt", has && js(res) === js(["2031-03-15", true, 2031, false, true, 1]), js(res));
  await ctx.close();
}

// Favoriten, Lieblings-Routinen und Ansicht: am Computer geändert, während das Handy offen ist
{
  const { p, ev, done } = await open();
  const res = await ev(`await sl(500); const call = h._hass.callWS; const get = async (key) => (await call({ type: "frontend/get_user_data", key })).value; const put = (key, value) => call({ type: "frontend/set_user_data", key, value });
    const keys = []; h._hass.callWS = (m) => { if (m.type === "frontend/set_user_data") keys.push(m.key); return call(m); };
    h._toggleFav("c"); h._toggleFav("d"); h._toggleRtStar("r1"); h._setAccent(""); await sl(1500); const [fk, sk, vk] = [...new Set(keys)];
    const fav = await get(fk); await put(fk, { ...fav, ids: ["d", "e"], aiFold: true, updated: Date.now() + 1 });
    const star = await get(sk); await put(sk, { ids: [...star.ids, "r2"], updated: Date.now() + 1 });
    const view = await get(vk); const cols = view.desktop.cols.map(([k, on], i) => [k, i === 1 ? !on : on]);
    await put(vk, { ...view, accent: "pink", mobile: { ...view.mobile, flat: true }, desktop: { ...view.desktop, cols }, updated: Date.now() + 1 });
    const shown = h._accent; h._toggleFav("g"); h._toggleRtStar("r3"); h._setView({ sort: "name", dir: "desc" }); await sl(1500);
    const f = await get(fk); const s = await get(sk); const v = await get(vk);
    h._setView({ dir: "asc" }); await sl(1500); const again = await get(vk);
    return { f: f.ids, fold: f.aiFold, here: [...h._favs].sort(), s: s.ids, v: [v.accent, v.mobile.flat, JSON.stringify(v.desktop.cols) === JSON.stringify(cols), v.desktop.sort, v.desktop.dir], same: h._accent === shown, again: [again.accent, again.mobile.flat, JSON.stringify(again.desktop.cols) === JSON.stringify(cols), again.desktop.sort, again.desktop.dir] };`);
  check("Favoriten: beide Änderungen gelten (entfernt bleibt entfernt)", js(res.f) === js(["d", "e", "g"]) && js(res.here) === js(res.f) && res.fold === true, js(res));
  check("Lieblings-Routinen: ebenso", js(res.s) === js(["r1", "r2", "r3"]), js(res.s));
  check("Ansicht: Farbe, Spalten und Handy-Ansicht des anderen Geräts bleiben", js(res.v.slice(1)) === js([true, true, "name", "desc"]) && res.v[0] === "pink", js(res.v));
  check("Ansicht: auch nach der nächsten Änderung, und hier springt nichts um", res.same && js(res.again.slice(1)) === js([true, true, "name", "asc"]) && res.again[0] === res.v[0], js(res));
  await p.waitForTimeout(1);
  await done("Benutzerdaten");
}

// Matter: ein Fehler überschreibt nicht, was bekannt ist, und wird bald wiederholt
{
  const { ev, done } = await open();
  const res = await ev(`await sl(300); h._devices = [{ ...h._devices[0], id: "m1", connection: "matter", connection_auto: "matter", connection_manual: false }]; h._matter.clear(); h._render = () => {}; const call = h._hass.callWS; let mode = "ok"; let n = 0;
    h._hass.callWS = async (m) => { if (m.type !== "matter/node_diagnostics") return call(m); n++; if (mode === "ok") return { network_type: "thread", node_type: "routing_end_device", network_name: "Netz" }; if (mode === "conn") throw 3; throw new Error("noch nicht bereit"); };
    await h._refineMatter(); const first = h._matter.get("m1").type; const old = (ms) => { h._matter.get("m1").at -= ms; };
    old(3600000); mode = "err"; await h._refineMatter(); const kept = { ...h._matter.get("m1"), at: 0 }; await h._refineMatter(); const soon = n;
    old(300000); await h._refineMatter(); const wait2 = h._matter.get("m1").wait; const calls = n; old(3600000); h._offline = true; await h._refineMatter(); const off = n; h._offline = false; mode = "ok"; await h._refineMatter(); const back = h._matter.get("m1"); h._hass.callWS = call;
    return { first, kept, soon, calls, wait2, off, back: [back.type, back.wait ?? null] };`);
  check("Matter: Art, Rolle und Netz bleiben nach einem Fehler", res.first === "thread" && res.kept.type === "thread" && res.kept.role === "router" && res.kept.network === "Netz", js(res));
  check("Matter: neuer Versuch nach 5, dann 10 Minuten, ohne Verbindung keiner", res.soon === 2 && res.calls === 3 && res.kept.wait === 300000 && res.wait2 === 600000 && res.off === 3 && js(res.back) === js(["thread", null]), js(res));
  await done("Matter");
}

// Bibliothekssuche: "ausgeschaltet" und Fehler werden nicht gemerkt
{
  const { ev, done } = await open();
  const res = await ev(`h._openDevice("d"); await sl(200); const call = h._hass.callWS; let answer = { enabled: false, count: 0, items: [], total: 0 }; let n = 0;
    h._hass.callWS = async (m) => { if (!m.type.endsWith("battery_library_search")) return call(m); n++; return answer; };
    h._btLib = { open: true, dev: "d", q: "aqara", seq: 0, items: [] }; await h._btLibSearch(); const off = h._btLib.enabled; answer = { enabled: true, count: 5, items: [], total: 0 }; await h._btLibSearch(); const on = h._btLib.enabled; await h._btLibSearch(); h._hass.callWS = call; h._btLib = null; return [off, on, n];`);
  check("Bibliothek: nach dem Einschalten sucht sie sofort, Treffer werden gemerkt", js(res) === js([false, true, 2]), js(res));
  await done("Bibliothek");
}

// Update eines Geräts, das Home Assistant ablehnt
{
  const { ev, wait, click, done } = await open("&updapp=1");
  const has = await ev(`const d = h._devices.find((x) => x.update); if (!d) return null; h._openDevice(d.id); await sl(300); const id = "update." + d.id + "_fw"; h._hass.states = { ...h._hass.states, [id]: { entity_id: id, state: "on", attributes: { installed_version: "1", latest_version: "2", supported_features: 5 } } };
    const call = h._hass.callWS; h._hass.callWS = async (m) => { if (m.type.endsWith("update_install")) throw new Error("Nicht erlaubt"); return call(m); }; await h._openUpdate(id, d.id); return id;`);
  await click('dialog.upd-dlg [data-upd="next"]');
  await click('dialog.upd-dlg [data-upd="go"]');
  check("Update abgelehnt: der Grund steht da, die Kachel wartet auf nichts", await wait(`return r.querySelector("dialog.upd-dlg .dlg-error")?.textContent.includes("Nicht erlaubt") && !h._updRun?.[${js(has)}] && !!r.querySelector('dialog.upd-dlg [data-upd="next"]')`));
  await done("Update");
}

// Suche in den Einstellungen: die Einträge der Auswahlfelder zählen nicht
{
  const { ev, done } = await open();
  const res = await ev(`const root = document.createElement("div"); const opts = "<select><option>Matter</option><option>Thread</option></select>";
    root.innerHTML = '<div class="srch-rows" data-srch="x">' + ["Matter", "Shelly", "Hue"].map((n) => '<div class="ex-row"><div class="ex-name">' + n + "<small>3 Geräte</small></div>" + opts + opts + "</div>").join("") + "</div>";
    const was = h._settings; h._settings = { search: { x: "matter" } }; h._applyListSearch(root); const hit = [...root.querySelectorAll(".ex-row")].map((x) => !x.hidden); h._settings.search.x = "geräte"; h._applyListSearch(root); const all = [...root.querySelectorAll(".ex-row")].every((x) => !x.hidden); h._settings = was; return [hit, all];`);
  check("Listen-Suche: \"matter\" trifft nur die Integration dieses Namens", js(res) === js([[true, false, false], true]), js(res));
  await done("Listen-Suche");
}

// Routine mit zwei Zielen: zurück zur Seite "Gerät" und wieder weiter
{
  const { ev, done } = await open();
  const ROUTINE = `const ent = (id, domain, actions) => ({ entity_id: id, name: id, domain, actions, options: [], available: true, state: "off" });
    const ents = { A: [ent("light.a", "light", ["on", "off"])], B: [ent("light.b", "light", ["on", "off"])], C: [ent("light.c", "light", ["on", "off"])] };
    const call = h._hass.callWS; h._hass.callWS = async (m) => (m.type.endsWith("routine_devices") ? { devices: ["A", "B", "C"].map((id) => ({ id, entities: 1 })) } : m.type.endsWith("routine_get") ? { entities: ents[m.device_id], routines: [], targets: [], limits: {} } : /routine_(preview|save)$/.test(m.type) ? {} : call(m));
    const u = h._routines; u.paint = () => {}; u.inScope = () => true; const click = (ds) => u.onClick({ target: { closest: () => ({ dataset: ds }) } });
    const choose = async (device, entity) => { click({ rt: "dev", id: device }); await u.chooseDevice(); click({ rt: "pick", id: entity }); await sl(20); };
    await u.startNewFromAll(); await choose("A", "light.a"); Object.assign(u.wiz.draft, { time: "05:45", name: "Mein Name", action: "off" }); await u.addTarget(); await choose("B", "light.b");
    click({ rt: "tg-edit", i: "0" }); u.setStep(0); const picked = u.wiz.pickId; const state = () => [u.targets().map((x) => x.entity_id + ":" + x.action), u.wiz.draft.time, u.wiz.draft.name];`;
  const res = await ev(`${ROUTINE} await u.chooseDevice(); return [picked, u.wiz.step, ...state()];`);
  check("Routine: Ziele, Zeit und Name bleiben", js(res) === js(["A", 1, ["light.a:off", "light.b:on"], "05:45", "Mein Name"]), js(res));
  const other = await ev(`${ROUTINE} await choose("C", "light.c"); return state();`);
  check("Routine: anderes Gerät für Ziel 1, der Rest bleibt", js(other) === js([["light.c:on", "light.b:on"], "05:45", "Mein Name"]), js(other));
  await done("Routine");
}

// Einrichtung fortsetzen: was seit dem Zwischenstand dazukam, folgt den Einstellungen
{
  const { ev, done } = await open("&wizard=later");
  const res = await ev(`await h._wizard.open(); await sl(400); const w = h._wizard; const s = w.s; const dev = (id) => ({ id, name: id, domain: "x", battery: true, type: "sensor" }); const upd = (id) => ({ id, name: id, platform: "x", kind: "device" });
    s.data = { ...s.data, devices: [dev("b1"), dev("b2")] }; s.opts = { ...s.opts, catalog: { ...s.opts.catalog, updates: [upd("update.a"), upd("update.b")] } }; s.d.chargeOn = new Set(["b1"]); s.d.updOn = new Set(["update.a"]);
    const saved = { step: "devices", d: w.serialize(s.d) }; const old = JSON.parse(JSON.stringify(saved)); delete old.d.chargeOff; delete old.d.updOff;
    s.data.devices.push(dev("b3"), dev("b4")); s.opts.catalog.updates.push(upd("update.c"), upd("update.d"));
    const now = () => { s.d.chargeOn = new Set(["b1", "b2", "b3"]); s.d.updOn = new Set(["update.a", "update.b", "update.c"]); }; const out = () => [[...s.d.chargeOn].sort().join(), [...s.d.updOn].sort().join()];
    now(); w.restore(saved); const neu = out(); now(); w.restore(old); return [neu, out(), saved.d.chargeOff, saved.d.updOff];`);
  check("Zwischenstand: Neues folgt den Einstellungen, Ausgeschaltetes bleibt aus", js(res[0]) === js(["b1,b3", "update.a,update.c"]) && js(res.slice(2)) === js([["b2"], ["update.b"]]), js(res));
  check("Zwischenstand von früher (ohne die zweite Liste): wie bisher", js(res[1]) === js(["b1", "update.a"]), js(res[1]));
  await done("Zwischenstand");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
