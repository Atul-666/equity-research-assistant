import requests
import re
import json

HEADERS = {"User-Agent": "h20250842@pilani.bits-pilani.ac.in"}

def get_10k_url(ticker):
    """Get the latest 10-K filing URL for a company"""
    
    cik_url = "https://data.sec.gov/submissions/CIK0000320193.json"
    
    response = requests.get(cik_url, headers=HEADERS)
    data = response.json()
    
    filings = data['filings']['recent']
    forms = filings['form']
    accession_numbers = filings['accessionNumber']
    
    for i, form in enumerate(forms):
        if form == '10-K':
            accession = accession_numbers[i].replace('-', '')
            cik = '320193'
            index_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/"
            print(f"Found 10-K index: {index_url}")
            return index_url, cik, accession
    
    return None, None, None


def get_filing_text(filing_index_url, cik, accession):
    """Get actual 10-K main document text"""
    
    index_json_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/index.json"
    
    print(f"Fetching index: {index_json_url}")
    response = requests.get(index_json_url, headers=HEADERS)
    print(f"Status: {response.status_code}")
    print(f"Response preview: {response.text[:200]}")
    
    data = response.json()
    
    print("Files in filing:")
    for doc in data['directory']['item']:
        print(f"  {doc['name']} - {doc.get('type', 'N/A')}")
    
    # Find main 10-K document
    main_doc = None
    for doc in data['directory']['item']:
        if doc.get('type') == '10-K':
            main_doc = doc['name']
            break
    
    if not main_doc:
        print("Trying to find htm file...")
        for doc in data['directory']['item']:
            if doc['name'].endswith('.htm') and 'exhibit' not in doc['name'].lower():
                main_doc = doc['name']
                break
    
    if not main_doc:
        print("Could not find main document!")
        return None
    
    doc_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{main_doc}"
    print(f"\nDownloading main doc: {doc_url}")
    
    doc_response = requests.get(doc_url, headers=HEADERS)
    return doc_response.text


def clean_text(raw_html):
    """Remove HTML tags and clean up text"""
    
    clean = re.sub(r'<[^>]+>', ' ', raw_html)
    clean = re.sub(r'\s+', ' ', clean)
    clean = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)\$\%]', '', clean)
    
    return clean.strip()


def chunk_text(text, chunk_size=1000, overlap=100):
    """Split text into overlapping chunks for RAG"""
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    
    print(f"Created {len(chunks)} chunks")
    return chunks


def ingest_company(ticker, company_name):
    """Full pipeline: fetch → clean → chunk"""
    
    print(f"\n{'='*50}")
    print(f"Processing {company_name} ({ticker})")
    print('='*50)
    
    filing_url, cik, accession = get_10k_url(ticker)
    if not filing_url:
        return None
    
    raw_text = get_filing_text(filing_url, cik, accession)
    if not raw_text:
        return None
    
    clean = clean_text(raw_text)
    print(f"\nCleaned text length: {len(clean)} characters")
    
    chunks = chunk_text(clean)
    
    output = {
        "company": company_name,
        "ticker": ticker,
        "chunks": chunks
    }
    
    filename = f"{ticker}_chunks.json"
    with open(filename, "w") as f:
        json.dump(output, f)
    
    print(f"Saved to {filename} ✅")
    return chunks


# Run it!
chunks = ingest_company("AAPL", "Apple")
if chunks:
    print(f"\nSample chunk:\n{chunks[0][:300]}")