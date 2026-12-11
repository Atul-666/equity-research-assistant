"""Step 1: download each company's latest 10-K from SEC EDGAR, clean it, and chunk it.

Usage:
    python ingest.py              # all companies in config.py
    python ingest.py AAPL MSFT    # specific tickers
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from config import COMPANIES, CHUNK_OVERLAP, CHUNK_SIZE, DATA_DIR

load_dotenv()


def _headers():
    # The SEC requires a descriptive User-Agent with a contact email.
    ua = os.getenv("SEC_USER_AGENT")
    if not ua:
        raise RuntimeError(
            "SEC_USER_AGENT is missing. Add it to .env, e.g. "
            "SEC_USER_AGENT=Your Name you@example.com"
        )
    return {"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}


def latest_10k(cik):
    """Find the most recent 10-K for a company using the SEC submissions feed."""
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    resp = requests.get(url, headers=_headers(), timeout=30)
    resp.raise_for_status()
    recent = resp.json()["filings"]["recent"]

    # The feed lists filings newest first, so the first 10-K is the latest.
    for form, accession, document, filed in zip(
        recent["form"], recent["accessionNumber"],
        recent["primaryDocument"], recent["filingDate"],
    ):
        if form == "10-K":
            return {
                "cik": str(int(cik)),
                "accession": accession.replace("-", ""),
                "document": document,
                "filed": filed,
            }
    raise ValueError(f"No 10-K found for CIK {cik}")


def download_filing(info):
    url = (
        f"https://www.sec.gov/Archives/edgar/data/{info['cik']}/"
        f"{info['accession']}/{info['document']}"
    )
    time.sleep(0.2)  # stay well under the SEC's rate limit
    resp = requests.get(url, headers=_headers(), timeout=120)
    resp.raise_for_status()
    return resp.text


def html_to_text(raw_html):
    """Strip markup, hidden XBRL metadata and scripts, and normalise whitespace."""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    # Inline-XBRL filings carry a hidden header full of tags; drop it.
    for tag in soup.find_all(["ix:header"]):
        tag.decompose()
    for tag in soup.find_all(style=re.compile(r"display:\s*none", re.I)):
        tag.decompose()
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def chunk_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Split text into overlapping character windows."""
    step = size - overlap
    return [text[start:start + size] for start in range(0, len(text), step)]


def ingest_company(ticker):
    name, cik = COMPANIES[ticker]
    info = latest_10k(cik)
    text = html_to_text(download_filing(info))
    chunks = chunk_text(text)

    payload = {
        "ticker": ticker,
        "company": name,
        "filed": info["filed"],
        "accession": info["accession"],
        "chunks": chunks,
    }
    Path(DATA_DIR).mkdir(exist_ok=True)
    out = Path(DATA_DIR) / f"{ticker}_chunks.json"
    out.write_text(json.dumps(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    tickers = [t.upper() for t in sys.argv[1:]] or list(COMPANIES)
    for t in tickers:
        if t not in COMPANIES:
            print(f"Skipping {t}: not in config.py")
            continue
        data = ingest_company(t)
        print(f"{t}: {len(data['chunks'])} chunks from 10-K filed {data['filed']}")
