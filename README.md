# quant-data-toolkit

**One quality/cleaning framework for financial data — prices, macro, fundamentals, text.**

Financial data types disagree on almost everything: what "missing" means, whether filling is
allowed, where the look-ahead traps hide. So this library does not pretend one universal cleaner
exists. Instead it ships a small data-type-agnostic **framework** — typed datasets, auditable
issue reports, composable cleaning pipelines — plus one **expert module per data type** that
encodes what "clean" means *there*.

```python
from quantdata import prices
from quantdata.prices import OHLCVPanel

panel  = OHLCVPanel.from_raw(raw_df)            # schema guaranteed on construction
report = prices.default_audit().run(panel)      # what's wrong, as a table
clean  = prices.default_pipeline().run(panel)   # fix it, per price-data rules
prices.blocking_audit().assert_clean(clean)     # prove it
```

`report.to_frame()` gives one row per finding, for any data type:

| entity | issue_type | issue_date | description | severity |
|---|---|---|---|---|
| CCC | extreme_return | 2024-01-17 | Daily return z-score > 3.0: ret=0.7885, z=5.09 | medium |
| BBB | high_lt_low | 2024-01-15 | Impossible OHLC relationship detected (high_lt_low). | high |
| BBB | missing_trading_days | 2024-01-01 | BBB is missing 1 trading days between ... | medium |

## Design rationale

| | `prices` | `macro` | `fundamentals` | `text` |
|---|---|---|---|---|
| Natural key | (ticker, date) | (series, date) | (entity, period) | (source, date) |
| "Missing" means | gap vs. holiday | not yet published | not yet filed | extraction failure |
| Filling policy | ffill / repair interpolation | **never** — report only | **never** — lag instead | repair PDF artifacts |
| Look-ahead trap | corporate actions | revisions → use first release | `datadate` ≠ publication | filing date ≠ period |

Concretely:

- **`prices`** — full OHLCV suite: trading calendar inferred from the union of dates (no false
  holiday gaps), impossible-relationship and bounds checks, extreme-return repair using the
  geometric mean of neighbor closes (repairs data-entry spikes, keeps genuine moves).
- **`macro`** — `MacroSeries` carries its **vintage** (`latest` vs `first_release`) in the type,
  so point-in-time discipline shows up in code review. The module contains *no* interpolation
  step, by design.
- **`fundamentals`** — `LagPublication` turns the classic Compustat trap (fiscal period end ≠
  publication date) into an explicit, testable transform; duplicate-filing checks encode the
  format-flag lesson.
- **`text`** — corpora of filings/statements with extraction-artifact checks and PDF repair
  steps (re-joining hyphenated words, unwrapping hard line breaks).

## Extensibility

Adding a data type touches **zero existing files**. Subclass `Dataset` (declare key, required
columns, synonyms), write your checks and steps, done — the audit, pipeline, report, and
validation machinery work unchanged. `core/` imports nothing from the data-type modules;
dependency arrows only point inward.

```python
class TickTape(Dataset):
    KEY = ("symbol", "ts")
    REQUIRED = ("symbol", "ts", "price", "size")

class CrossedQuoteCheck(QualityCheck):
    def run(self, tape): ...

QualityAudit([CrossedQuoteCheck()]).run(tape)   # just works
```

`tests/test_extension_contract.py` proves this cycle end-to-end on a data type the library has
never seen.

## Data sources

`quantdata.sources` ships clients with a shared discipline: credentials from the environment,
tidy outputs, and the vendor-specific traps documented next to the code that triggers them.

| Client | Source | Needs |
|---|---|---|
| `WRDSClient` | CRSP / Compustat / TAQ via WRDS | WRDS account |
| `DatabentoClient` | message-level tick data (trades, MBP, MBO, bars) | API key (metered — `cost()` first) |
| `FredClient` | FRED macro series (incl. point-in-time first releases) | free API key |
| `FamaFrenchClient` | Ken French factor library | nothing |
| `EdgarClient` | SEC EDGAR filings + XBRL facts | your email (SEC User-Agent rule) |
| `FOMCLibrary` | FOMC statements/minutes (HTML + PDF eras) | nothing |

`quantdata.sources.samples` provides synthetic frames mirroring the CRSP/Compustat/TAQ schemas
(explicitly FAKE numbers) so the tests and a first exploration run with zero credentials — and
zero licensed data. **No licensed data ships with, or should ever be committed to, this repo.**

## Batch reporting

`quantdata.reporting` scales a papermill notebook template across a whole universe: per-ticker
risk reports, a portfolio summary CSV, a risk-return scatter, per-ticker failure isolation.

```bash
python -m quantdata.reporting --db-path data.db --clean-table ohlcv_clean
```

## Install

```bash
pip install -e .                # core: numpy, pandas, matplotlib
pip install -e ".[all]"         # + reporting, FRED, factors, text, WRDS extras
pip install -e ".[dev]" && pytest
```

## Roadmap

- `ticks/` — tick/quote tapes (crossed-quote checks, session filters)
- `fixed_income/` — curve construction and bond analytics
- `derivatives/` — Monte Carlo pricing and Greeks

## Provenance

Built by [Elias Roubache](https://github.com/eliasroub) (UC Berkeley MFE '26). The cleaning
heuristics, source clients, and reporting pipeline grew out of graduate coursework and were
redesigned here into a typed, extensible framework. MIT licensed.
