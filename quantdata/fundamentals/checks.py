"""Quality checks for fundamentals panels."""
from __future__ import annotations

import pandas as pd

from ..core import Issue, QualityCheck, Severity
from .panel import FundamentalsPanel


class DuplicateFilingCheck(QualityCheck):
    """Duplicate (entity, period) rows.

    In Compustat this is what happens when the four format flags
    (indfmt='INDL', datafmt='STD', popsrc='D', consol='C') are not filtered:
    restated and alternative-format rows double-count the same fiscal period.
    """

    issue_type = "duplicate_filing"

    def run(self, dataset: FundamentalsPanel) -> list[Issue]:
        df = dataset.frame
        dupes = df[df.duplicated(subset=["entity", "period"], keep=False)]
        issues = []
        for (entity, period), g in dupes.groupby(["entity", "period"]):
            issues.append(Issue(
                entity=entity,
                issue_type=self.issue_type,
                date=period.date(),
                description=f"{entity} has {len(g)} rows for period {period.date()} "
                            f"(unfiltered restatements / format variants?)",
                severity=Severity.HIGH,
            ))
        return issues


class MissingPeriodCheck(QualityCheck):
    """Gaps in an entity's fiscal-period sequence.

    Assumes a regular reporting cadence (default annual). A missing period may
    be a data problem or a genuinely absent filing — report, never invent.
    """

    issue_type = "missing_period"

    def __init__(self, freq: str = "YE"):
        self.freq = freq

    def run(self, dataset: FundamentalsPanel) -> list[Issue]:
        issues = []
        for entity, g in dataset.frame.groupby("entity"):
            periods = pd.DatetimeIndex(sorted(g["period"].unique()))
            if len(periods) < 2:
                continue
            expected = pd.date_range(periods.min(), periods.max(), freq=self.freq)
            missing = expected.difference(periods)
            if len(missing) > 0:
                issues.append(Issue(
                    entity=entity,
                    issue_type=self.issue_type,
                    date=missing.min().date(),
                    description=f"{entity} is missing {len(missing)} fiscal period(s) at cadence "
                                f"{self.freq} between {periods.min().date()} and {periods.max().date()}",
                    severity=Severity.MEDIUM,
                ))
        return issues
