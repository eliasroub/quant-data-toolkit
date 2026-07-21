"""The Dataset abstraction — the contract every data type implements.

A Dataset wraps a pandas DataFrame and guarantees its schema on construction:
any dataset that exists is schema-valid. Subclasses declare their natural key,
required columns, and column-name synonyms; `from_raw` normalizes a raw frame
into that schema.

Nothing in `core` imports from the data-type modules (prices, macro,
fundamentals, text, ...). Dependency arrows only point inward — that is the
extension contract that makes adding a new data type (e.g. tick data) a matter
of subclassing, not editing the framework.
"""
from __future__ import annotations

from abc import ABC

import pandas as pd


class Dataset(ABC):
    """Base class for all typed datasets.

    Subclasses declare:
      - KEY: the natural key columns, e.g. ("ticker", "date")
      - REQUIRED: columns that must exist for the dataset to be valid
      - SYNONYMS: mapping of common raw column names to canonical names

    and may override `_coerce` to parse dates, coerce dtypes, and drop
    structurally invalid rows during `from_raw`.
    """

    KEY: tuple[str, ...] = ()
    REQUIRED: tuple[str, ...] = ()
    SYNONYMS: dict[str, str] = {}

    def __init__(self, frame: pd.DataFrame, **kwargs):
        missing = set(self.REQUIRED) - set(frame.columns)
        if missing:
            raise ValueError(
                f"{type(self).__name__} missing required columns: {missing}. "
                f"Found: {set(frame.columns)}"
            )
        self._frame = frame

    @property
    def frame(self) -> pd.DataFrame:
        """The underlying DataFrame (always available as an escape hatch)."""
        return self._frame

    def __len__(self) -> int:
        return len(self._frame)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(rows={len(self._frame)})"

    @classmethod
    def from_raw(cls, df: pd.DataFrame, **kwargs):
        """Normalize a raw frame into this dataset's schema.

        Steps:
          - lowercase/strip column names
          - map common synonyms to canonical names
          - verify required columns exist
          - subclass-specific coercion via `_coerce`
        """
        df = df.copy()
        df.columns = [str(c).strip().lower() for c in df.columns]
        df = df.rename(columns={c: cls.SYNONYMS.get(c, c) for c in df.columns})

        missing = set(cls.REQUIRED) - set(df.columns)
        if missing:
            raise ValueError(
                f"Missing required columns: {missing}. Found: {set(df.columns)}"
            )

        df = cls._coerce(df)
        return cls(df, **kwargs)

    @classmethod
    def _coerce(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Subclass hook: parse dates, coerce dtypes, drop invalid rows."""
        return df

    def with_frame(self, frame: pd.DataFrame):
        """Return a new dataset of the same type wrapping `frame`.

        Cleaning steps use this so they never mutate their input.
        """
        new = type(self).__new__(type(self))
        new.__dict__.update(self.__dict__)
        new._frame = frame
        return new
