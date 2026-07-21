"""Databento — message-level (nanosecond) market data, pay-as-you-go.

When you need the full order book or every trade, Databento is the modern
alternative to raw exchange feeds. One client; you pick a **dataset** (venue),
a **schema** (granularity), and a **symbology**.

Common schemas: `trades`, `mbp-1` (top of book), `mbp-10` (10 levels),
`mbo` (every order message), `ohlcv-1m/1h/1d` (bars).
Common datasets: `XNAS.ITCH` (Nasdaq), `DBEQ.BASIC` (consolidated US
equities), `GLBX.MDP3` (CME futures).

This API is METERED: every `get_range` costs money. Check `cost(...)` with the
same arguments before you commit to a pull — the method exists so that the
cheap question is always asked first.

The returned frames are tick-shaped and are the natural feed for a future
`quantdata.ticks` module (see the extension contract in core/).
"""
from __future__ import annotations

import os

import pandas as pd


class DatabentoClient:
    """Databento historical gateway. Requires the `databento` package and an API key.

    The key comes from the constructor or the DATABENTO_API_KEY environment
    variable — never from code.
    """

    def __init__(self, api_key: str | None = None):
        import databento as dbn
        self.client = dbn.Historical(api_key or os.environ["DATABENTO_API_KEY"])

    def schemas(self, dataset: str) -> list:
        """What granularities exist for a dataset (e.g. 'XNAS.ITCH')."""
        return self.client.metadata.list_schemas(dataset=dataset)

    def cost(
        self,
        dataset: str,
        symbols: list[str],
        schema: str,
        start: str,
        end: str,
        stype_in: str = "raw_symbol",
    ) -> float:
        """Dollar cost of a pull — ALWAYS check this before `get_range`."""
        return self.client.metadata.get_cost(
            dataset=dataset,
            symbols=symbols,
            schema=schema,
            stype_in=stype_in,
            start=start,
            end=end,
        )

    def get_range(
        self,
        dataset: str,
        symbols: list[str],
        schema: str,
        start: str,
        end: str,
        stype_in: str = "raw_symbol",
    ) -> pd.DataFrame:
        """Pull a time range and return a tidy DataFrame (ts_event index).

        Timestamps are UTC — a 09:30 ET open is 14:30 UTC (13:30 in DST).
        """
        data = self.client.timeseries.get_range(
            dataset=dataset,
            symbols=symbols,
            schema=schema,
            stype_in=stype_in,
            start=start,
            end=end,
        )
        return data.to_df()

    # ------------------------------------------------------------------
    # Conveniences for the two most common pulls
    # ------------------------------------------------------------------

    def trades(self, dataset: str, symbols: list[str], start: str, end: str) -> pd.DataFrame:
        """Every trade in the range (schema='trades')."""
        return self.get_range(dataset, symbols, "trades", start, end)

    def top_of_book(self, dataset: str, symbols: list[str], start: str, end: str) -> pd.DataFrame:
        """Best bid/offer stream (schema='mbp-1')."""
        return self.get_range(dataset, symbols, "mbp-1", start, end)

    def bars(self, dataset: str, symbols: list[str], start: str, end: str, freq: str = "1d") -> pd.DataFrame:
        """OHLCV bars (schema='ohlcv-{freq}', freq in {'1s','1m','1h','1d'})."""
        return self.get_range(dataset, symbols, f"ohlcv-{freq}", start, end)
