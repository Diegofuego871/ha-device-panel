// Mockups "Empfängergruppen" (Wunsch des Nutzers, 2026-11-29): eigene Benachrichtigungsgruppen als eigener notify-Dienst, dazu die Gruppen,
// die Home Assistant schon kennt (nur lesbar). Im echten Panel (Nachbau aus tests/panel), erfundene Daten; die Bausteine (Abschnitt, Kapitel mit
// zwei Knöpfen, Listenfenster, Reiterleiste) sind die echten des Panels, nur mit neuem Inhalt.
// Vorbild und Abstimmung: Alarmageddon (docs/mockups/benachrichtigungsgruppen-v1 dort), Name "Empfängergruppen", Dienstname notify.<name>.
// Aufruf: CHROMIUM_PATH=... node docs/mockups/recipient-groups-v1/src/render.mjs
import { chromium } from "../../../../tests/panel/node_modules/playwright-core/index.mjs";
import { startServer } from "../../../../tests/panel/server.mjs";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("../", import.meta.url));
const server = await startServer(8962);
const b = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
const R = `document.querySelector("device-panel").shadowRoot`;
const ICON = `<svg class="ic" width="__S__" height="__S__" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="__D__"></path></svg>`;
const PATHS = {
  group: "M16 17V19H2V17S2 13 9 13 16 17 16 17M12.5 7.5A3.5 3.5 0 1 0 9 11A3.5 3.5 0 0 0 12.5 7.5M15.94 13A5.32 5.32 0 0 1 18 17V19H22V17S22 13.37 15.94 13M15 4A3.39 3.39 0 0 0 13.07 4.59A5 5 0 0 1 13.07 10.41A3.39 3.39 0 0 0 15 11A3.5 3.5 0 0 0 15 4Z",
  plus: "M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",
  edit: "M20.71,7.04C21.1,6.65 21.1,6 20.71,5.63L18.37,3.29C18,2.9 17.35,2.9 16.96,3.29L15.12,5.12L18.87,8.87M3,17.25V21H6.75L17.81,9.93L14.06,6.18L3,17.25Z",
  trash: "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z",
  lock: "M12,17A2,2 0 0,0 14,15C14,13.89 13.1,13 12,13A2,2 0 0,0 10,15A2,2 0 0,0 12,17M18,8A2,2 0 0,1 20,10V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V10C4,8.89 4.9,8 6,8H7V6A5,5 0 0,1 12,1A5,5 0 0,1 17,6V8H18M12,3A3,3 0 0,0 9,6V8H15V6A3,3 0 0,0 12,3Z",
  close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
  search: "M9.5,3A6.5,6.5 0 0,1 16,9.5C16,11.11 15.41,12.59 14.44,13.73L14.71,14H15.5L20.5,19L19,20.5L14,15.5V14.71L13.73,14.44C12.59,15.41 11.11,16 9.5,16A6.5,6.5 0 0,1 3,9.5A6.5,6.5 0 0,1 9.5,3M9.5,5C7,5 5,7 5,9.5C5,12 7,14 9.5,14C12,14 14,12 14,9.5C14,7 12,5 9.5,5Z",
  chev: "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",
  info: "M13,9H11V7H13M13,17H11V11H13M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z",
  home: "M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z",
};
const ic = (name, size = 18) => ICON.replace(/__S__/g, size).replace("__D__", PATHS[name]);

const CSS = `
.rg-ico { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 12px; background: color-mix(in srgb, #00a7a0 18%, transparent); color: #00a7a0; flex: none; }
.rg-pill { display: inline-flex; align-items: center; gap: 4px; padding: 2px 9px; border-radius: 99px; background: var(--dp-subtle); border: 1px solid var(--dp-divider); font-size: 12px; color: var(--dp-text); white-space: nowrap; }
.rg-pill.x { padding-right: 5px; }
.rg-pill.x i { display: inline-grid; place-items: center; width: 16px; height: 16px; border-radius: 50%; color: var(--dp-text2); font-style: normal; }
.rg-pill.miss { border-style: dashed; color: var(--dp-text2); }
.rg-pills { display: flex; flex-wrap: wrap; gap: 5px; }
.rg-brand { display: inline-flex; align-items: center; gap: 4px; padding: 1px 8px; border-radius: 99px; background: var(--dp-primary-soft); color: var(--dp-primary); font-size: 11px; }
.rg-lock { color: var(--dp-text3); display: inline-flex; }
.rg-t2 { color: var(--dp-text2); font-size: 12.5px; }
.rg-code { font-family: ui-monospace, Menlo, monospace; font-size: 12.5px; color: var(--dp-text2); }
.rg-table { width: 100%; border-collapse: collapse; }
.rg-table th { text-align: left; font-size: 11.5px; letter-spacing: .04em; text-transform: uppercase; color: var(--dp-text2); font-weight: 500; padding: 8px 10px; border-bottom: 1px solid var(--dp-divider); }
.rg-table td { padding: 11px 10px; border-bottom: 1px solid var(--dp-divider); vertical-align: middle; }
.rg-table tr.ha td { background: color-mix(in srgb, var(--dp-subtle) 60%, transparent); }
.rg-card { display: flex; gap: 10px; align-items: flex-start; padding: 12px; border: 1px solid var(--dp-divider); border-radius: 14px; background: var(--dp-card); margin-bottom: 10px; }
.rg-card.ha { background: var(--dp-subtle); }
.rg-card .rg-main { min-width: 0; flex: 1; display: grid; gap: 5px; }
.rg-btns { display: flex; gap: 6px; flex: none; }
.rg-field { display: flex; align-items: center; min-height: 42px; padding: 0 12px; border-radius: 12px; border: 1px solid var(--dp-divider); background: var(--dp-bg, var(--dp-card)); }
.rg-sel { display: flex; align-items: center; justify-content: space-between; min-height: 42px; padding: 0 12px; border-radius: 12px; border: 1px solid var(--dp-divider); color: var(--dp-text2); }
.rg-chap { margin: 14px 0 6px; font-weight: 600; font-size: 14px; display: flex; gap: 8px; align-items: center; }
.rg-chap i { width: 4px; height: 18px; background: #00a7a0; border-radius: 2px; display: inline-block; }
.rg-hint { margin: 6px 0 0; font-size: 12.5px; color: var(--dp-text2); line-height: 1.45; }
.rg-prev { margin-top: 8px; padding: 8px 12px; border-radius: 10px; background: var(--dp-primary-soft); font-size: 12.5px; }
.rg-steps { display: flex; gap: 6px; margin: 2px 0 12px; }
.rg-steps b { flex: 1; height: 4px; border-radius: 3px; background: var(--dp-divider); }
.rg-steps b.on { background: #00a7a0; }
.rg-badge { position: absolute; top: 8px; left: 10px; z-index: 50; padding: 3px 10px; border-radius: 99px; background: #00a7a0; color: #fff; font-size: 12px; font-weight: 600; }
.rg-note { margin: 10px 0; padding: 9px 12px; border-radius: 10px; background: var(--dp-primary-soft); font-size: 12.5px; line-height: 1.45; }
`;

async function page(mobile, theme = "light") {
  const ctx = await b.newContext(mobile
    ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }
    : { viewport: { width: 1400, height: 900 }, deviceScaleFactor: 1.5 });
  const p = await ctx.newPage();
  await p.goto(`http://127.0.0.1:8962/ha-sim.html?lang=de&theme=${theme}`);
  const f = await (await p.waitForSelector("#panel-frame")).contentFrame();
  await f.waitForFunction(new Function(`return ${R}?.querySelectorAll(".dev").length > 1`));
  const ev = (code, arg) => f.evaluate(new Function("arg", `const r=${R};` + code), arg);
  await ev(`const s=document.createElement("style"); s.textContent=arg; r.appendChild(s);`, CSS);
  return { ctx, p, ev };
}

const OWN = [
  { name: "Familie", svc: "notify.familie", members: ["Handy Anna", "Handy Ben", "iPad Küche"] },
  { name: "Nachtwache", svc: "notify.nachtwache", members: ["Handy Anna"] },
  { name: "Eltern", svc: "notify.eltern", members: ["Handy Anna", "Handy Ben"] },
];
const HA = [
  { name: "Alle Handys", svc: "notify.alle_handys", members: ["Handy Anna", "Handy Ben", "Handy Clara", "Handy Dario"] },
  { name: "Wohnzimmer", svc: "notify.wohnzimmer", members: ["Fernseher", "Küchenradio"] },
];
const pills = (list, x = false) => `<div class="rg-pills">${list.map((m) => `<span class="rg-pill${x ? " x" : ""}">${m}${x ? `<i>${ic("close", 12)}</i>` : ""}</span>`).join("")}</div>`;
const btns = () => `<span class="rg-btns"><button type="button" class="hc-ib" title="Bearbeiten">${ic("edit")}</button><button type="button" class="hc-ib bad" title="Entfernen">${ic("trash")}</button></span>`;

// Kapitel mit zwei Knöpfen (wie HealthCheck-Dienste, Routinen, Töne): Erklärung, Zahl, "Gruppe hinzufügen" und "Gruppen anzeigen"
const chapter = (heading = true) => `${heading ? `<div class="mon-grp">Empfängergruppen</div>` : ""}
  <div class="opt hc-sum">
    <div class="opt-short" style="margin:0 0 8px">Mehrere Empfänger unter einem Namen, zum Beispiel alle Handys der Familie. Die Gruppe steht danach in Home Assistant als Dienst <span class="rg-code">notify.familie</span> bereit, auch in Automationen, und lässt sich überall als Ziel wählen.</div>
    <div class="hc-sum-head"><div class="hc-sum-tx"><b>3 Gruppen</b> <span class="rg-t2">und 2 weitere von Home Assistant</span></div></div>
    <div class="hc-sum-btns">
      <button type="button" class="dlg-btn" data-set="rg-add">${ic("plus")}<span>Gruppe anlegen</span></button>
      <button type="button" class="dlg-btn" data-set="rg-open">${ic("group")}<span>Alle Gruppen</span></button>
    </div>
  </div>`;

async function openSettings(ev, p) {
  await ev(`r.host._openSettings()`);
  await p.waitForTimeout(700);
}
const shot = async (p, name, clip) => { await p.screenshot({ path: `${out}${name}.png`, ...(clip ? { clip } : {}) }); console.log("ok", name); };
const badge = (ev, text) => ev(`const d=r.querySelector("dialog[open]"); const e=document.createElement("div"); e.className="rg-badge"; e.textContent=arg; (d||r).appendChild(e);`, text);

// 1: Einstiege in den Einstellungen (Handy): A eigener Abschnitt (Empfehlung), B im Abschnitt "Überwachung und Meldungen", C im Abschnitt "Magic Push"
async function entry(variant) {
  const { ev, p, ctx } = await page(true);
  await openSettings(ev, p);
  if (variant === "A") {
    await ev(`const d=r.querySelector("dialog.settings"); const secs=[...d.querySelectorAll("section.set-sec")];
      const magic=secs.find((s)=>s.querySelector('[data-id="magic"]'));
      const nu=magic.cloneNode(true); nu.querySelector('[data-id]').dataset.id="rgroups";
      nu.querySelector(".set-sec-title").textContent="Empfängergruppen"; nu.querySelector(".set-sec-sum").textContent="3 eigene Gruppen, 2 von Home Assistant";
      nu.classList.add("open"); nu.querySelector(".set-sec-head").setAttribute("aria-expanded","true");
      let body=nu.querySelector(".set-sec-body"); if(!body){body=document.createElement("div"); body.className="set-sec-body"; nu.appendChild(body);} body.innerHTML=arg;
      magic.classList.remove("open"); magic.querySelector(".set-sec-body")?.remove(); magic.querySelector(".set-sec-head").setAttribute("aria-expanded","false");
      magic.after(nu); nu.scrollIntoView({block:"start"});`, chapter(false));
  } else if (variant === "B") {
    await ev(`const d=r.querySelector("dialog.settings"); d.querySelector('[data-set="section"][data-id="monitor"]').click();`);
    await p.waitForTimeout(500);
    await ev(`const d=r.querySelector("dialog.settings"); const grp=[...d.querySelectorAll(".mon-grp")].find((g)=>g.textContent.trim()==="Ruhezeit"); const tmp=document.createElement("div"); tmp.innerHTML=arg; while(tmp.firstChild) grp.before(tmp.firstChild); d.querySelector(".mon-grp:nth-of-type(1)").scrollIntoView({block:"start"}); [...d.querySelectorAll(".mon-grp")].find((g)=>g.textContent.trim()==="Empfängergruppen").scrollIntoView({block:"start"});`, chapter(true));
  } else {
    await ev(`const d=r.querySelector("dialog.settings"); d.querySelector('[data-set="section"][data-id="magic"]').click();`);
    await p.waitForTimeout(500);
    await ev(`const d=r.querySelector("dialog.settings"); const body=[...d.querySelectorAll("section.set-sec")].find((s)=>s.querySelector('[data-id="magic"]')).querySelector(".set-sec-body"); body.insertAdjacentHTML("beforeend", arg); body.querySelector(".mon-grp").scrollIntoView({block:"center"});`, chapter(true));
  }
  await p.waitForTimeout(400);
  await shot(p, `1${variant.toLowerCase()}-einstieg-${{ A: "eigener-abschnitt", B: "in-ueberwachung", C: "in-magic-push" }[variant]}-handy`);
  await ctx.close();
}

// Listenfenster wie "HealthCheck-Dienste": Titel mit Symbolkachel, Suche, Filter (Reiterleiste), Tabelle (Desktop) oder Karten (Handy)
async function list(mobile) {
  const { ev, p, ctx } = await page(mobile);
  await p.evaluate(() => { window.__hc = [{ id: "a", name: "Haus", url: "https://hc-ping.com/aaaa", interval: 300, cases: [], fail_suffix: "", status: { at: new Date().toISOString(), sent: "ok", result: "ok", code: 200, test: false }, log: { state: "ok", since: new Date().toISOString() } }]; window.__hcPing = []; window.__hcLog = {}; });
  await ev(`return r.host._fetch().then(() => true)`);
  await ev(`r.host._hc.loaded = false; r.host._hc.load().then(() => r.host._hc.openList())`);
  await p.waitForTimeout(900);
  const rowsDesktop = [...OWN.map((g) => ({ ...g, own: true })), ...HA.map((g) => ({ ...g, own: false }))].map((g) => `<tr class="${g.own ? "" : "ha"}"><td><b>${g.name}</b>${g.own ? "" : ` <span class="rg-brand">${ic("home", 12)} Home Assistant</span>`}</td><td class="rg-code">${g.svc}</td><td>${pills(g.members)}</td><td style="text-align:right;white-space:nowrap">${g.own ? btns() : `<span class="rg-lock" title="Nur lesbar">${ic("lock", 16)}</span>`}</td></tr>`).join("");
  const cardsPhone = [...OWN.map((g) => ({ ...g, own: true })), ...HA.map((g) => ({ ...g, own: false }))].map((g) => `<div class="rg-card${g.own ? "" : " ha"}"><div class="rg-main"><div><b>${g.name}</b></div><div class="rg-code">${g.svc}</div>${g.own ? "" : `<div><span class="rg-brand">${ic("home", 12)} Home Assistant</span></div>`}${pills(g.members)}</div>${g.own ? btns() : `<span class="rg-lock">${ic("lock", 16)}</span>`}</div>`).join("");
  await ev(`const d=r.querySelector("dialog.hc-dlg");
    d.querySelector(".dlg-avatar").className="dlg-avatar rg-ico"; d.querySelector(".dlg-avatar").innerHTML=arg.icon;
    d.querySelector(".dlg-title h2").textContent="Empfängergruppen";
    const body=d.querySelector(".dlg-body");
    body.innerHTML='<div class="hc-tools"><label class="list-search">'+arg.search+'<input type="search" placeholder="Gruppen durchsuchen" aria-label="Gruppen durchsuchen"></label></div>'
      +'<div class="sub-tabs" role="tablist" style="margin:10px 0 12px"><button type="button" role="tab" class="sub-tab on" data-dlg="rg-filter">Alle <span class="rg-t2" style="margin-left:6px">5</span></button><button type="button" role="tab" class="sub-tab" data-dlg="rg-filter">Eigene <span class="rg-t2" style="margin-left:6px">3</span></button><button type="button" role="tab" class="sub-tab" data-dlg="rg-filter">Home Assistant <span class="rg-t2" style="margin-left:6px">2</span></button></div>'
      + arg.list
      + '<div class="rg-note">Gruppen von Home Assistant stammen aus der Konfiguration und lassen sich hier nur ansehen. Eigene Gruppen legst du mit "Gruppe anlegen" an; ihr Name ist danach der Dienstname und lässt sich nicht mehr ändern.</div>';
    const fb=[...d.querySelectorAll('.dlg-actions button, .dlg-foot button, button.primary')].find((x)=>/hinzuf/.test(x.textContent)); if(fb){ fb.innerHTML=arg.plus+'<span>Gruppe anlegen</span>'; }
    r.host._initSeg(d);`, { icon: ic("group", 26), plus: ic("plus"), search: ic("search"), list: mobile ? cardsPhone : `<table class="rg-table"><thead><tr><th>Name</th><th>Dienst</th><th>Mitglieder</th><th></th></tr></thead><tbody>${rowsDesktop}</tbody></table>` });
  await p.waitForTimeout(500);
  await shot(p, mobile ? "3-liste-handy" : "2-liste-desktop");
  await ctx.close();
}

// Bearbeiten: A ein Fenster (Empfehlung), B kleiner Assistent in zwei Schritten (wie bei den Routinen)
async function editor(kind, step = 1) {
  const { ev, p, ctx } = await page(true);
  await p.evaluate(() => { window.__hc = [{ id: "a", name: "Haus", url: "https://hc-ping.com/aaaa", interval: 300, cases: [], fail_suffix: "", status: { at: new Date().toISOString(), sent: "ok", result: "ok", code: 200, test: false }, log: { state: "ok", since: new Date().toISOString() } }]; window.__hcPing = []; window.__hcLog = {}; });
  await ev(`return r.host._fetch().then(() => true)`);
  await ev(`r.host._hc.loaded = false; r.host._hc.load().then(() => r.host._hc.openList())`);
  await p.waitForTimeout(900);
  const nameBlock = `<div class="rg-chap"><i></i>Name</div><div class="rg-field">Familie</div><div class="rg-prev">Danach in Home Assistant als <span class="rg-code">notify.familie</span> verfügbar. Der Name lässt sich später nicht mehr ändern.</div>`;
  const memberBlock = `<div class="rg-chap"><i></i>Mitglieder <span class="rg-t2" style="font-weight:400">3 von höchstens 20</span></div>
    <div class="rg-sel"><span>Mitglied hinzufügen …</span>${ic("chev")}</div>
    <div style="margin-top:10px">${pills(["Handy Anna", "Handy Ben", "iPad Küche"], true)}</div>
    <p class="rg-hint">Zur Wahl stehen die notify-Dienste, auch Handys der Companion-App. Gruppen in Gruppen sind nicht möglich. Ein Handy, das gerade fehlt, bleibt beim Speichern in der Gruppe.</p>`;
  const foot = () => "";
  const save = (t) => t;
  const cancel = (t) => t;
  let title, content, left, right;
  if (kind === "A") { title = "Gruppe anlegen"; content = nameBlock + memberBlock; left = "Abbrechen"; right = "Speichern"; }
  else if (step === 1) { title = "Gruppe anlegen"; content = `<div class="rg-steps"><b class="on"></b><b></b></div><div class="rg-t2">Schritt 1 von 2</div>` + nameBlock; left = "Abbrechen"; right = "Weiter"; }
  else { title = "Gruppe anlegen"; content = `<div class="rg-steps"><b class="on"></b><b class="on"></b></div><div class="rg-t2">Schritt 2 von 2 · Familie</div>` + memberBlock; left = "Zurück"; right = "Speichern"; }
  await ev(`const d=r.querySelector("dialog.hc-dlg");
    d.querySelector(".dlg-avatar").className="dlg-avatar rg-ico"; d.querySelector(".dlg-avatar").innerHTML=arg.icon;
    d.querySelector(".dlg-title h2").textContent=arg.title; d.querySelector(".dlg-body").innerHTML=arg.content;
    const fb=[...d.querySelectorAll(".dlg-body ~ * button, .dlg-body ~ button")]; if(fb.length>=2){ fb[0].innerHTML="<span>"+arg.left+"</span>"; fb[fb.length-1].innerHTML="<span>"+arg.right+"</span>"; }`, { icon: ic("group", 26), title, content, left, right });
  await p.waitForTimeout(400);
  await shot(p, kind === "A" ? "4-bearbeiten-a-ein-fenster-handy" : `5${step === 1 ? "a" : "b"}-bearbeiten-b-zwei-schritte-handy`);
  await ctx.close();
}

// 6: Wo die Gruppen sonst auftauchen: Ziel-Auswahl (jedes Ziel der Meldungen) und eine Zeile im Einrichtungsassistenten
async function around() {
  const { ev, p, ctx } = await page(true);
  await openSettings(ev, p);
  await ev(`const d=r.querySelector("dialog.settings"); d.querySelector('[data-set="section"][data-id="monitor"]').click();`);
  await p.waitForTimeout(500);
  await ev(`const d=r.querySelector("dialog.settings"); const sel=d.querySelector('select[data-opt="notify_service"]'); const line=sel.closest(".opt-line");
    const card=document.createElement("div"); card.style.cssText="margin:8px 0 4px;border:1px solid var(--dp-divider);border-radius:14px;background:var(--dp-card);overflow:hidden;box-shadow:0 6px 18px rgba(0,0,0,.18)";
    const row=(t,s,g)=>'<div style="padding:10px 14px;border-bottom:1px solid var(--dp-divider);display:flex;gap:10px;align-items:center">'+(g?'<span class="rg-ico" style="width:28px;height:28px;border-radius:9px">'+arg.icon+'</span>':'<span style="width:28px"></span>')+'<span><b style="font-weight:500">'+t+'</b><span class="rg-t2" style="display:block">'+s+'</span></span></div>';
    card.innerHTML='<div class="rg-t2" style="padding:8px 14px 2px;text-transform:uppercase;letter-spacing:.04em;font-size:11px">Gruppen</div>'+row("Familie","notify.familie · 3 Mitglieder",1)+row("Eltern","notify.eltern · 2 Mitglieder",1)+row("Nachtwache","notify.nachtwache · 1 Mitglied",1)+'<div class="rg-t2" style="padding:8px 14px 2px;text-transform:uppercase;letter-spacing:.04em;font-size:11px">Einzelne</div>'+row("notify.mobile_app_handy_anna","Companion-App",0)+row("notify.mobile_app_handy_ben","Companion-App",0);
    line.after(card); line.scrollIntoView({block:"center"});`, { icon: ic("group", 16) });
  await p.waitForTimeout(400);
  await shot(p, "6a-ziel-auswahl-handy");
  await ctx.close();
}

await entry("A"); await entry("B"); await entry("C");
await list(false); await list(true);
await editor("A"); await editor("B", 1); await editor("B", 2);
await around();
await b.close();
server.close?.();
