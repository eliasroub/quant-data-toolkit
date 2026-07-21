"""Data-quality vocabulary: Issue, QualityCheck, QualityAudit, QualityReport.

One vocabulary for every data type: a gap in AAPL prices and an empty 10-K
section produce the same shape of record. Detection and validation are the
same code run twice — `QualityAudit.run` produces the report, and
`QualityAudit.assert_clean` re-runs the checks and raises if anything is found.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from enum import Enum

import pandas as pd

from .dataset import Dataset


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class Issue:
    """A single data-quality finding, in a shape shared by all data types."""
    entity: str
    issue_type: str
    date: object          # datetime.date, pd.Timestamp, or None
    description: str
    severity: Severity
    field: str | None = None


class QualityCheck(ABC):
    """One detector. Subclasses implement `run(dataset) -> list[Issue]`."""

    issue_type: str = ""

    @abstractmethod
    def run(self, dataset: Dataset) -> list[Issue]:
        ...


class QualityReport:
    """The result of an audit: a list of Issues with tabular views."""

    def __init__(self, issues: list[Issue]):
        self.issues = list(issues)

    @property
    def is_clean(self) -> bool:
        return len(self.issues) == 0

    def __len__(self) -> int:
        return len(self.issues)

    def to_frame(self) -> pd.DataFrame:
        """Tabular report: entity | issue_type | issue_date | description | severity."""
        rows = [
            {
                "entity": i.entity,
                "issue_type": i.issue_type,
                "issue_date": i.date,
                "description": i.description,
                "severity": i.severity.value,
            }
            for i in self.issues
        ]
        return pd.DataFrame(
            rows, columns=["entity", "issue_type", "issue_date", "description", "severity"]
        )

    def by_severity(self, severity: Severity) -> list[Issue]:
        return [i for i in self.issues if i.severity == severity]

    def summary(self) -> pd.Series:
        """Issue counts by severity."""
        frame = self.to_frame()
        if frame.empty:
            return pd.Series(dtype=int)
        return frame["severity"].value_counts()


class QualityAudit:
    """Runs a suite of checks against a dataset."""

    def __init__(self, checks: list[QualityCheck]):
        self.checks = list(checks)

    def run(self, dataset: Dataset) -> QualityReport:
        issues: list[Issue] = []
        for check in self.checks:
            issues.extend(check.run(dataset))
        return QualityReport(issues)

    def assert_clean(self, dataset: Dataset) -> None:
        """Re-run the checks and raise if any issue is found.

        Used as post-cleaning validation: an audit built from the blocking
        checks proves the cleaning pipeline did its job.
        """
        report = self.run(dataset)
        if not report.is_clean:
            counts = report.summary().to_dict()
            raise AssertionError(
                f"Dataset failed validation: {len(report)} issue(s) remain ({counts}). "
                f"First: {report.issues[0]}"
            )
