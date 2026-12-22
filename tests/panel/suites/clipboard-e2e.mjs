// Zwischenablage und Dateiauswahl, wie sie der Browser wirklich behandelt (Review 2026-12). Die übrigen Suiten ersetzen navigator.clipboard und setzen
// Dateien direkt; hier läuft das Panel ohne HTTPS (kein sicherer Kontext, navigator.clipboard fehlt), und geprüft wird, was in der Zwischenablage steht.
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { chromium } from "playwright-core";
import { launchOptions } from "../lib.mjs";

// panel.test zeigt auf den Testserver: ein Name ohne HTTPS ist kein sicherer Kontext, 127.0.0.1 schon
const b = await chromium.launch({ ...launchOptions, args: ["--host-resolver-rules=MAP panel.test 127.0.0.1"] });
let ok = true;
const check = (l, c, i = "") => { ok &&= !!c; console.log(`${c ? "PASS" : "FAIL"} ${l}${i ? " - " + i : ""}`); };

async function open(host = "panel.test", query = "") {
  const ctx = await b.newContext({ viewport: { width: 1400, height: 900 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  // Zweites Fenster mit Leserecht: nur dort lässt sich die Zwischenablage zurücklesen
  const reader = await ctx.newPage();
  await ctx.grantPermissions(["clipboard-read", "clipboard-write"], { origin: "http://127.0.0.1:8950" });
  await reader.goto("http://127.0.0.1:8950/card-sim.html");
  const clip = async (set) => {
    await reader.bringToFront();
    const text = set === undefined ? await reader.evaluate(() => navigator.clipboard.readText()) : await reader.evaluate((t) => navigator.clipboard.writeText(t), set);
    await p.bringToFront();
    return text;
  };
  await p.bringToFront();
  await p.goto(`http://${host}:8950/ha-sim.html?lang=de&theme=light${query}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(() => document.querySelector("device-panel")?.shadowRoot?.querySelectorAll(".dev").length > 1, null, { timeout: 15000 });
  const ev = (code) => f.evaluate(new Function(`const h = document.querySelector("device-panel"); const r = h.shadowRoot; const sl = (n) => new Promise((x) => setTimeout(x, n)); return (async () => { ${code} })()`));
  const click = async (sel) => { const e = (await f.evaluateHandle((s) => document.querySelector("device-panel").shadowRoot.querySelector(s), sel)).asElement(); if (!e) throw new Error(`fehlt: ${sel}`); await e.scrollIntoViewIfNeeded(); await e.click(); };
  const done = async (label) => { check(`${label}: keine Skriptfehler`, errors.length === 0, errors.join(" | ")); await ctx.close(); };
  return { ctx, p, f, ev, click, clip, done };
}

// Kopieren in Fenstern ohne HTTPS: der Text steht wirklich in der Zwischenablage, nicht nur ein Haken am Knopf
{
  const { p, f, ev, click, clip, done } = await open();
  check("ohne HTTPS gibt es navigator.clipboard nicht", await f.evaluate(() => !isSecureContext && !navigator.clipboard));

  // Link zu diesem Gerät
  await clip("VORHER");
  await ev(`h._openDevice(h._devices[0].id); await sl(500); for (const b of [...r.querySelectorAll('dialog.device [data-tab]')]) { b.click(); await sl(80); if (r.querySelector('[data-dlg="copy-link"]')) break; } await sl(200);`);
  await click('dialog.device [data-dlg="copy-link"][data-kind="web"]');
  await p.waitForTimeout(200);
  const link = await clip();
  check("Link zu diesem Gerät: in der Zwischenablage, Haken in der Zeile", /\/device-panel\?device=/.test(link) && (await ev(`return !!r.querySelector('dialog.device .dl-ic.done')`)), link);

  // Der Fokus bleibt, wo er war: mit der Tastatur kopiert, führt Tab zur nächsten Zeile und nicht an den Anfang des Fensters
  const focus = () => ev(`const a = r.activeElement; return a ? [a.dataset.dlg || a.id || a.tagName, a.dataset.kind || "", a.matches(":focus-visible")].join("|") : ""`);
  await clip("VORHER");
  await ev(`r.querySelector('dialog.device [data-dlg="copy-link"][data-kind="app"]').focus({ preventScroll: true });`);
  await p.keyboard.press("Shift+Tab");
  const scroll = `const s = [...r.querySelectorAll("dialog.device, dialog.device *")].filter((e) => e.scrollTop > 0).map((e) => e.scrollTop); return JSON.stringify(s)`;
  const at = await ev(scroll);
  await p.keyboard.press("Enter");
  await p.waitForTimeout(200);
  check("mit der Tastatur kopiert: Text da, Fokus bleibt auf der Zeile", (await clip()) === link && (await focus()) === "copy-link|web|true", await focus());
  check("mit der Tastatur kopiert: das Fenster scrollt nicht", (await ev(scroll)) === at, `${at} ${await ev(scroll)}`);
  await p.keyboard.press("Tab");
  check("danach führt Tab zur nächsten Zeile", (await focus()).startsWith("copy-link|app|"), await focus());
  // Mit der Maus: kein Fokusrahmen, der vorher nicht da war
  await click('dialog.device [data-dlg="copy-link"][data-kind="web"]');
  await p.waitForTimeout(200);
  check("mit der Maus kopiert: Fokus auf der Zeile, kein Rahmen", (await focus()) === "copy-link|web|false", await focus());
  // Ohne Fokus vorher bleibt es dabei, und ein während des Kopierens entferntes Element stört nicht
  check("ohne Fokus vorher und mit entferntem Element: kein Fehler, kein Fokus", await ev(`r.activeElement?.blur(); const d = r.querySelector("dialog.device"); await h._copyText("x", null, d); const none = r.activeElement === null; const b = document.createElement("button"); d.appendChild(b); b.focus(); b.addEventListener("blur", () => b.remove(), { once: true }); await h._copyText("x", null, d); return none && r.activeElement === null && !r.querySelector("textarea[style*='opacity']")`));
  await ev(`h._requestCloseDevice(); await sl(200);`);

  // Sicherung und Bericht
  await ev(`await h._openSettings(); await sl(500); r.querySelector('[data-set="section"][data-id="updates"]').click(); await sl(100); r.querySelector('[data-set="subtab"][data-key="pstart"]').click(); await sl(150); r.querySelector('[data-set="bk-export"]').click(); await sl(200);`);
  await clip("VORHER");
  await click('dialog.backup-dlg [data-bk="copy"]');
  await p.waitForTimeout(400);
  const file = await clip();
  check("Sicherung kopieren: die Datei steht in der Zwischenablage", file.startsWith("{") && file.includes("device_panel_backup"), file.slice(0, 80));
  check("Sicherung kopieren: Hinweis statt Fehler", await ev(`const d = r.querySelector("dialog.backup-dlg"); return !d.querySelector(".dlg-error") && d.querySelector('[role="status"]')?.textContent === h._t("bkCopied")`), await ev(`return r.querySelector("dialog.backup-dlg .dlg-error")?.textContent || ""`));
  await clip("VORHER");
  await ev(`h._bk.mode = "done"; h._bk.fileName = "x.json"; h._bk.result = { sections: {}, totals: { changed: 1, unchanged: 0, skipped: 0 } }; h._bkReportText = () => "BERICHT"; const t = document.createElement("button"); t.id = "probe"; t.textContent = "Probe"; t.style.cssText = "display:block;height:40px"; t.onclick = () => h._bkCopyReport(); h._renderBackup = () => {}; r.querySelector("dialog.backup-dlg").prepend(t);`);
  await click("#probe");
  await p.waitForTimeout(300);
  check("Bericht kopieren: in der Zwischenablage", (await clip()) === "BERICHT" && (await ev(`return h._bk.status === h._t("bkReportCopied") && !h._bk.error`)));
  await done("Kopieren");
}

// Ablauf einer Routine im Protokoll, Adressen im HealthCheck-Protokoll
{
  const { p, ev, click, clip, done } = await open();
  await clip("VORHER");
  await ev(`const u = h._protocol; u.open({ kind: "routine" }); await sl(400); u.traceText = () => "ABLAUF"; u.s.data = { entries: [{}] }; u.s.trace = 0; const t = document.createElement("button"); t.id = "probe"; t.textContent = "Probe"; t.style.cssText = "display:block;height:40px"; t.onclick = () => u.action("copy-trace", t); r.querySelector("dialog.proto-dlg").prepend(t);`);
  await click("#probe");
  await p.waitForTimeout(200);
  check("Ablauf kopieren: Fokus bleibt auf dem Knopf", await ev(`return r.activeElement?.id === "probe"`));
  check("Ablauf kopieren: in der Zwischenablage", (await clip()) === "ABLAUF");
  await ev(`h._protocol.close(); await sl(100);`);
  await clip("VORHER");
  await ev(`const u = h._hl; const d = u.dlg; window.__toast = []; h._toast = (x) => window.__toast.push(x); d.showModal(); const t = document.createElement("button"); t.id = "probe2"; t.textContent = "Probe"; t.dataset.hl = "copy"; t.dataset.value = "https://a.example/x"; t.style.cssText = "display:block;height:40px"; d.prepend(t);`);
  await click("#probe2");
  await p.waitForTimeout(200);
  check("HealthCheck-Protokoll: Fokus bleibt auf dem Knopf", await ev(`return r.activeElement?.id === "probe2"`));
  check("HealthCheck-Protokoll: Adresse in der Zwischenablage, Hinweis \"Kopiert\"", (await clip()) === "https://a.example/x" && (await ev(`return JSON.stringify(window.__toast) === JSON.stringify([h._t("hlCopied")])`)));
  await done("Protokolle");
}

// Mit sicherem Kontext gilt weiter die Zwischenablage des Browsers; lehnt sie ab und hilft auch der Ersatzweg nicht, gibt es keine Erfolgsmeldung
{
  const { f, ev, done } = await open("127.0.0.1");
  await f.evaluate(() => { window.__clip = []; Object.defineProperty(navigator, "clipboard", { value: { writeText: async (t) => { window.__clip.push(t); } }, configurable: true }); });
  const res = await ev(`h._bk = { mode: "export", sections: new Set(["monitor"]) }; h._renderBackup = () => {}; await h._bkExport("copy"); const good = [window.__clip.length, h._bk.status === h._t("bkCopied"), h._bk.error];
    document.execCommand = () => false; navigator.clipboard.writeText = async () => { throw new Error("nicht erlaubt"); }; h._bk.status = null; await h._bkExport("copy"); return [...good, h._bk.status, h._bk.error];`);
  check("Sicherung: mit HTTPS wie bisher, bei Ablehnung der Fehler", JSON.stringify(res) === '[1,true,null,null,"nicht erlaubt"]', JSON.stringify(res));
  await done("Sicherer Kontext");
}

// Dieselbe Datei nach einem Fehler noch einmal wählen (korrigiert, gleicher Name): mit dem echten Dateidialog, ein gesetzter Wert löste "change" immer aus
{
  const { ctx, p, f, ev, click, done } = await open("127.0.0.1");
  await ev(`await h._openSettings(); await sl(500); r.querySelector('[data-set="section"][data-id="updates"]').click(); await sl(100); r.querySelector('[data-set="subtab"][data-key="pstart"]').click(); await sl(150); r.querySelector('[data-set="bk-import"]').click(); await sl(200); window.__read = []; const preview = h._bkPreview.bind(h); h._bkPreview = (text, name) => { window.__read.push([text.slice(0, 8), name]); return preview(text, name); };`);
  const cdp = await ctx.newCDPSession(p);
  await cdp.send("Page.enable");
  await cdp.send("DOM.enable");
  await cdp.send("Page.setInterceptFileChooserDialog", { enabled: true });
  const path = join(mkdtempSync(join(tmpdir(), "dp-file-")), "sicherung.json");
  const choose = async (content) => {
    writeFileSync(path, content);
    const opened = new Promise((x) => { cdp.once("Page.fileChooserOpened", x); setTimeout(() => x(null), 4000); });
    await click("dialog.backup-dlg .bk-file");
    const e = await opened;
    if (e) await cdp.send("DOM.setFileInputFiles", { files: [path], backendNodeId: e.backendNodeId });
    await p.waitForTimeout(500);
  };
  await choose("{kaputt");
  check("kaputte Datei: Fehler, Auswahl bleibt da", await ev(`return !!r.querySelector("dialog.backup-dlg .dlg-error") && !!r.querySelector("[data-bk-file]")`));
  await choose(JSON.stringify({ format: "device_panel_backup", format_version: 1, integration_version: "2", sections: { monitor: { options: { battery_low: 25 } } } }));
  check("gleiche Datei korrigiert: wird gelesen, Vorschau kommt", (await f.evaluate(() => JSON.stringify(window.__read))) === '[["{kaputt","sicherung.json"],["{\\"format","sicherung.json"]]' && (await ev(`return h._bk.mode`)) === "preview", await f.evaluate(() => JSON.stringify(window.__read)));
  await done("Datei");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
