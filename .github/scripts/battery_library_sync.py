"""
Öffentliche Bibliothek der Batterietypen (seit 2.265.0): eigene, geprüfte Kopie der Gerätebibliothek von Battery Notes.

Der Workflow battery-library.yml lädt die Datei jeden Tag aus dem Repository von Battery Notes (andrew-codechimp/HA-Battery-Notes,
library/library.json, MIT-Lizenz, Copyright Andrew Jackson; siehe data/LICENSE-battery-library) und ruft dieses Skript auf. Erst was hier
durchkommt, landet in data/battery_library.json; nur von dort lädt die Integration. So vertrauen die Nutzer nur diesem Repository, und
verschwindet die Quelle, bleibt der letzte Stand.

Prüfung: gültiges JSON, Geräteliste, jeder Eintrag mit bekannten Feldern und kurzen Texten ohne Steuerzeichen. Einzelne ungültige
Einträge fallen weg; sind es zu viele, ist die Datei kaputt und nichts wird übernommen. Bremse: schrumpft die Liste stark gegenüber
dem bisherigen Stand (oder liegt sie unter einer Mindestzahl) oder ändern sich viele Batterietypen auf einmal, wird nichts übernommen und der Lauf schlägt
fehl, damit jemand nachsieht; stimmt die Änderung, übernimmt sie ein Lauf von Hand mit dem Haken "allow_changes".

Eigene Einträge (seit 2.267.0): data/battery_library_own.json, gleicher Aufbau ({"devices": [...]}), von Hand gepflegt. Sie werden mit der
Kopie zusammengeführt: ein eigener Eintrag mit gleichem Hersteller, Modell, Modell-ID, Hardware-Version und Zuordnung ersetzt den der Quelle
(Korrektur), sonst kommt er dazu (Ergänzung). Eigene Einträge müssen alle gültig sein; ein Fehler darin lässt den Lauf fehlschlagen.

Aufruf: battery_library_sync.py QUELLE ZIEL [EIGENE]   (Exit 0: übernommen oder unverändert, Exit 1: abgelehnt)
Nur Standardbibliothek: der Workflow läuft ohne Home Assistant.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

UPSTREAM = "https://raw.githubusercontent.com/andrew-codechimp/HA-Battery-Notes/main/library/library.json"
MAX_BYTES = 5_000_000
# Heute rund 2400 Geräte; deutlich weniger heisst: Quelle kaputt oder geleert
MIN_DEVICES = 500
# Höchstens dieser Anteil darf gegenüber dem bisherigen Stand wegfallen
MAX_DROP = 0.2
# Höchstens dieser Anteil bestehender Einträge darf auf einmal einen anderen Batterietyp bekommen (und nie Anstoss bei weniger als CHANGED_MIN)
MAX_CHANGED = 0.1
CHANGED_MIN = 25
# Höchstens dieser Anteil ungültiger Einträge, sonst gilt die ganze Datei als kaputt
MAX_INVALID = 0.05
FIELDS = ("manufacturer", "model", "model_match_method", "model_id", "hw_version", "battery_type", "battery_quantity")
REQUIRED = ("manufacturer", "model", "battery_type")
MATCH_METHODS = ("startswith", "endswith", "contains")
MAX_TEXT = 200
MAX_TYPE = 40


class Rejected(Exception):
    """Die Datei wird nicht übernommen."""


def _text_ok(value: Any, limit: int) -> bool:
    return isinstance(value, str) and 0 < len(value.strip()) <= limit and value.isprintable()


def clean_device(item: Any) -> dict[str, Any] | None:
    """Ein Eintrag in fester Feldfolge, oder None, wenn er ungültig ist."""
    if not isinstance(item, dict) or any(key not in FIELDS for key in item):
        return None
    if not all(_text_ok(item.get(key), MAX_TYPE if key == "battery_type" else MAX_TEXT) for key in REQUIRED):
        return None
    # Freiwillige Felder dürfen leer sein (Battery Notes nimmt sie so an), nur nicht zu lang oder mit Steuerzeichen
    for key in ("model_id", "hw_version"):
        value = item.get(key)
        if value is not None and not (isinstance(value, str) and len(value) <= MAX_TEXT and value.isprintable()):
            return None
    if item.get("model_match_method") is not None and item["model_match_method"] not in MATCH_METHODS:
        return None
    quantity = item.get("battery_quantity", 1)
    if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 99:
        return None
    return {key: item[key] for key in FIELDS if item.get(key) is not None}


def _key(device: dict[str, Any]) -> tuple[str, ...]:
    """Was einen Eintrag ausmacht (wie die Zuordnung von Battery Notes: Gross- und Kleinschreibung egal)."""
    return tuple(str(device.get(field) or "").casefold() for field in ("manufacturer", "model", "model_id", "hw_version", "model_match_method"))


def own_devices(raw: bytes | None) -> list[dict[str, Any]]:
    """Eigene Einträge; Rejected bei einem ungültigen (die Datei pflegen wir selbst, da soll nichts still wegfallen)."""
    if raw is None:
        return []
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as err:
        raise Rejected(f"eigene Einträge: kein gültiges JSON: {err}") from err
    if not isinstance(data, dict) or not isinstance(data.get("devices"), list):
        raise Rejected("eigene Einträge: keine Geräteliste")
    out = []
    for index, item in enumerate(data["devices"]):
        device = clean_device(item)
        if device is None:
            raise Rejected(f"eigene Einträge: Eintrag {index + 1} ungültig: {item!r}")
        out.append(device)
    keys = [_key(x) for x in out]
    if len(set(keys)) != len(keys):
        raise Rejected("eigene Einträge: doppelt")
    return out


def merge(upstream: list[dict[str, Any]], own: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int, int]:
    """Kopie und eigene Einträge zusammen: (Liste, ersetzt, ergänzt). Ersetzte bleiben an ihrer Stelle, ergänzte kommen sortiert dazu."""
    by_key = {_key(x): x for x in own}
    replaced = 0
    merged = []
    for device in upstream:
        if (mine := by_key.pop(_key(device), None)) is not None:
            merged.append(mine)
            replaced += 1
        else:
            merged.append(device)
    added = sorted(by_key.values(), key=lambda x: (x["manufacturer"].casefold(), x["model"].casefold()))
    return merged + added, replaced, len(added)


def changed_types(previous: dict[str, Any] | None, devices: list[dict[str, Any]]) -> int:
    """Bestehende Einträge, deren Batterietyp oder Anzahl nun anders lautet: viele auf einmal sind eher eine Manipulation als Pflege."""
    if not isinstance(previous, dict) or os.environ.get("ALLOW_CHANGES") == "1":
        return 0
    old = {_key(x): (x.get("battery_type"), x.get("battery_quantity", 1)) for x in previous.get("devices", []) if isinstance(x, dict)}
    return sum(1 for x in devices if (was := old.get(_key(x))) is not None and was != (x.get("battery_type"), x.get("battery_quantity", 1)))


def build(raw: bytes, previous: dict[str, Any] | None, own_raw: bytes | None = None) -> dict[str, Any]:
    """Die geprüfte Fassung aus der geladenen Datei (und den eigenen Einträgen); Rejected, wenn sie nicht übernommen werden darf."""
    if len(raw) > MAX_BYTES:
        raise Rejected(f"zu gross: {len(raw)} Byte")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as err:
        raise Rejected(f"kein gültiges JSON: {err}") from err
    if not isinstance(data, dict) or not isinstance(data.get("devices"), list):
        raise Rejected("keine Geräteliste")
    items = data["devices"]
    devices = [device for item in items if (device := clean_device(item)) is not None]
    invalid = len(items) - len(devices)
    if items and invalid / len(items) > MAX_INVALID:
        raise Rejected(f"zu viele ungültige Einträge: {invalid} von {len(items)}")
    if len(devices) < MIN_DEVICES:
        raise Rejected(f"zu wenige Geräte: {len(devices)} (mindestens {MIN_DEVICES})")
    before = len(previous.get("devices", [])) if isinstance(previous, dict) else 0
    if before and len(devices) < before * (1 - MAX_DROP):
        raise Rejected(f"Liste stark geschrumpft: {before} → {len(devices)}")
    ignored = sorted({x for x in data.get("ignored_domains") or [] if _text_ok(x, 100)})
    devices, replaced, added = merge(devices, own_devices(own_raw))
    changed = changed_types(previous, devices)
    if before and changed > max(CHANGED_MIN, before * MAX_CHANGED):
        raise Rejected(f"zu viele geänderte Batterietypen auf einmal: {changed} von {before} (bitte ansehen; mit ALLOW_CHANGES=1 trotzdem übernehmen)")
    return {
        "source": UPSTREAM,
        "license": "MIT, Copyright (c) Andrew Jackson, see LICENSE-battery-library",
        "own": {"file": "battery_library_own.json", "replaced": replaced, "added": added},
        "ignored_domains": ignored,
        "devices": devices,
    }


def dump(library: dict[str, Any]) -> str:
    """Ein Gerät pro Zeile: kurze, lesbare Unterschiede im Git-Verlauf."""
    head = {key: value for key, value in library.items() if key != "devices"}
    lines = [json.dumps(device, ensure_ascii=False) for device in library["devices"]]
    body = ",\n    ".join(lines)
    text = json.dumps(head, ensure_ascii=False, indent=2)
    return text[:-2] + ',\n  "devices": [\n    ' + body + "\n  ]\n}\n"


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4):
        print("Aufruf: battery_library_sync.py QUELLE ZIEL [EIGENE]", file=sys.stderr)
        return 2
    source, target = Path(argv[1]), Path(argv[2])
    own = Path(argv[3]) if len(argv) == 4 else None
    previous = None
    if target.exists():
        try:
            previous = json.loads(target.read_text(encoding="utf-8"))
        except ValueError:
            previous = None
    try:
        library = build(source.read_bytes(), previous, own.read_bytes() if own is not None and own.exists() else None)
    except Rejected as err:
        print(f"Nicht übernommen: {err}", file=sys.stderr)
        return 1
    text = dump(library)
    if target.exists() and target.read_text(encoding="utf-8") == text:
        print(f"Unverändert: {len(library['devices'])} Geräte (eigene: {library['own']['replaced']} ersetzt, {library['own']['added']} ergänzt)")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"Übernommen: {len(library['devices'])} Geräte (eigene: {library['own']['replaced']} ersetzt, {library['own']['added']} ergänzt)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
