// Sternschnuppe am Knopf mit Punkt (2.147.0): Launcher-Knopf mit Punkt bekommt den Schweif (Animationen dp-comet und dp-comet-vis) und der Punkt selbst fliegt (dp-land);
// seit 2.255.0 wie der Komet in Alarmageddon: der Punkt bleibt im Flug sichtbar, der Schweif hängt an ihm, beim Ankommen blitzt er gross auf und ein Ring breitet sich aus;
// ohne Punkt nichts; bei "Bewegung reduzieren" keine Animation. Farbe folgt dem Punkt (orange bei Debug, rot bei Neustart).
import { chromium } from "playwright-core";
import { launchOptions, outDir } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;

for (const reduce of [false, true]) {
  for (const mobile of [false, true]) {
    const tag = `${reduce ? "reduziert" : "normal"}/${mobile ? "mobile" : "desktop"}`;
    const ctx = await b.newContext(mobile
      ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2, reducedMotion: reduce ? "reduce" : "no-preference" }
      : { viewport: { width: 1400, height: 900 }, reducedMotion: reduce ? "reduce" : "no-preference" });
    const p = await ctx.newPage();
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=de&theme=dark`);
    const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
    await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
    const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
    const anim = () => ev(`const b = r.querySelector(".apps-btn"); const s = (pseudo) => getComputedStyle(b, pseudo).animationName; return [b.classList.contains("has-dot"), s("::before"), s("::after"), getComputedStyle(b).getPropertyValue("--cm").trim()]`);
    let a = await anim();
    check(`[${tag}] ohne Punkt keine Sternschnuppe`, !a[0] && a[1] === "none", JSON.stringify(a));
    // Debug-Modus an: orange Punkt am Launcher-Knopf
    await ev(`r.host._debugOn = true; r.host._apps.paintDots()`);
    await f.waitForFunction(new Function(`return ${R}.querySelector(".apps-btn").classList.contains("has-dot")`), null, { timeout: 5000 });
    a = await anim();
    {
      check(`[${tag}] Punkt da: Schweif (dp-comet) und atmender Punkt (dp-land)`, a[0] && a[1] === "dp-comet, dp-comet-vis" && a[2] === "dp-land", JSON.stringify(a));
      check(`[${tag}] orange bei Debug`, /warning/.test(await ev(`return r.querySelector(".apps-btn").classList.contains("dot-warn") + " " + (getComputedStyle(r.querySelector(".apps-btn")).getPropertyValue("--cm") || "")`)) || (await ev(`return r.querySelector(".apps-btn").classList.contains("dot-warn")`)) === true);
      check(`[${tag}] Schweif mit eigener Deckkraft-Zeitleiste (dp-comet-vis)`, /dp-comet-vis/.test(await ev(`return getComputedStyle(r.querySelector(".apps-btn"), "::before").animationName`)));
      // Zeitpunkt t (ms im 10-s-Takt) für alle Teile setzen; zurück: Deckkraft des Schweifs, Deckkraft, Grösse und Mitte des Punktes (relativ zur Knopfmitte), Mitte des Schweifkopfs
      const at = (t) => ev(`r.getAnimations().filter((x) => /^dp-(comet|comet-vis|land)$/.test(x.animationName)).forEach((x) => { x.pause(); x.currentTime = x.effect.getTiming().delay + ${t}; });
        const b = r.querySelector(".apps-btn"), cs = getComputedStyle(b, "::after"), m = new DOMMatrix(cs.transform), bs = getComputedStyle(b);
        const size = b.clientWidth, cr = size / 2 - 8, o = cs.transformOrigin.split(" ").map(parseFloat);
        // Mitte des Punktes: lokale Mitte (5, 5) durch Ursprung und Matrix, dann in Koordinaten relativ zur Knopfmitte (Innenkante)
        const lx = 5 - o[0], ly = 5 - o[1], px = m.a * lx + m.c * ly + m.e + o[0], py = m.b * lx + m.d * ly + m.f + o[1];
        const left = size - 13, top = 3, dx = left + px - size / 2, dy = top + py - size / 2;
        const deg = (Math.atan2(dx, -dy) * 180 / Math.PI + 360) % 360;
        const rot = new DOMMatrix(getComputedStyle(b, "::before").transform), head = ((Math.atan2(rot.b, rot.a) * 180 / Math.PI) + 358 + 720) % 360;
        return { tail: +getComputedStyle(b, "::before").opacity, op: +cs.opacity, scale: Math.hypot(m.a, m.b), deg, head, ring: cs.outlineColor, off: parseFloat(cs.outlineOffset) }`);
      const near = (a, b2, tol) => Math.abs((((a - b2) % 360) + 540) % 360 - 180) <= tol;
      const rest0 = await at(0), mid = await at(700), boom = await at(1500), ring = await at(1700), rest = await at(6000);
      check(`[${tag}] in Ruhe: Punkt normal gross oben rechts, kein Schweif`, rest0.op === 1 && Math.abs(rest0.scale - 1) < 0.01 && near(rest0.deg, 45, 3) && rest0.tail === 0, JSON.stringify(rest0));
      check(`[${tag}] mitten im Lauf: Schweif sichtbar, Punkt sichtbar und vergrössert unterwegs`, mid.tail === 1 && mid.op === 1 && mid.scale > 1.1 && !near(mid.deg, 45, 30), JSON.stringify(mid));
      check(`[${tag}] mitten im Lauf: Kopf des Schweifs liegt auf dem Punkt`, near(mid.head, mid.deg, 4), JSON.stringify(mid));
      check(`[${tag}] beim Ankommen: grosses Aufblitzen am Platz`, boom.scale > 2 && near(boom.deg, 45, 3), JSON.stringify(boom));
      check(`[${tag}] danach Ring der Explosion breitet sich aus`, ring.off > 3 && !/rgba\(0, 0, 0, 0\)|transparent/.test(ring.ring), JSON.stringify(ring));
      check(`[${tag}] danach wieder normal gross, ohne Schweif und Ring`, rest.op === 1 && Math.abs(rest.scale - 1) < 0.01 && rest.tail === 0 && near(rest.deg, 45, 3), JSON.stringify(rest));
      await at(900);
      await p.screenshot({ path: `${outDir}/comet-${mobile ? "mobile" : "desktop"}.png` });
    }
    // Gleichschritt (2.150.0): kommt ein zweiter Knopf später dazu (Neustart steht aus, Zahnrad), laufen beide Sternschnuppen synchron
    {
      await p.waitForTimeout(1300);
      await ev(`r.getAnimations().forEach((x) => { if (x.playState === "paused") x.play(); })`);
      await ev(`r.host._debugOn = true; r.host._gearRestart = true; r.host._apps.paintDots()`);
      await p.waitForTimeout(1300);
      await ev(`r.host._apps.paintDots()`);
      const sync = await ev(`const l = r.getAnimations().filter((x) => /^dp-(comet|comet-vis|land)$/.test(x.animationName)); const btns = r.querySelectorAll(".has-dot").length; return { n: l.length, btns, starts: [...new Set(l.map((x) => (((Math.round(x.startTime + x.effect.getTiming().delay) % 10000) + 10000) % 10000)))], delays: [...new Set(l.map((x) => getComputedStyle(r.querySelector(".has-dot")).getPropertyValue("--cd").trim()))] }`);
      check(`[${tag}] Sternschnuppen laufen im Gleichschritt (eine gemeinsame Startzeit, ${sync.btns} Knöpfe)`, sync.n >= 2 && sync.starts.length === 1 && sync.starts[0] % 10000 === 0, JSON.stringify(sync));
      await ev(`r.host._gearRestart = false`);
    }
    // Punkt aus: Schweif weg
    await ev(`r.host._debugOn = false; r.host._apps.paintDots()`);
    await f.waitForFunction(new Function(`return !${R}.querySelector(".apps-btn").classList.contains("has-dot")`), null, { timeout: 5000 });
    a = await anim();
    check(`[${tag}] Punkt weg: Schweif weg`, !a[0] && a[1] === "none", JSON.stringify(a));
    check(`[${tag}] keine Skriptfehler`, errors.length === 0, errors.join("|"));
    await ctx.close();
  }
}
await b.close();
process.exit(ok ? 0 : 1);
