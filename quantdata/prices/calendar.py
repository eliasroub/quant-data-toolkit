"""TradingCalendar — trading days inferred from the data itself.

The set of trading days is the union of dates present in the dataset across
all tickers. This avoids false gap detection due to market holidays without
needing an external trading calendar: if no ticker traded on a date, it was
not a trading day.
"""
from __future__ import annotations

import pandas as pd


class TradingCalendar:
    """The trading-day calendar implied by an OHLCV panel."""

    def __init__(self, dates: pd.DatetimeIndex):
        self.dates = pd.DatetimeIndex(sorted(dates))

    @classmethod
    def from_panel(cls, panel) -> "TradingCalendar":
        """Infer trading days from the union of dates in the dataset."""
        return cls(pd.DatetimeIndex(sorted(panel.frame["date"].dropna().unique())))

    def __len__(self) -> int:
        return len(self.dates)

    def missing_days(self, dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
        """Calendar days between the first and last of `dates` that `dates` lacks."""
        dates = pd.DatetimeIndex(sorted(dates))
        if len(dates) == 0:
            return pd.DatetimeIndex([])
        start, end = dates.min(), dates.max()
        expected = self.dates[(self.dates >= start) & (self.dates <= end)]
        return expected.difference(dates)
