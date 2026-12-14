// Abgleich statt Ersetzen (seit 2.261.2 im Panel, seit 2.261.3 als eigenes Modul für alle Fenster): Statt innerHTML gleicht morphInto den vorhandenen Baum
// mit dem neuen ab und ändert nur, was sich unterscheidet (Text, Attribute, fehlende oder überzählige Knoten). Grund: WebKit (iPhone, iPad) zeichnete nach
// dem Ersetzen eines ganzen, gescrollten Fensters Streifen nicht neu; dunkle Querlinien blieben quer durch Zeilen stehen (Kachel "Zuletzt gemeldet",
// Einstellungen des Geräts, Fortschritt in der App "Updates"). Formularfelder bekommen wie bei innerHTML den Stand aus dem neuen HTML.

// Zuletzt geschriebenes HTML je Element (setHtml im Panel, setInner hier): gleich geblieben heisst nichts tun
export const lastHtml = new WeakMap();
const morphing = new WeakSet();
const TOUCH_QUERY = "(pointer: coarse)";
let tpl = null;

export function isMorphing(el) {
  return morphing.has(el);
}

// Abgleich mit Rückfall: läuft gerade einer für dasselbe Element, danach; bei einem Fehler wie früher alles ersetzen
export function morphInto(el, html) {
  morphing.add(el);
  try {
    morphHtml(el, html);
  } catch (err) {
    el.innerHTML = html;
  } finally {
    morphing.delete(el);
  }
  lastHtml.set(el, html);
  // Wie beim früheren Ersetzen: am Handy behält ein Auswahl-, Zeit- oder Datumsfeld den Fokus nicht (iOS öffnete sonst die Auswahl erneut)
  const active = el.getRootNode?.()?.activeElement;
  if (active && el.contains(active) && window.matchMedia?.(TOUCH_QUERY).matches && (active.tagName === "SELECT" || (active.tagName === "INPUT" && (active.type === "time" || active.type === "date")))) active.blur();
}

// Für die Fenster der Module (App "Updates", Status …): statt el.innerHTML = html. Gleicht immer ab (auch bei gleichem HTML), damit Felder wie bei
// innerHTML auf den Stand des HTML zurückgehen (zum Beispiel eine gelöschte Uhrzeit, die nicht gespeichert wurde).
export function setInner(el, html) {
  if (!el) return false;
  if (morphing.has(el)) {
    queueMicrotask(() => setInner(el, html));
    return true;
  }
  morphInto(el, html);
  return true;
}

function morphHtml(el, html) {
  tpl = tpl || document.createElement("template");
  tpl.innerHTML = html;
  morphChildren(el, tpl.content);
  tpl.innerHTML = "";
}
function sameNode(a, b) {
  return a.nodeType === b.nodeType && a.nodeName === b.nodeName && (a.nodeType !== 1 || a.namespaceURI === b.namespaceURI);
}
// Von Skripten eingefügte Elemente, die nicht im HTML stehen und stehen bleiben müssen: die gleitende Kapsel der Reiter (seg.js) liefe sonst bei jedem
// Neuzeichnen neu an und spränge mitten in der Fahrt zurück
const keep = (n) => n?.nodeType === 1 && n.classList.contains("seg-pill");
const skipKept = (n) => {
  while (keep(n)) n = n.nextSibling;
  return n;
};
function morphChildren(from, to) {
  const want = [...to.childNodes];
  let cur = skipKept(from.firstChild);
  for (const b of want) {
    cur = skipKept(cur);
    if (!cur) {
      from.appendChild(b);
      continue;
    }
    if (!sameNode(cur, b)) {
      from.replaceChild(b, cur);
      cur = b.nextSibling;
      continue;
    }
    if (cur.nodeType === 1) morphElement(cur, b);
    else if (cur.nodeValue !== b.nodeValue) cur.nodeValue = b.nodeValue;
    cur = cur.nextSibling;
  }
  while (cur) {
    const after = cur.nextSibling;
    if (!keep(cur)) from.removeChild(cur);
    cur = after;
  }
}
function morphElement(a, b) {
  // Was ein Teil-Update früher in dieses Element geschrieben hat, ist jetzt ersetzt: beim nächsten setHtml darauf neu schreiben
  lastHtml.delete(a);
  for (const { name } of [...a.attributes]) if (!b.hasAttribute(name)) a.removeAttribute(name);
  for (const { name, value } of [...b.attributes]) if (a.getAttribute(name) !== value) a.setAttribute(name, value);
  const tag = a.nodeName;
  if (tag === "TEXTAREA") {
    if (a.value !== b.value) a.value = b.value;
    return;
  }
  morphChildren(a, b);
  // Wie bei einem frisch gebauten Element: Wert und Auswahl folgen dem HTML (der Nutzer hat sie vielleicht geändert, die Attribute nicht)
  if (tag === "INPUT") {
    if (a.type === "checkbox" || a.type === "radio") a.checked = b.hasAttribute("checked");
    else if (a.type !== "file") {
      const v = b.getAttribute("value") ?? "";
      if (a.value !== v) a.value = v;
    }
  } else if (tag === "OPTION") {
    a.selected = b.hasAttribute("selected");
  } else if (tag === "SELECT" && !a.multiple) {
    const idx = [...a.options].findIndex((o) => o.hasAttribute("selected"));
    a.selectedIndex = idx >= 0 ? idx : a.options.length ? 0 : -1;
  }
}
