"""Cleaning steps for fundamentals panels.

No interpolation step exists in this module — never interpolate accounting
data. The one transform that matters is making publication lag explicit.
"""
from __future__ import annotations

import pandas as pd

from ..core import CleaningStep
from .panel import FundamentalsPanel


class LagPublication(CleaningStep):
    """Add an `available_date` column: period end + a publication lag.

    Compustat's `datadate` is the fiscal period end; the numbers are only
    public months later, once the filing is out. Any merge of fundamentals
    onto market data must join on `available_date`, not `period` — joining
    on `period` uses information that did not exist yet (look-ahead bias).

    The conventional conservative lag for annual data is 3-6 months.
    """

    def __init__(self, months: int = 3):
        self.months = months

    def apply(self, dataset: FundamentalsPanel) -> FundamentalsPanel:
        d = dataset.frame.copy()
        d["available_date"] = d["period"] + pd.DateOffset(months=self.months)
        return dataset.with_frame(d)
