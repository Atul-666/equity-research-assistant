AI-Powered Equity Research Assistant

> Autonomous equity research powered by RAG + Agentic AI | Source: SEC 10-K Filings

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Gemini](https://img.shields.io/badge/Google-Gemini%20API-orange)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20DB-green)

---

## What It Does

This tool automates the equity research workflow that analysts at investment banks perform manually. It fetches real SEC 10-K annual filings, semantically searches financial data using RAG, and autonomously generates professional Buy/Hold/Sell analyst reports — all via an interactive web dashboard.

**Cuts research time from hours to minutes.**

---

## Demo

> Select a company → Click Generate Report → Get a full analyst report in minutes

Supported companies: Apple (AAPL), Microsoft (MSFT), Google (GOOGL), Amazon (AMZN), Tesla (TSLA), Meta (META)

---

## Architecture
```
SEC EDGAR API
      ↓
10-K Filing (200,000+ words)
      ↓
Text Cleaning + Chunking (255 chunks)
      ↓
Gemini Embeddings → ChromaDB Vector DB
      ↓
Semantic Search (RAG)
      ↓
Agentic AI (4-step autonomous research)
      ↓
Buy/Hold/Sell Report → Streamlit Dashboard
```

---

## Features

- **Automated Data Ingestion** — Fetches real 10-K filings directly from SEC EDGAR
- **RAG Pipeline** — Semantically searches 255+ financial chunks using vector embeddings
- **Agentic AI** — Autonomously runs 4 research steps without human intervention
- **Financial Analysis** — Extracts revenue, net income, profit margins, growth rates
- **Risk Assessment** — Identifies top investment risks from official filings
- **Buy/Hold/Sell** — Professional investment recommendation with reasoning
- **Streamlit Dashboard** — Interactive web UI with downloadable reports

---

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.10+ |
| LLM | Google Gemini 2.5 Flash |
| Embeddings | Gemini Embedding 001 |
| Vector Database | ChromaDB |
| Data Source | SEC EDGAR API |
| Dashboard | Streamlit |
| Environment | python-dotenv |

---

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/equity-research-assistant.git
cd equity-research-assistant
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
```

### 3. Install dependencies
```bash
pip install anthropic chromadb sentence-transformers requests beautifulsoup4 pdfplumber streamlit pandas python-dotenv google-genai
```

### 4. Set up API key
Create a `.env` file in the project root:
```
GEMINI_API_KEY=your_gemini_api_key_here
```
Get your free API key at [aistudio.google.com](https://aistudio.google.com)

### 5. Run the dashboard
```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Project Structure
```
equity-research-assistant/
│
├── app.py                  # Streamlit dashboard (main UI)
├── agent.py                # Agentic AI pipeline
├── rag_pipeline.py         # RAG search + answer generation
├── data_ingestion.py       # SEC EDGAR fetching + chunking
├── .env                    # API keys (not uploaded to GitHub)
├── .gitignore              # Files to exclude from GitHub
├── README.md               # This file
│
├── chroma_db/              # Vector database (auto-created)
└── AAPL_chunks.json        # Cached filing chunks (auto-created)
```

---

## Sample Output
```
╔══════════════════════════════════════════════════════════════╗
║         EQUITY RESEARCH REPORT - AAPL                       ║
║         AI-Powered Analysis | Source: SEC 10-K Filing        ║
╚══════════════════════════════════════════════════════════════╝

1. BUSINESS OVERVIEW
Apple Inc. operates as a global technology company across
Americas, Europe, Greater China, Japan, and Asia Pacific...

2. FINANCIAL PERFORMANCE
Net income grew 19.5% from $93,736M (2024) to $112,010M (2025).
Operating income rose consistently at ~8% YoY...

3. RISK ASSESSMENT
Key risks: competitive pressure, cybersecurity threats,
gross margin volatility...

4. INVESTMENT RECOMMENDATION
HOLD — Strong operational performance offset by competitive
headwinds and margin uncertainty...
```

---

## Disclaimer

This tool is built for **educational purposes only** as part of an MBA Business Analytics project. Reports are AI-generated from SEC filings and do not constitute financial advice. Always consult a qualified financial advisor before making investment decisions.

---


---

## 🙏 Acknowledgements

- [SEC EDGAR](https://www.sec.gov/edgar) for providing free access to financial filings
- [Google Gemini](https://aistudio.google.com) for LLM and embedding APIs
- [ChromaDB](https://www.trychroma.com) for the vector database
