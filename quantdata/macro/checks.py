"""Quality checks for macro series."""
from __future__ import annotations

import pandas as pd

from ..core import Issue, QualityCheck, Severity
from .series import MacroSeries


class FrequencyGapCheck(QualityCheck):
    """Missing observations vs. the series' (inferred or declared) frequency.

    Unlike prices, macro calendars are regular per series (daily / monthly /
    quarterly). If `freq` is None the check infers it per series with
    `pd.infer_freq`; series whose frequency cannot be inferred are skipped
    rather than guessed.
    """

    issue_type = "frequency_gap"

    def __init__(self, freq: str | None = None):
        self.freq = freq

    def run(self, dataset: MacroSeries) -> list[Issue]:
        issues = []
        for name, g in dataset.frame.groupby("series"):
            dates = pd.DatetimeIndex(sorted(g["date"].unique()))
            if len(dates) < 3:
                continue
            freq = self.freq or pd.infer_freq(dates)
            if freq is None:
                continue
            expected = pd.date_range(dates.min(), dates.max(), freq=freq)
            missing = expected.difference(dates)
            if len(missing) > 0:
                issues.append(Issue(
                    entity=name,
                    issue_type=self.issue_type,
                    date=missing.min().date(),
                    description=f"{name} is missing {len(missing)} observations at frequency {freq} "
                                f"between {dates.min().date()} and {dates.max().date()}",
                    severity=Severity.MEDIUM,
                ))
        return issues


class StaleValueCheck(QualityCheck):
    """Suspiciously long runs of an identical value.

    A repeated value can be legitimate (an administered rate) or a stale feed.
    The check reports; it never repairs.
    """

    issue_type = "stale_value"

    def __init__(self, max_run: int = 10):
        self.max_run = max_run

    def run(self, dataset: MacroSeries) -> list[Issue]:
        issues = []
        for name, g in dataset.frame.groupby("series"):
            g = g.sort_values("date")
            run_id = (g["value"] != g["value"].shift()).cumsum()
            for _, run in g.groupby(run_id):
                if len(run) > self.max_run and run["value"].notna().all():
                    issues.append(Issue(
                        entity=name,
                        issue_type=self.issue_type,
                        date=run["date"].iloc[0].date(),
                        description=f"{name} repeats value {run['value'].iloc[0]} for {len(run)} "
                                    f"consecutive observations starting {run['date'].iloc[0].date()}",
                        severity=Severity.LOW,
                    ))
        return issues
