"""Cleaning steps for OHLCV price panels.

The default order (see `prices.default_pipeline()`):
  1. DropAllNaRows          — rows with every price column missing are unusable
  2. MaskImpossiblePrices   — invalid values become NaN (repair, don't guess yet)
  3. RepairExtremeReturns   — data-entry spikes -> NaN + time interpolation
  4. FillMissingPrices      — per-ticker ffill, then bfill for leading NaNs
  5. FillMissingVolume      — missing volume means no observed trading: 0
  6. EnforceOHLCBounds      — final low <= open/close <= high enforcement
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core import CleaningStep
from .panel import OHLCVPanel

PRICE_COLS = OHLCVPanel.PRICE_COLS


class DropAllNaRows(CleaningStep):
    """Drop rows where all price columns are missing."""

    def apply(self, dataset: OHLCVPanel) -> OHLCVPanel:
        d = dataset.frame.copy()
        d = d.dropna(subset=PRICE_COLS, how="all")
        return dataset.with_frame(d)


class MaskImpossiblePrices(CleaningStep):
    """Set obviously invalid OHLC values to NaN (does not fill).

    If high < something, high is wrong; if low > something, low is wrong.
    """

    def apply(self, dataset: OHLCVPanel) -> OHLCVPanel:
        d = dataset.frame.copy()

        # Negative prices
        for c in PRICE_COLS:
            d.loc[d[c] < 0, c] = np.nan

        # Relationship issues: make offending fields NaN
        d.loc[d["high"] < d[["open", "close", "low"]].max(axis=1), "high"] = np.nan
        d.loc[d["low"] > d[["open", "close", "high"]].min(axis=1), "low"] = np.nan

        # Open/close outside bounds => set to NaN
        d.loc[(d["open"] < d["low"]) | (d["open"] > d["high"]), "open"] = np.nan
        d.loc[(d["close"] < d["low"]) | (d["close"] > d["high"]), "close"] = np.nan

        # If high < low, both suspect
        bad_hl = d["high"] < d["low"]
        d.loc[bad_hl, ["high", "low"]] = np.nan

        return dataset.with_frame(d)


class RepairExtremeReturns(CleaningStep):
    """For extreme returns likely caused by data errors, set OHLC to NaN and interpolate.

    Heuristic:
      - compute per-ticker return z-scores on close
      - for flagged days, compare close to the geometric mean of its neighbors:
            expected = sqrt(prev_close * next_close)
        If close deviates by > neighbor_ratio (or < 1/neighbor_ratio), treat it
        as a data-entry error. Genuine large moves are kept (the audit already
        recorded them in the report).
    """

    def __init__(self, z_thresh: float = 3.0, neighbor_ratio: float = 1.30):
        self.z_thresh = z_thresh
        self.neighbor_ratio = neighbor_ratio

    def _interpolate_time(self, group: pd.DataFrame) -> pd.DataFrame:
        """Interpolate price columns in time order using datetime index."""
        g = group.sort_values("date").copy()
        g = g.set_index("date")
        g[PRICE_COLS] = g[PRICE_COLS].interpolate(method="time", limit_direction="both")
        g = g.reset_index()
        return g

    def apply(self, dataset: OHLCVPanel) -> OHLCVPanel:
        d = dataset.frame.sort_values(["ticker", "date"]).copy()
        d["prev_close"] = d.groupby("ticker")["close"].shift(1)
        d["next_close"] = d.groupby("ticker")["close"].shift(-1)
        d["ret"] = d.groupby("ticker")["close"].pct_change()

        # Zscore per ticker
        zscores = []
        for tkr, g in d.groupby("ticker"):
            r = g["ret"].dropna()
            if r.empty or r.std(ddof=0) == 0:
                z = pd.Series(index=g.index, dtype=float)
            else:
                z = (g["ret"] - r.mean()) / r.std(ddof=0)
            zscores.append(z)
        d["zscore"] = pd.concat(zscores).sort_index()

        flag = d["zscore"].abs() > self.z_thresh
        # Need neighbors
        have_neighbors = d["prev_close"].notna() & d["next_close"].notna()
        flag = flag & have_neighbors

        expected = np.sqrt(d["prev_close"] * d["next_close"])
        ratio = d["close"] / expected
        looks_like_error = flag & ((ratio > self.neighbor_ratio) | (ratio < 1.0 / self.neighbor_ratio))

        # Set OHLC to NaN for those dates
        d.loc[looks_like_error, PRICE_COLS] = np.nan

        # Interpolate per ticker for OHLC
        out = d.drop(columns=["prev_close", "next_close", "ret", "zscore"])
        parts = [self._interpolate_time(g) for _, g in out.groupby("ticker")]
        out = pd.concat(parts, ignore_index=True)

        return dataset.with_frame(out)


class FillMissingPrices(CleaningStep):
    """Forward-fill prices within each ticker by date; back-fill leading NaNs."""

    def apply(self, dataset: OHLCVPanel) -> OHLCVPanel:
        d = dataset.frame.sort_values(["ticker", "date"]).copy()
        d[PRICE_COLS] = d.groupby("ticker")[PRICE_COLS].ffill()
        d[PRICE_COLS] = d.groupby("ticker")[PRICE_COLS].bfill()
        return dataset.with_frame(d)


class FillMissingVolume(CleaningStep):
    """Fill missing volume with 0."""

    def apply(self, dataset: OHLCVPanel) -> OHLCVPanel:
        d = dataset.frame.copy()
        d["volume"] = d["volume"].fillna(0)
        return dataset.with_frame(d)


class EnforceOHLCBounds(CleaningStep):
    """Make high/low consistent with open/close, then clamp open/close into [low, high]."""

    def apply(self, dataset: OHLCVPanel) -> OHLCVPanel:
        d = dataset.frame.copy()

        row_max = d[["high", "open", "close", "low"]].max(axis=1)
        row_min = d[["low", "open", "close", "high"]].min(axis=1)
        d["high"] = row_max
        d["low"] = row_min

        d["open"] = d["open"].clip(lower=d["low"], upper=d["high"])
        d["close"] = d["close"].clip(lower=d["low"], upper=d["high"])

        return dataset.with_frame(d)
