/**
 * Uhr des Panels (seit 2.268.0): Zeitformat und Zeitzone aus dem Benutzerprofil von Home Assistant.
 *
 * Home Assistant kennt im Profil "Zeitformat" (Sprache, System, 12 oder 24 Stunden) und "Zeitzone" (die des Browsers oder die des Servers). Statt jede
 * Rechnung mit Tagen und Stunden umzubauen, gibt dieses Modul eine Klasse "Date" ab, die sich wie die des Browsers verhält, aber in der gewählten Zone
 * rechnet und anzeigt. Module holen sie sich unter demselben Namen: const { Date } = await import("./clock.js…"). Ohne abweichende Einstellung (Standard)
 * läuft überall die ursprüngliche Klasse des Browsers durch.
 */

const Native = globalThis.Date;
let zone = null; // Zeitzone, wenn sie von der des Browsers abweicht
let cycle = null; // "h12" oder "h23", wenn das Profil es festlegt
let partsFmt = null;
const offsets = new Map(); // Viertelstunde -> Abstand zu UTC in Millisekunden

/** Übernimmt die Einstellung aus hass; true, wenn sich etwas geändert hat (dann muss alles neu gezeichnet werden). */
export function setClock(hass) {
  const locale = hass?.locale || {};
  let nextZone = null;
  if (locale.time_zone === "server" && hass?.config?.time_zone) {
    try {
      const wanted = new Intl.DateTimeFormat("en", { timeZone: hass.config.time_zone }).resolvedOptions().timeZone;
      if (wanted !== new Intl.DateTimeFormat("en").resolvedOptions().timeZone) nextZone = wanted;
    } catch {
      // Zone, die der Browser nicht kennt: bei seiner eigenen bleiben
    }
  }
  const format = locale.time_format;
  let nextCycle = null;
  if (format === "12") nextCycle = "h12";
  else if (format === "24") nextCycle = "h23";
  else if (format === "system") nextCycle = new Intl.DateTimeFormat(undefined, { hour: "numeric" }).resolvedOptions().hour12 ? "h12" : "h23";
  if (nextZone === zone && nextCycle === cycle) return false;
  if (nextZone !== zone) {
    offsets.clear();
    partsFmt = nextZone ? new Intl.DateTimeFormat("en-US", { timeZone: nextZone, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", second: "numeric" }) : null;
  }
  zone = nextZone;
  cycle = nextCycle;
  return true;
}

/** Kennung der Einstellung, für Zwischenspeicher fertiger Formatierer. */
export const clockKey = () => `${zone || ""}|${cycle || ""}`;

/** Angaben für Intl und toLocale…String ergänzen; eine ausdrücklich gesetzte Zone oder Zählweise bleibt. */
export function clockOpts(opts = {}) {
  const out = { ...opts };
  if (zone && !out.timeZone) out.timeZone = zone;
  if (cycle && (out.hour || out.timeStyle) && out.hourCycle === undefined && out.hour12 === undefined) out.hourCycle = cycle;
  return out;
}

function offset(ms) {
  if (!Number.isFinite(ms)) return 0;
  const slot = Math.floor(ms / 900000);
  let value = offsets.get(slot);
  if (value === undefined) {
    const p = {};
    const at = slot * 900000;
    for (const { type, value: v } of partsFmt.formatToParts(at)) p[type] = Number(v);
    value = Native.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - at;
    if (offsets.size > 4000) offsets.clear();
    offsets.set(slot, value);
  }
  return value;
}

// Wanduhr der Zone (als wäre sie UTC) in einen Zeitpunkt; wie im Browser gilt in der doppelten Stunde die erste, in der fehlenden die Zeit nach dem Sprung
function fromWall(wall) {
  if (!Number.isFinite(wall)) return NaN;
  const before = offset(wall - 86400000);
  if (offset(wall - before) === before) return wall - before;
  const after = offset(wall + 86400000);
  return offset(wall - after) === after ? wall - after : wall - before;
}

const LOCAL_TEXT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/;
const parse = (text) => {
  // "2026-10-25T14:00" ohne Zone meint die Ortszeit
  if (zone && LOCAL_TEXT.test(text)) return fromWall(Native.parse(`${text}Z`));
  return Native.parse(text);
};

class ZonedDate extends Native {
  constructor(...args) {
    if (!zone || !args.length) super(...args);
    else if (args.length === 1) super(typeof args[0] === "string" ? parse(args[0]) : args[0]);
    else {
      const wall = new Native(Native.UTC(...args));
      // Zweistellige Jahre deutet auch die ursprüngliche Klasse um; gebraucht wird es nirgends
      super(fromWall(wall.getTime()));
    }
  }

  static parse(text) {
    return parse(String(text));
  }

  getTimezoneOffset() {
    return zone ? -offset(this.getTime()) / 60000 : super.getTimezoneOffset();
  }

  toLocaleString(locale, opts) {
    return super.toLocaleString(locale, clockOpts(opts || { dateStyle: "medium", timeStyle: "medium" }));
  }

  toLocaleDateString(locale, opts) {
    return super.toLocaleDateString(locale, clockOpts(opts));
  }

  toLocaleTimeString(locale, opts) {
    return super.toLocaleTimeString(locale, clockOpts(opts || { hour: "numeric", minute: "2-digit", second: "2-digit" }));
  }

  toDateString() {
    return zone ? new Native(this.getTime() + offset(this.getTime())).toISOString().slice(0, 10) : super.toDateString();
  }

  toTimeString() {
    return zone ? new Native(this.getTime() + offset(this.getTime())).toISOString().slice(11, 19) : super.toTimeString();
  }
}
for (const part of ["FullYear", "Month", "Date", "Day", "Hours", "Minutes", "Seconds", "Milliseconds"]) {
  const get = Native.prototype[`get${part}`];
  Object.defineProperty(ZonedDate.prototype, `get${part}`, {
    configurable: true,
    writable: true,
    value() {
      return zone ? new Native(this.getTime() + offset(this.getTime()))[`getUTC${part}`]() : get.call(this);
    },
  });
  const set = Native.prototype[`set${part}`];
  if (!set) continue; // setDay gibt es nicht
  Object.defineProperty(ZonedDate.prototype, `set${part}`, {
    configurable: true,
    writable: true,
    value(...args) {
      if (!zone) return set.apply(this, args);
      const wall = new Native(this.getTime() + offset(this.getTime()));
      wall[`setUTC${part}`](...args);
      return this.setTime(fromWall(wall.getTime()));
    },
  });
}

export { ZonedDate as Date };

/** Monate dazuzählen, höchstens bis zum letzten Tag des Zielmonats (setMonth allein macht aus dem 31. Januar plus einem Monat den 3. März). */
export function addMonths(date, months) {
  const day = date.getDate();
  date.setDate(1);
  date.setMonth(date.getMonth() + months);
  date.setDate(Math.min(day, new ZonedDate(date.getFullYear(), date.getMonth() + 1, 0).getDate()));
  return date;
}
