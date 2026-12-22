// Takte und Zuhörer enden mit ihrem Fenster (Review 2026-12): eine Abfrage im Sekundentakt oder eine Animation, die nach dem Schliessen weiterläuft,
// kostet Akku und Last, ohne dass man es sieht. Je Fall: läuft nach dem Schliessen nichts mehr, und läuft es nach dem erneuten Öffnen wieder.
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

// Ladeanzeige: das Fenster geht zu, bevor die Antwort da ist
{
  const { p, ev, done } = await open();
  await p.evaluate(() => { window.__wsDelay = { "device_panel/availability": 900 }; });
  await ev(`h._openDevice(h._devices[0].id); await sl(1200); h._statKind = "avail"; h._openStat("7d"); await sl(150);`);
  check("Ladeanzeige: Punkte im Verlauf", await ev(`return !!r.querySelector("dialog.stat-dlg[open] .pl-ld") && h._ldRaf !== 0`));
  // Die Antwort zeichnet ein geschlossenes Fenster nicht mehr: die Punkte bleiben darin stehen
  await ev(`r.querySelector("dialog.stat-dlg").close(); await sl(2500);`);
  check("Ladeanzeige: nach dem Schliessen läuft keine Animation mehr", await ev(`return !h._ldRaf`));
  await p.evaluate(() => { window.__wsDelay = { "device_panel/availability": 900 }; });
  check("Ladeanzeige: beim nächsten Öffnen bewegt sie sich wieder", await ev(`h._openStat("30d"); await sl(300); const css = () => r.querySelector("dialog.stat-dlg .pl-ld s")?.style.cssText || ""; const a = css(); await sl(150); return a !== "" && css() !== a;`));
  await done("Ladeanzeige");
}

// App "Updates": geschlossen, bevor die erste Antwort da ist
{
  const { p, ev, done } = await open("&updapp=1");
  await p.evaluate(() => { window.__wsDelay = { "device_panel/updates_list": 500 }; });
  await ev(`const u = h._updApp; const o = u.open(); await sl(50); u.close(); await o; await sl(50);`);
  check("Updates: geschlossen während des Ladens, kein Takt", await ev(`return !h._updApp._timer && !r.querySelector("dialog.updapp-dlg").open`));
  await p.evaluate(() => { window.__wsDelay = {}; });
  check("Updates: offen läuft der Takt", await ev(`await h._updApp.open(); return Boolean(h._updApp._timer) && r.querySelector("dialog.updapp-dlg").open`));
  check("Updates: nach dem Schliessen nicht mehr", await ev(`h._updApp.close(); await sl(100); return !h._updApp._timer`));
  await done("Updates");
}

// Status-App: Escape mehrmals mit offener Änderung (der Browser schliesst das Fenster dann selbst, ohne die Rückfrage abzuwarten)
{
  const { p, ev, done } = await open();
  await ev(`await h._status.open(); await sl(800); h._status.setDraft("status_notify", !h._status.cfg.values.status_notify); h._status.renderFoot();`);
  check("Status: offen läuft der Takt", await ev(`return r.querySelector("dialog.status-dlg").open && h._status._timer != null`));
  await ev(`r.querySelector("dialog.status-dlg").close(); await sl(100);`);
  check("Status: vom Browser geschlossen, kein Takt mehr", await ev(`return !r.querySelector("dialog.status-dlg").open && h._status._timer == null`));
  check("Status: wieder offen, wieder ein Takt", await ev(`await h._status.open(); await sl(300); return r.querySelector("dialog.status-dlg").open && h._status._timer != null`));
  // Zu und sofort wieder auf: das verspätete Ereignis "close" darf den neuen Takt nicht löschen
  check("Status: zu und gleich wieder auf, der Takt bleibt", await ev(`const d = r.querySelector("dialog.status-dlg"); d.close(); await h._status.open(); await sl(300); return d.open && h._status._timer != null`));
  void p;
  await done("Status");
}

// Protokoll "System": fragt nicht im verdeckten Tab, und nicht nach dem Schliessen
{
  const { p, ev, done } = await open();
  const calls = () => p.evaluate(() => window.__wsCalls.filter((m) => m.type === "device_panel/protocol_get").length);
  await ev(`h._protocol.open({ kind: "system" }); await sl(600);`);
  let n = await calls();
  await ev(`h._protocol.pollOnce(); await sl(200);`);
  check("Protokoll: sichtbar fragt es nach", (await calls()) === n + 1);
  n = await calls();
  await ev(`Object.defineProperty(document, "visibilityState", { value: "hidden", configurable: true }); h._protocol.pollOnce(); await sl(200); delete document.visibilityState;`);
  check("Protokoll: verdeckt fragt es nicht nach", (await calls()) === n);
  check("Protokoll: vom Browser geschlossen, kein Takt mehr", await ev(`r.querySelector("dialog.proto-dlg").close(); await sl(100); return h._protocol._poll == null`));
  await done("Protokoll");
}

// iframe-Panel (Home Assistant vor 2026.9): das Fenster von Home Assistant bleibt stehen, der Rahmen verschwindet beim Verlassen des Panels
{
  const { p, done } = await open("&iframe=1");
  const counts = await p.evaluate(async () => {
    const sl = (n) => new Promise((x) => setTimeout(x, n));
    const set = new Set();
    const add = window.addEventListener.bind(window), del = window.removeEventListener.bind(window);
    window.addEventListener = (t, fn, o) => { if (t === "location-changed") set.add(fn); return add(t, fn, o); };
    window.removeEventListener = (t, fn, o) => { if (t === "location-changed") set.delete(fn); return del(t, fn, o); };
    const src = document.getElementById("panel-frame").src;
    const out = [];
    for (let i = 0; i < 2; i++) {
      const frame = document.createElement("iframe");
      frame.src = src;
      document.body.appendChild(frame);
      for (let n = 0; n < 100 && !frame.contentDocument?.querySelector("device-panel")?.shadowRoot?.querySelector(".dev"); n++) await sl(100);
      const open = set.size;
      frame.remove();
      await sl(100);
      out.push([open, set.size]);
    }
    return out;
  });
  check("iframe: offen hört das Panel auf die Adresse, entfernt nicht mehr", JSON.stringify(counts) === "[[1,0],[1,0]]", JSON.stringify(counts));
  await done("iframe");
}

// Panel ausgehängt: auch der Takt alle 3 Sekunden (Zahl der Updates) endet; wieder eingehängt läuft er
{
  const { ev, done } = await open();
  const counts = await ev(`let n = 0; h._quickState = () => { n++; }; const home = h.parentNode; h.remove(); await sl(3600); const off = n; home.appendChild(h); await sl(3600); return [off, n > off];`);
  check("ausgehängt: kein Takt, wieder eingehängt: Takt", counts[0] === 0 && counts[1] === true, JSON.stringify(counts));
  await done("ausgehängt");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
