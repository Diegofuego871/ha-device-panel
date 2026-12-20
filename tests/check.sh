#!/usr/bin/env bash
# Alle Prüfungen vor dem Commit in einem Aufruf, nebeneinander statt nacheinander (seit 2.253.0):
#   1. statisch: pyflakes, JSON, strings.json = translations/en.json, Syntax der Panel-Module, kein scharfes S
#   2. Python-Tests auf allen Kernen (pytest-xdist)
#   3. Panel-Suiten (tests/panel/run.mjs)
# Aufruf:   tests/check.sh                 alles
#           tests/check.sh status silent   Panel nur mit den Suiten, deren Name so beginnt (statisch und Python immer ganz)
#           PANEL=0 tests/check.sh         ohne Panel-Suiten (nur Backend geändert)
# Umgebung: PYTHON (Standard python3), CHROMIUM_PATH (eigenes Chromium), PANEL_JOBS.
# Ausgaben: tests/panel/output/check/*.log; am Ende je Teil eine Zeile, Exit-Code 1 bei einem Fehler.
set -u
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
OUT=tests/panel/output/check
mkdir -p "$OUT"

static() {
  local bad=0
  "$PY" -m pyflakes custom_components/device_panel/*.py || bad=1
  for f in custom_components/device_panel/*.json custom_components/device_panel/translations/*.json hacs.json; do
    "$PY" -c 'import json,sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$f" || { echo "JSON ungültig: $f"; bad=1; }
  done
  cmp -s custom_components/device_panel/strings.json custom_components/device_panel/translations/en.json || { echo "strings.json weicht von translations/en.json ab"; bad=1; }
  # node --check allein findet in den Modulen keine Syntaxfehler (siehe LEARNINGS): als Modul von der Standardeingabe prüfen
  for f in custom_components/device_panel/panel/*.js; do
    node --input-type=module --check < "$f" || { echo "Syntax: $f"; bad=1; }
  done
  # Schweizer Rechtschreibung: kein scharfes S in Textdateien (CLAUDE.md nennt das Zeichen in der Regel selbst, der Nachbau braucht es in einem Suchmuster, ein Test prüft damit eine Datei;
  # die Kopie der öffentlichen Bibliothek und ihre Lizenz sind fremde Texte, die unverändert bleiben)
  local hits
  hits=$(git grep -lI "$(printf '\xc3\x9f')" -- . ':!CLAUDE.md' ':!tests/panel/sim/ha-sim.html' ':!tests/check.sh' ':!tests/test_dashboard_card.py' ':!data/battery_library.json' ':!data/LICENSE-battery-library' || true)
  [ -z "$hits" ] || { echo "Scharfes S in: $hits"; bad=1; }
  return $bad
}

static > "$OUT/static.log" 2>&1 &
p_static=$!
"$PY" -m pytest -q -n auto -p no:cacheprovider > "$OUT/python.log" 2>&1 &
p_python=$!
p_panel=""
if [ "${PANEL:-1}" != "0" ]; then
  (cd tests/panel && node run.mjs "$@") > "$OUT/panel.log" 2>&1 &
  p_panel=$!
fi

fail=0
wait $p_static && echo "✓ statisch" || { echo "✗ statisch"; cat "$OUT/static.log"; fail=1; }
wait $p_python && echo "✓ Python: $(tail -n 1 "$OUT/python.log")" || { echo "✗ Python"; tail -n 40 "$OUT/python.log"; fail=1; }
if [ -n "$p_panel" ]; then
  wait $p_panel && echo "✓ Panel: $(tail -n 1 "$OUT/panel.log")" || { echo "✗ Panel"; grep -E '^(FAIL|✗)' "$OUT/panel.log" | head -n 40; tail -n 2 "$OUT/panel.log"; fail=1; }
fi
exit $fail
