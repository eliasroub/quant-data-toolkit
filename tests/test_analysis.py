from datetime import date

import numpy as np
import pandas as pd
import pytest

from quantdata.analysis import AnalysisWindow, PerformanceSummary
from quantdata.sources import samples


class TestAnalysisWindow:
    def test_mid_month_reference(self):
        w = AnalysisWindow.last_complete_months(date(2024, 12, 15), n=6)
        assert w.start == date(2024, 6, 1)
        assert w.end == date(2024, 11, 30)

    def test_year_boundary(self):
        w = AnalysisWindow.last_complete_months(date(2024, 2, 10), n=6)
        assert w.start == date(2023, 8, 1)
        assert w.end == date(2024, 1, 31)

    def test_db_max_on_month_end_counts_as_complete(self):
        w = AnalysisWindow.from_db_max(date(2024, 11, 30), n=6)
        assert w.start == date(2024, 6, 1)
        assert w.end == date(2024, 11, 30)

    def test_db_max_mid_month_uses_previous_month(self):
        w = AnalysisWindow.from_db_max(date(2024, 11, 20), n=6)
        assert w.start == date(2024, 5, 1)
        assert w.end == date(2024, 10, 31)


class TestPerformanceSummary:
    def test_monotone_rising_series_has_zero_drawdown(self):
        prices = pd.Series(np.linspace(100, 120, 50))
        perf = PerformanceSummary(prices)
        assert perf.max_drawdown() == 0.0
        assert perf.total_return() == pytest.approx(0.2)

    def test_known_drawdown(self):
        prices = pd.Series([100.0, 110.0, 88.0, 95.0])
        perf = PerformanceSummary(prices)
        assert perf.max_drawdown() == pytest.approx(88.0 / 110.0 - 1.0)

    def test_constant_series_has_nan_sharpe(self):
        perf = PerformanceSummary(pd.Series([100.0] * 30))
        assert np.isnan(perf.sharpe_ratio())

    def test_sharpe_formula(self):
        # Constant 10bp daily log return, tiny alternating noise for nonzero std
        r = 0.001 + 0.0001 * np.tile([1, -1], 50)
        prices = pd.Series(100 * np.exp(np.cumsum(np.concatenate([[0], r]))))
        perf = PerformanceSummary(prices, risk_free_rate=0.02)
        rets = perf.returns
        expected = (rets.mean() * 252 - 0.02) / (rets.std() * np.sqrt(252))
        assert perf.sharpe_ratio() == pytest.approx(expected)

    def test_to_row_keys(self):
        row = PerformanceSummary(pd.Series(np.linspace(100, 105, 40))).to_row()
        assert set(row) == {
            "avg_daily_return", "avg_volatility", "max_drawdown", "sharpe_ratio", "total_return",
        }


class TestSamples:
    def test_crsp_adjusted_price_is_continuous_across_split(self):
        crsp = samples.crsp_daily()
        adj = crsp["prc"] / crsp["cfacpr"]
        # raw price halves at the 2:1 split; the adjusted series must not jump
        assert (adj.pct_change().abs().dropna() < 0.05).all()
        assert (crsp["prc"].pct_change().abs().dropna() > 0.4).any()

    def test_crsp_ret_matches_adjusted_price_path(self):
        crsp = samples.crsp_daily()
        wealth = (1 + crsp["ret"].fillna(0)).cumprod()
        adj = crsp["prc"] / crsp["cfacpr"]
        # cumulating total returns tracks the adjusted price path (within data rounding)
        np.testing.assert_allclose(wealth / wealth.iloc[0], adj / adj.iloc[0], rtol=0.01)

    def test_fundamentals_sample_becomes_a_panel(self):
        from quantdata.fundamentals import FundamentalsPanel
        panel = FundamentalsPanel.from_raw(samples.compustat_funda())
        assert panel.entities == ["012345"]
        assert len(panel) == 3
