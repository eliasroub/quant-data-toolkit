"""OHLCVPanel — a multi-ticker daily OHLCV table with a guaranteed schema."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core import Dataset
from .calendar import TradingCalendar


class OHLCVPanel(Dataset):
    """Daily OHLCV bars for one or more tickers.

    Canonical columns:
      - date: datetime64[ns]
      - ticker: str (uppercased)
      - open, high, low, close: float
      - volume: float (NaN-filled if absent in the raw data)

    Prices are expected to satisfy: low <= open <= high and low <= close <= high.
    Volume can be 0 (treated as "no trading / stale") but is reported as a
    data issue by the audit.
    """

    KEY = ("ticker", "date")
    REQUIRED = ("date", "ticker", "open", "high", "low", "close")
    PRICE_COLS = ["open", "high", "low", "close"]
    SYNONYMS = {
        "symbol": "ticker",
        "security": "ticker",
        "dt": "date",
        "datetime": "date",
        "timestamp": "date",
        "adj_close": "close",
        "adjclose": "close",
        "closing": "close",
        "vol": "volume",
        "qty": "volume",
    }

    @classmethod
    def _coerce(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Parse dates, coerce numerics, and drop structurally invalid rows."""
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()

        for col in ["open", "high", "low", "close"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce")
        else:
            df["volume"] = np.nan

        # Drop rows with invalid date or ticker
        df = df.dropna(subset=["date", "ticker"])
        return df

    @property
    def tickers(self) -> list[str]:
        return sorted(self._frame["ticker"].unique().tolist())

    @property
    def calendar(self) -> TradingCalendar:
        return TradingCalendar.from_panel(self)

    def returns(self) -> pd.Series:
        """Per-ticker daily simple returns based on close."""
        d = self._frame.sort_values(["ticker", "date"]).copy()
        return d.groupby("ticker")["close"].pct_change()
