import numpy as np
import pandas as pd
import pytest

from quantdata import prices
from quantdata.core import SQLiteRepository
from quantdata.prices import OHLCVPanel


class TestFromRaw:
    def test_synonym_columns_are_normalized(self):
        raw = pd.DataFrame({
            "Dt": ["2024-01-02", "2024-01-03"],
            "Symbol": ["aapl", "aapl"],
            "Open": [1.0, 2.0],
            "High": [2.0, 3.0],
            "Low": [0.5, 1.5],
            "Adj_Close": [1.5, 2.5],
            "Vol": [100, 200],
        })
        panel = OHLCVPanel.from_raw(raw)
        assert list(panel.frame.columns[:2]) == ["date", "ticker"]
        assert panel.tickers == ["AAPL"]
        assert panel.frame["close"].tolist() == [1.5, 2.5]

    def test_missing_required_column_raises(self):
        with pytest.raises(ValueError, match="Missing required columns"):
            OHLCVPanel.from_raw(pd.DataFrame({"date": [], "ticker": []}))

    def test_invalid_dates_are_dropped(self):
        raw = pd.DataFrame({
            "date": ["2024-01-02", "not-a-date"],
            "ticker": ["A", "A"],
            "open": [1, 1], "high": [1, 1], "low": [1, 1], "close": [1, 1],
        })
        panel = OHLCVPanel.from_raw(raw)
        assert len(panel) == 1


class TestAudit:
    def test_default_audit_finds_every_planted_issue(self, dirty_panel):
        report = prices.default_audit().run(dirty_panel)
        found = set(report.to_frame()["issue_type"])
        assert "missing_value" in found            # AAA NaN close
        assert "zero_volume" in found              # AAA zero volume
        assert "negative_low" in found             # BBB negative low
        assert "high_lt_low" in found              # BBB high < low
        assert "missing_trading_days" in found     # BBB missing day
        assert "extreme_return" in found           # CCC spike

    def test_report_frame_schema(self, dirty_panel):
        frame = prices.default_audit().run(dirty_panel).to_frame()
        assert list(frame.columns) == ["entity", "issue_type", "issue_date", "description", "severity"]
        assert set(frame["severity"]) <= {"low", "medium", "high"}

    def test_clean_data_produces_empty_report(self):
        dates = pd.bdate_range("2024-01-01", periods=10)
        df = pd.DataFrame({
            "date": dates, "ticker": "AAA",
            "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5,
            "volume": 1000.0,
        })
        report = prices.blocking_audit().run(OHLCVPanel.from_raw(df))
        assert report.is_clean


class TestCleaning:
    def test_cleaned_panel_passes_blocking_audit(self, dirty_panel):
        clean = prices.default_pipeline().run(dirty_panel)
        prices.blocking_audit().assert_clean(clean)  # raises on failure

    def test_dirty_panel_fails_blocking_audit(self, dirty_panel):
        with pytest.raises(AssertionError, match="failed validation"):
            prices.blocking_audit().assert_clean(dirty_panel)

    def test_spike_is_repaired_toward_neighbors(self, dirty_panel):
        clean = prices.default_pipeline().run(dirty_panel)
        d = clean.frame
        spike_day = pd.Timestamp("2024-01-01") + pd.offsets.BDay(12)
        repaired = d.loc[(d["ticker"] == "CCC") & (d["date"] == spike_day), "close"].iloc[0]
        # The 180.0 data-entry value must be replaced by something near its ~100 neighbors
        assert 90 < repaired < 110

    def test_no_missing_prices_or_volume_after_clean(self, dirty_panel):
        clean = prices.default_pipeline().run(dirty_panel)
        assert clean.frame[OHLCVPanel.PRICE_COLS].isna().sum().sum() == 0
        assert clean.frame["volume"].isna().sum() == 0

    def test_bounds_hold_after_clean(self, dirty_panel):
        d = prices.default_pipeline().run(dirty_panel).frame
        assert (d["low"] <= d["high"]).all()
        assert d["open"].between(d["low"], d["high"]).all()
        assert d["close"].between(d["low"], d["high"]).all()

    def test_steps_do_not_mutate_input(self, dirty_panel):
        before = dirty_panel.frame.copy()
        prices.default_pipeline().run(dirty_panel)
        pd.testing.assert_frame_equal(dirty_panel.frame, before)


class TestSQLiteRoundtrip:
    def test_save_load_roundtrip(self, dirty_panel, tmp_path):
        db = tmp_path / "test.db"
        repo = SQLiteRepository(db, must_exist=False)

        clean = prices.default_pipeline().run(dirty_panel)
        n = repo.save(clean.frame, "ohlcv_clean")
        assert n == len(clean)
        assert repo.table_exists("ohlcv_clean")
        assert not repo.table_exists("nope")

        loaded = OHLCVPanel.from_raw(repo.load("ohlcv_clean"))
        assert len(loaded) == len(clean)
        prices.blocking_audit().assert_clean(loaded)

    def test_missing_db_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            SQLiteRepository(tmp_path / "absent.db")
