"""Batch report generation: one papermill notebook per ticker + a portfolio summary.

Workflow (per run):
  1. Resolve the analysis window (user-specified, or last 6 complete months in the DB).
  2. For every ticker in the cleaned table: execute the template notebook via
     papermill with (ticker, start, end) parameters. Failures are isolated per
     ticker and collected in failed_stocks.txt.
  3. Build portfolio_summary.csv (one PerformanceSummary row per ticker) and a
     risk-return scatter plot.
"""
from __future__ import annotations

import logging
import sys
import traceback
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..analysis import AnalysisWindow, PerformanceSummary
from ..core import SQLiteRepository


@dataclass(frozen=True)
class ReportConfig:
    db_path: Path
    clean_table: str = "ohlcv_clean"
    template_notebook: Path = Path("notebooks/stock_report_template.ipynb")
    reports_root: Path = Path("reports")
    risk_free_rate: float = 0.02
    vol_window: int = 20
    min_obs: int = 60
    start_date: date | None = None
    end_date: date | None = None


class ReportBatch:
    """Run the per-ticker report template across a whole universe."""

    def __init__(self, config: ReportConfig):
        self.config = config
        self.repo = SQLiteRepository(config.db_path)

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------

    @staticmethod
    def setup_logging(log_path: Path) -> logging.Logger:
        logger = logging.getLogger("quantdata.reporting")
        logger.setLevel(logging.INFO)
        logger.handlers.clear()

        fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        fh.setLevel(logging.INFO)

        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        sh.setLevel(logging.INFO)

        logger.addHandler(fh)
        logger.addHandler(sh)
        return logger

    # ------------------------------------------------------------------
    # Data access (parameterized SQL only)
    # ------------------------------------------------------------------

    def tickers(self) -> list[str]:
        df = self.repo.query(
            f"SELECT DISTINCT ticker FROM {self.config.clean_table} ORDER BY ticker"
        )
        return df["ticker"].astype(str).tolist()

    def date_bounds(self) -> tuple[date, date]:
        df = self.repo.query(
            f"SELECT MIN(date) AS min_date, MAX(date) AS max_date FROM {self.config.clean_table}"
        )
        min_str, max_str = df.loc[0, "min_date"], df.loc[0, "max_date"]
        if min_str is None or str(min_str).strip() == "":
            raise ValueError(f"Table {self.config.clean_table} has no dates.")
        return pd.to_datetime(min_str).date(), pd.to_datetime(max_str).date()

    def load_close_series(self, ticker: str, window: AnalysisWindow) -> pd.DataFrame:
        df = self.repo.query(
            f"""
            SELECT date, close
            FROM {self.config.clean_table}
            WHERE ticker = ?
              AND date >= ?
              AND date <= ?
            ORDER BY date
            """,
            params=(ticker, window.start.isoformat(), window.end.isoformat()),
        )
        if df.empty:
            return df
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        return df

    # ------------------------------------------------------------------
    # Per-ticker report
    # ------------------------------------------------------------------

    def execute_report(
        self,
        output_path: Path,
        ticker: str,
        window: AnalysisWindow,
        logger: logging.Logger,
    ) -> None:
        """Run papermill to generate a single report notebook."""
        import papermill as pm

        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info("Running %s (%s -> %s)", ticker, window.start.isoformat(), window.end.isoformat())
        pm.execute_notebook(
            input_path=str(self.config.template_notebook),
            output_path=str(output_path),
            parameters={
                "ticker": ticker,
                "start_date": window.start.isoformat(),
                "end_date": window.end.isoformat(),
                "db_path": str(self.config.db_path),
                "table": self.config.clean_table,
            },
            log_output=False,
            progress_bar=False,
        )

    # ------------------------------------------------------------------
    # Portfolio summary
    # ------------------------------------------------------------------

    def build_portfolio_summary(
        self,
        tickers: Iterable[str],
        window: AnalysisWindow,
        reports_dir: Path,
        logger: logging.Logger,
    ) -> pd.DataFrame:
        rows: list[dict] = []

        for t in tickers:
            df = self.load_close_series(t, window)
            report_path = str((reports_dir / f"{t}_report.ipynb").as_posix())

            if df.empty or df["close"].dropna().shape[0] < self.config.min_obs:
                rows.append({
                    "ticker": t,
                    "avg_daily_return": np.nan,
                    "avg_volatility": np.nan,
                    "max_drawdown": np.nan,
                    "sharpe_ratio": np.nan,
                    "total_return": np.nan,
                    "report_path": report_path,
                })
                continue

            perf = PerformanceSummary(
                df["close"],
                risk_free_rate=self.config.risk_free_rate,
                vol_window=self.config.vol_window,
            )
            rows.append({"ticker": t, **perf.to_row(), "report_path": report_path})

        summary_df = pd.DataFrame(rows)
        # Sharpe sort descending; NaNs last
        summary_df = summary_df.sort_values(
            by="sharpe_ratio", ascending=False, na_position="last"
        ).reset_index(drop=True)

        logger.info(
            "Top 10 by Sharpe:\n%s",
            summary_df.head(10)[["ticker", "sharpe_ratio", "total_return", "avg_volatility"]],
        )
        logger.info(
            "Bottom 10 by Sharpe:\n%s",
            summary_df.tail(10)[["ticker", "sharpe_ratio", "total_return", "avg_volatility"]],
        )
        return summary_df

    def plot_risk_return(
        self,
        summary_df: pd.DataFrame,
        output_path: Path,
        logger: logging.Logger,
    ) -> None:
        """Scatter: x=avg_volatility, y=total_return, colored by sharpe_ratio; annotate top 5 by return."""
        df = summary_df.copy()

        # Drop rows missing axis values
        df = df.dropna(subset=["avg_volatility", "total_return"])
        if df.empty:
            logger.warning("No valid rows for risk-return plot.")
            return

        plt.figure(figsize=(12, 8))
        sc = plt.scatter(df["avg_volatility"], df["total_return"], c=df["sharpe_ratio"], cmap="viridis", alpha=0.85)
        plt.xlabel("Average Volatility (annualized, rolling mean)")
        plt.ylabel("Total Return (simple)")
        plt.title("Risk-Return Profile of Portfolio")
        plt.grid(True)
        cbar = plt.colorbar(sc)
        cbar.set_label("Sharpe Ratio")

        # Annotate top 5 by total return
        top = df.sort_values("total_return", ascending=False).head(5)
        for _, r in top.iterrows():
            plt.annotate(
                r["ticker"],
                (r["avg_volatility"], r["total_return"]),
                textcoords="offset points",
                xytext=(6, 6),
                ha="left",
                fontsize=9,
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        plt.tight_layout()
        plt.savefig(output_path, dpi=150)
        plt.close()
        logger.info("Saved risk-return plot to %s", output_path.as_posix())

    # ------------------------------------------------------------------
    # Full run
    # ------------------------------------------------------------------

    def run(self) -> int:
        """Execute the full batch. Returns a process exit code."""
        from tqdm import tqdm

        cfg = self.config

        run_date = datetime.now().strftime("%Y-%m-%d")
        reports_dir = cfg.reports_root / run_date
        reports_dir.mkdir(parents=True, exist_ok=True)

        logger = self.setup_logging(reports_dir / "run.log")

        logger.info("DB: %s", cfg.db_path.as_posix())
        logger.info("Template notebook: %s", cfg.template_notebook.as_posix())
        logger.info("Clean table: %s", cfg.clean_table)
        logger.info("Reports dir: %s", reports_dir.as_posix())

        if not cfg.template_notebook.exists():
            logger.error("Template notebook not found at %s", cfg.template_notebook.as_posix())
            return 2

        if not self.repo.table_exists(cfg.clean_table):
            logger.error("Required table '%s' not found. Clean the data first.", cfg.clean_table)
            return 2

        tickers = self.tickers()
        if not tickers:
            logger.error("No tickers found in %s.", cfg.clean_table)
            return 2

        db_min, db_max = self.date_bounds()
        logger.info("DB date range: %s -> %s", db_min.isoformat(), db_max.isoformat())

        # Determine analysis window
        if cfg.start_date and cfg.end_date:
            window = AnalysisWindow(cfg.start_date, cfg.end_date)
            logger.info("Using user-specified window: %s -> %s", window.start.isoformat(), window.end.isoformat())
        else:
            window = AnalysisWindow.from_db_max(db_max)
            logger.info("Using last 6 complete months in DB: %s -> %s", window.start.isoformat(), window.end.isoformat())

        failed: list[str] = []
        succeeded: list[str] = []

        # Generate notebooks
        for t in tqdm(tickers, desc="Generating reports"):
            out_nb = reports_dir / f"{t}_report.ipynb"
            try:
                self.execute_report(out_nb, t, window, logger)
                succeeded.append(t)
            except Exception as e:
                failed.append(t)
                logger.error("FAILED %s: %s", t, str(e))
                logger.error(traceback.format_exc())

        # Save failed tickers
        failed_path = reports_dir / "failed_stocks.txt"
        with failed_path.open("w", encoding="utf-8") as f:
            for t in failed:
                f.write(f"{t}\n")
        logger.info("Saved failed tickers list: %s", failed_path.as_posix())
        logger.info("Generated %d/%d reports", len(succeeded), len(tickers))

        # Portfolio summary
        summary_df = self.build_portfolio_summary(tickers, window, reports_dir, logger)

        summary_csv = reports_dir / "portfolio_summary.csv"
        summary_df.to_csv(summary_csv, index=False)
        logger.info("Saved portfolio summary CSV to %s", summary_csv.as_posix())

        # Visualization
        self.plot_risk_return(summary_df, reports_dir / "risk_return_profile.png", logger)

        print(f"Generated {len(succeeded)}/{len(succeeded) + len(failed)} reports")
        if failed:
            print(f"Failed tickers saved to {str((reports_dir / 'failed_stocks.txt').as_posix())}")
        print(f"Portfolio summary: {str((reports_dir / 'portfolio_summary.csv').as_posix())}")
        return 0
