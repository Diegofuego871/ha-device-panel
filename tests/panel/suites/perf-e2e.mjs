// Weniger Arbeit im Browser (2.268.0), gleiches Bild: Die Tabelle gleicht nur geänderte Zeilen ab, der 24-Std.-Streifen besteht aus höchstens drei Pfaden,
// die Karten laden Texte und Stile erst, wenn es eine gibt, und die Status-App holt die Einstellungen nur für ihren Reiter.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const js = (x) => JSON.stringify(x);

async function open(query = "", mobile = false) {
  const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } : { viewport: { width: 1400, height: 900 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=de&theme=light${query}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(() => document.querySelector("device-panel")?.shadowRoot?.querySelectorAll(".dev").length > 1, null, { timeout: 15000 });
  const ev = (code) => f.evaluate(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; const sl = (n) => new Promise((x) => setTimeout(x, n)); return (async () => { ${code} })()`));
  const done = async (label) => { check(`${label}: keine Skriptfehler`, errors.length === 0, errors.join(" | ")); await ctx.close(); };
  return { p, ev, done };
}

// Tabelle: nach jeder Änderung genau der Baum, den ein Neuaufbau ergäbe
{
  const { ev, done } = await open();
  const res = await ev(`window.clearInterval(h._timer); window.clearInterval(h._tick); h._fetch = () => {}; await sl(300); const list = r.querySelector(".list"); let seed = 5; const rnd = (n) => (seed = (seed * 48271) % 2147483647) % n;
    // Name der Attribute sortiert: ihre Reihenfolge ist ohne Bedeutung
    const plain = (root) => { for (const e of root.querySelectorAll("*")) { const at = [...e.attributes].map((a) => [a.name, a.value]).sort((x, y) => (x[0] < y[0] ? -1 : 1)); for (const [n] of at) e.removeAttribute(n); for (const [n, v] of at) e.setAttribute(n, v); } return root.innerHTML; };
    const fresh = () => { const box = document.createElement("div"); box.innerHTML = h._listHtml(h._visibleRows ? h._visibleRows() : rows); return box; };
    let rows = null; const real = h._listHtml.bind(h); h._listHtml = (x) => { rows = x; return real(x); };
    const out = { wrong: 0, steps: 0 };
    for (let n = 0; n < 60; n += 1) {
      const d = h._devices[rnd(h._devices.length)]; const act = rnd(7);
      if (act === 0) d.name = "Gerät " + rnd(1000); else if (act === 1) d.online = d.online === false; else if (act === 2 && d.battery) d.battery = { level: rnd(100), low: rnd(2) === 0 };
      else if (act === 3 && d.avail24) d.avail24 = { ...d.avail24, strip: d.avail24.strip.map(() => rnd(3)), pct: rnd(1000) / 10 }; else if (act === 4) h._devices = [...h._devices].reverse(); else if (act === 5) d.area = d.area ? null : "Flur"; else h._setView({ dir: rnd(2) ? "asc" : "desc", sort: rnd(2) ? "name" : "default" });
      h._render(); const want = document.createElement("div"); want.innerHTML = real(rows); const have = list.cloneNode(true); out.steps += 1; if (plain(have) !== plain(want)) out.wrong += 1;
    }
    // Eine Änderung an einem Gerät fasst nur seine Zeile an
    h._setView({ sort: "name", dir: "asc" }); h._render(); await sl(50); const dev = h._devices.find((x) => x.avail24); const touched = new Set(); const mo = new MutationObserver((l) => { for (const m of l) touched.add((m.target.closest ? m.target : m.target.parentElement).closest("tr")?.dataset.open || "?"); });
    mo.observe(list, { subtree: true, childList: true, attributes: true, characterData: true }); dev.avail24 = { ...dev.avail24, pct: 12.3 }; h._render(); await sl(50); mo.disconnect(); out.touched = [...touched]; out.dev = dev.id;
    // Fokus auf einer anderen Zeile bleibt
    const other = [...r.querySelectorAll("tr.dev")].find((x) => x.dataset.open !== dev.id); other.focus(); dev.avail24 = { ...dev.avail24, pct: 45.6 }; h._render(); out.focus = r.activeElement === other; out.text = [...r.querySelectorAll("tr.dev")].find((x) => x.dataset.open === dev.id).textContent.includes("45,6"); return out;`);
  check("Tabelle: nach 60 zufälligen Änderungen derselbe Baum wie bei einem Neuaufbau", res.wrong === 0 && res.steps === 60, js(res));
  check("Tabelle: eine Änderung fasst nur die Zeile des Geräts an, der Fokus bleibt", js(res.touched) === js([res.dev]) && res.focus && res.text, js(res));
  const strip = await ev(`const s = [...r.querySelectorAll("svg.strip")]; return { n: s.length, most: Math.max(...s.map((x) => x.children.length)), bars: s.every((x) => [...x.children].reduce((k, e) => k + (e.getAttribute("d").match(/M/g) || []).length, 0) === 48), wide: s[0]?.getBoundingClientRect().width };`);
  check("Streifen: 48 Balken in höchstens drei Pfaden", strip.n > 0 && strip.most <= 3 && strip.bars && strip.wide === 96, js(strip));
  await done("Tabelle");
}

// Abfrage im Takt mit geteilter Liste, nach einer eigenen Änderung nicht
{
  const { p, ev, done } = await open();
  await ev(`await sl(300); window.clearInterval(h._timer);`);
  const n = await p.evaluate(() => window.__wsCalls.filter((m) => m.type.endsWith("list_devices")).length);
  await ev(`await h._fetch(); await h._fetch(true); await h._fetch(); const call = h._hass.callWS; h._hass.callWS = (m) => (m.type.endsWith("list_devices") ? Promise.reject(new Error("weg")) : call(m)); await h._fetch(true); h._hass.callWS = call; await h._fetch(); await h._fetch();`);
  const shared = await p.evaluate((k) => window.__wsCalls.filter((m) => m.type.endsWith("list_devices")).slice(k).map((m) => Boolean(m.shared)), n);
  check("Liste: nach einer Änderung der Stand von jetzt, auch nach einem Fehlversuch", js(shared) === js([true, false, true, false, true]), js(shared));
  // Update eingespielt, Home Assistant noch nicht neu gestartet: das alte Backend kennt "shared" nicht
  const old = await ev(`const call = h._hass.callWS; const seen = []; h._hass.callWS = (m) => { if (!m.type.endsWith("list_devices")) return call(m); seen.push(Boolean(m.shared)); return m.shared ? Promise.reject({ code: "invalid_format", message: "extra keys not allowed" }) : call(m); }; await h._fetch(); await h._fetch(); h._hass.callWS = call; return [seen, h._error || null, h._devices.length > 1];`);
  check("Liste: altes Backend ohne \"shared\" geht weiter", js(old) === js([[true, false, false], null, true]), js(old));
  await done("Liste");
}

// Status-App: Einstellungen nur, wenn ihr Reiter sie zeigt
{
  const { p, ev, done } = await open();
  const count = () => p.evaluate(() => window.__wsCalls.filter((m) => m.type.endsWith("get_options")).length);
  const from = await count();
  await ev(`h._status.open(); await sl(300); window.clearInterval(h._status._timer);`);
  const opened = (await count()) - from;
  await ev(`await h._status.load(); await h._status.load();`);
  const idle = (await count()) - from;
  await ev(`r.querySelector('dialog.status-dlg [data-st-tab="settings"]').click(); await sl(300);`);
  const tab = (await count()) - from;
  await ev(`await h._status.load();`);
  const beat = (await count()) - from;
  const text = await ev(`return !!r.querySelector("dialog.status-dlg [data-st-notify]")`);
  check("Status: Einstellungen beim Öffnen, beim Wechsel auf den Reiter und dort im Takt", js([opened, idle, tab, beat, text]) === js([1, 1, 2, 3, true]), js([opened, idle, tab, beat, text]));
  await done("Status");
}

// card.js auf einer Seite ohne Karte: keine Texte und Stile; mit Karte einmal für alle
{
  const ctx = await b.newContext({ viewport: { width: 1200, height: 900 } });
  const p = await ctx.newPage();
  const loaded = [];
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("request", (q) => { const m = /panel\/([a-z-]+\.js)/.exec(q.url()); if (m) loaded.push(m[1]); });
  await p.route("**/card-sim.html*", (route) => route.fulfill({ contentType: "text/html", body: "<!doctype html><body></body>" }));
  await p.goto("http://127.0.0.1:8950/card-sim.html?leer=1");
  const names = await p.evaluate(async () => { await import("/device_panel/panel/card.js?v=1"); return window.customCards.map((c) => [c.name, c.description.length > 20]); });
  await p.waitForTimeout(300);
  check("Karten: ohne Karte auf der Seite kommt nur card.js, die Namen stehen in der Auswahl", js(loaded) === js(["card.js"]) && names.length === 3 && names.every(([a, long]) => a.startsWith("Device Panel: ") && long), js([loaded, names]));
  const two = await p.evaluate(async () => {
    const state = { state: "90", last_updated: "x", attributes: { total: 10, online: 9, offline: 1, stable: 9, pulse: [0, 1, 0], offline_list: [{ id: "a", name: "Lampe", since: new Date().toISOString() }] } };
    const hass = { language: "de", states: { "sensor.v": state }, entities: { "sensor.v": { platform: "device_panel", translation_key: "availability" } }, user: { is_admin: true } };
    const cards = ["device-panel-card", "device-panel-offline-card"].map((t) => { const c = document.createElement(t); c.setConfig({}); document.body.append(c); c.hass = hass; return c; });
    const early = cards.map((c) => c.getCardSize());
    for (let i = 0; i < 50 && !cards.every((c) => c.shadowRoot.querySelector(".kt")); i += 1) await new Promise((x) => setTimeout(x, 50));
    return { early, tiles: cards.map((c) => c.shadowRoot.querySelectorAll(".kt").length), shared: cards[0].shadowRoot.adoptedStyleSheets[0] === cards[1].shadowRoot.adoptedStyleSheets[0], styled: getComputedStyle(cards[0].shadowRoot.querySelector(".cgrid")).display, text: cards[1].shadowRoot.textContent.includes("Lampe") };
  });
  check("Karten: mit Karte kommen Texte und Stile, einmal für alle", js(loaded) === js(["card.js", "strings.js", "styles.js", "clock.js", "pulse.js"]) && js(two) === js({ early: [6, 3], tiles: [3, 1], shared: true, styled: "grid", text: true }), js([loaded, two]));
  check("Karten: keine Skriptfehler", errors.length === 0, errors.join(" | "));
  await ctx.close();
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
