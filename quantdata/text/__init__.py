"""Text data: document corpora, extraction-artifact checks, and PDF-repair steps."""
from ..core import CleaningPipeline, QualityAudit
from .checks import DuplicateDocumentCheck, EmptyDocumentCheck, EncodingArtifactCheck
from .corpus import TextCorpus
from .steps import (
    MergeHyphenSplits,
    MergeSplitLines,
    NormalizeWhitespace,
    merge_hyphen_splits,
    merge_splitted_words,
    normalize_whitespace,
)


def default_audit() -> QualityAudit:
    return QualityAudit([
        EmptyDocumentCheck(),
        EncodingArtifactCheck(),
        DuplicateDocumentCheck(),
    ])


def default_pipeline() -> CleaningPipeline:
    """Undo PDF extraction damage, in order."""
    return CleaningPipeline([
        MergeHyphenSplits(),
        MergeSplitLines(),
        NormalizeWhitespace(),
    ])


__all__ = [
    "TextCorpus",
    "EmptyDocumentCheck",
    "EncodingArtifactCheck",
    "DuplicateDocumentCheck",
    "MergeHyphenSplits",
    "MergeSplitLines",
    "NormalizeWhitespace",
    "merge_hyphen_splits",
    "merge_splitted_words",
    "normalize_whitespace",
    "default_audit",
    "default_pipeline",
]
