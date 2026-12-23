"""
Panel-Dateien komprimiert ausliefern (seit 2.268.0): 2,4 MB werden zu rund 650 KB, spürbar beim ersten Öffnen nach einem Update über Mobilfunk.

Home Assistant (aiohttp) schickt eine Datei nur dann komprimiert, wenn "<Datei>.gz" daneben liegt. Diese Fassungen gehören nicht in das Verzeichnis der
Integration: Nach einem Update läge eine alte neben der neuen Datei. Darum bekommt jeder Stand der Dateien einen eigenen Ordner unter ".cache", benannt nach
ihrem Inhalt; er enthält Original und komprimierte Fassung. Geht etwas schief (kein Platz, kein Schreibrecht), liefert Home Assistant wie bisher die Originale.
"""

from __future__ import annotations

import gzip
import hashlib
import logging
import shutil
import tempfile
from pathlib import Path

_LOGGER = logging.getLogger(__name__)

SUFFIXES = (".js", ".html")


def _read(source: Path) -> dict[str, bytes]:
    return {path.relative_to(source).as_posix(): path.read_bytes() for path in sorted(source.rglob("*")) if path.is_file() and "__pycache__" not in path.parts}


def _build(files: dict[str, bytes], target: Path) -> None:
    """Originale und komprimierte Fassungen nach target. Zuerst vollständig in einen Zwischenordner: ein Abbruch hinterlässt nie einen halben Stand."""
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix="tmp-", dir=target.parent))
    try:
        for name, data in files.items():
            path = temp / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            if path.suffix in SUFFIXES:
                path.with_name(f"{path.name}.gz").write_bytes(gzip.compress(data, 9, mtime=0))
        temp.chmod(0o755)
        temp.rename(target)
    except OSError:
        shutil.rmtree(temp, ignore_errors=True)
        # Ein zweiter Start zugleich war schneller: dessen Ordner ist gleich
        if not target.is_dir():
            raise


def prepare(source: Path, cache: Path) -> Path:
    """Ordner, aus dem das Panel ausgeliefert wird (Executor): der komprimierte unter cache, sonst source."""
    try:
        files = _read(source)
        digest = hashlib.sha256()
        for name, data in files.items():
            digest.update(f"{name}\0{len(data)}\0".encode())
            digest.update(data)
        target = cache / digest.hexdigest()[:16]
        if not target.is_dir():
            _build(files, target)
        for old in cache.iterdir():
            if old != target:
                shutil.rmtree(old, ignore_errors=True)
        return target
    except OSError as err:
        _LOGGER.debug("Komprimierte Panel-Dateien nicht angelegt (%s), ausgeliefert werden die Originale", err)
        return source


def restore(source: Path, served: Path) -> None:
    """Den angemeldeten Ordner wieder anlegen, falls er fehlt (Executor)."""
    if served == source or served.is_dir():
        return
    try:
        _build(_read(source), served)
    except OSError as err:
        _LOGGER.warning("Panel-Dateien nicht wieder angelegt (%s): bis zum Neustart von Home Assistant fehlt das Panel", err)
