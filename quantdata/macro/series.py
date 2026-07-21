"""MacroSeries — macroeconomic time series in tidy long format.

Macro data has a property price data does not: revisions. The GDP number you
see today is not the number you would have traded on. A MacroSeries therefore
carries its `vintage` in the type — "latest" (revised history) or
"first_release" (point-in-time, no look-ahead) — so the discipline is visible
in code review, not a footnote.

By design this module contains NO interpolation step: never interpolate
macro/accounting data. Missing here usually means "not yet published".
"""
from __future__ import annotations

import pandas as pd

from ..core import Dataset


class MacroSeries(Dataset):
    """One or more macro series, one row per (series, date).

    Canonical columns:
      - series: str  (e.g. "DFF", "VIXCLS", "CPIAUCSL")
      - date:   datetime64[ns]
      - value:  float
    """

    KEY = ("series", "date")
    REQUIRED = ("series", "date", "value")
    SYNONYMS = {
        "code": "series",
        "series_id": "series",
        "dt": "date",
        "datetime": "date",
        "timestamp": "date",
        "val": "value",
        "obs_value": "value",
    }

    def __init__(self, frame: pd.DataFrame, vintage: str = "latest"):
        super().__init__(frame)
        if vintage not in ("latest", "first_release"):
            raise ValueError(f"vintage must be 'latest' or 'first_release', got {vintage!r}")
        self.vintage = vintage

    @classmethod
    def _coerce(cls, df: pd.DataFrame) -> pd.DataFrame:
        df["series"] = df["series"].astype(str).str.strip().str.upper()
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["series", "date"])
        return df

    @classmethod
    def from_wide(cls, df: pd.DataFrame, vintage: str = "latest") -> "MacroSeries":
        """Build from a wide frame (DatetimeIndex, one column per series)."""
        long = (
            df.rename_axis("date")
            .reset_index()
            .melt(id_vars="date", var_name="series", value_name="value")
        )
        return cls.from_raw(long, vintage=vintage)

    @property
    def series_names(self) -> list[str]:
        return sorted(self._frame["series"].unique().tolist())

    def to_wide(self) -> pd.DataFrame:
        """Pivot back to a wide frame (date index, one column per series)."""
        return self._frame.pivot(index="date", columns="series", values="value").sort_index()

    def __repr__(self) -> str:
        return f"MacroSeries(rows={len(self._frame)}, vintage={self.vintage!r})"
