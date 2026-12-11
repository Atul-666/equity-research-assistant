"""Step 2: embed chunks into ChromaDB and answer questions with retrieved context.

Usage:
    python rag.py AAPL                       # build the index for Apple (run after ingest.py)
    python rag.py AAPL "Apple's revenue?"    # index if needed, then ask a question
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

from config import CHAT_MODEL, CHROMA_DIR, DATA_DIR, EMBED_MODEL

load_dotenv()

_gemini = None
_chroma = None
EMBED_BATCH = 50  # Gemini accepts up to 100 texts per embedding request


def gemini():
    global _gemini
    if _gemini is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing from .env")
        _gemini = genai.Client(api_key=key)
    return _gemini


def chroma():
    global _chroma
    if _chroma is None:
        _chroma = chromadb.PersistentClient(path=CHROMA_DIR)
    return _chroma


def _is_rate_limit(err):
    text = str(err)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


def _with_retry(fn, tries=5):
    """Retry on Gemini free-tier rate limits with exponential backoff."""
    for attempt in range(tries):
        try:
            return fn()
        except Exception as err:
            if attempt == tries - 1 or not _is_rate_limit(err):
                raise
            wait = 10 * (2 ** attempt)
            print(f"Rate limited. Waiting {wait}s before retrying...")
            time.sleep(wait)


def embed(texts, task_type):
    """Embed a list of texts. task_type is RETRIEVAL_DOCUMENT or RETRIEVAL_QUERY."""
    def call():
        result = gemini().models.embed_content(
            model=EMBED_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        return [e.values for e in result.embeddings]
    return _with_retry(call)


def generate(prompt):
    def call():
        return gemini().models.generate_content(model=CHAT_MODEL, contents=prompt).text
    return _with_retry(call)


def collection_name(ticker):
    return f"{ticker}_10k"


def index_company(ticker, force=False):
    """Embed a company's chunks into ChromaDB. Skips work if already indexed."""
    name = collection_name(ticker)
    client = chroma()

    if not force:
        try:
            existing = client.get_collection(name)
            if existing.count() > 0:
                return existing.count()
        except Exception:
            pass  # collection does not exist yet

    try:
        client.delete_collection(name)
    except Exception:
        pass
    col = client.create_collection(name)

    data_path = Path(DATA_DIR) / f"{ticker}_chunks.json"
    if not data_path.exists():
        raise FileNotFoundError(f"{data_path} not found. Run ingest.py for {ticker} first.")
    data = json.loads(data_path.read_text(encoding="utf-8"))
    chunks = data["chunks"]

    for start in range(0, len(chunks), EMBED_BATCH):
        batch = chunks[start:start + EMBED_BATCH]
        vectors = embed(batch, "RETRIEVAL_DOCUMENT")
        col.add(
            ids=[f"{ticker}_{start + i}" for i in range(len(batch))],
            documents=batch,
            embeddings=vectors,
            metadatas=[{"ticker": ticker, "chunk": start + i, "filed": data["filed"]}
                       for i in range(len(batch))],
        )
        print(f"  indexed {min(start + EMBED_BATCH, len(chunks))}/{len(chunks)}")
        time.sleep(1)  # be gentle with the free tier

    return col.count()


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
