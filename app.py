import streamlit as st
import json
import os
import time
import requests
import re
import chromadb
from google import genai
from dotenv import load_dotenv

load_dotenv()

# ── Setup ──────────────────────────────────────────
st.set_page_config(
    page_title="AI Equity Research Assistant",
    page_icon="📈",
    layout="wide"
)

chroma_client = chromadb.PersistentClient(path="./chroma_db")
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

HEADERS = {"User-Agent": "h20250842@pilani.bits-pilani.ac.in"}

COMPANY_CIK = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "GOOGL": "0001652044",
    "AMZN": "0001018724",
    "TSLA": "0001318605",
    "META": "0001326801"
}


# ── Helper Functions ───────────────────────────────
def get_embeddings(texts):
    result = gemini_client.models.embed_content(
        model="models/gemini-embedding-001",
        contents=texts
    )
    return [e.values for e in result.embeddings]


def clean_text(raw_html):
    clean = re.sub(r'<[^>]+>', ' ', raw_html)
    clean = re.sub(r'\s+', ' ', clean)
    clean = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)\$\%]', '', clean)
    return clean.strip()


def chunk_text(text, chunk_size=1000, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start+chunk_size])
        start = start + chunk_size - overlap
    return chunks


def is_already_stored(ticker):
    try:
        chroma_client.get_collection(f"{ticker}_10k")
        return True
    except:
        return False


def ingest_company(ticker, progress_bar, status_text):
    """Fetch, process and store 10-K filing"""

    cik = COMPANY_CIK[ticker]
    cik_clean = cik.lstrip('0')

    status_text.text("📥 Fetching SEC filing...")
    progress_bar.progress(10)

    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    response = requests.get(url, headers=HEADERS)
    data = response.json()

    filings = data['filings']['recent']
    accession = None
    for i, form in enumerate(filings['form']):
        if form == '10-K':
            accession = filings['accessionNumber'][i].replace('-', '')
            break

    if not accession:
        return False

    status_text.text("📄 Downloading 10-K document...")
    progress_bar.progress(25)

    index_json_url = f"https://www.sec.gov/Archives/edgar/data/{cik_clean}/{accession}/index.json"
    response = requests.get(index_json_url, headers=HEADERS)
    index_data = response.json()

    main_doc = None
    for doc in index_data['directory']['item']:
        if doc.get('type') == '10-K':
            main_doc = doc['name']
            break
    if not main_doc:
        for doc in index_data['directory']['item']:
            if doc['name'].endswith('.htm') and 'exhibit' not in doc['name'].lower():
                main_doc = doc['name']
                break

    if not main_doc:
        return False

    doc_url = f"https://www.sec.gov/Archives/edgar/data/{cik_clean}/{accession}/{main_doc}"
    doc_response = requests.get(doc_url, headers=HEADERS)

    status_text.text("🔄 Processing and chunking text...")
    progress_bar.progress(40)

    clean = clean_text(doc_response.text)
    chunks = chunk_text(clean)

    status_text.text(f"🧠 Embedding {len(chunks)} chunks into vector DB...")
    progress_bar.progress(50)

    try:
        chroma_client.delete_collection(f"{ticker}_10k")
    except:
        pass
    collection = chroma_client.create_collection(f"{ticker}_10k")

    batch_size = 10
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i+batch_size]
        embeddings = get_embeddings(batch)
        ids = [f"{ticker}_chunk_{j}" for j in range(i, i+len(batch))]
        collection.add(documents=batch, embeddings=embeddings, ids=ids)
        progress = 50 + int((i / len(chunks)) * 40)
        progress_bar.progress(progress)
        status_text.text(f"🧠 Embedding chunks {i}/{len(chunks)}...")
        time.sleep(7)

    progress_bar.progress(100)
    status_text.text("✅ Done!")
    return True


def search_filing(query, ticker):
    time.sleep(2)
    result = gemini_client.models.embed_content(
        model="models/gemini-embedding-001",
        contents=[query]
    )
    question_embedding = result.embeddings[0].values
    collection = chroma_client.get_collection(f"{ticker}_10k")
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=4
    )
    return "\n\n".join(results['documents'][0])


def generate_section(section, context, company_name):
    time.sleep(3)
    prompts = {
        "business_overview": f"Write a 3-4 sentence professional business overview of {company_name} based on this 10-K data. Focus on what the company does and its market position. Data: {context}",
        "financial_performance": f"Write a 3-4 sentence analysis of {company_name}'s financial performance based on this 10-K data. Include specific revenue numbers and growth rates. Data: {context}",
        "risk_assessment": f"Write a 3-4 sentence risk assessment for {company_name} based on this 10-K data. Highlight top 3 risks an investor should know. Data: {context}",
        "investment_recommendation": f"Based on this data, provide a professional buy/hold/sell recommendation for {company_name} with 3 clear reasons. Data: {context}"
    }
    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompts[section]
    )
    return response.text


def run_agent(ticker, company_name):
    """Run the full research agent"""
    report = {}

    with st.status("🤖 Agent is researching...", expanded=True) as status:
        st.write("📊 Researching business overview...")
        data = search_filing("business segments products services revenue streams", ticker)
        report['business_overview'] = generate_section("business_overview", data, company_name)

        st.write("💰 Analyzing financial performance...")
        data = search_filing("total revenue net income earnings profit growth fiscal year", ticker)
        report['financial_performance'] = generate_section("financial_performance", data, company_name)

        st.write("⚠️ Assessing risks...")
        data = search_filing("risk factors competition regulatory cybersecurity", ticker)
        report['risk_assessment'] = generate_section("risk_assessment", data, company_name)

        st.write("🎯 Generating investment recommendation...")
        all_context = f"Business: {report['business_overview']} Financials: {report['financial_performance']} Risks: {report['risk_assessment']}"
        report['investment_recommendation'] = generate_section("investment_recommendation", all_context, company_name)

        status.update(label="✅ Research complete!", state="complete")

    return report


# ── UI ─────────────────────────────────────────────
st.title("📈 AI Equity Research Assistant")
st.markdown("*Powered by RAG + Agentic AI | Source: SEC 10-K Filings*")
st.divider()

# Sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    st.markdown("**Supported Companies:**")
    for ticker, cik in COMPANY_CIK.items():
        stored = "✅" if is_already_stored(ticker) else "⬜"
        st.markdown(f"{stored} {ticker}")
    
    st.divider()
    st.markdown("**How it works:**")
    st.markdown("1. Select a company")
    st.markdown("2. Click Analyze")
    st.markdown("3. AI fetches SEC filing")
    st.markdown("4. RAG retrieves relevant data")
    st.markdown("5. Agent writes analyst report")

# Main area
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("🔍 Select Company")
    
    ticker = st.selectbox(
        "Choose a company:",
        options=list(COMPANY_CIK.keys()),
        format_func=lambda x: {
            "AAPL": "🍎 Apple (AAPL)",
            "MSFT": "🪟 Microsoft (MSFT)",
            "GOOGL": "🔍 Google (GOOGL)",
            "AMZN": "📦 Amazon (AMZN)",
            "TSLA": "⚡ Tesla (TSLA)",
            "META": "👤 Meta (META)"
        }[x]
    )
    
    company_names = {
        "AAPL": "Apple Inc.",
        "MSFT": "Microsoft Corporation",
        "GOOGL": "Alphabet Inc.",
        "AMZN": "Amazon.com Inc.",
        "TSLA": "Tesla Inc.",
        "META": "Meta Platforms Inc."
    }
    company_name = company_names[ticker]
    
    already_stored = is_already_stored(ticker)
    
    if already_stored:
        st.success(f"✅ {ticker} data already loaded!")
    else:
        st.warning(f"⚠️ {ticker} needs to be fetched first (~10 mins)")
    
    analyze_btn = st.button("🚀 Generate Report", type="primary", use_container_width=True)
    
    if not already_stored and analyze_btn:
        st.subheader("📥 Loading Data...")
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        success = ingest_company(ticker, progress_bar, status_text)
        
        if not success:
            st.error("Failed to fetch filing. Try another company.")
            st.stop()

with col2:
    if analyze_btn:
        st.subheader(f"📋 Analyst Report — {company_name}")
        
        report = run_agent(ticker, company_name)
        
        # Display report sections
        with st.expander("🏢 Business Overview", expanded=True):
            st.write(report['business_overview'])
        
        with st.expander("💰 Financial Performance", expanded=True):
            st.write(report['financial_performance'])
        
        with st.expander("⚠️ Risk Assessment", expanded=True):
            st.write(report['risk_assessment'])
        
        with st.expander("🎯 Investment Recommendation", expanded=True):
            rec_text = report['investment_recommendation']
            
            if "BUY" in rec_text.upper():
                st.success("🟢 " + rec_text)
            elif "SELL" in rec_text.upper():
                st.error("🔴 " + rec_text)
            else:
                st.warning("🟡 " + rec_text)
        
        # Download button
        full_report = f"""
EQUITY RESEARCH REPORT - {ticker}
AI-Powered Analysis | Source: SEC 10-K Filing
{'='*60}

COMPANY: {company_name}

1. BUSINESS OVERVIEW
{report['business_overview']}

2. FINANCIAL PERFORMANCE
{report['financial_performance']}

3. RISK ASSESSMENT
{report['risk_assessment']}

4. INVESTMENT RECOMMENDATION
{report['investment_recommendation']}

{'='*60}
DISCLAIMER: AI-generated from SEC filings. Not financial advice.
"""
        
        st.download_button(
            label="📥 Download Report",
            data=full_report,
            file_name=f"{ticker}_research_report.txt",
            mime="text/plain"
        )
    
    else:
        st.info("👈 Select a company and click **Generate Report** to start!")
        st.markdown("""
        ### What this tool does:
        - 📥 Fetches real SEC 10-K annual filings
        - 🧠 Uses RAG to find relevant financial data  
        - 🤖 AI agent writes professional analyst reports
        - 🎯 Gives Buy/Hold/Sell recommendation
        
        ### Tech Stack:
        - **RAG Pipeline** — ChromaDB + Gemini Embeddings
        - **Agentic AI** — Multi-step autonomous research
        - **Data Source** — SEC EDGAR (official filings)
        - **LLM** — Google Gemini 2.5 Flash
        """)