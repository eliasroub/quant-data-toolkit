"""quantdata — one quality/cleaning framework, many financial data types.

Core vocabulary (data-type-agnostic):
    Dataset, Issue, QualityCheck, QualityAudit, QualityReport,
    CleaningStep, CleaningPipeline, SQLiteRepository

Data-type modules (each ships default_audit() / default_pipeline()):
    quantdata.prices        OHLCV panels
    quantdata.macro         vintage-aware macro series
    quantdata.fundamentals  (entity, period) accounting data
    quantdata.text          document corpora

Sources (lazy heavy deps):    quantdata.sources
Analysis / batch reporting:   quantdata.analysis, quantdata.reporting
"""
from .analysis import AnalysisWindow, PerformanceSummary
from .core import (
    CleaningPipeline,
    CleaningStep,
    Dataset,
    Issue,
    QualityAudit,
    QualityCheck,
    QualityReport,
    Severity,
    SQLiteRepository,
)

__version__ = "0.1.0"

__all__ = [
    "AnalysisWindow",
    "CleaningPipeline",
    "CleaningStep",
    "Dataset",
    "Issue",
    "PerformanceSummary",
    "QualityAudit",
    "QualityCheck",
    "QualityReport",
    "Severity",
    "SQLiteRepository",
    "__version__",
]
