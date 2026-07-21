"""SEC EDGAR — every US filing, free, through the documented REST API.

One rule the SEC enforces: send a descriptive User-Agent with your contact
email, or you get a 403. Stay polite — they ask for <= 10 requests/second.
"""
from __future__ import annotations

import pandas as pd


class EdgarClient:
    """SEC EDGAR REST client. `email` is required — it goes in the User-Agent."""

    def __init__(self, email: str, timeout: int = 30):
        if "@" not in email:
            raise ValueError("EdgarClient needs a real contact email for the SEC User-Agent.")
        self.headers = {"User-Agent": f"quant-data-toolkit {email}"}
        self.timeout = timeout

    def _get(self, url: str, **kwargs) -> dict:
        import requests
        resp = requests.get(url, headers=self.headers, timeout=self.timeout, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def cik_for(self, ticker: str) -> str:
        """Ticker -> zero-padded 10-digit CIK (the key every other endpoint wants)."""
        tickers = self._get("https://www.sec.gov/files/company_tickers.json")
        tmap = {row["ticker"]: row["cik_str"] for row in tickers.values()}
        return str(tmap[ticker.upper()]).zfill(10)

    def recent_filings(self, cik: str, forms=("10-K", "10-Q", "8-K")) -> pd.DataFrame:
        """Filing history for a company, newest first, filtered to `forms`."""
        subs = self._get(f"https://data.sec.gov/submissions/CIK{cik}.json")
        return (
            pd.DataFrame(subs["filings"]["recent"])
            .loc[:, ["form", "filingDate", "primaryDocument", "accessionNumber"]]
            .query("form in @forms")
            .assign(filingDate=lambda d: pd.to_datetime(d["filingDate"]))
            .reset_index(drop=True)
        )

    def company_facts(self, cik: str) -> dict:
        """XBRL "company facts": structured financials straight from the filings — no parsing."""
        return self._get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json")

    def annual_revenue(self, cik: str) -> pd.DataFrame:
        """Annual revenue from 10-K XBRL facts, deduplicated by period end."""
        facts = self.company_facts(cik)
        return (
            pd.DataFrame(facts["facts"]["us-gaap"]["Revenues"]["units"]["USD"])
            .query("form == '10-K'")
            .loc[:, ["end", "val", "fy"]]
            .assign(end=lambda d: pd.to_datetime(d["end"]))
            .drop_duplicates("end")
            .reset_index(drop=True)
        )
