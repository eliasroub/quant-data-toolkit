"""CLI: python -m quantdata.reporting --db-path data.db --clean-table ohlcv_clean"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .batch import ReportBatch, ReportConfig


def parse_args() -> ReportConfig:
    p = argparse.ArgumentParser(
        description="Generate all stock reports via papermill and build a portfolio summary."
    )
    p.add_argument("--db-path", type=str, required=True, help="Path to SQLite DB")
    p.add_argument("--clean-table", type=str, default="ohlcv_clean", help="Cleaned OHLCV table name")
    p.add_argument("--template", type=str, default="notebooks/stock_report_template.ipynb",
                   help="Template notebook path")
    p.add_argument("--reports-root", type=str, default="reports", help="Reports output root directory")
    p.add_argument("--risk-free-rate", type=float, default=0.02, help="Annual risk-free rate (e.g. 0.02)")
    p.add_argument("--vol-window", type=int, default=20, help="Rolling volatility window length")
    p.add_argument("--min-obs", type=int, default=60,
                   help="Minimum non-null close observations to compute metrics")
    p.add_argument("--start-date", type=str, default=None, help="Override analysis start date (YYYY-MM-DD)")
    p.add_argument("--end-date", type=str, default=None, help="Override analysis end date (YYYY-MM-DD)")
    args = p.parse_args()

    start_dt = pd.to_datetime(args.start_date).date() if args.start_date else None
    end_dt = pd.to_datetime(args.end_date).date() if args.end_date else None

    return ReportConfig(
        db_path=Path(args.db_path),
        clean_table=args.clean_table,
        template_notebook=Path(args.template),
        reports_root=Path(args.reports_root),
        risk_free_rate=args.risk_free_rate,
        vol_window=args.vol_window,
        min_obs=args.min_obs,
        start_date=start_dt,
        end_date=end_dt,
    )


def main() -> int:
    config = parse_args()
    return ReportBatch(config).run()


if __name__ == "__main__":
    raise SystemExit(main())
