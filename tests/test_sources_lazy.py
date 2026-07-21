"""Source clients must be importable without their heavy dependencies.

Heavy packages (wrds, fredapi, databento, pandas_datareader, pdfplumber, bs4,
requests) are imported lazily inside constructors/methods — so the core
install stays light and `import quantdata.sources` never crashes. This test
pins that contract.
"""
import importlib

import pytest


@pytest.mark.parametrize("module", [
    "quantdata.sources",
    "quantdata.sources.wrds",
    "quantdata.sources.fred",
    "quantdata.sources.french",
    "quantdata.sources.edgar",
    "quantdata.sources.fomc",
    "quantdata.sources.databento_client",
    "quantdata.sources.samples",
])
def test_source_module_imports_without_heavy_deps(module):
    importlib.import_module(module)


def test_edgar_requires_contact_email():
    from quantdata.sources import EdgarClient
    with pytest.raises(ValueError, match="contact email"):
        EdgarClient("not-an-email")
