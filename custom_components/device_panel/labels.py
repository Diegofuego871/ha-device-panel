"""Namen von Bluetooth-Empfängern (seit 2.50.0) und Fehlertexte fremder Dienste (seit 2.268.0) für die Anzeige."""

from __future__ import annotations

import re
from typing import Any

# (?<!\s): nur am Anfang einer Folge von Leerzeichen beginnen, sonst dauerte die Suche bei tausenden hintereinander Sekunden
_MAC_RE = re.compile(r"(?<!\s)\s*\(?\b[0-9A-Fa-f]{2}(?:[:-][0-9A-Fa-f]{2}){5}\b\)?")
# Adresse in einem Fehlertext: der Rechnername bleibt, Pfad und Parameter (dort stehen Token) und ein Benutzerteil fallen weg
_URL_RE = re.compile(r"\b([a-z][a-z0-9+.-]{1,20}://)(?:[^\s/@'\"<>]*@)?([^\s/?#'\"<>)]+)[^\s'\"<>)]*", re.IGNORECASE)
_PATH_RE = re.compile(r"\b(url|path): ?/[^\s'\"<>)]*", re.IGNORECASE)


def safe_error(err: Any) -> str:
    """
    Text eines Fehlers für Protokoll und Panel ohne Geheimnisse: Dienste auf Basis von "requests" nennen darin die ganze Adresse samt Token. Der volle
    Text steht weiterhin im Protokoll von Home Assistant.
    """
    text = str(err) or type(err).__name__
    return _PATH_RE.sub(r"\1: …", _URL_RE.sub(r"\1\2/…", text[:2000]))


def strip_address(text: Any) -> Any:
    """
    Adressen aus einem Namen entfernen ("Küche (AA:BB:CC:00:01:F1)" wird "Küche"); andere Werte bleiben. Home Assistant nennt einen
    Bluetooth-Proxy oft "Name (Adresse)": Die Adresse macht die Zeilen im Panel lang und gehört nicht zur KI. Besteht der Name nur aus
    der Adresse, bleibt er unverändert (lieber eine Adresse als nichts).
    """
    if not isinstance(text, str):
        return text
    return _MAC_RE.sub("", text).strip() or text
