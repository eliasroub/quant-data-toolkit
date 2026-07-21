"""Macro data: vintage-aware series, their checks, and their (deliberately minimal) cleaning."""
from ..core import CleaningPipeline, QualityAudit
from .checks import FrequencyGapCheck, StaleValueCheck
from .series import MacroSeries
from .steps import ResampleToFrequency


def default_audit(freq: str | None = None) -> QualityAudit:
    return QualityAudit([
        FrequencyGapCheck(freq=freq),
        StaleValueCheck(),
    ])


def default_pipeline() -> CleaningPipeline:
    """Intentionally empty: macro data is reported on, not repaired.

    Add ResampleToFrequency explicitly when a target frequency is wanted.
    """
    return CleaningPipeline([])


__all__ = [
    "MacroSeries",
    "FrequencyGapCheck",
    "StaleValueCheck",
    "ResampleToFrequency",
    "default_audit",
    "default_pipeline",
]
