// Rundgang durch alle Fenster mit vergifteten Texten (2.268.0): jeder Text aus dem Backend und aus den Zuständen von Home Assistant trägt ein Stück HTML
// (siehe sim/ha-sim.html, ?xss=1). Wird es irgendwo als HTML statt als Text eingesetzt, meldet es sich. Anders als xss-run.mjs (alle Suiten, von Hand)
// hängt der Rundgang an keinem Text: er öffnet jedes Fenster und tippt jeden Reiter, Filter und Aufklapper an, nie Speichern oder Löschen.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };

// Daten für Fenster, die im Simulator sonst leer sind (alles erfunden); vergiftet werden sie in callWS
const seed = () => {
  const now = Date.now() / 1000, iso = new Date().toISOString();
  window.__magic = { tests: [], seq: 10, rules: ["d", "a"].map((id, i) => ({ id: `r0000000000${i}`, device_id: id, entity_id: "sensor.probe", name: "Regel", kind: "below", value: 12, for_s: 600, message: "Meldung {value}",
    body: "Text", recover: true, recover_message: "Zurück", recover_body: "", repeat_s: 0, target: null, enabled: true, critical: false, critical_volume: 10, reset_value: null })) };
  window.__routines = { seq: 3, runs: [], tests: [], list: ["d", "a"].map((id, i) => ({ id: `aaaaaaaaaaa${i}`, device_id: id, entity_id: "switch.plug", name: "Routine", action: "on", back_s: null, kind: "repeat", delay_s: null,
    date: null, time: "06:30", repeat: "daily", weekdays: null, mday: null, enabled: true, push: false, target: null, created: now })) };
  window.__rg = { own: [{ id: "g1", name: "Familie", service: "notify.familie", members: ["notify.mobile_app_handy_anna"], registered: true }], ha: [{ name: "Alle", service: "notify.alle", members: ["notify.fernseher"] }],
    candidates: ["notify.mobile_app_handy_anna", "notify.fernseher"] };
  window.__hc = [{ id: "a1", name: "Haus", url: "https://hc-ping.com/00000000-1111-2222-3333-444444444444", interval: 300, fail_suffix: "", cases: ["offline"], status: { at: iso, sent: "ok", result: "ok", code: 200, test: false },
    log: { state: "ok", since: iso } }];
};

async function tour(label, mobile, stops) {
  const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } : { viewport: { width: 1400, height: 1000 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto("http://127.0.0.1:8950/ha-sim.html?lang=de&theme=light&updapp=1&xss=1");
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(() => document.querySelector("device-panel")?.shadowRoot?.querySelectorAll(".dev").length > 1, null, { timeout: 15000 });
  await p.evaluate(seed);
  for (const [name, code] of stops) {
    const seen = await f.evaluate(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; const sl = (n) => new Promise((x) => setTimeout(x, n));
      // Alles antippen, was nur umschaltet; was dadurch neu erscheint, kommt in der nächsten Runde dran
      let poisoned = false;
      const look = () => { poisoned ||= [...r.querySelectorAll("dialog[open]")].some((d) => d.innerHTML.includes("onerror=")); };
      const crawl = async (max = 90) => { look(); const done = new Set(); let n = 0; for (let round = 0; round < 6 && n < max; round += 1) { let fresh = false;
        for (const el of r.querySelectorAll('dialog[open] :is(.sub-tab, .mon-tab, .chip, .set-sec-head, .ovr-toggle, [aria-expanded="false"], [role="tab"])')) {
          if (n >= max || !el.isConnected || el.disabled || el.closest(".dlg-actions, .dlg-close")) continue;
          const key = [el.closest("dialog").className, el.tagName, ...Object.entries(el.dataset).flat(), el.className.replace(/ on\\b| open\\b/g, "")].join("|");
          if (done.has(key)) continue; done.add(key); fresh = true; n += 1; try { el.click(); } catch {} await sl(12); look();
        } if (!fresh) break; await sl(120); look(); } return n; };
      const close = () => { for (const d of [...r.querySelectorAll("dialog[open]")].reverse()) d.close(); };
      return (async () => { ${code} const n = await crawl(); const size = [...r.querySelectorAll("dialog[open]")].reduce((a, d) => a + d.innerHTML.length, 0); close(); await sl(60); return [n, size, poisoned]; })()`)).catch((e) => String(e).slice(0, 200));
    const hits = await p.evaluate(() => window.__xssHits);
    check(`[${label}] ${name}: Fenster offen, vergiftete Texte darin, kein HTML ausgeführt`, Array.isArray(seen) && seen[1] > 500 && (seen[2] || name.includes("(ohne Namen)")) && hits === 0, JSON.stringify([seen, hits]));
  }
  const inPage = await f.evaluate(() => document.querySelector("device-panel").shadowRoot.querySelectorAll('img[src="x"]').length);
  check(`[${label}] Übersicht: vergiftete Namen nur als Text`, inPage === 0 && (await f.evaluate(() => document.querySelector("device-panel").shadowRoot.querySelector(".list").textContent.includes("onerror="))));
  check(`[${label}] keine Skriptfehler`, errors.length === 0, [...new Set(errors)].slice(0, 3).join(" | "));
  await ctx.close();
}

const device = (id, tab = "ov") => `h._openDevice("${id}", "${tab}"); await sl(350);`;
const STOPS = [
  ["Gerät D", device("d")],
  ["Gerät E, Einstellungen", device("e", "set")],
  ["Bibliothek der Batterietypen", `const d = h._devices.find((x) => x.has_battery); h._openDevice(d.id); await sl(300); h._btLib = { dev: d.id, open: true, q: "beispiel", items: [], total: 0, loading: false, done: true, enabled: true, count: 0, error: null, seq: 0 };
    r.querySelector('dialog.device [data-tab="set"]')?.click(); await sl(80); r.querySelector('dialog.device [data-stab="bat"]')?.click(); await sl(80); const res = await h._hass.callWS({ type: "device_panel/battery_library_search", query: "beispiel" }); Object.assign(h._btLib, { items: res.items, total: res.total, count: res.count }); h._devForce = true; h._renderDevice(); await sl(80); if (!r.querySelector(".bt-lib-row")) throw new Error("Trefferliste fehlt");`],
  ["Verlauf Verfügbarkeit", `${device("d")} h._openStat("7d", "avail"); await sl(400);`],
  ["Verlauf Empfang", `${device("d")} h._openStat("7d", "signal"); await sl(400);`],
  ["Puls", `h._openPulse(); await sl(200);`],
  ["Einstellungen", `await h._openSettings(); await sl(400);`],
  ["Ansicht (ohne Namen)", `h._openView(); await sl(300);`],
  ["Updates", `await h._updApp.open(); await sl(300);`],
  ["Magic Push", `h._openMagicAll(); await sl(500);`],
  ["Alle Routinen", `h._openRtAll(); await sl(500);`],
  ["Protokoll", `h._protocol.open({ kind: "all" }); await sl(500);`],
  ["Status", `h._status.open("services"); await sl(500);`],
  ["Launcher (ohne Namen)", `h._apps.openLauncher(); await sl(300);`],
  ["Empfängergruppen", `h._rg.openList(); await sl(300);`],
  ["HealthCheck", `await h._hc.load(); h._hc.openForm(h._hc.items[0]?.id || null); await sl(200); h._hc.openList?.(); await sl(200);`],
  ["Einrichtungsassistent", `await h._wizard.open(); await sl(400); for (const s of h._wizard.steps()) { h._wizard.go(s); await sl(60); for (const x of r.querySelectorAll("dialog[open] [data-wz-mopen], dialog[open] [data-wz-iopen]")) { x.click(); await sl(10); } } h._wizard.go("devices");`],
];
await tour("Desktop", false, STOPS);
await tour("Handy", true, STOPS);

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
