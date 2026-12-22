// Späte Antworten und Getipptes (Review 2026-12): Kommt die Antwort auf einen Befehl erst, wenn der Benutzer schon weiter ist (anderes Gerät, anderer Zeitraum,
// anderes Formular), darf sie weder das neue Fenster schliessen noch Eingaben löschen noch fremde Daten zeigen.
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

// Laden "Anstieg": das Popup zeichnet neu, während die Zahl getippt wird
{
  const { ev, done } = await open("&charge=1");
  const res = await ev(`h._openDevice("c"); await sl(300); r.querySelector('dialog.device [data-tab="set"]').click(); await sl(100); r.querySelector('dialog.device [data-stab="chg"]').click(); await sl(100);
    for (const [key, value] of [["dev-charge", "on"], ["dev-charge-rise", "own"]]) { const el = r.querySelector('select[data-dlg="' + key + '"]'); if (!el) return [key, r.querySelector("dialog.device").innerText.slice(0, 300)]; el.value = value; el.dispatchEvent(new Event("change", { bubbles: true })); await sl(150); }
    const field = () => r.querySelector('input[data-dlg="dev-charge-rise-val"]'); const start = field().value; const title = () => r.querySelector("dialog.device h2 span").textContent;
    const paint = () => { h._devices.find((x) => x.id === "c").name += "x"; h._devForce = false; const was = title(); h._renderDevice(); return title() !== was; };
    field().focus(); field().value = "33"; const drawn = paint(); const typed = field().value; field().value = start; return [drawn, typed, paint()];`);
  check("Laden: die getippte Zahl bleibt, unverändert zeichnet das Popup neu", JSON.stringify(res) === '[false,"33",true]', JSON.stringify(res));
  await done("Laden");
}

await b.close();
console.log(ok ? "ALL PASSED" : "SOME FAILED");
process.exit(ok ? 0 : 1);
