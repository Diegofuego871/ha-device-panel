// Neustart nach einem Update (2.254.0, Meldung des Nutzers): Der Punkt am Launcher-Knopf (bzw. an der angehefteten App) und die Pille "Neustart"
// kommen vom Server (restart_needed in der Geräteliste: Platte gegen laufenden Code), nicht mehr nur von der Update-Entität von HACS.
// Andere Integration: rot an "Updates"; Device Panel selbst: rot an den Einstellungen; nichts offen: kein Punkt. Deutsch und Englisch, Desktop und Handy.
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const T = {
  de: { badge: "Neustart", why: "Neustart nötig: Alarmageddon", own: "Neustart steht aus" },
  en: { badge: "Restart", why: "Restart needed: Alarmageddon", own: "restart pending" },
};
const OTHER = [{ domain: "alarm", name: "Alarmageddon", running: "0.22.0", installed: "0.23.0" }];
const OWN = [{ domain: "device_panel", name: "Device Panel", running: "2.253.0", installed: "2.254.0" }];

for (const lang of ["de", "en"]) {
  const L = T[lang];
  for (const mobile of [false, true]) {
    const tag = `${lang}/${mobile ? "mobile" : "desktop"}`;
    const ctx = await b.newContext(mobile ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } : { viewport: { width: 1400, height: 900 } });
    const errors = [];
    const p = await ctx.newPage();
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=${lang}&theme=dark&updapp=1`);
    const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
    const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
    const wait = (code) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: 8000 }).then(() => true, () => false);
    const handle = async (sel) => (await f.evaluateHandle(new Function(`return ${R}.querySelector(${JSON.stringify(sel)})`))).asElement();
    const tap = async (sel) => { const h = await handle(sel); if (!h) throw new Error("fehlt: " + sel); await h.scrollIntoViewIfNeeded(); if (mobile) await h.tap(); else await h.click(); };
    const poll = () => ev(`r.host._fetch(true)`);
    const dot = () => ev(`const b = r.querySelector(".apps-btn"); return b.classList.contains("has-dot") ? (b.classList.contains("dot-bad") ? "bad" : b.classList.contains("dot-warn") ? "warn" : "info") : ""`);

    // --- nichts offen: kein roter Punkt am Launcher
    check(`[${tag}] nichts offen: kein roter Punkt am Launcher`, (await dot()) !== "bad" && await ev(`return !r.host._gearRestart`));

    // --- andere Integration braucht einen Neustart: roter Punkt am Launcher, Grund im Titel
    await p.evaluate((o) => { window.__restartNeeded = o; }, OTHER);
    await poll();
    check(`[${tag}] andere Integration: roter Punkt am Launcher-Knopf`, await wait(`return r.querySelector(".apps-btn").classList.contains("has-dot") && r.querySelector(".apps-btn").classList.contains("dot-bad")`));
    check(`[${tag}] Titel nennt den Grund "${L.why}"`, (await ev(`return r.querySelector(".apps-btn").title`)).includes(L.why), await ev(`return r.querySelector(".apps-btn").title`));
    check(`[${tag}] Device Panel selbst ist nicht betroffen (kein Punkt an den Einstellungen)`, await ev(`return !r.host._gearRestart`));
    await tap(".apps-btn");
    await wait(`return r.querySelector("dialog.apps-dlg")?.open || r.querySelector("dialog[open] .ap-tile")`);
    const badge = await ev(`const t = [...r.querySelectorAll(".ap-tile")].find((x) => x.querySelector('[data-id="updates"]')); return t?.querySelector(".ap-badge.bad")?.textContent.trim() || ""`);
    check(`[${tag}] Launcher: Pille "${L.badge}" an der Kachel "Updates"`, badge.startsWith(L.badge), badge);
    await tap('dialog[open] [data-ap="close"], dialog.apps-dlg .dlg-close');
    await wait(`return !r.querySelector("dialog.apps-dlg")?.open`);

    // --- offene Updates gehen nicht verloren (Befund der Prüfung, 2.254.1): die Zahl steht in der Pille und im Tooltip; bei vielen Integrationen nur drei Namen und "+N"
    await p.evaluate(() => { window.__restartNeeded = ["a", "b", "c", "d", "e"].map((n) => ({ domain: n, name: n.toUpperCase(), running: "1", installed: "2" })); });
    await poll();
    await wait(`return r.host._restartNeeded.length === 5`);
    const cnt = await ev(`return r.host._apps.updCount()`);
    const why = await ev(`return r.querySelector(".apps-btn").title`);
    check(`[${tag}] viele Integrationen: nur "A, B, C +2" im Tooltip, nicht alle fünf`, why.includes("A, B, C +2") && !why.includes("D"), why);
    check(`[${tag}] die Zahl der offenen Updates (${cnt}) bleibt im Tooltip`, cnt > 0 && why.includes(String(cnt)), why);
    await tap(".apps-btn");
    await wait(`return r.querySelector("dialog[open] .ap-tile")`);
    const pill = await ev(`const t = [...r.querySelectorAll(".ap-tile")].find((x) => x.querySelector('[data-id="updates"]')); return t?.querySelector(".ap-badge.bad")?.textContent.trim() || ""`);
    // Seit 2.257.0 (Mockup app-zahl-v3): der Text oben links, die Zahl als runde Marke oben rechts (vorher "Neustart · N" in einer Pille)
    const cntTxt = await ev(`const t = [...r.querySelectorAll(".ap-tile")].find((x) => x.querySelector('[data-id="updates"]')); const c = t?.querySelector(".ap-count"); const b = t?.querySelector(".ap-badge.bad"); if (!c || !b) return null; const tb = t.getBoundingClientRect(), cb = c.getBoundingClientRect(), bb = b.getBoundingClientRect(); return { n: c.textContent.trim(), right: cb.right <= tb.right && cb.left > tb.left + tb.width / 2, left: bb.left < tb.left + tb.width / 2, apart: bb.right <= cb.left + 0.5, ellipsis: b.scrollWidth <= b.clientWidth + 1 }`);
    check(`[${tag}] Text "${L.badge}" oben links, Zahl ${cnt} als Marke oben rechts, nebeneinander, Text nicht gekürzt`, pill === L.badge && cntTxt && cntTxt.n === String(cnt) && cntTxt.right && cntTxt.left && cntTxt.apart && cntTxt.ellipsis, JSON.stringify({ pill, cntTxt }));
    await tap('dialog[open] [data-ap="close"], dialog.apps-dlg .dlg-close');
    await wait(`return !r.querySelector("dialog.apps-dlg")?.open`);
    await p.evaluate((o) => { window.__restartNeeded = o; }, OTHER);
    await poll();

    // --- erledigt (Neustart gemacht): Punkt weg
    await p.evaluate(() => { window.__restartNeeded = []; });
    await poll();
    check(`[${tag}] nach dem Neustart: der Punkt ist weg`, await wait(`return !r.querySelector(".apps-btn").classList.contains("dot-bad")`));

    // --- Device Panel selbst: rot an den Einstellungen (Pille "Neustart" dort), die Updates-Kachel bleibt ohne Pille
    await p.evaluate((o) => { window.__restartNeeded = o; }, OWN);
    await poll();
    // Der Punkt sitzt am angehefteten Knopf der Einstellungen, sonst am Launcher-Knopf (seit 2.88.0)
    const holder = `(r.querySelector(".app-pin.gear-btn") || r.querySelector(".apps-btn"))`;
    check(`[${tag}] Device Panel selbst: roter Punkt an den Einstellungen bzw. am Launcher (Grund "${L.own}")`, await wait(`return r.host._gearRestart === true && ${holder}.classList.contains("dot-bad")`) && (await ev(`return ${holder}.title`)).includes(L.own), await ev(`return ${holder}.title`));
    await tap(".apps-btn");
    await wait(`return r.querySelector("dialog[open] .ap-tile")`);
    const tiles = await ev(`const q = (id) => [...r.querySelectorAll(".ap-tile")].find((x) => x.querySelector('[data-id="' + id + '"]'))?.querySelector(".ap-badge.bad")?.textContent.trim() || ""; return JSON.stringify({ settings: q("settings"), updates: q("updates") })`);
    check(`[${tag}] Pille "${L.badge}" an den Einstellungen, nicht an "Updates"`, JSON.parse(tiles).settings === L.badge && JSON.parse(tiles).updates === "", tiles);
    // --- Launcher bleibt offen (2.258.0): ein neuer Neustart-Hinweis erscheint nach höchstens einem schnellen Takt (3 s), ohne dass die Liste neu geholt wird
    //     (deren Abruf kommt nur alle 10 s und läge ausserhalb der Wartezeit von 8 s)
    await p.evaluate((o) => { window.__restartNeeded = o; }, OTHER);
    check(`[${tag}] offener Launcher: "${L.badge}" erscheint von selbst (schneller Takt)`, await wait(`const t = [...r.querySelectorAll(".ap-tile")].find((x) => x.querySelector('[data-id="updates"]')); return t?.querySelector(".ap-badge.bad")?.textContent.trim() === ${JSON.stringify(L.badge)}`));
    await p.evaluate(() => { window.__restartNeeded = []; });
    check(`[${tag}] offener Launcher: nach dem Neustart verschwindet "${L.badge}" von selbst`, await wait(`const t = [...r.querySelectorAll(".ap-tile")].find((x) => x.querySelector('[data-id="updates"]')); return !t?.querySelector(".ap-badge.bad")`));
    // Zu: kein schneller Takt (kein Dauerabruf ohne Grund)
    await tap('dialog[open] [data-ap="close"], dialog.apps-dlg .dlg-close');
    await wait(`return !r.querySelector("dialog.apps-dlg")?.open`);
    await p.waitForTimeout(500);
    const calls = await p.evaluate(() => window.__quickCalls || 0);
    await p.waitForTimeout(7000);
    check(`[${tag}] Launcher zu: kein schneller Takt`, (await p.evaluate(() => window.__quickCalls || 0)) === calls, String(calls));
    check(`[${tag}] keine Seitenfehler`, errors.length === 0, errors.join("; "));
    await ctx.close();
  }
}
await b.close();
process.exit(ok ? 0 : 1);
