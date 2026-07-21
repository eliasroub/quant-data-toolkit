"""Performance analysis on a close-price series, and analysis-window calendar logic."""
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

TRADING_DAYS = 252


class PerformanceSummary:
    """Risk/return metrics for one ticker's daily close series.

    Usage:

        perf = PerformanceSummary(close, risk_free_rate=0.02, vol_window=20)
        perf.sharpe_ratio()
        perf.to_row()     # dict — one row of a portfolio summary table
    """

    def __init__(
        self,
        prices: pd.Series,
        risk_free_rate: float = 0.02,
        vol_window: int = 20,
    ):
        self.prices = prices.astype(float)
        self.risk_free_rate = risk_free_rate
        self.vol_window = vol_window
        self.returns = self.log_returns().dropna()

    def log_returns(self) -> pd.Series:
        """Daily log returns: ln(Pt / Pt-1)."""
        return np.log(self.prices / self.prices.shift(1))

    def rolling_volatility(self) -> pd.Series:
        """Annualized rolling volatility."""
        return self.returns.rolling(self.vol_window).std() * np.sqrt(TRADING_DAYS)

    def drawdown_series(self) -> pd.Series:
        """Running drawdown series from peak: (P / cummax(P)) - 1."""
        cummax = self.prices.cummax()
        return (self.prices / cummax) - 1.0

    def max_drawdown(self) -> float:
        dd = self.drawdown_series()
        return float(dd.min()) if dd.notna().any() else np.nan

    def sharpe_ratio(self) -> float:
        """Annualized Sharpe ratio using log returns."""
        r = self.returns.dropna()
        if r.empty:
            return np.nan
        mu = r.mean() * TRADING_DAYS
        sigma = r.std() * np.sqrt(TRADING_DAYS)
        if sigma == 0 or np.isnan(sigma):
            return np.nan
        return (mu - self.risk_free_rate) / sigma

    def total_return(self) -> float:
        """Simple total return over the full series."""
        p = self.prices.dropna()
        if p.empty:
            return np.nan
        return float((p.iloc[-1] - p.iloc[0]) / p.iloc[0])

    def to_row(self) -> dict:
        """Headline metrics as one summary-table row."""
        vol = self.rolling_volatility()
        sharpe = self.sharpe_ratio()
        return {
            "avg_daily_return": float(self.returns.mean()) if not self.returns.empty else np.nan,
            "avg_volatility": float(vol.mean()) if vol.notna().any() else np.nan,
            "max_drawdown": self.max_drawdown(),
            "sharpe_ratio": float(sharpe) if sharpe == sharpe else np.nan,  # NaN-safe
            "total_return": self.total_return(),
        }


@dataclass(frozen=True)
class AnalysisWindow:
    """A [start, end] date window for an analysis run."""

    start: date
    end: date

    @staticmethod
    def _last_day_of_month(y: int, m: int) -> date:
        """Return the last calendar day of (year=y, month=m)."""
        return date(y, m, calendar.monthrange(y, m)[1])

    @staticmethod
    def _prev_month(y: int, m: int) -> tuple[int, int]:
        """Return (year, month) for the month immediately preceding y-m."""
        if m == 1:
            return y - 1, 12
        return y, m - 1

    @staticmethod
    def _add_months(y: int, m: int, delta: int) -> tuple[int, int]:
        """Add delta months to y-m and return (new_year, new_month). delta can be negative."""
        # Convert to month index (0-based), add, convert back.
        idx = (y * 12 + (m - 1)) + delta
        ny = idx // 12
        nm = (idx % 12) + 1
        return ny, nm

    @classmethod
    def last_complete_months(cls, reference: date, n: int = 6) -> "AnalysisWindow":
        """The last n complete calendar months relative to a reference date.

        A "complete" month is strictly before the reference month.
        Example: reference=2024-12-15, n=6 -> 2024-06-01 to 2024-11-30.
        """
        end_y, end_m = cls._prev_month(reference.year, reference.month)
        end_dt = cls._last_day_of_month(end_y, end_m)

        start_y, start_m = cls._add_months(end_y, end_m, -(n - 1))
        start_dt = date(start_y, start_m, 1)
        return cls(start_dt, end_dt)

    @classmethod
    def from_db_max(cls, max_dt: date, n: int = 6) -> "AnalysisWindow":
        """Last n complete months given the max date available in the data.

        If the max date is itself a month-end, that month counts as complete.
        Otherwise it is treated as incomplete and the previous month is used.
        """
        if max_dt == cls._last_day_of_month(max_dt.year, max_dt.month):
            end_y, end_m = max_dt.year, max_dt.month
            start_y, start_m = cls._add_months(end_y, end_m, -(n - 1))
            return cls(date(start_y, start_m, 1), max_dt)

        return cls.last_complete_months(max_dt, n=n)
