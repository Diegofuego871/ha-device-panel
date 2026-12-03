// Startet den HA-Nachbau und alle Suiten (oder die als Argument genannten).
// Die Suiten laufen parallel (PANEL_JOBS, Standard: Kerne minus eins, höchstens 4): der Server ist reiner Dateiserver,
// jeder Browser hält seinen eigenen Zustand. PANEL_JOBS=1 startet sie nacheinander wie früher.
// Unter Last schlagen Suiten mit Zeitabhängigkeit (Animationen, Wartezeiten) sporadisch fehl: eine fehlgeschlagene Suite
// wird nach dem Parallellauf einzeln, ohne Last, ein zweites Mal gestartet. Besteht sie, zählt sie als bestanden und wird
// als "instabil" ausgewiesen (PANEL_RETRY=0 schaltet das ab); besteht sie nicht, gilt der Fehler. Exit-Code 1 bei Fehlern.
import { spawn } from "node:child_process";
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { cpus } from "node:os";
import { fileURLToPath } from "node:url";
import { startServer } from "./server.mjs";

const dir = fileURLToPath(new URL("./suites/", import.meta.url));
// Aufruf: node run.mjs [Anfang eines Suitennamens ...] [--shard=I/N]
// --shard=I/N (seit 2.253.0, für GitHub): nur der I-te von N Teilen. Die Suiten werden nach Dauer absteigend reihum verteilt, so
// dauern die Teile etwa gleich lang; mehrere Runner laufen dann nebeneinander statt einer 15 Minuten lang.
const args = process.argv.slice(2);
const shardArg = args.find((a) => a.startsWith("--shard="));
const [shardIndex, shardCount] = shardArg ? shardArg.slice(8).split("/").map(Number) : [1, 1];
if (!(shardCount >= 1 && shardIndex >= 1 && shardIndex <= shardCount)) throw new Error(`Ungültig: ${shardArg} (erwartet --shard=I/N)`);
const wanted = args.filter((a) => !a.startsWith("--"));
// Gemessene Dauer je Suite in Sekunden (durations.json, bei einem vollen Lauf mit PANEL_DURATIONS=1 neu geschrieben). Die längsten Suiten
// starten zuerst: am Ende des Laufs bleiben nur kurze übrig, kein Arbeiter wartet minutenlang allein auf eine lange. Unbekannte Suiten
// (neu) werden nach Dateigrösse geschätzt.
const durationsFile = fileURLToPath(new URL("./durations.json", import.meta.url));
const durations = existsSync(durationsFile) ? JSON.parse(readFileSync(durationsFile, "utf8")) : {};
const guess = (f) => durations[f] ?? statSync(dir + f).size / 600;
const suites = readdirSync(dir)
  .filter((f) => f.endsWith("-e2e.mjs"))
  .sort((a, b) => guess(b) - guess(a) || a.localeCompare(b))
  .filter((_f, i) => i % shardCount === shardIndex - 1)
  .filter((f) => !wanted.length || wanted.some((w) => f.startsWith(w)));
// Die Suiten warten vor allem (Animationen, Abfragen), darum so viele Arbeiter wie Kerne (seit 2.253.0, vorher Kerne minus eins, höchstens 4)
const jobs = Math.max(1, Number(process.env.PANEL_JOBS) || cpus().length);
const retryOn = process.env.PANEL_RETRY !== "0" && jobs > 1;
const server = await startServer(8950);

const run = (suite) =>
  new Promise((ok) => {
    const began = Date.now();
    const child = spawn(process.execPath, [dir + suite], { stdio: ["ignore", "pipe", "pipe"] });
    let text = "";
    child.stdout.on("data", (d) => (text += d));
    child.stderr.on("data", (d) => (text += d));
    child.on("close", (code) => ok({ code, text, seconds: Math.round((Date.now() - began) / 1000) }));
  });
const verdict = (out) => {
  const pass = (out.text.match(/^PASS/gm) || []).length;
  const fail = (out.text.match(/^FAIL/gm) || []).length;
  return { pass, fail, bad: fail > 0 || out.code !== 0 || pass === 0 };
};
const detail = (out) => out.text.split("\n").filter((l) => !l.startsWith("PASS")).join("\n");

let failed = 0;
const took = {};
const startedAt = Date.now();
const retry = [];
const unstable = [];
let next = 0;
async function worker() {
  while (next < suites.length) {
    const suite = suites[next++];
    const out = await run(suite);
    const { pass, fail, bad } = verdict(out);
    took[suite] = out.seconds;
    if (bad && retryOn) {
      retry.push(suite);
      console.log(`? ${suite}: ${pass} bestanden, ${fail} fehlgeschlagen, wird einzeln wiederholt`);
      continue;
    }
    if (bad) failed += 1;
    console.log(`${bad ? "✗" : "✓"} ${suite}: ${pass} bestanden, ${fail} fehlgeschlagen${out.code ? `, Exit ${out.code}` : ""} (${out.seconds} s)`);
    if (bad) console.log(detail(out));
  }
}
await Promise.all(Array.from({ length: Math.min(jobs, suites.length) }, worker));
for (const suite of retry.sort()) {
  const out = await run(suite);
  const { pass, fail, bad } = verdict(out);
  if (bad) failed += 1;
  else unstable.push(suite);
  console.log(`${bad ? "✗" : "✓"} ${suite}: ${pass} bestanden, ${fail} fehlgeschlagen${out.code ? `, Exit ${out.code}` : ""}${bad ? "" : " (instabil: erst im zweiten Versuch bestanden)"}`);
  if (bad) console.log(detail(out));
}
server.close();
// Dauern festhalten (nur auf Wunsch und nur nach einem vollen Lauf: ein Teillauf oder ein Lauf unter fremder Last verfälschte die Reihenfolge)
if (process.env.PANEL_DURATIONS === "1" && !wanted.length && shardCount === 1) {
  writeFileSync(durationsFile, JSON.stringify(Object.fromEntries(Object.entries(took).sort(([a], [b]) => a.localeCompare(b))), null, 1) + "\n");
}
console.log(`Dauer: ${Math.round((Date.now() - startedAt) / 1000)} s mit ${jobs} Arbeitern${shardCount > 1 ? `, Teil ${shardIndex} von ${shardCount}` : ""}`);
if (unstable.length) console.log(`Instabil unter Last (im Einzellauf bestanden): ${unstable.join(", ")}`);
console.log(failed ? `${failed} Suite(n) fehlgeschlagen` : `Alle ${suites.length} Suiten bestanden`);
process.exit(failed ? 1 : 0);
