"""Shared settings for the equity research assistant."""

# ticker -> (company name, SEC CIK, zero-padded to 10 digits)
COMPANIES = {
    "AAPL": ("Apple Inc.", "0000320193"),
    "MSFT": ("Microsoft Corp.", "0000789019"),
    "GOOGL": ("Alphabet Inc.", "0001652044"),
    "AMZN": ("Amazon.com Inc.", "0001018724"),
    "TSLA": ("Tesla Inc.", "0001318605"),
    "META": ("Meta Platforms Inc.", "0001326801"),
}

CHUNK_SIZE = 1000       # characters per chunk
CHUNK_OVERLAP = 150     # characters shared between neighbouring chunks

EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 768         # smaller vectors = smaller index files
CHAT_MODEL = "gemini-2.5-flash"

DATA_DIR = "data"       # raw cleaned chunks (not committed)
INDEX_DIR = "index"     # prebuilt vector indexes (committed, so no re-embedding)
REPORT_DIR = "reports"  # saved analyst reports
