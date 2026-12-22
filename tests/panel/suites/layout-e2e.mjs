// Entlaufene absolut positionierte Kästen (2.267.1). Anlass: Im Geräte-Fenster lief am Handy ein dunkles Band quer durch Kacheln und Zeilen (iPhone
// und Android, seit 2.243.0). Es war der Auslauf-Schatten der Reiterleiste (.dev-tabs::after, position: absolute; top: 100 %): Seit die Leiste am Handy
// nicht mehr klebt (position: static), bezog er sich auf das ganze Fenster, lag an dessen unterem Rand und scrollte mit dem Inhalt mit.
//   1. Bild: am Handy bei vielen Fensterhöhen ans Ende und in die Mitte scrollen; durch jede Kachel muss links und rechts eine Spalte in einer Farbe
//      laufen (mit dem alten CSS läuft bei mehreren Höhen das Band hindurch, die Prüfung schlägt fehl).
//   2. Aufbau: am Handy klebt die Leiste nicht und hat keinen Schatten; am Tablet klebt sie unter dem Kopf, der Schatten hängt direkt an ihr.
//   3. Verwaiste Kapsel: nach "Einstellungen" und zurück zur "Übersicht" steht keine gleitende Kapsel (.seg-pill) ausserhalb einer Reiterleiste
//      (der Abgleich liess sie bis 2.267.0 in einer Kachel-Beschriftung stehen, oben links im Fenster).
//   4. Wächter des Simulators: stellt man die Fehler nach, meldet er sie als Seitenfehler (Regeln A, B, K); so prüft jede Suite mit.
import { chromium } from "playwright-core";
import { decodePng, launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const URL_SIM = "http://127.0.0.1:8950/ha-sim.html?lang=de&theme=dark&inset=59,34";

async function open(ctx) {
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(URL_SIM);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
  const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
  const wait = (code, ms = 5000) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: ms }).then(() => true, () => false);
  const device = async (id) => {
    await ev(`r.host._openDevice(${JSON.stringify(id)})`);
    await wait(`return r.querySelectorAll("dialog.device .dlg-body .tile").length > 3`);
    await p.waitForTimeout(600);
  };
  const escapes = () => p.evaluate(() => { window.__layoutAudit?.(); return window.__layoutEscapes.map((x) => `${x.rule}: ${x.what}`); });
  return { p, f, ev, wait, device, errors, escapes };
}

// 1. Bild: Spalten durch die Kacheln
{
  const ctx = await b.newContext({ viewport: { width: 402, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
  const { p, ev, device, errors, escapes } = await open(ctx);
  await device("a");
  const frameBox = await p.evaluate(() => { const r = document.getElementById("panel-frame").getBoundingClientRect(); return { x: r.left, y: r.top }; });
  const uneven = [];
  let scanned = 0;
  const heights = [];
  for (let h = 844; h <= 964; h += 12) heights.push(h);
  for (const h of heights) {
    await p.setViewportSize({ width: 402, height: h });
    await p.waitForTimeout(200);
    for (const part of [1, 0.5]) {
      await ev(`const d = r.querySelector("dialog.device"); d.scrollTop = Math.round((d.scrollHeight - d.clientHeight) * ${part});`);
      await p.waitForTimeout(150);
      const geo = await ev(`
        const d = r.querySelector("dialog.device");
        const top = d.querySelector(".dlg-head").getBoundingClientRect().bottom;
        const bottom = d.querySelector(".dlg-actions").getBoundingClientRect().top;
        const tiles = [...d.querySelectorAll(".dlg-body .tile, .dlg-body .st-tile")].map((t) => { const b = t.getBoundingClientRect(); return { name: t.querySelector(".tile-k, .st-k")?.textContent || t.className, left: b.left, right: b.right, top: b.top, bottom: b.bottom }; });
        return { top, bottom, tiles, max: d.scrollHeight - d.clientHeight };`);
      const png = decodePng(await p.screenshot());
      for (const t of geo.tiles) {
        // Ohne die gerundeten Ecken und nur, was zwischen Kopf und Fuss sichtbar ist
        const y0 = Math.ceil(Math.max(t.top + 14, geo.top + 3) + frameBox.y);
        const y1 = Math.floor(Math.min(t.bottom - 14, geo.bottom - 3) + frameBox.y);
        if (y1 - y0 < 6) continue;
        for (const x of [Math.round(t.left + 5 + frameBox.x), Math.round(t.right - 5 + frameBox.x)]) {
          const first = png.at(x, y0);
          scanned += 1;
          for (let y = y0; y <= y1; y++) {
            const c = png.at(x, y);
            if (Math.abs(c[0] - first[0]) > 3 || Math.abs(c[1] - first[1]) > 3 || Math.abs(c[2] - first[2]) > 3) { uneven.push(`Höhe ${h}, Kachel "${t.name}", x ${x}, y ${y}: ${c.join("/")} statt ${first.join("/")}`); break; }
          }
        }
      }
    }
  }
  check(`[handy] Bild: ${scanned} Spalten durch die Kacheln bei ${heights.length} Fensterhöhen (Ende und Mitte), jede in einer Farbe (kein Band)`, scanned > 150 && uneven.length === 0, uneven.slice(0, 4).join(" | ") || `nur ${scanned} Spalten`);
  check(`[handy] Bild: der Wächter meldet nichts, keine Fehler`, (await escapes()).length === 0 && errors.length === 0, [...(await escapes()), ...errors].join(" | "));
  await ctx.close();
}

// 2. Aufbau der Reiterleiste und 3. verwaiste Kapsel
for (const [name, viewport, sticky] of [["handy", { width: 402, height: 874 }, false], ["tablet", { width: 820, height: 1180 }, true], ["desktop", { width: 1400, height: 900 }, true]]) {
  const touch = name !== "desktop";
  const ctx = await b.newContext(touch ? { viewport, isMobile: true, hasTouch: true, deviceScaleFactor: 1 } : { viewport });
  const { p, ev, device, errors, escapes } = await open(ctx);
  await device("a");
  const tabs = () => ev(`
    const d = r.querySelector("dialog.device"), t = d.querySelector(".dev-tabs"), cs = getComputedStyle(t), after = getComputedStyle(t, "::after");
    // Ein Pseudo-Element lässt sich nicht messen: ein Kind mit denselben Angaben zeigt, wohin "top: 100 %" hier führt
    const probe = document.createElement("i"); probe.style.cssText = "position:absolute;left:0;right:0;top:100%;height:12px;pointer-events:none";
    t.appendChild(probe); const pb = probe.getBoundingClientRect(); probe.remove();
    const tb = t.getBoundingClientRect(), hb = d.querySelector(".dlg-head").getBoundingClientRect();
    return { position: cs.position, after: after.display, glass: cs.backdropFilter && cs.backdropFilter !== "none", top: Math.round(tb.top), bottom: Math.round(tb.bottom), headBottom: Math.round(hb.bottom), probeTop: Math.round(pb.top), scroll: d.scrollTop };`);
  const t0 = await tabs();
  if (sticky) {
    check(`[${name}] Reiterleiste klebt (sticky); ihr Schatten hängt direkt unter ihr`, t0.position === "sticky" && t0.probeTop === t0.bottom, JSON.stringify(t0));
    // Der Schatten ist nur ohne Glas da (Tablet); mit Glas (Maus) übernimmt die Unschärfe
    check(`[${name}] Schatten ${t0.glass ? "aus (Glas)" : "an"}`, t0.glass ? t0.after === "none" : t0.after !== "none", JSON.stringify(t0));
    await ev(`r.querySelector("dialog.device").scrollTop = 260`);
    await p.waitForTimeout(250);
    const t1 = await tabs();
    check(`[${name}] gescrollt: Leiste bleibt unter dem Kopf, der Schatten bleibt an ihr`, t1.scroll > 100 ? t1.top === t1.headBottom && t1.probeTop === t1.bottom : true, JSON.stringify(t1));
  } else {
    check(`[${name}] Reiterleiste klebt nicht, ist aber Bezugsrahmen (relative) und hat keinen Schatten`, t0.position === "relative" && t0.after === "none" && t0.probeTop === t0.bottom, JSON.stringify(t0));
    await ev(`r.querySelector("dialog.device").scrollTop = 260`);
    await p.waitForTimeout(250);
    const t1 = await tabs();
    check(`[${name}] gescrollt: Leiste wandert mit dem Inhalt unter den Kopf (${t1.top} < ${t1.headBottom})`, t1.top < t1.headBottom - 100 && t1.probeTop === t1.bottom, JSON.stringify(t1));
  }
  // 3. Reiter hin und her: keine Kapsel ausserhalb einer Leiste, die Leisten behalten ihre eigene
  const stray = () => ev(`return [...r.querySelectorAll(".seg-pill")].filter((x) => !x.parentElement.matches(".sub-tabs, .mon-tabs")).map((x) => x.parentElement.className)`);
  for (const seq of [["set", "ov"], ["ent", "ov"], ["set", "ent", "set", "ov"]]) {
    for (const t of seq) { await ev(`r.querySelector('dialog.device [data-dlg="tab"][data-tab="${t}"]')?.click()`); await p.waitForTimeout(350); }
    const s = await stray();
    check(`[${name}] Reiter ${seq.join(" › ")}: keine verwaiste Kapsel`, s.length === 0, s.join());
  }
  check(`[${name}] die Reiterleiste hat genau eine Kapsel`, (await ev(`return r.querySelectorAll("dialog.device .dev-tabs .sub-tabs > .seg-pill").length`)) === 1);
  check(`[${name}] der Wächter meldet nichts, keine Fehler`, (await escapes()).length === 0 && errors.length === 0, [...(await escapes()), ...errors].join(" | "));
  await ctx.close();
}

// 4. Der Wächter selbst: nachgestellte Fehler werden zu Seitenfehlern
{
  const ctx = await b.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
  const { p, ev, device, errors, escapes } = await open(ctx);
  await device("a");
  check(`[wächter] vorher still`, (await escapes()).length === 0 && errors.length === 0, errors.join(" | "));
  // Regel A: der Fehler von 2.243.0 bis 2.267.0 (Leiste static, Schatten absolut)
  await ev(`const st = document.createElement("style"); st.id = "old-bug"; st.textContent = ".dev-tabs{position:static!important}.dev-tabs::after{display:block!important}"; r.appendChild(st);`);
  await p.waitForTimeout(600);
  const a = await escapes();
  check(`[wächter] Regel A: Schatten ohne Bezugsrahmen gemeldet, mit dem Fenster als Bezugsrahmen`, a.some((x) => x.startsWith("A: ") && x.includes("dev-tabs::after")) && errors.some((e) => e.includes("Regel A") && e.includes("dialog.device")), [...a, ...errors].join(" | "));
  await ev(`r.querySelector("#old-bug").remove()`);
  // Regel B: ein absolutes Element direkt im scrollenden Fenster
  await ev(`const i = document.createElement("i"); i.id = "abs-b"; i.style.cssText = "position:absolute;left:0;right:0;bottom:0;height:4px"; r.querySelector("dialog.device").appendChild(i);`);
  await p.waitForTimeout(600);
  check(`[wächter] Regel B: absolutes Element mit scrollendem Bezugsrahmen gemeldet`, (await escapes()).some((x) => x.startsWith("B: ")) && errors.some((e) => e.includes("Regel B")), errors.join(" | "));
  await ev(`r.querySelector("#abs-b").remove()`);
  // Regel K: eine Kapsel ausserhalb einer Reiterleiste
  await ev(`const i = document.createElement("i"); i.className = "seg-pill"; i.id = "pill-k"; r.querySelector("dialog.device .tile-k").appendChild(i);`);
  await p.waitForTimeout(600);
  check(`[wächter] Regel K: Kapsel ausserhalb einer Reiterleiste gemeldet`, (await escapes()).some((x) => x.startsWith("K: ")) && errors.some((e) => e.includes("Regel K")), errors.join(" | "));
  await ev(`r.querySelector("#pill-k").remove()`);
  check(`[wächter] sonst keine Fehler`, errors.every((e) => e.startsWith("Layout-Wächter")), errors.join(" | "));
  // ?layoutwatch=0 schaltet ihn ab
  const off = await ctx.newPage();
  const offErrors = [];
  off.on("pageerror", (e) => offErrors.push(e.message));
  await off.goto(URL_SIM + "&layoutwatch=0");
  const f2 = await (await off.waitForSelector("#panel-frame")).contentFrame();
  await f2.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
  await f2.evaluate(new Function(`const r=${R}; r.host._openDevice("a"); const st = document.createElement("style"); st.textContent = ".dev-tabs{position:static!important}.dev-tabs::after{display:block!important}"; r.appendChild(st);`));
  await off.waitForTimeout(700);
  check(`[wächter] mit ?layoutwatch=0 abgeschaltet`, offErrors.length === 0 && (await off.evaluate(() => window.__layoutEscapes.length)) === 0, offErrors.join(" | "));
  await ctx.close();
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
