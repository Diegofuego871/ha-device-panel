// Einstieg als eigenes Panel (seit 2.259.0, Vorbild: Alarmageddon 2.0.0). Home Assistant (ab 2026.9) legt für das Panel ein iframe an, lädt dieses Modul
// darin (module_url) und erzeugt danach das Element <device-panel>; hass, narrow, route und panel setzt es als Eigenschaften, bei jeder Änderung neu.
// Mit handle_safe_area schreibt Home Assistant die Abstände (Statusleiste, Home-Balken) als --safe-area-inset-* in dieses Dokument; das Panel hält sie
// selbst frei und zeichnet seinen Menüknopf selbst (Home Assistant zeichnet keinen Kopf), das Fenster reicht bis an den unteren Rand.
// Das Element muss definiert sein, bevor dieses Modul fertig ist: sonst setzte Home Assistant hass auf ein noch nicht aufgewertetes Element und
// umginge den Setter der Klasse. Darum das await auf oberster Ebene. Nie statische Imports: sie kämen ohne den Cache-Buster (?v=) und lägen als zweite,
// alte Kopie im Cache der App.
const V = new URL(import.meta.url).search;

// Das Dokument scrollt nie selbst, nur .content im Panel
const style = document.createElement("style");
style.textContent = `
  html, body { height: 100%; margin: 0; overflow: hidden; background: var(--primary-background-color, #fff); }
  device-panel { height: 100%; }
`;
document.head.appendChild(style);
// Merkmal für das Panel: eigener Menüknopf und eigene Abstände (im iframe-Panel macht das Home Assistant)
globalThis.__dpOwnHead = true;
// Beide zugleich anfordern: nacheinander kostete das erste Öffnen einen Weg zum Server mehr
await Promise.all([import(`./frame.js${V}`).then(({ watchTheme }) => watchTheme(window)), import(`./device-panel.js${V}`)]);
