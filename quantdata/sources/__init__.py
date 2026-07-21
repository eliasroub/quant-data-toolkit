"""Data-source clients. Each returns tidy frames or typed datasets.

Conventions shared by every client:
  - credentials come from the environment or constructor args, never from code;
  - fetch methods return tidy pandas objects (or Dataset subclasses);
  - docstrings carry the vendor-specific traps (adjustment factors, look-ahead,
    rate limits) next to the code that triggers them.

Heavy dependencies (`wrds`, `fredapi`, `pandas_datareader`, `pdfplumber`,
`bs4`, `requests`) are imported lazily inside the clients, so the core library
stays installable without them.
"""
from .databento_client import DatabentoClient
from .edgar import EdgarClient
from .fomc import FOMCLibrary
from .fred import FredClient
from .french import FamaFrenchClient
from .wrds import WRDSClient

__all__ = [
    "DatabentoClient",
    "EdgarClient",
    "FOMCLibrary",
    "FredClient",
    "FamaFrenchClient",
    "WRDSClient",
]
