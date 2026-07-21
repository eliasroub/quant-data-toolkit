import pandas as pd
import pytest

from quantdata import fundamentals as fnd
from quantdata import macro
from quantdata.fundamentals import FundamentalsPanel, LagPublication
from quantdata.macro import MacroSeries


class TestMacro:
    def _series(self, dates, values, name="TEST"):
        return MacroSeries.from_raw(pd.DataFrame({
            "series": name, "date": dates, "value": values,
        }))

    def test_vintage_is_carried_and_validated(self):
        s = self._series(pd.date_range("2024-01-01", periods=5, freq="MS"), range(5))
        assert s.vintage == "latest"
        with pytest.raises(ValueError, match="vintage"):
            MacroSeries(s.frame, vintage="whatever")

    def test_frequency_gap_check_finds_dropped_month(self):
        dates = pd.date_range("2024-01-01", periods=8, freq="MS").delete(4)
        s = self._series(dates, range(7))
        report = macro.default_audit(freq="MS").run(s)
        assert "frequency_gap" in set(report.to_frame()["issue_type"])

    def test_stale_value_check_finds_frozen_series(self):
        dates = pd.date_range("2024-01-01", periods=20, freq="D")
        s = self._series(dates, [3.14] * 20)
        issues = macro.StaleValueCheck(max_run=10).run(s)
        assert len(issues) == 1
        assert issues[0].issue_type == "stale_value"

    def test_wide_roundtrip(self):
        wide = pd.DataFrame(
            {"DFF": [5.0, 5.1], "VIX": [14.0, 15.0]},
            index=pd.date_range("2024-01-01", periods=2),
        )
        s = MacroSeries.from_wide(wide)
        assert s.series_names == ["DFF", "VIX"]
        pd.testing.assert_frame_equal(
            s.to_wide(), wide.rename_axis("date").rename_axis("series", axis=1),
            check_dtype=False, check_freq=False,
        )

    def test_default_pipeline_is_empty_by_design(self):
        # Macro data is reported on, not repaired — no fill/interpolation steps.
        assert macro.default_pipeline().steps == []


class TestFundamentals:
    def _panel(self, df):
        return FundamentalsPanel.from_raw(df)

    def test_compustat_synonyms(self):
        p = self._panel(pd.DataFrame({
            "gvkey": ["012345"] * 2,
            "datadate": ["2022-12-31", "2023-12-31"],
            "ni": [1.0, 2.0],
        }))
        assert list(p.frame.columns[:2]) == ["entity", "period"]

    def test_duplicate_filing_check(self):
        p = self._panel(pd.DataFrame({
            "gvkey": ["012345", "012345"],
            "datadate": ["2023-12-31", "2023-12-31"],
            "ni": [1.0, 1.1],
        }))
        report = fnd.default_audit().run(p)
        assert "duplicate_filing" in set(report.to_frame()["issue_type"])

    def test_missing_period_check(self):
        p = self._panel(pd.DataFrame({
            "gvkey": ["012345"] * 3,
            "datadate": ["2020-12-31", "2021-12-31", "2023-12-31"],  # 2022 missing
            "ni": [1.0, 2.0, 3.0],
        }))
        report = fnd.default_audit().run(p)
        assert "missing_period" in set(report.to_frame()["issue_type"])

    def test_lag_publication_shifts_availability(self):
        p = self._panel(pd.DataFrame({
            "gvkey": ["012345"],
            "datadate": ["2023-12-31"],
            "ni": [1.0],
        }))
        lagged = LagPublication(months=3).apply(p)
        assert lagged.frame["available_date"].iloc[0] == pd.Timestamp("2024-03-31")
        # the original period column is untouched — the lag is explicit, not destructive
        assert lagged.frame["period"].iloc[0] == pd.Timestamp("2023-12-31")
