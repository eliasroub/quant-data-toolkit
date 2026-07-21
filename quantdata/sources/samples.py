"""Synthetic sample frames mirroring vendor schemas — all numbers are FAKE.

These exist so the README, the tests, and a first exploration of the library
run with zero credentials and zero licensed data. Each frame mirrors the shape
(columns, dtypes, conventions) of the real vendor table it names.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def crsp_daily() -> pd.DataFrame:
    """FAKE frame mirroring crsp.dsf, with a 2-for-1 split on day 4.

    Shows the adjustment conventions without pulling proprietary data:
      - `prc` (raw close) halves at the split; `ret` (total return) stays clean;
      - adjusted price = prc / cfacpr, adjusted shares = shrout * cfacshr;
      - `cfacpr`/`cfacshr` are cumulative factors, normalized to 1 at the most
        recent date.
    """
    return pd.DataFrame({
        "permno":  10107,                                             # a made-up PERMNO
        "date":    pd.bdate_range("2024-06-24", periods=6),
        "prc":     [200.4, 202.1, 198.6, 100.2, 101.5, 103.1],        # raw close; halves at split
        "ret":     [np.nan, 0.0085, -0.0173, 0.0091, 0.0130, 0.0158], # total return: no -50% jump
        "shrout":  [15_000, 15_000, 15_000, 30_000, 30_000, 30_000],  # thousands; doubles at split
        "facpr":   [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],                    # +1 share per old share = 2:1
        "facshr":  [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
        "cfacpr":  [2.0, 2.0, 2.0, 1.0, 1.0, 1.0],                    # cumulative; 1 at latest date
        "cfacshr": [2.0, 2.0, 2.0, 1.0, 1.0, 1.0],
    })


def compustat_funda() -> pd.DataFrame:
    """FAKE frame mirroring comp.funda (annual, $ millions)."""
    return pd.DataFrame({
        "gvkey":    "012345",                                  # a made-up GVKEY
        "datadate": pd.to_datetime(["2021-12-31", "2022-12-31", "2023-12-31"]),
        "fyear":    [2021, 2022, 2023],
        "at":       [318_000.0, 352_000.0, 339_000.0],         # total assets
        "ni":       [57_400.0, 59_970.0, 73_400.0],            # net income
        "sale":     [274_500.0, 282_800.0, 307_400.0],         # revenue
        "ceq":      [65_300.0, 58_100.0, 62_100.0],            # common equity
    })


def taq_trades() -> pd.DataFrame:
    """FAKE frame mirroring taqmsec.ctm_ (millisecond consolidated trades)."""
    return pd.DataFrame({
        "date":     pd.Timestamp("2024-01-02"),
        "time_m":   ["09:30:00.001", "09:30:00.001", "09:30:00.014", "09:30:00.052"],
        "sym_root": "AAPL",
        "price":    [185.12, 185.12, 185.13, 185.11],
        "size":     [100, 50, 200, 75],
    })


def taq_quotes() -> pd.DataFrame:
    """FAKE frame mirroring taqmsec.cqm_ (millisecond consolidated quotes)."""
    return pd.DataFrame({
        "time_m":   ["09:30:00.000", "09:30:00.005", "09:30:00.011", "09:30:00.048"],
        "sym_root": "AAPL",
        "bid":      [185.10, 185.10, 185.11, 185.10], "bidsiz": [3, 5, 2, 4],
        "ask":      [185.13, 185.13, 185.14, 185.13], "asksiz": [2, 2, 6, 3],
    })


def databento_trades() -> pd.DataFrame:
    """FAKE frame mirroring databento client.timeseries.get_range(...).to_df()."""
    return pd.DataFrame({
        "ts_event": pd.to_datetime(["2024-01-02T14:30:00.001Z", "2024-01-02T14:30:00.001Z",
                                    "2024-01-02T14:30:00.009Z", "2024-01-02T14:30:00.021Z"]),
        "symbol":   "AAPL",
        "price":    [185.12, 185.12, 185.13, 185.11],
        "size":     [100, 50, 200, 75],
        "side":     ["B", "B", "A", "B"],
    }).set_index("ts_event")
