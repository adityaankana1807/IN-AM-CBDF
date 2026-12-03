"""Lightweight analytics over local NCRB-derived CSVs."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from src.core.config import ROOT


class NCRBAnalytics:
    def __init__(self, ncrb_dir: str | Path | None = None) -> None:
        self.ncrb_dir = Path(ncrb_dir) if ncrb_dir else ROOT / "data" / "ncrb"

    def _read(self, name: str) -> list[dict[str, str]]:
        path = self.ncrb_dir / name
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))

    def all_india_trend(self) -> list[dict[str, Any]]:
        rows = self._read("ncrb_all_india_cybercrime_trend.csv")
        out = []
        for r in rows:
            out.append({"year": int(r["year"]), "cases": int(float(r["cases"])), "source": r.get("source", "")})
        return out

    def top_states(self, year: int = 2024, top_k: int = 10) -> list[dict[str, Any]]:
        rows = self._read("ncrb_state_cybercrime_long.csv")
        filtered = [
            r
            for r in rows
            if str(r.get("year")) == str(year) and r.get("type") in ("State", "Union Territory")
        ]
        ranked = sorted(filtered, key=lambda r: int(float(r["cases"])), reverse=True)[:top_k]
        return [
            {"jurisdiction": r["jurisdiction"], "year": year, "cases": int(float(r["cases"]))}
            for r in ranked
        ]

    def snapshot(self) -> dict[str, Any]:
        trend = self.all_india_trend()
        latest = trend[-1] if trend else {}
        return {
            "institution": "NCRB / MHA India",
            "latest_all_india": latest,
            "trend": trend,
            "top_states_2024": self.top_states(2024, 8),
            "language_policy": "English + Indic (hi, bn, ta, te, mr, gu, kn, ml, pa, ur, or, as)",
        }
