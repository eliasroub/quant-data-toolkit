"""FRED (Federal Reserve Bank of St. Louis) — 800k+ macro series.

Uses the `fredapi` library with a free API key (get one on the FRED website;
keep it in the FRED_API_KEY environment variable, never in code). Beyond
pulling series, FRED offers point-in-time vintages (ALFRED) — this matters
because series like GDP are revised, so the number you see today is not the
number you would have traded on.
"""
from __future__ import annotations

import os

import pandas as pd

from ..macro import MacroSeries


class FredClient:
    """FRED gateway returning vintage-aware MacroSeries."""

    def __init__(self, api_key: str | None = None):
        from fredapi import Fred
        self.fred = Fred(api_key=api_key or os.environ["FRED_API_KEY"])

    def search(self, text: str) -> pd.DataFrame:
        """Discover series codes by keyword."""
        return self.fred.search(text)

    def series(self, code: str, start=None, end=None) -> MacroSeries:
        """One series, latest (revised) vintage."""
        s = self.fred.get_series(code, start, end)
        df = s.rename("value").rename_axis("date").reset_index()
        df["series"] = code
        return MacroSeries.from_raw(df, vintage="latest")

    def first_release(self, code: str) -> MacroSeries:
        """One series, as first published — real-time, no look-ahead."""
        s = self.fred.get_series_first_release(code)
        df = s.rename("value").rename_axis("date").reset_index()
        df["series"] = code
        return MacroSeries.from_raw(df, vintage="first_release")

    def macro_panel(self, start, end) -> MacroSeries:
        """A small standard panel: fed funds (DFF), VIX (VIXCLS), CPI (CPIAUCSL)."""
        wide = pd.DataFrame({
            "fed_funds": self.fred.get_series("DFF", start, end),       # effective fed funds rate
            "vix":       self.fred.get_series("VIXCLS", start, end),    # equity-market volatility
            "cpi":       self.fred.get_series("CPIAUCSL", start, end),  # CPI level
        })
        return MacroSeries.from_wide(wide, vintage="latest")
