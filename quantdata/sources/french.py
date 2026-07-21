"""Ken French Data Library — canonical factor returns (free, no key).

FF3/FF5, momentum, industry and size/value sorts via `pandas_datareader`'s
famafrench reader. The reader returns a dict of frames ([0] is usually the
main table); values are in percent, so they are divided by 100 here.
"""
from __future__ import annotations

import pandas as pd


class FamaFrenchClient:
    """Factor returns from the Ken French Data Library."""

    def five_factors(self, start, end) -> pd.DataFrame:
        """FF5 monthly factors, decimal returns, lowercase columns (mkt_excess, smb, hml, rmw, cma)."""
        import pandas_datareader as pdr
        return (
            pdr.DataReader("F-F_Research_Data_5_Factors_2x3", "famafrench", start, end)[0]
            .divide(100)
            .rename(columns=str.lower)
            .rename(columns={"mkt-rf": "mkt_excess"})
        )

    def momentum(self, start, end) -> pd.DataFrame:
        """Momentum factor, decimal returns (column arrives padded as '   Mom   ')."""
        import pandas_datareader as pdr
        return (
            pdr.DataReader("F-F_Momentum_Factor", "famafrench", start, end)[0]
            .divide(100)
            .rename(columns=lambda c: c.strip().lower())
        )

    def factors(self, start, end) -> pd.DataFrame:
        """FF5 + momentum, joined on the monthly period index."""
        return self.five_factors(start, end).join(self.momentum(start, end))
