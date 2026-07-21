"""FOMC minutes and statements — monetary-policy text from the Fed's own site.

Two eras, two access paths:
  - pre-1993: scanned/served as PDFs -> download, extract with pdfplumber,
    then repair the line breaks PDFs leave behind (see `quantdata.text`).
  - 1993-present: HTML -> requests + BeautifulSoup, take the article text.
"""
from __future__ import annotations

import pandas as pd

from ..text import TextCorpus, merge_hyphen_splits, merge_splitted_words


class FOMCLibrary:
    """Fetch FOMC statements/minutes into a TextCorpus."""

    def __init__(self, user_agent: str = "quant-data-toolkit", timeout: int = 60):
        self.user_agent = user_agent
        self.timeout = timeout

    def _fetch(self, url: str):
        import requests
        resp = requests.get(url, headers={"User-Agent": self.user_agent}, timeout=self.timeout)
        resp.raise_for_status()
        return resp

    def statement_from_pdf(self, url: str) -> str:
        """Download a Fed PDF and return repaired plain text."""
        import io
        import pdfplumber

        resp = self._fetch(url)
        with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
            raw = "\n".join(
                page.extract_text(x_tolerance=0.5, y_tolerance=0.5) or "" for page in pdf.pages
            )
        return merge_splitted_words(merge_hyphen_splits(raw))

    def statement_from_html(self, url: str) -> str:
        """Grab the article text of a press-release page directly."""
        from bs4 import BeautifulSoup

        html = self._fetch(url).text
        soup = BeautifulSoup(html, "lxml")
        article = soup.find("div", {"id": "article"}) or soup
        return "\n".join(p.get_text(" ", strip=True) for p in article.find_all("p"))

    def corpus(self, documents: list[tuple[str, str]], source: str = "fomc_statement") -> TextCorpus:
        """Fetch a list of (date, url) into a TextCorpus.

        The path is chosen per URL: .pdf -> pdfplumber + repair, else HTML.
        """
        rows = []
        for date, url in documents:
            if url.lower().endswith(".pdf"):
                text = self.statement_from_pdf(url)
            else:
                text = self.statement_from_html(url)
            rows.append({"source": source, "date": date, "text": text, "url": url})
        return TextCorpus.from_raw(pd.DataFrame(rows))
