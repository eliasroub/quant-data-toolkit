"""Cleaning steps for macro series.

Deliberately minimal: there is no interpolation or fill step in this module.
Missing macro data usually means "not yet published" — inventing values
creates look-ahead. The rule is enforced by omission.
"""
from __future__ import annotations

from ..core import CleaningStep
from .series import MacroSeries


class ResampleToFrequency(CleaningStep):
    """Resample each series to a target frequency, taking the last observation.

    Downsampling only (e.g. daily -> monthly). This is aggregation of published
    values, not invention of unpublished ones.
    """

    def __init__(self, freq: str, how: str = "last"):
        self.freq = freq
        self.how = how

    def apply(self, dataset: MacroSeries) -> MacroSeries:
        parts = []
        for name, g in dataset.frame.groupby("series"):
            g = g.sort_values("date").set_index("date")
            r = getattr(g["value"].resample(self.freq), self.how)().dropna()
            part = r.reset_index()
            part["series"] = name
            parts.append(part[["series", "date", "value"]])
        import pandas as pd
        return dataset.with_frame(pd.concat(parts, ignore_index=True))
