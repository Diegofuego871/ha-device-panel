/**
 * Messpunkt des Ausfall-Pulses (seit 2.148.0, eigenes Modul seit 2.268.0): alle 10 Sekunden fährt ein Punkt in 3,4 Sekunden auf der Kurve von links nach
 * rechts, in der Farbe der Linie. Reine CSS-Animation; die Punkte der Kurve stehen als Keyframes in Prozent (die Kurve ist gestreckt).
 *
 * Bewegt wird über transform mit Container-Einheiten (cqw, cqh) statt über left und top: das übernimmt der Compositor, sonst rechnet der Browser auf einem
 * Wandtablet dauernd das Layout neu. Die Farbe hat eine eigene Animation und nur dann, wenn die Kurve überhaupt Ausfälle zeigt.
 */
const RUN = 3.4;
const CYCLE = 10;

/** points: Zahl je Abschnitt; top: Höhe eines Werts von oben in Prozent */
export function pulseDot(points, top) {
  const n = points.length;
  if (n < 2) return "";
  const at = (i) => ((((i + 0.5) / n) * RUN) / CYCLE) * 100;
  const move = (i) => `transform:translate(${(((i + 0.5) / n) * 100).toFixed(2)}cqw,${top(points[i]).toFixed(2)}cqh)`;
  const color = (v) => `color:var(${v > 0 ? "--dp-error" : "--dp-success"})`;
  const end = at(n - 1);
  const path = `0%{opacity:0;${move(0)}}0.4%{opacity:1}${points.map((_v, i) => `${at(i).toFixed(2)}%{${move(i)}}`).join("")}${(end + 0.8).toFixed(2)}%{opacity:1;${move(n - 1)}}${(end + 1.6).toFixed(2)}%,100%{opacity:0;${move(n - 1)}}`;
  const mixed = points.some((v) => v > 0);
  const colors = mixed ? points.map((v, i) => `${at(i).toFixed(2)}%{${color(v)}}`).join("") : "";
  const name = `pd${[...(path + colors)].reduce((h, c) => (Math.imul(h, 31) + c.charCodeAt(0)) >>> 0, 7).toString(36)}`;
  return `<style>@keyframes ${name}{${path}}${mixed ? `@keyframes ${name}c{${colors}}` : ""}</style><span class="pdots" aria-hidden="true"><i class="pdot" style="animation-name:${name}${mixed ? `,${name}c` : `;${color(0)}`}"></i></span>`;
}
