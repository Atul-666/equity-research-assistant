"""Build the committed search indexes. Run once per company, then commit index/.

Usage:
    python build_index.py              # all companies not yet indexed
    python build_index.py AAPL MSFT    # specific companies
"""
import sys
from pathlib import Path

from config import COMPANIES, DATA_DIR
from ingest import ingest_company
from rag import build_index, index_path

tickers = [t.upper() for t in sys.argv[1:]] or list(COMPANIES)
for t in tickers:
    if t not in COMPANIES:
        print(f"Skipping {t}: not in config.py")
        continue
    if index_path(t).exists():
        print(f"{t}: index already exists, skipping")
        continue
    if not (Path(DATA_DIR) / f"{t}_chunks.json").exists():
        ingest_company(t)
    out = build_index(t)
    print(f"{t}: saved {len(out['chunks'])} chunks to {index_path(t)}")
