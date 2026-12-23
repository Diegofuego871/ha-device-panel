/**
 * Dashboard-Karten (seit 2.216.0): "Verfügbarkeit", "Gerade ausgefallen" und eine Übersicht mit beiden und dem Ausfall-Puls.
 *
 * Die Karten laufen in der Oberfläche von Home Assistant (nicht im iframe des Panels) und lesen nur den Sensor "Verfügbarkeit"
 * (summary._availability): kein WebSocket-Befehl des Panels, kein Token. Das Panel verlangt Administratorrechte, die Karten nicht;
 * darum steht darin nur, was auch die Sensoren zeigen (Zahlen, Zeiten, Namen der ausgefallenen Geräte). Aussehen und Texte kommen aus
 * styles.js und strings.js des Panels, damit Karte und Panel gleich aussehen. Home Assistant lädt diese Datei auf jeder Seite, auch ohne eine
 * Karte: Texte und Stile (rund 800 KB) kommen darum erst, wenn eine Karte gebaut wird (seit 2.268.0); hier steht nur, was die Auswahl der Karten braucht.
 */

const V = new URL(import.meta.url).search;
// Dieselben Texte wie in strings.js (tests/test_dashboard_card.py vergleicht sie)
const META = {
  de: {
    cardAvailName: "Device Panel: Verfügbarkeit",
    cardAvailDesc: "Wie viele Geräte gerade online sind, mit Durchschnitt der letzten 24 Stunden.",
    cardOfflineName: "Device Panel: Gerade ausgefallen",
    cardOfflineDesc: "Wie viele Geräte gerade ausgefallen sind, dazu pausierte Geräte und Warnungen.",
    cardAllName: "Device Panel: Übersicht",
    cardAllDesc: "Verfügbarkeit, ausgefallene Geräte und der Ausfall-Puls der letzten 24 Stunden.",
    cardEntity: "Sensor \"Verfügbarkeit\" von Device Panel",
  },
  en: {
    cardAvailName: "Device Panel: Availability",
    cardAvailDesc: "How many devices are online right now, with the average of the last 24 hours.",
    cardOfflineName: "Device Panel: Offline right now",
    cardOfflineDesc: "How many devices are offline right now, plus paused devices and warnings.",
    cardAllName: "Device Panel: Overview",
    cardAllDesc: "Availability, offline devices and the outage pulse of the last 24 hours.",
    cardEntity: "Device Panel sensor \"Availability\"",
  },
};
// Wie pickLang in strings.js
function pickLang(hass) {
  const lang = String((hass && (hass.locale?.language || hass.language)) || "en").toLowerCase();
  return lang === "de" || lang.startsWith("de-") ? "de" : "en";
}

let STRINGS = null;
let sheets = null; // Stile als geteilte Blätter: alle Karten der Seite nutzen dieselben, statt 330 KB je Karte
let css = "";
let loading = null;
let tries = 0;
function assets() {
  // Nach einem Fehler mit anderer Adresse: manche Browser merken sich den fehlgeschlagenen Import
  const q = tries ? `${V || "?"}&r=${tries}` : V;
  loading ||= Promise.all([import(`./strings.js${q}`), import(`./styles.js${q}`)]).then(([strings, styles]) => {
    css = `${styles.PANEL_CSS}${CARD_CSS}`;
    try {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(css);
      sheets = [sheet];
    } catch {
      sheets = null; // ältere Browser: eigenes <style> je Karte
    }
    STRINGS = strings.STRINGS;
  });
  return loading;
}
const RETRY_MS = 15000;

const PANEL_PATH = "/device-panel";
const DOCS = "https://github.com/Diegofuego871/ha-device-panel#dashboard-cards";
const PULSE_W = 480;
const PULSE_H = 84;

const MDI = {
  pause: "M14,19H18V5H14M6,19H10V5H6V19Z",
  alert: "M13,14H11V10H13M13,18H11V16H13M1,21H23L12,2L1,21Z",
  check: "M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z",
  chevron: "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z",
  pulse: "M3,13H5.79L10.1,4.79L11.28,13.75L14.5,9.66L17.83,13H21V15H17L14.67,12.67L9.92,18.73L8.94,11.31L7,15H3V13Z",
  closeCircle: "M12,2C17.53,2 22,6.47 22,12C22,17.53 17.53,22 12,22C6.47,22 2,17.53 2,12C2,6.47 6.47,2 12,2M15.59,7L12,10.59L8.41,7L7,8.41L10.59,12L7,15.59L8.41,17L12,13.41L15.59,17L17,15.59L13.41,12L17,8.41L15.59,7Z",
};
const mdi = (name, size = 18) => `<svg class="ic" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="${MDI[name]}"/></svg>`;

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escape = (value) => (value == null ? "" : String(value)).replace(/[&<>"']/g, (c) => ESCAPES[c]);

const CARD_CSS = `
:host { display: block; height: auto; background: transparent; color-scheme: light; }
/* Dunkles Design von Home Assistant (seit 2.217.0): Die Farben kommen aus den Variablen des Themas und wechseln mit. Fehlt eine (Thema ohne eigene Farben),
   gelten dunkle statt heller Ersatzwerte; sonst stünden helle Kacheln in einem dunklen Dashboard. */
:host([dark]) {
  color-scheme: dark;
  --dp-bg: var(--primary-background-color, #111111);
  --dp-card: var(--card-background-color, #1c1c1c);
  --dp-text: var(--primary-text-color, #e1e1e1);
  --dp-text2: var(--secondary-text-color, #9b9b9b);
  --dp-text3: var(--disabled-text-color, #6f6f6f);
  --dp-divider: var(--divider-color, rgba(255,255,255,0.12));
  --dp-shadow: 0 10px 30px rgba(0,0,0,0.5);
}
.cgrid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); }
.cgrid .kt.pul { grid-column: 1 / -1; }
.kt.tap { cursor: pointer; }
.kt.tap:hover { border-color: color-mix(in srgb, var(--dp-primary) 45%, var(--dp-divider)); }
.kt.tap:focus-visible { outline: 2px solid var(--dp-primary); outline-offset: 2px; }
.kt .k .kchev { display: inline-flex; margin-left: auto; }
.orow { display: grid; grid-template-columns: 20px minmax(0, 1fr) auto; column-gap: 8px; align-items: center; gap: 8px; padding: 5px 0; font-size: 13.5px; }
.orow.has-pz { grid-template-columns: 20px minmax(0, 1fr) auto auto; }
/* Der Knopf liegt in .olist: die Regeln des Panels für Knöpfe dort (volle Breite, ab dem dritten ausgeblendet auf dem Handy) gelten für ihn nicht */
.olist .orow button.pu-chip { display: inline-flex; width: auto; margin: 0; padding: 3px 10px; grid-template-columns: none; border: 1px solid var(--dp-primary); border-radius: 999px; background: transparent; font-size: 12.5px; }
dialog.discard-dlg { margin: auto; }
.pause-dlg .dd-card { text-align: left; }
.pause-dlg .pu-err { color: var(--dp-error); font-size: 13px; }
.orow > span:first-child { color: var(--dp-error); display: flex; }
.orow b { color: var(--dp-error); font-weight: 600; font-variant-numeric: tabular-nums; }
.orow .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kpause { cursor: default; }
@media (prefers-reduced-motion: reduce) { .pchart .pdot { display: none; } }
.msg { padding: 16px 18px; border-radius: 20px; border: 1px solid var(--dp-divider); background: var(--dp-card); color: var(--dp-text2); }
.cgrid .kt.ring, .cgrid .kt.offl { min-height: 100%; }
.pticks span:first-child { transform: none; }
`;

function ringSvg(pct, size, width) {
  const r = (size - width) / 2;
  const c = 2 * Math.PI * r;
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="var(--dp-bar-off)" stroke-width="${width}"/>
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="var(--dp-success)" stroke-width="${width}" stroke-linecap="round"
      stroke-dasharray="${((c * pct) / 100).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 ${size / 2} ${size / 2})"/></svg>`;
}

// Entität suchen: über die Registrierung (Plattform und Schlüssel, nicht über den Namen, den der Nutzer ändern kann), sonst über das Attribut "pulse"
function findEntity(hass) {
  for (const [id, entry] of Object.entries(hass.entities || {})) {
    if (entry.platform === "device_panel" && entry.translation_key === "availability" && hass.states[id]) return id;
  }
  return Object.keys(hass.states).find((id) => id.startsWith("sensor.") && hass.states[id].attributes?.pulse !== undefined && hass.states[id].attributes?.offline_list !== undefined) || null;
}

function docLang() {
  const hass = document.querySelector("home-assistant")?.hass;
  return pickLang(hass);
}

class DevicePanelBaseCard extends HTMLElement {
  // Teile der Karte, in der Reihenfolge der Anzeige: "ring", "offline", "pulse"
  static parts = ["ring", "offline", "pulse"];
  static nameKey = "cardAllName";
  static descKey = "cardAllDesc";

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    // Stile einmal: sie sind gross, nur der Inhalt wird neu gezeichnet. Tippen und Tasten einmal an der Wurzel (nicht je Kachel und Zeichnung)
    this.shadowRoot.innerHTML = `<div class="body"></div><dialog class="discard-dlg pause-dlg"></dialog>`;
    this._dlg = this.shadowRoot.querySelector("dialog");
    this._dlg.addEventListener("click", (ev) => this._onDialogClick(ev));
    this._dlg.addEventListener("change", (ev) => {
      const z = this._pz;
      if (!z || !ev.target.matches?.("[data-field]")) return;
      const [y, m, d] = String(ev.target.value).split("-").map(Number);
      z.sel = null;
      // Mitternacht Ortszeit des gewählten Tages; ein leeres Feld oder ein halb getipptes Jahr ("0002", "0020") heisst: noch keine Wahl
      z.until = y >= 2000 && m && d ? Math.floor(new Date(y, m - 1, d).getTime() / 1000) : 0;
      z.err = "";
      // Browser am Computer melden "change" bei jeder Ziffer: das Feld bleibt stehen, sonst verlöre es beim Tippen den Fokus
      this._renderPause(ev.target);
    });
    this._dlg.addEventListener("close", () => {
      this._pz = null;
    });
    this._body = this.shadowRoot.querySelector(".body");
    this._body.addEventListener("click", (ev) => {
      const pause = ev.target.closest("[data-pause]");
      if (pause) {
        ev.stopPropagation(); // nicht zugleich das Panel öffnen
        this._openPause(pause.dataset.pause, pause.dataset.name || "");
        return;
      }
      if (ev.target.closest(".kt.tap")) this._open();
    });
    this._body.addEventListener("keydown", (ev) => {
      if ((ev.key === "Enter" || ev.key === " ") && ev.target.matches?.(".kt.tap")) {
        ev.preventDefault();
        this._open();
      }
    });
    this._config = {};
    this._hass = null;
    this._sig = null;
  }

  static getConfigForm() {
    const t = (k) => META[docLang()][k];
    return {
      schema: [{ name: "entity", selector: { entity: { domain: "sensor", integration: "device_panel" } } }],
      computeLabel: (schema) => (schema.name === "entity" ? t("cardEntity") : schema.name),
    };
  }

  static getStubConfig(hass) {
    const entity = hass ? findEntity(hass) : null;
    return entity ? { entity } : {};
  }

  setConfig(config) {
    this._config = { ...(config || {}) };
    this._sig = null;
    if (this._hass) this._draw();
  }

  set hass(hass) {
    this._hass = hass;
    // Hell oder dunkel wie das Dashboard (Thema von Home Assistant, sonst die Einstellung des Systems); Attribute wie am Panel
    const dark = Boolean(hass.themes?.darkMode ?? window.matchMedia?.("(prefers-color-scheme: dark)").matches);
    this.toggleAttribute("dark", dark);
    this.toggleAttribute("light", !dark);
    this._loadAnim(hass);
    const id = this._config.entity || findEntity(hass);
    const st = id ? hass.states[id] : null;
    // Nur neu zeichnen, wenn sich etwas ändert: HA ruft das bei jeder Zustandsänderung im ganzen System auf
    const sig = `${id}|${st ? `${st.last_updated}|${st.state}` : "-"}|${pickLang(hass)}|${hass.user?.is_admin ? 1 : 0}`;
    if (sig === this._sig) return;
    this._sig = sig;
    this._draw();
  }

  // Einstellung "Animationen" des Benutzers (wie im Panel, Daten des Benutzers in Home Assistant; jeder Benutzer liest nur seine eigenen): aus = kein Messpunkt.
  // Einmal je Karte; fehlt die Antwort, bleibt es beim Standard (an)
  _loadAnim(hass) {
    if (this._animAsked || typeof hass.callWS !== "function") return;
    this._animAsked = true;
    hass
      .callWS({ type: "frontend/get_user_data", key: "device_panel_view" })
      .then((result) => this._applyAnim(result?.value?.anim !== false))
      .catch(() => {});
  }

  _applyAnim(on) {
    if (on) this.removeAttribute("data-anim");
    else this.setAttribute("data-anim", "off");
  }

  connectedCallback() {
    // Die Dauer eines Ausfalls wächst mit der Zeit, auch ohne neuen Zustand: nur dann jede Minute nachführen
    clearInterval(this._timer);
    this._timer = setInterval(() => this._live && this._hass && this._draw(), 60000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  getCardSize() {
    return this.constructor.parts.length === 3 ? 6 : 3;
  }

  getGridOptions() {
    return { columns: this.constructor.parts.length === 3 ? 12 : 6, min_columns: 6, rows: this.constructor.parts.length === 3 ? 6 : 3 };
  }

  _t(key, ...args) {
    const value = STRINGS[pickLang(this._hass)][key];
    return typeof value === "function" ? value(...args) : value;
  }

  _fmtPct(v) {
    const digits = v >= 100 ? 0 : 1;
    return new Intl.NumberFormat(pickLang(this._hass), { minimumFractionDigits: digits, maximumFractionDigits: 1 }).format(Number(v));
  }

  _duration(iso, short = false) {
    const min = Math.max(0, Math.floor((Date.now() - Date.parse(iso)) / 60000));
    if (min < 1) return this._t("underMinute");
    const d = Math.floor(min / 1440);
    const h = Math.floor((min % 1440) / 60);
    const m = min % 60;
    const [du, hu, mu] = [this._t("dayUnit"), this._t("hourUnit"), this._t("minuteUnit")];
    if (d) return short || !h ? `${d} ${du}` : `${d} ${du} ${h} ${hu}`;
    if (h) return short || !m ? `${h} ${hu}` : `${h} ${hu} ${m} ${mu}`;
    return `${m} ${mu}`;
  }

  _canOpen() {
    return Boolean(this._hass?.user?.is_admin);
  }

  _open() {
    // Das Panel ist nur für Administratoren erreichbar
    if (!this._canOpen()) return;
    history.pushState(null, "", PANEL_PATH);
    window.dispatchEvent(new CustomEvent("location-changed", { bubbles: true, composed: true }));
  }

  _tapAttrs() {
    return this._canOpen() ? ` tap" role="button" tabindex="0" aria-label="${escape(this._t("cardOpen"))}` : "";
  }

  _chev() {
    return this._canOpen() ? `<span class="kchev"><span class="cbtn" aria-hidden="true">${mdi("chevron", 16)}</span></span>` : "";
  }

  _ringHtml(a) {
    const total = Number(a.total) || 0;
    const share = Number(a.share);
    const avg = a.avg24 == null ? "" : `<div class="pavg">${escape(this._t("avg24"))}: <b>${escape(this._fmtPct(a.avg24))} %</b></div>`;
    const line = (color, text) => `<div><i style="background:${color}"></i>${escape(text)}</div>`;
    return `<div class="kt ring${this._tapAttrs()}"><div class="ringwrap">${ringSvg(Number.isFinite(share) ? share : 0, 108, 11)}<div class="c"><div><b>${a.online}</b><span>${escape(this._t("ofTotal", total))}</span></div></div></div>
      <div class="rtxt"><div class="k">${escape(this._t("availability"))}${this._chev()}</div><div class="pct${avg ? " with-avg" : ""}">${escape(this._fmtPct(share))} %<small>${escape(this._t("pctNow"))}</small></div>${avg}
      <div class="lines">${line("var(--dp-success)", this._t("linesOnline", a.stable))}
      ${a.flaky ? line("var(--dp-warning)", this._t("linesFlaky", a.flaky)) : ""}
      ${line("var(--dp-error)", this._t("linesOffline", a.offline))}
      ${a.no_data ? line("var(--dp-text3)", this._t("linesNoData", a.no_data)) : ""}
      ${a.no_status ? `<div><i class="ring"></i>${escape(this._t("linesNoStatus", a.no_status))}</div>` : ""}</div></div></div>`;
  }

  _offlineHtml(a) {
    const paused = a.paused
      ? `<div class="kpause">${mdi("pause", 14)}<span><b>${a.paused}</b> ${escape(this._t("pausedNow", a.paused))}</span></div>`
      : "";
    const warn = a.warnings
      ? `<div class="kwarn"><span class="w-ic">${mdi("alert", 16)}</span><span><b>${a.warnings}</b> ${escape(this._t("warnDevices", a.warnings))}</span></div>`
      : `<div class="kwarn none"><span class="w-ic">${mdi("check", 16)}</span><span>${escape(this._t("warnNone"))}</span></div>`;
    const head = `<div class="k">${a.offline ? '<span class="pulse"></span>' : ""}${escape(this._t("offlineNow"))}${this._chev()}</div>`;
    if (!a.offline) {
      return `<div class="kt offl${this._tapAttrs()}">${head}
        <div class="top"><span class="num ok">0</span><span class="lbl">${escape(this._t("allOnline"))}</span></div>
        <div class="durs">${escape(this._t("allOnlineSub"))}</div>${paused}${warn}</div>`;
    }
    const list = (a.offline_list || []).slice(0, 4);
    const rows = list
      .map((d) => {
        // Pausieren nur für Administratoren (den Dienst prüft Home Assistant selbst: nur Administratoren); ohne Kennung des Geräts kein Knopf
        const pz = this._canOpen() && typeof d.id === "string" && d.id
          ? `<button type="button" class="pu-chip dpz-chip" data-pause="${escape(d.id)}" data-name="${escape(d.name)}" title="${escape(this._t("dpzTitle"))}" aria-label="${escape(`${this._t("dpzTitle")}: ${d.name}`)}">${mdi("pause", 13)}<span>${escape(this._t("dpzApply"))}</span></button>`
          : "";
        return `<div class="orow${pz ? " has-pz" : ""}"><span>${mdi("closeCircle", 16)}</span><span class="name">${escape(d.name)}</span><b>${d.since ? `${d.at_least ? "≥ " : ""}${escape(this._duration(d.since, true))}` : ""}</b>${pz}</div>`;
      })
      .join("");
    const more = a.offline > list.length ? `<div class="more">${escape(this._t("more", a.offline - list.length))}</div>` : "";
    const longest = a.longest_since ? this._t("longest", `${a.longest_at_least ? "≥ " : ""}${this._duration(a.longest_since)}`) : "";
    return `<div class="kt err offl${this._tapAttrs()}">${head}
      <div class="top"><span class="num">${a.offline}</span><span class="lbl">${escape(longest)}</span></div>
      <div class="olist">${rows}${more}</div>${paused}${warn}</div>`;
  }

  _pulseChart(p) {
    const n = p.length;
    const max = Math.max(...p);
    const x = (i) => (((i + 0.5) / n) * PULSE_W).toFixed(1);
    const y = (v) => (PULSE_H - 3 - (max ? (v / max) * (PULSE_H - 12) : 0)).toFixed(1);
    const pt = (i) => `${x(i)},${y(p[i])}`;
    const runs = [];
    for (let i = 0; i < n - 1; i++) {
      const off = p[i] > 0 || p[i + 1] > 0;
      const last = runs[runs.length - 1];
      if (last && last.off === off) last.to = i + 1;
      else runs.push({ off, from: i, to: i + 1 });
    }
    const path = (r) => `M${Array.from({ length: r.to - r.from + 1 }, (_, k) => pt(r.from + k)).join(" L")}`;
    const areas = runs.filter((r) => r.off).map((r) => `<path class="area" d="${path(r)} L${x(r.to)},${PULSE_H} L${x(r.from)},${PULSE_H} Z"/>`).join("");
    const lines = runs.map((r) => `<path class="line ${r.off ? "off" : "ok"}" d="${path(r)}" vector-effect="non-scaling-stroke"/>`).join("");
    const end = Math.floor(Date.now() / 300000) * 300000; // auf 5 Minuten: so ändert sich die Kachel (und die Animation läuft ungestört) nicht jede Minute
    const fmt = new Intl.DateTimeFormat(pickLang(this._hass), { hour: "2-digit", minute: "2-digit" });
    const ticks = [0, 1, 2, 3].map((k) => `<span style="left:${k * 25}%">${escape(fmt.format(new Date(end - 86400000 + k * 21600000)))}</span>`).join("");
    // Messpunkt wie im Panel (die "Sternschnuppe" des Pulses): alle 10 Sekunden fährt ein Punkt in der Farbe der Linie in 3,4 Sekunden von links nach rechts;
    // reine CSS-Animation, die Punkte der Kurve stehen als Keyframes in Prozent (die Kurve ist gestreckt)
    let dot = "";
    if (n > 1) {
      const RUN = 3.4;
      const CYCLE = 10;
      const frames = p.map((v, i) => `${((((i + 0.5) / n) * RUN) / CYCLE * 100).toFixed(2)}%{left:${(((i + 0.5) / n) * 100).toFixed(2)}%;top:${((Number(y(v)) / PULSE_H) * 100).toFixed(2)}%;color:var(${v > 0 ? "--dp-error" : "--dp-success"})}`);
      const name = `pd${[...frames.join("")].reduce((h, c) => (Math.imul(h, 31) + c.charCodeAt(0)) >>> 0, 7).toString(36)}`;
      const last = (((n - 0.5) / n) * RUN) / CYCLE * 100;
      dot = `<style>@keyframes ${name}{0%{opacity:0;${frames[0].slice(frames[0].indexOf("{") + 1, -1)}}0.4%{opacity:1}${frames.join("")}${(last + 0.8).toFixed(2)}%{opacity:1}${(last + 1.6).toFixed(2)}%,100%{opacity:0;left:${(((n - 0.5) / n) * 100).toFixed(2)}%;top:${((Number(y(p[n - 1])) / PULSE_H) * 100).toFixed(2)}%}}</style><i class="pdot" style="animation-name:${name}" aria-hidden="true"></i>`;
    }
    return `<div class="pchart${max ? "" : " quiet"}"><svg viewBox="0 0 ${PULSE_W} ${PULSE_H}" preserveAspectRatio="none" aria-hidden="true">
        <line class="base" x1="0" x2="${PULSE_W}" y1="${PULSE_H - 0.5}" y2="${PULSE_H - 0.5}" vector-effect="non-scaling-stroke"/>${areas}${lines}</svg>${dot}</div>
      <div class="pticks">${ticks}<span class="now-label">${escape(this._t("now"))}</span></div>`;
  }

  _pulseHtml(a) {
    const p = Array.isArray(a.pulse) ? a.pulse.map((v) => Number(v) || 0) : [];
    if (!p.length) return "";
    const note = a.outages
      ? `<div class="pnote">${escape(this._t("pulseSummary", a.outages, a.affected))}</div>`
      : `<div class="pnote ok">${escape(this._t("pulseNone"))}</div>`;
    return `<div class="kt pul${this._tapAttrs()}"><div class="k">${mdi("pulse", 16)}${escape(this._t("pulseTitle"))}${this._chev()}</div>${this._pulseChart(p)}${note}</div>`;
  }

  // --- Pausieren (seit 2.217.0): Fenster wie im Panel (Bis wieder online / Bis Datum); gesetzt wird über den Dienst device_panel.pause_monitoring,
  // den Home Assistant nur Administratoren erlaubt. Eine Abweisung oder ein Fehler erscheint im Fenster, in der Sprache von Home Assistant.
  _openPause(id, name) {
    if (!this._canOpen()) return;
    this._pz = { id, name, mode: "online", sel: null, until: 0, err: "", busy: false };
    this._renderPause();
    if (typeof this._dlg.showModal === "function") this._dlg.showModal();
    else this._dlg.setAttribute("open", "");
  }

  _preset(key) {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    if (key === "month") d.setMonth(d.getMonth() + 1);
    else if (key === "quarter") d.setMonth(d.getMonth() + 3);
    else {
      d.setMonth(3, 1);
      if (d.getTime() <= Date.now()) d.setFullYear(d.getFullYear() + 1);
    }
    return Math.floor(d.getTime() / 1000);
  }

  _day(sec) {
    if (!(sec > 0)) return "";
    const d = new Date(sec * 1000);
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  _fmtDay(sec) {
    try {
      return new Intl.DateTimeFormat(pickLang(this._hass), { day: "numeric", month: "short", year: "numeric" }).format(new Date(sec * 1000));
    } catch {
      return this._day(sec);
    }
  }

  // field: Datumsfeld, in dem gerade getippt wird; es zieht in den neuen Aufbau um
  _renderPause(field = null) {
    const z = this._pz;
    if (!z) return;
    const t = (k, ...a) => this._t(k, ...a);
    const bad = z.mode === "date" && z.until > 0 && z.until * 1000 <= Date.now();
    const none = z.mode === "date" && !(z.until > 0);
    const tabs = (key, items, cur) => items.map(([k, label]) => `<button type="button" role="tab" class="sub-tab${cur === k ? " on" : ""}" data-${key}="${k}" aria-selected="${cur === k}">${escape(t(label))}</button>`).join("");
    let body;
    if (z.mode === "online") {
      body = `<small class="dpz-note">${escape(t("dpzOnlineNote"))}</small><div class="pu-res">${escape(t("dpzResultOnline"))}</div>`;
    } else {
      body = `<div class="sub-tabs pu-quick" role="tablist">${tabs("q", [["month", "dpzMonth"], ["quarter", "dpzQuarter"], ["spring", "dpzSpring"]], z.sel)}</div>
        <label class="pu-field${bad ? " bad" : ""}"><span>${escape(t("dpzCustom"))}</span><input type="date" data-field value="${escape(this._day(z.until))}" aria-label="${escape(t("dpzCustom"))}"></label>
        <div class="pu-res${bad || none ? " bad" : ""}">${escape(bad ? t("pauseUntilPast") : none ? t("dpzPickDate") : t("dpzResultDate", this._fmtDay(z.until)))}</div>`;
    }
    const html = `<div class="dd-card pu-card" role="dialog" aria-labelledby="cpz-t"><b id="cpz-t">${escape(t("dpzTitle"))}</b><small>${escape(z.name)}. ${escape(t("dpzNote"))}</small>
      <div class="sub-tabs" role="tablist">${tabs("mode", [["online", "dpzModeOnline"], ["date", "dpzModeDate"]], z.mode)}</div>
      ${body}
      ${z.err ? `<div class="pu-err" role="alert">${escape(z.err)}</div>` : ""}
      <div class="dd-btns"><button type="button" class="dlg-btn" data-act="cancel">${escape(t("puCancel"))}</button><button type="button" class="dlg-btn primary" data-act="apply"${bad || none || z.busy ? " disabled" : ""}>${mdi("pause", 18)}${escape(t("dpzApply"))}</button></div></div>`;
    if (field) {
      const next = document.createElement("template");
      next.innerHTML = html;
      for (const sel of [".pu-quick", ".pu-res", ".pu-err", ".dd-btns"]) {
        const old = this._dlg.querySelector(sel);
        const neu = next.content.querySelector(sel);
        if (old && neu) old.replaceWith(neu);
        else old?.remove();
      }
      field.closest(".pu-field").classList.toggle("bad", bad);
    } else this._dlg.innerHTML = html;
    this._seg();
  }

  // Gleitende Kapsel der Reiterleisten wie im Panel (.seg-pill): Lage und Grösse des gewählten Knopfs
  _seg() {
    for (const bar of this._dlg.querySelectorAll(".sub-tabs")) {
      const on = bar.querySelector(".sub-tab.on");
      if (!on || !bar.offsetWidth) continue;
      const pill = document.createElement("i");
      pill.className = "seg-pill";
      pill.setAttribute("aria-hidden", "true");
      pill.style.cssText = `width:${on.offsetWidth}px;height:${on.offsetHeight}px;transform:translate(${on.offsetLeft}px,${on.offsetTop}px)`;
      bar.prepend(pill);
    }
  }

  _closePause() {
    this._pz = null;
    if (typeof this._dlg.close === "function") this._dlg.close();
    else this._dlg.removeAttribute("open");
  }

  _onDialogClick(ev) {
    const z = this._pz;
    if (!z) return;
    const mode = ev.target.closest("[data-mode]");
    if (mode) {
      z.mode = mode.dataset.mode;
      z.err = "";
      this._renderPause();
      return;
    }
    const q = ev.target.closest("[data-q]");
    if (q) {
      z.sel = z.sel === q.dataset.q ? null : q.dataset.q;
      z.until = z.sel ? this._preset(z.sel) : 0;
      this._renderPause();
      return;
    }
    const btn = ev.target.closest("[data-act]");
    if (!btn || btn.disabled) return;
    if (btn.dataset.act === "cancel") this._closePause();
    else if (btn.dataset.act === "apply") this._applyPause();
  }

  async _applyPause() {
    const z = this._pz;
    if (!z || z.busy) return;
    const data = z.mode === "online" ? { device_id: z.id, mode: "online" } : { device_id: z.id, mode: "date", until: z.until };
    z.busy = true;
    z.err = "";
    this._renderPause();
    try {
      await this._hass.callService("device_panel", "pause_monitoring", data);
      // Inzwischen kann das Fenster für ein anderes Gerät offen sein
      if (this._pz === z) this._closePause();
    } catch (err) {
      // Die Meldung kommt von Home Assistant, in der Sprache des Benutzers (Abweisung, unbekanntes Gerät, Datum in der Vergangenheit): nicht selbst übersetzen
      if (this._pz === z) {
        z.busy = false;
        z.err = String(err?.message || err?.error?.message || err || "");
        this._renderPause();
      }
    }
  }

  // Texte und Stile holen, dann zeichnen; ohne Verbindung etwas später noch einmal
  async _prepare() {
    if (this._preparing) return;
    this._preparing = true;
    try {
      await assets();
      if (sheets) this.shadowRoot.adoptedStyleSheets = sheets;
      else this.shadowRoot.prepend(Object.assign(document.createElement("style"), { textContent: css }));
      this._styled = true;
      this._draw();
    } catch {
      if (loading) tries += 1;
      loading = null;
      setTimeout(() => this.isConnected && this._draw(), RETRY_MS);
    } finally {
      this._preparing = false;
    }
  }

  _draw() {
    const hass = this._hass;
    if (!hass) return;
    if (!this._styled) {
      this._prepare();
      return;
    }
    const id = this._config.entity || findEntity(hass);
    const st = id ? hass.states[id] : null;
    const a = st && st.state !== "unavailable" && st.state !== "unknown" && Number.isFinite(Number(st.state)) ? { ...st.attributes, share: Number(st.state) } : null;
    // Alle Zahlen als Zahlen: nichts aus den Attributen gelangt ungeprüft ins HTML
    if (a) for (const key of ["total", "online", "stable", "flaky", "offline", "no_data", "no_status", "paused", "warnings", "outages", "affected"]) a[key] = Math.max(0, Math.trunc(Number(a[key])) || 0);
    if (a) a.avg24 = a.avg24 == null || !Number.isFinite(Number(a.avg24)) ? null : Number(a.avg24);
    this._live = Boolean(a && a.offline > 0);
    let body;
    if (!a) {
      body = `<div class="msg">${escape(this._t("cardMissing"))}</div>`;
    } else {
      const html = { ring: (x) => this._ringHtml(x), offline: (x) => this._offlineHtml(x), pulse: (x) => this._pulseHtml(x) };
      body = `<div class="cgrid">${this.constructor.parts.map((part) => html[part](a)).join("")}</div>`;
    }
    this._setBody(body);
  }

  // Nur geänderte Kacheln ersetzen: eine unveränderte Kachel behält ihre laufende Animation (Messpunkt des Pulses), auch wenn die Karte neu gezeichnet wird
  _setBody(html) {
    const tpl = document.createElement("template");
    tpl.innerHTML = html;
    const next = tpl.content.firstElementChild;
    const cur = this._body.firstElementChild;
    if (!next || !cur || next.className !== cur.className || next.children.length !== cur.children.length || !next.classList.contains("cgrid")) {
      this._body.innerHTML = html;
      this._tiles = [...(this._body.firstElementChild?.children || [])].map((t) => t.outerHTML);
      return;
    }
    const was = this._tiles || [];
    [...next.children].forEach((tile, i) => {
      if (was[i] !== tile.outerHTML) cur.children[i].replaceWith(tile);
    });
    this._tiles = [...next.children].map((t) => t.outerHTML);
  }
}

class DevicePanelAvailabilityCard extends DevicePanelBaseCard {
  static parts = ["ring"];
  static nameKey = "cardAvailName";
  static descKey = "cardAvailDesc";
}
class DevicePanelOfflineCard extends DevicePanelBaseCard {
  static parts = ["offline"];
  static nameKey = "cardOfflineName";
  static descKey = "cardOfflineDesc";
}
class DevicePanelOverviewCard extends DevicePanelBaseCard {}

const CARDS = [
  ["device-panel-availability-card", DevicePanelAvailabilityCard],
  ["device-panel-offline-card", DevicePanelOfflineCard],
  ["device-panel-card", DevicePanelOverviewCard],
];
window.customCards = window.customCards || [];
for (const [type, cls] of CARDS) {
  // Die Abfragen verhindern den Fehler, wenn die Datei zweimal geladen wird (zum Beispiel zusätzlich als Ressource)
  if (!customElements.get(type)) customElements.define(type, cls);
  if (!window.customCards.some((c) => c.type === type)) {
    window.customCards.push({
      type,
      get name() {
        return META[docLang()][cls.nameKey];
      },
      get description() {
        return META[docLang()][cls.descKey];
      },
      preview: true,
      documentationURL: DOCS,
    });
  }
}
