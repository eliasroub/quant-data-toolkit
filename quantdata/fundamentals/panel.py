"""FundamentalsPanel — accounting data keyed by (entity, fiscal period).

Fundamentals carry the worst look-ahead trap in the stack: `datadate` (the
fiscal period end) is NOT the date the numbers became public — filings arrive
months later. Merging fundamentals onto returns by `datadate` silently uses
information from the future. The `LagPublication` step exists to make the lag
explicit; never interpolate accounting data.
"""
from __future__ import annotations

import pandas as pd

from ..core import Dataset


class FundamentalsPanel(Dataset):
    """Fundamental data, one row per (entity, period).

    Canonical columns:
      - entity: str  (e.g. a GVKEY or ticker)
      - period: datetime64[ns]  (fiscal period end, e.g. Compustat datadate)
      - any number of numeric fundamental columns (at, ni, sale, ceq, ...)
    """

    KEY = ("entity", "period")
    REQUIRED = ("entity", "period")
    SYNONYMS = {
        "gvkey": "entity",
        "ticker": "entity",
        "permno": "entity",
        "cik": "entity",
        "datadate": "period",
        "fiscal_period": "period",
        "report_date": "period",
    }

    @classmethod
    def _coerce(cls, df: pd.DataFrame) -> pd.DataFrame:
        df["entity"] = df["entity"].astype(str).str.strip()
        df["period"] = pd.to_datetime(df["period"], errors="coerce")
        df = df.dropna(subset=["entity", "period"])
        return df

    @property
    def entities(self) -> list[str]:
        return sorted(self._frame["entity"].unique().tolist())
