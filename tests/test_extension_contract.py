"""The flexibility guarantee: a data type the library has never seen plugs into
the framework — audit, pipeline, report, validation — without touching core.

This test defines a toy sensor dataset *inside the test file* (as a future
tick-data module would live in its own package) and runs the full
audit -> clean -> validate cycle on it.
"""
import pandas as pd
import pytest

from quantdata.core import (
    CleaningPipeline,
    CleaningStep,
    Dataset,
    Issue,
    QualityAudit,
    QualityCheck,
    Severity,
)


class SensorReadings(Dataset):
    """A data type core has never heard of."""

    KEY = ("sensor", "ts")
    REQUIRED = ("sensor", "ts", "value")
    SYNONYMS = {"sensor_id": "sensor", "time": "ts"}

    @classmethod
    def _coerce(cls, df):
        df["ts"] = pd.to_datetime(df["ts"], errors="coerce")
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        return df.dropna(subset=["sensor", "ts"])


class NegativeValueCheck(QualityCheck):
    issue_type = "negative_value"

    def run(self, dataset):
        issues = []
        d = dataset.frame
        for _, r in d[d["value"] < 0].iterrows():
            issues.append(Issue(
                entity=r["sensor"], issue_type=self.issue_type, date=r["ts"].date(),
                description=f"negative reading {r['value']}", severity=Severity.HIGH,
            ))
        return issues


class ClampNegatives(CleaningStep):
    def apply(self, dataset):
        d = dataset.frame.copy()
        d.loc[d["value"] < 0, "value"] = 0.0
        return dataset.with_frame(d)


@pytest.fixture
def readings():
    return SensorReadings.from_raw(pd.DataFrame({
        "sensor_id": ["s1", "s1", "s2"],
        "time": ["2024-01-01", "2024-01-02", "2024-01-01"],
        "value": [1.5, -3.0, 2.0],
    }))


def test_from_raw_applies_synonyms(readings):
    assert list(readings.frame.columns) == ["sensor", "ts", "value"]


def test_audit_runs_on_unknown_type(readings):
    report = QualityAudit([NegativeValueCheck()]).run(readings)
    assert len(report) == 1
    frame = report.to_frame()
    assert frame.loc[0, "issue_type"] == "negative_value"
    assert frame.loc[0, "entity"] == "s1"


def test_pipeline_and_validation_run_on_unknown_type(readings):
    audit = QualityAudit([NegativeValueCheck()])
    clean = CleaningPipeline([ClampNegatives()]).run(readings)

    assert isinstance(clean, SensorReadings)   # type is preserved through steps
    audit.assert_clean(clean)                  # and validation passes

    with pytest.raises(AssertionError):
        audit.assert_clean(readings)           # while the raw data still fails
