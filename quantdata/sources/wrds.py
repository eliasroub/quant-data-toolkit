"""WRDS — the standard academic gateway to CRSP, Compustat, and TAQ.

One Postgres login, SQL against dozens of vendor schemas. The pattern is
always the same: connect, then run SQL with the date filter pushed into the
query so you pull member-rows, not the whole multi-GB table.

Credentials: the first `wrds.Connection()` prompts for username/password and
offers to save a `pgpass` file for passwordless later runs. NEVER commit that
file, and never put credentials in code.

Licensing: CRSP/Compustat/TAQ data is licensed — query results must not be
committed to a public repository.
"""
from __future__ import annotations

import re

import pandas as pd

from ..fundamentals import FundamentalsPanel


class WRDSClient:
    """WRDS gateway. Requires the `wrds` package and a WRDS account."""

    def __init__(self, username: str | None = None):
        import wrds
        self.db = wrds.Connection(wrds_username=username) if username else wrds.Connection()

    def close(self) -> None:
        self.db.close()

    def sp500_daily(self, start: str, end: str) -> pd.DataFrame:
        """CRSP daily stock file, S&P 500 members only.

        Notes that bite later:
          - `ret` is a decimal TOTAL return: it already incorporates splits and
            dividends and never shows a spurious jump at a split. For returns
            work, just use `ret`.
          - `prc` can be negative (it stores a bid/ask midpoint when there is
            no closing trade) — hence abs(prc) in the query.
          - `shrout` is in thousands.
          - The join to `crsp.msp500list` restricts to membership SPELLS
            (start/ending dates), not today's constituents — that is the
            survivorship-bias guard.
        """
        return self.db.raw_sql(
            """
            select d.permno, d.date, d.ret, abs(d.prc) as prc, d.shrout
            from crsp.dsf as d
            inner join crsp.msp500list as m
              on d.permno = m.permno
             and d.date >= m.start and d.date <= m.ending
            where d.date between %(start)s and %(end)s
            """,
            params={"start": start, "end": end},
            date_cols=["date"],
        )

    def fundamentals(self, start: str, end: str) -> FundamentalsPanel:
        """Compustat annual fundamentals (`comp.funda`) as a FundamentalsPanel.

        Always filter the four "format" flags or you double-count restated
        rows. `datadate` is the fiscal period end — the number is only PUBLIC
        months later, so lag it before merging onto returns (see
        `fundamentals.LagPublication`).
        """
        df = self.db.raw_sql(
            """
            select gvkey, datadate, fyear, at, ni, sale, ceq
            from comp.funda
            where indfmt='INDL' and datafmt='STD' and popsrc='D' and consol='C'
              and datadate between %(start)s and %(end)s
            """,
            params={"start": start, "end": end},
            date_cols=["datadate"],
        )
        return FundamentalsPanel.from_raw(df)

    @staticmethod
    def _validate_taq_day(day: str) -> str:
        """TAQ tables are one-per-day (ctm_YYYYMMDD); the date lands in the table
        name, which SQL parameters cannot reach — so validate it strictly."""
        if not re.fullmatch(r"\d{8}", day):
            raise ValueError(f"day must be YYYYMMDD, got {day!r}")
        return day

    def taq_trades(self, day: str, sym_root: str) -> pd.DataFrame:
        """Millisecond consolidated trades for one symbol, one day (`taqmsec.ctm_YYYYMMDD`).

        Pull a single day — a full day of one large-cap name is already
        millions of rows. For multi-year cross-sections, aggregate on the WRDS
        server instead of downloading raw data.
        """
        day = self._validate_taq_day(day)
        return self.db.raw_sql(
            f"""
            select date, time_m, sym_root, price, size
            from taqmsec.ctm_{day}
            where sym_root = %(sym)s
            """,
            params={"sym": sym_root},
        )

    def taq_quotes(self, day: str, sym_root: str) -> pd.DataFrame:
        """Millisecond consolidated quotes for one symbol, one day (`taqmsec.cqm_YYYYMMDD`)."""
        day = self._validate_taq_day(day)
        return self.db.raw_sql(
            f"""
            select time_m, sym_root, bid, bidsiz, ask, asksiz
            from taqmsec.cqm_{day}
            where sym_root = %(sym)s
            """,
            params={"sym": sym_root},
        )
