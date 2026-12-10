// Eigenes Panel (2.259.0, Vorbild Alarmageddon 2.0.0): Home Assistant ab 2026.9 zeichnet mit handle_safe_area keinen Kopf; das Panel zeichnet seinen Menüknopf
// selbst und reicht bis an den unteren Rand. Geprüft: der Knopf je Lage (Handy, Computer mit und ohne Seitenleiste, Kiosk, hasSidebar), Klick, Punkt für
// Mitteilungen (kommt, geht, Abonnement nur bei sichtbarem Knopf), unten kein Abstand im Inhalt, Fusszeilen mit Abstand, Statusleiste oben, Vollbild-Fenster
// darunter, früh gesetzte Eigenschaften (Aufwerten), und der Rückfall auf das iframe-Panel (panel.html).
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

const b = await chromium.launch(launchOptions);
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };
const R = `document.querySelector("device-panel").shadowRoot`;
const MOBILE = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 };
const DESKTOP = { viewport: { width: 1280, height: 860 } };

async function open(q, ctxOpts) {
  const ctx = await b.newContext(ctxOpts);
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(`http://127.0.0.1:8950/ha-sim.html?lang=de&theme=dark&${q}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`), null, { timeout: 15000 });
  const ev = (c) => f.evaluate(new Function(`const r=${R};` + c));
  const wait = (code, ms = 6000) => f.waitForFunction(new Function(`const r=${R};` + code), null, { timeout: ms }).then(() => true, () => false);
  return { ctx, p, f, ev, wait, errors };
}
const state = (ev) => ev(`const h = r.host; const mb = r.querySelector(".menubar").getBoundingClientRect(); return { own: h.hasAttribute("own-head"), menu: h.hasAttribute("menu"), barH: Math.round(mb.height), dot: r.querySelector(".menubtn").classList.contains("has") }`);

// --- Handy: Knopf da, 44 px hoch, Klick meldet hass-toggle-menu, Punkt für Mitteilungen
{
  const { ctx, p, ev, wait, errors } = await open("notes=1&inset=47,34", MOBILE);
  let s = await state(ev);
  check("[Handy] eigenes Panel, Menüknopf sichtbar (44 px)", s.own && s.menu && s.barH === 44, JSON.stringify(s));
  check("[Handy] Punkt für die offene Mitteilung", await wait(`return r.querySelector(".menubtn").classList.contains("has")`));
  await p.evaluate(() => window.__unnote("n1"));
  check("[Handy] Punkt weg, wenn die Mitteilung weg ist", await wait(`return !r.querySelector(".menubtn").classList.contains("has")`));
  await p.evaluate(() => window.__note("n2"));
  check("[Handy] Punkt kommt wieder bei einer neuen Mitteilung", await wait(`return r.querySelector(".menubtn").classList.contains("has")`));
  const fr = (await p.waitForSelector("#panel-frame")).contentFrame ? await (await p.$("#panel-frame")).contentFrame() : null;
  const btn = await fr.evaluateHandle(new Function(`return ${R}.querySelector(".menubtn")`));
  await btn.asElement().tap();
  check("[Handy] Tipp auf den Knopf: hass-toggle-menu geht an Home Assistant", (await p.evaluate(() => window.__menuToggles)) === 1);
  // Abstände: Statusleiste oben frei, der Inhalt reicht unten bis an den Rand, die Fusszeile eines Fensters hält den Home-Balken frei
  const pos = await ev(`const c = r.querySelector(".content").getBoundingClientRect(); const mb = r.querySelector(".menubar").getBoundingClientRect(); return { cBottom: Math.round(c.bottom), vh: innerHeight, mbTop: Math.round(mb.top), pad: parseFloat(getComputedStyle(r.querySelector(".content")).paddingBottom) }`);
  check("[Handy] Statusleiste oben (47 px) frei, der Menüknopf darunter", pos.mbTop === 47, JSON.stringify(pos));
  check("[Handy] Inhalt reicht unten bis an den Rand (kein Streifen), Polster hält den Home-Balken frei", pos.cBottom === pos.vh && pos.pad === 16 + 34, JSON.stringify(pos));
  await ev(`r.querySelector(".dev").click()`);
  check("[Handy] Geräte-Fenster geöffnet", await wait(`return r.querySelector("dialog.device")?.open`));
  const dlg = await ev(`const d = r.querySelector("dialog.device").getBoundingClientRect(); const a = r.querySelector("dialog.device .dlg-actions"); const ab = a ? a.getBoundingClientRect() : null; return { radius: getComputedStyle(r.querySelector("dialog.device")).borderRadius, top: Math.round(d.top), bottom: Math.round(d.bottom), vh: innerHeight, actionsPad: a ? parseFloat(getComputedStyle(a).paddingBottom) : null, aBottom: ab ? Math.round(ab.bottom) : null }`);
  check("[Handy] Vollbild-Fenster beginnt 44 px unter der Statusleiste (47 + 44), oben gerundet, reicht unten bis an den Rand", dlg.top === 47 + 44 && dlg.bottom === dlg.vh && dlg.radius === "22px 22px 0px 0px", JSON.stringify(dlg));
  check("[Handy] Fusszeile des Fensters hält den Home-Balken frei (Polster 16 + 34)", dlg.actionsPad === 50, JSON.stringify(dlg));
  check("[Handy] keine Seitenfehler", errors.length === 0, errors.join("; "));
  await ctx.close();
}

// --- Handy: das Abonnement der Mitteilungen läuft nur, solange der Knopf sichtbar ist
{
  const { ctx, p, ev, wait } = await open("notes=1", DESKTOP);
  const s = await state(ev);
  check("[Computer, Seitenleiste sichtbar] kein Menüknopf, keine Leiste", s.own && !s.menu && s.barH === 0, JSON.stringify(s));
  check("[Computer, Seitenleiste sichtbar] kein Abonnement der Mitteilungen", (await p.evaluate(() => window.__noteSubs.length)) === 0);
  // Fenster schmal ziehen: HA meldet narrow, der Knopf erscheint und das Abonnement beginnt; wieder breit: weg und abgemeldet
  await ctx.pages()[0].setViewportSize({ width: 600, height: 860 });
  check("[Computer, schmal gezogen] Menüknopf erscheint", await wait(`return r.host.hasAttribute("menu")`));
  check("[Computer, schmal gezogen] Abonnement läuft", await wait(`return true`) && (await p.evaluate(() => window.__noteSubs.length)) === 1);
  await ctx.pages()[0].setViewportSize({ width: 1280, height: 860 });
  check("[Computer, wieder breit] Menüknopf weg", await wait(`return !r.host.hasAttribute("menu")`));
  check("[Computer, wieder breit] abgemeldet", await wait(`return true`) && (await p.evaluate(() => window.__noteUnsubs)) === 1 && (await p.evaluate(() => window.__noteSubs.length)) === 0);
  await ctx.close();
}

// --- Computer mit ausgeblendeter Seitenleiste: Knopf da
{
  const { ctx, ev } = await open("sidebar=always_hidden", DESKTOP);
  const s = await state(ev);
  check("[Computer, Seitenleiste ausgeblendet] Menüknopf sichtbar", s.menu && s.barH === 44, JSON.stringify(s));
  await ctx.close();
}

// --- Kioskmodus und App mit eigener Seitenleiste: nie ein Knopf
{
  const { ctx, ev } = await open("kiosk=1", MOBILE);
  const s = await state(ev);
  check("[Handy, Kioskmodus] kein Menüknopf", s.own && !s.menu && s.barH === 0, JSON.stringify(s));
  await ctx.close();
}
{
  const { ctx, p, ev, wait } = await open("", MOBILE);
  await p.evaluate(() => { const ha = document.querySelector("home-assistant").hass; ha.auth = { external: { config: { hasSidebar: true } } }; window.__pushHass(); });
  check("[Handy, App zeigt die Seitenleiste selbst] kein Menüknopf", await wait(`return !r.host.hasAttribute("menu")`));
  await ctx.close();
}

// --- Eigenschaften, bevor das Element aufgewertet ist (Home Assistant setzt sie vor dem Ende des Moduls): kommen an
{
  const { ctx, ev, wait, errors } = await open("early=1&inset=47,34", MOBILE);
  check("[früh gesetzte Eigenschaften] Panel läuft mit hass, Menüknopf da", await wait(`return r.host.hasAttribute("menu") && r.querySelectorAll(".dev").length > 1`));
  check("[früh gesetzte Eigenschaften] narrow kam an", await ev(`return r.host.narrow === true`));
  check("[früh gesetzte Eigenschaften] keine Seitenfehler", errors.length === 0, errors.join("; "));
  await ctx.close();
}

// --- Rückfall (Home Assistant vor 2026.9): iframe-Panel wie bisher, Kopf und Abstände von Home Assistant, kein eigener Knopf
{
  const { ctx, ev, errors } = await open("iframe=1", MOBILE);
  const s = await state(ev);
  check("[Rückfall iframe-Panel] kein eigener Knopf, kein own-head", !s.own && !s.menu && s.barH === 0, JSON.stringify(s));
  const pad = await ev(`return parseFloat(getComputedStyle(r.querySelector(".content")).paddingBottom)`);
  check("[Rückfall iframe-Panel] Inhalt wie bisher (Polster ohne Abstand für den Home-Balken, Home Assistant hält ihn frei)", pad <= 16, String(pad));
  check("[Rückfall iframe-Panel] keine Seitenfehler", errors.length === 0, errors.join("; "));
  await ctx.close();
}

await b.close();
process.exit(ok ? 0 : 1);
