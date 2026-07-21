"""Fundamentals: (entity, period)-keyed accounting data and its look-ahead discipline."""
from ..core import CleaningPipeline, QualityAudit
from .checks import DuplicateFilingCheck, MissingPeriodCheck
from .panel import FundamentalsPanel
from .steps import LagPublication


def default_audit(freq: str = "YE") -> QualityAudit:
    return QualityAudit([
        DuplicateFilingCheck(),
        MissingPeriodCheck(freq=freq),
    ])


def default_pipeline(lag_months: int = 3) -> CleaningPipeline:
    """Make publication lag explicit. Nothing here fills or interpolates."""
    return CleaningPipeline([
        LagPublication(months=lag_months),
    ])


__all__ = [
    "FundamentalsPanel",
    "DuplicateFilingCheck",
    "MissingPeriodCheck",
    "LagPublication",
    "default_audit",
    "default_pipeline",
]
