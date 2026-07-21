"""Cleaning steps for text corpora — mostly undoing what PDFs do to text.

PDF extraction splits words across line breaks and hyphenates at the margin.
The two cleaners below repair that; they are plain string functions wrapped as
steps so they compose in a CleaningPipeline like everything else.
"""
from __future__ import annotations

import re

from ..core import CleaningStep
from .corpus import TextCorpus


def merge_hyphen_splits(text: str) -> str:
    """Re-join words hyphenated across a line break: 'infla-\\ntion' -> 'inflation'."""
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)


def merge_splitted_words(text: str) -> str:
    """Glue a line to the next when the break is mid-sentence (no end punctuation and
    the next line starts lowercase) — undoes PDF hard-wrapping."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        line = lines[i].rstrip()
        if i < len(lines) - 1:
            nxt = lines[i + 1].lstrip()
            if line and not re.search(r"[.,;:!?]$", line) and nxt and nxt[0].islower():
                line += nxt
                i += 1
        out.append(line)
        i += 1
    return "\n".join(out)


def normalize_whitespace(text: str) -> str:
    """Collapse runs of blank lines and trailing spaces left by extraction."""
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class _TextColumnStep(CleaningStep):
    """Base for steps that apply a string function to the text column."""

    def _transform(self, text: str) -> str:
        raise NotImplementedError

    def apply(self, dataset: TextCorpus) -> TextCorpus:
        d = dataset.frame.copy()
        d["text"] = d["text"].map(self._transform)
        return dataset.with_frame(d)


class MergeHyphenSplits(_TextColumnStep):
    """Repair words hyphenated across PDF line breaks."""

    def _transform(self, text: str) -> str:
        return merge_hyphen_splits(text)


class MergeSplitLines(_TextColumnStep):
    """Repair PDF hard-wrapping that splits sentences across lines."""

    def _transform(self, text: str) -> str:
        return merge_splitted_words(text)


class NormalizeWhitespace(_TextColumnStep):
    """Collapse extraction whitespace artifacts."""

    def _transform(self, text: str) -> str:
        return normalize_whitespace(text)
