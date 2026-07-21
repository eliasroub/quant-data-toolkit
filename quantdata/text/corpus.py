"""TextCorpus — a collection of documents (filings, statements, minutes)."""
from __future__ import annotations

import pandas as pd

from ..core import Dataset


class TextCorpus(Dataset):
    """Documents, one row per (source, date).

    Canonical columns:
      - source: str  (e.g. "fomc_statement", "10-K")
      - date:   datetime64[ns]  (publication date)
      - text:   str
      - url:    str (optional provenance)
    """

    KEY = ("source", "date")
    REQUIRED = ("source", "date", "text")
    SYNONYMS = {
        "doc_type": "source",
        "form": "source",
        "dt": "date",
        "filing_date": "date",
        "filingdate": "date",
        "body": "text",
        "content": "text",
        "link": "url",
    }

    @classmethod
    def _coerce(cls, df: pd.DataFrame) -> pd.DataFrame:
        df["source"] = df["source"].astype(str).str.strip()
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["text"] = df["text"].fillna("").astype(str)
        df = df.dropna(subset=["source", "date"])
        return df

    @property
    def sources(self) -> list[str]:
        return sorted(self._frame["source"].unique().tolist())

    def document(self, source: str, date) -> str:
        """The text of one document."""
        df = self._frame
        match = df[(df["source"] == source) & (df["date"] == pd.Timestamp(date))]
        if match.empty:
            raise KeyError(f"No document for ({source!r}, {date})")
        return match["text"].iloc[0]
