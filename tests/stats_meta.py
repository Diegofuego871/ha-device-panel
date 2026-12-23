"""Beschreibung einer Langzeitstatistik für Tests, passend zur Version von Home Assistant (bis 2025.3 "has_mean", danach "mean_type" und "unit_class")."""

from __future__ import annotations

from typing import Any

try:
    from homeassistant.components.recorder.models import StatisticMeanType
except ImportError:
    StatisticMeanType = None  # type: ignore[assignment,misc]


def stat_meta(statistic_id: str, unit: str, *, mean: bool) -> dict[str, Any]:
    """mean: Mittelwert (Prozent, Batterie), sonst Summe (Zähler)."""
    meta: dict[str, Any] = {"has_sum": not mean, "name": None, "source": "recorder", "statistic_id": statistic_id, "unit_of_measurement": unit}
    if StatisticMeanType is None:
        return {**meta, "has_mean": mean}
    return {**meta, "mean_type": StatisticMeanType.ARITHMETIC if mean else StatisticMeanType.NONE, "unit_class": None}
