"""Embed filings once, save the index to index/, and answer questions from it.

The index files are plain JSON (chunks + vectors), so the deployed app can load
them without calling Gemini again. Only new questions need an API call.

Usage:
    python rag.py AAPL                       # load or build the index for Apple
    python rag.py AAPL "Apple's revenue?"    # then ask a question
"""
import json
import os
import sys
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

from config import CHAT_MODEL, DATA_DIR, EMBED_DIM, EMBED_MODEL, INDEX_DIR

load_dotenv()

EMBED_BATCH = 50  # Gemini accepts up to 100 texts per embedding request
_gemini = None
_chroma = None


class QuotaExhausted(RuntimeError):
    """The daily Gemini quota is used up. Retrying won't help until it resets."""


def gemini():
    global _gemini
    if _gemini is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing from .env")
        _gemini = genai.Client(api_key=key)
    return _gemini


def chroma():
    # In-memory store. Persistence is handled by the JSON index files.
    global _chroma
    if _chroma is None:
        _chroma = chromadb.EphemeralClient()
    return _chroma


def _is_rate_limit(err):
    text = str(err)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


def _is_daily_quota(err):
    text = str(err)
    return _is_rate_limit(err) and ("PerDay" in text or "per day" in text.lower())


def _with_retry(fn, tries=5):
    """Retry per-minute rate limits with backoff. Stop at once on the daily quota."""
    for attempt in range(tries):
        try:
            return fn()
        except Exception as err:
            if _is_daily_quota(err):
                raise QuotaExhausted(
                    "Gemini daily quota is used up. It resets daily; try again later, "
                    "or enable billing in Google AI Studio."
                ) from err
            if attempt == tries - 1 or not _is_rate_limit(err):
                raise
            wait = 10 * (2 ** attempt)
            print(f"Rate limited. Waiting {wait}s before retrying...")
            time.sleep(wait)


def embed(texts, task_type):
    """Embed texts. task_type is RETRIEVAL_DOCUMENT or RETRIEVAL_QUERY."""
    def call():
        result = gemini().models.embed_content(
            model=EMBED_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBED_DIM),
        )
        return [e.values for e in result.embeddings]
    return _with_retry(call)


def generate(prompt):
    def call():
        return gemini().models.generate_content(model=CHAT_MODEL, contents=prompt).text
    return _with_retry(call)


def collection_name(ticker):
    return f"{ticker}_10k"


def index_path(ticker):
    return Path(INDEX_DIR) / f"{ticker}.json"


def build_index(ticker):
    """Embed a company's chunks (uses Gemini quota) and save them to index/TICKER.json."""
    data_path = Path(DATA_DIR) / f"{ticker}_chunks.json"
    if not data_path.exists():
        raise FileNotFoundError(f"{data_path} not found. Run ingest.py for {ticker} first.")
    data = json.loads(data_path.read_text(encoding="utf-8"))
    chunks = data["chunks"]

    vectors = []
    for start in range(0, len(chunks), EMBED_BATCH):
        batch = chunks[start:start + EMBED_BATCH]
        vectors += embed(batch, "RETRIEVAL_DOCUMENT")
        print(f"  embedded {min(start + EMBED_BATCH, len(chunks))}/{len(chunks)}")
        time.sleep(1)  # be gentle with the free tier

    out = {
        "ticker": ticker,
        "company": data["company"],
        "filed": data["filed"],
        "dim": EMBED_DIM,
        "chunks": chunks,
        "vectors": [[round(x, 6) for x in v] for v in vectors],
    }
    Path(INDEX_DIR).mkdir(exist_ok=True)
    index_path(ticker).write_text(json.dumps(out), encoding="utf-8")
    return out


def _load_collection(ticker, data):
    client = chroma()
    name = collection_name(ticker)
    try:
        client.delete_collection(name)
    except Exception:
        pass
    col = client.create_collection(name)
    n = len(data["chunks"])
    col.add(
        ids=[f"{ticker}_{i}" for i in range(n)],
        documents=data["chunks"],
        embeddings=data["vectors"],
        metadatas=[{"ticker": ticker, "chunk": i, "filed": data["filed"]} for i in range(n)],
    )
    return col


def index_company(ticker, force=False):
    """Make the company searchable. Uses the saved index if present, no API calls."""
    client = chroma()
    if not force:
        try:
            col = client.get_collection(collection_name(ticker))
            if col.count() > 0:
                return col.count()
        except Exception:
            pass  # not loaded yet

    path = index_path(ticker)
    if path.exists() and not force:
        data = json.loads(path.read_text(encoding="utf-8"))
    else:
        data = build_index(ticker)
    return _load_collection(ticker, data).count()


def retrieve(ticker, query, k=5):
    col = chroma().get_collection(collection_name(ticker))
    vector = embed([query], "RETRIEVAL_QUERY")[0]
    result = col.query(query_embeddings=[vector], n_results=k)
    return result["documents"][0]


def retrieve_many(ticker, queries, k=4):
    """Run several queries and merge the results, dropping duplicates."""
    seen, merged = set(), []
    for q in queries:
        for doc in retrieve(ticker, q, k=k):
            if doc not in seen:
                seen.add(doc)
                merged.append(doc)
    return merged


def ask(ticker, question, k=6):
    """Answer a single question about a company's 10-K."""
    excerpts = retrieve(ticker, question, k=k)
    context = "\n\n---\n\n".join(excerpts)
    prompt = f"""You are a professional equity research analyst.
Answer the question using ONLY the 10-K excerpts below for {ticker}.
Cite specific numbers and fiscal years. If the answer is not in the excerpts,
say so plainly instead of guessing.

10-K EXCERPTS:
{context}

QUESTION: {question}
"""
    return generate(prompt), excerpts


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    ticker = sys.argv[1].upper()
    count = index_company(ticker)
    print(f"{ticker} index holds {count} chunks.")
    if len(sys.argv) > 2:
        answer, _ = ask(ticker, " ".join(sys.argv[2:]))
        print("\n" + answer)
