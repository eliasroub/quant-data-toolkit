"""Quality checks for OHLCV price panels."""
from __future__ import annotations

import pandas as pd

from ..core import Issue, QualityCheck, Severity
from .panel import OHLCVPanel


class MissingValueCheck(QualityCheck):
    """Rows with missing values in price or volume columns.

    Severity is MEDIUM when a price column is missing, LOW when only volume is.
    """

    issue_type = "missing_value"

    def run(self, dataset: OHLCVPanel) -> list[Issue]:
        df = dataset.frame
        cols = OHLCVPanel.PRICE_COLS + ["volume"]
        issues = []
        na_mask = df[cols].isna().any(axis=1)
        for _, r in df.loc[na_mask, ["ticker", "date"] + cols].iterrows():
            missing_cols = [c for c in cols if pd.isna(r[c])]
            issues.append(Issue(
                entity=r["ticker"],
                issue_type=self.issue_type,
                date=r["date"].date(),
                description=f"Missing values in columns: {missing_cols}",
                severity=Severity.MEDIUM if any(c in OHLCVPanel.PRICE_COLS for c in missing_cols) else Severity.LOW,
            ))
        return issues


class TradingGapCheck(QualityCheck):
    """Missing dates per ticker vs. the union-of-dates trading calendar."""

    issue_type = "missing_trading_days"

    def run(self, dataset: OHLCVPanel) -> list[Issue]:
        df = dataset.frame
        calendar = dataset.calendar
        issues = []
        for tkr, g in df.groupby("ticker"):
            g_dates = pd.DatetimeIndex(sorted(g["date"].unique()))
            if len(g_dates) == 0:
                continue
            missing = calendar.missing_days(g_dates)
            if len(missing) > 0:
                start, end = g_dates.min().date(), g_dates.max().date()
                issues.append(Issue(
                    entity=tkr,
                    issue_type=self.issue_type,
                    date=start,
                    description=f"{tkr} is missing {len(missing)} trading days between {start} and {end}",
                    severity=Severity.MEDIUM,
                ))
        return issues


class ImpossiblePriceCheck(QualityCheck):
    """Rows where OHLC relationships are impossible (negative prices, high < low, ...)."""

    issue_type = "impossible_price"

    def run(self, dataset: OHLCVPanel) -> list[Issue]:
        d = dataset.frame
        conds = {
            "high_lt_close": d["high"] < d["close"],
            "high_lt_open": d["high"] < d["open"],
            "low_gt_close": d["low"] > d["close"],
            "low_gt_open": d["low"] > d["open"],
            "high_lt_low": d["high"] < d["low"],
            "negative_close": d["close"] < 0,
            "negative_open": d["open"] < 0,
            "negative_high": d["high"] < 0,
            "negative_low": d["low"] < 0,
        }
        issues = []
        for name, mask in conds.items():
            for _, r in d.loc[mask, ["ticker", "date"]].iterrows():
                issues.append(Issue(
                    entity=r["ticker"],
                    issue_type=name,
                    date=r["date"].date(),
                    description=f"Impossible OHLC relationship detected ({name}).",
                    severity=Severity.HIGH,
                ))
        return issues


class PriceBoundsCheck(QualityCheck):
    """Verify low <= open <= high and low <= close <= high."""

    issue_type = "bounds_violation"

    def run(self, dataset: OHLCVPanel) -> list[Issue]:
        d = dataset.frame
        mask_open = (d["open"] < d["low"]) | (d["open"] > d["high"])
        mask_close = (d["close"] < d["low"]) | (d["close"] > d["high"])
        issues = []
        for _, r in d.loc[mask_open | mask_close, ["ticker", "date"]].iterrows():
            issues.append(Issue(
                entity=r["ticker"],
                issue_type=self.issue_type,
                date=r["date"].date(),
                description="Violation: low <= open/close <= high.",
                severity=Severity.HIGH,
            ))
        return issues


class ZeroVolumeCheck(QualityCheck):
    """Rows whose volume is zero or missing (possible stale / no trading)."""

    issue_type = "zero_volume"

    def run(self, dataset: OHLCVPanel) -> list[Issue]:
        d = dataset.frame
        mask = d["volume"].fillna(0) == 0
        issues = []
        for _, r in d.loc[mask, ["ticker", "date"]].iterrows():
            issues.append(Issue(
                entity=r["ticker"],
                issue_type=self.issue_type,
                date=r["date"].date(),
                description="Volume is zero (possible stale/no trading).",
                severity=Severity.LOW,
            ))
        return issues


class ExtremeReturnCheck(QualityCheck):
    """Close-to-close returns whose per-ticker z-score exceeds a threshold."""

    issue_type = "extreme_return"

    def __init__(self, z_thresh: float = 3.0):
        self.z_thresh = z_thresh

    def run(self, dataset: OHLCVPanel) -> list[Issue]:
        d = dataset.frame.sort_values(["ticker", "date"]).copy()
        d["ret"] = d.groupby("ticker")["close"].pct_change()

        issues = []
        for tkr, g in d.groupby("ticker"):
            r = g["ret"].dropna()
            if r.empty or r.std(ddof=0) == 0:
                continue
            z = (g["ret"] - r.mean()) / r.std(ddof=0)
            mask = z.abs() > self.z_thresh
            for (_, row), zval in zip(g.loc[mask, ["ticker", "date", "ret"]].iterrows(), z[mask]):
                issues.append(Issue(
                    entity=row["ticker"],
                    issue_type=self.issue_type,
                    date=row["date"].date(),
                    description=f"Daily return z-score > {self.z_thresh}: ret={row['ret']:.4f}, z={zval:.2f}",
                    severity=Severity.MEDIUM,
                ))
        return issues
