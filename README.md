# AI-Powered Equity Research Assistant

An end-to-end pipeline that downloads SEC 10-K annual reports, indexes them for retrieval (RAG), and uses a four-step agent to write an analyst-style report with a Buy/Hold/Sell view. It runs in a Streamlit dashboard.

Covered companies: Apple (AAPL), Microsoft (MSFT), Alphabet (GOOGL), Amazon (AMZN), Tesla (TSLA), Meta (META).

## How it works

```
SEC EDGAR 10-K ──► ingest.py ──► data/*.json ──► rag.py ──► chroma_db/
                                                     │
                                  agent.py (4 steps) ◄┤
                                                     ▼
                                  reports/*.md   and   app.py (Streamlit)
```

1. **Ingest** (`ingest.py`): gets each company's latest 10-K from the SEC submissions feed, strips HTML and hidden XBRL metadata, and splits the text into 1,000-character chunks with 150-character overlap.
2. **Index and retrieve** (`rag.py`): embeds the chunks with Gemini (`gemini-embedding-001`), stores them in ChromaDB, and retrieves the most relevant chunks for a query. It also answers free-form questions.
3. **Agent** (`agent.py`): runs three research steps (business overview, financial performance, risks), each with several searches, then writes a recommendation from those findings.
4. **Dashboard** (`app.py`): choose a company, generate the report, read the source excerpts, download the report, or ask questions.

## Setup

Requires Python 3.10 or newer.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then edit .env
```

Edit `.env`:

- `GEMINI_API_KEY`: from Google AI Studio.
- `SEC_USER_AGENT`: your name and email. The SEC blocks requests without one.

Check the key:

```bash
python test_setup.py
```

## Run

Option A, command line:

```bash
python ingest.py              # download and chunk all six 10-Ks (about 1-2 minutes)
python rag.py AAPL            # build the Apple index (can take a few minutes on the free tier)
python rag.py AAPL "What are Apple's main risks?"
python agent.py AAPL          # write reports/AAPL_report.md
```

Option B, dashboard:

```bash
streamlit run app.py
```

The dashboard downloads and indexes a company the first time you select it, so the first run takes longer.

## Notes and limits

- **Free-tier rate limits.** Gemini's free tier limits requests per minute. The code retries with backoff, but a full six-company index can take a while.
- **Text only.** The pipeline reads the 10-K text. It does not use market prices, earnings calls or analyst estimates.
- **Financial tables.** Numbers in HTML tables are flattened into text, so some figures can be missed or split across chunks. Always check numbers against the filing.
- **Not financial advice.** The recommendation is a learning exercise built from one document. It is not a trading signal.

## Project files

| File | Purpose |
|---|---|
| `config.py` | Companies, CIKs, chunk sizes, model names |
| `ingest.py` | SEC download, cleaning, chunking |
| `rag.py` | Embeddings, ChromaDB indexing, retrieval, Q&A |
| `agent.py` | Four-step research agent and report writer |
| `app.py` | Streamlit dashboard |
| `test_setup.py` | Checks the Gemini key |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for your keys |

## Saved indexes and the Gemini quota

Embedding a filing costs Gemini quota, so each company's index is saved as a JSON file in `index/`. The deployed app loads these files and makes no embedding calls until you ask a question or generate a report.

To build the indexes once, run `python build_index.py` and commit the `index/` folder. Each company needs its filing downloaded and embedded, so run this when your quota has reset. Build one or two companies at a time if the quota is limited.

If the daily Gemini quota runs out, the app shows a message and stops. Wait for the quota to reset, or enable billing in Google AI Studio.
