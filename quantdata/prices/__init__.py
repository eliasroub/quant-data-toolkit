"""Price data: OHLCV panels, their quality checks, and their cleaning rules."""
from ..core import CleaningPipeline, QualityAudit
from .calendar import TradingCalendar
from .checks import (
    ExtremeReturnCheck,
    ImpossiblePriceCheck,
    MissingValueCheck,
    PriceBoundsCheck,
    TradingGapCheck,
    ZeroVolumeCheck,
)
from .panel import OHLCVPanel
from .steps import (
    DropAllNaRows,
    EnforceOHLCBounds,
    FillMissingPrices,
    FillMissingVolume,
    MaskImpossiblePrices,
    RepairExtremeReturns,
)


def default_audit(z_thresh: float = 3.0) -> QualityAudit:
    """The full detector suite for an OHLCV panel."""
    return QualityAudit([
        MissingValueCheck(),
        TradingGapCheck(),
        ImpossiblePriceCheck(),
        PriceBoundsCheck(),
        ZeroVolumeCheck(),
        ExtremeReturnCheck(z_thresh=z_thresh),
    ])


def blocking_audit() -> QualityAudit:
    """The checks a cleaned panel must pass (used for post-clean validation).

    Gaps, zero volume, and genuine large moves may legitimately remain after
    cleaning; missing prices and impossible/out-of-bounds relationships may not.
    """
    return QualityAudit([
        MissingValueCheck(),
        ImpossiblePriceCheck(),
        PriceBoundsCheck(),
    ])


def default_pipeline(z_thresh: float = 3.0, neighbor_ratio: float = 1.30) -> CleaningPipeline:
    """The standard OHLCV cleaning pipeline, in repair order."""
    return CleaningPipeline([
        DropAllNaRows(),
        MaskImpossiblePrices(),
        RepairExtremeReturns(z_thresh=z_thresh, neighbor_ratio=neighbor_ratio),
        FillMissingPrices(),
        FillMissingVolume(),
        EnforceOHLCBounds(),
    ])


__all__ = [
    "OHLCVPanel",
    "TradingCalendar",
    "MissingValueCheck",
    "TradingGapCheck",
    "ImpossiblePriceCheck",
    "PriceBoundsCheck",
    "ZeroVolumeCheck",
    "ExtremeReturnCheck",
    "DropAllNaRows",
    "MaskImpossiblePrices",
    "RepairExtremeReturns",
    "FillMissingPrices",
    "FillMissingVolume",
    "EnforceOHLCBounds",
    "default_audit",
    "blocking_audit",
    "default_pipeline",
]
