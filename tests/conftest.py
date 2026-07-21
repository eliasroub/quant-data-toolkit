import numpy as np
import pandas as pd
import pytest

from quantdata.prices import OHLCVPanel


@pytest.fixture
def dirty_ohlcv() -> pd.DataFrame:
    """A raw OHLCV frame with one of every issue the audit should catch.

    Three tickers, ~30 business days of quiet prices around 100, plus:
      - AAA: one NaN close, one zero-volume day
      - BBB: one negative low, one high < low day, one missing trading day
      - CCC: one data-entry spike (close 100 -> 180 -> 100)
    """
    rng = np.random.default_rng(7)
    dates = pd.bdate_range("2024-01-01", periods=30)
    frames = []
    for ticker in ["AAA", "BBB", "CCC"]:
        close = 100 + np.cumsum(rng.normal(0, 0.3, size=len(dates)))
        df = pd.DataFrame({
            "date": dates,
            "ticker": ticker,
            "open": close + rng.normal(0, 0.1, len(dates)),
            "close": close,
        })
        df["high"] = df[["open", "close"]].max(axis=1) + 0.2
        df["low"] = df[["open", "close"]].min(axis=1) - 0.2
        df["volume"] = rng.integers(1_000, 5_000, len(dates)).astype(float)
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)

    # AAA: missing close on day 5, zero volume on day 8
    df.loc[(df["ticker"] == "AAA") & (df["date"] == dates[5]), "close"] = np.nan
    df.loc[(df["ticker"] == "AAA") & (df["date"] == dates[8]), "volume"] = 0

    # BBB: negative low on day 4, high < low on day 10, missing day 15
    df.loc[(df["ticker"] == "BBB") & (df["date"] == dates[4]), "low"] = -1.0
    bbb10 = (df["ticker"] == "BBB") & (df["date"] == dates[10])
    df.loc[bbb10, "high"] = df.loc[bbb10, "low"] - 5.0
    df = df[~((df["ticker"] == "BBB") & (df["date"] == dates[15]))]

    # CCC: data-entry spike on day 12 (~80% jump, inconsistent with neighbors)
    ccc12 = (df["ticker"] == "CCC") & (df["date"] == dates[12])
    df.loc[ccc12, ["open", "high", "low", "close"]] = 180.0

    return df.reset_index(drop=True)


@pytest.fixture
def dirty_panel(dirty_ohlcv) -> OHLCVPanel:
    return OHLCVPanel.from_raw(dirty_ohlcv)
