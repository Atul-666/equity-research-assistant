import json
import os
import time
from dotenv import load_dotenv
import chromadb
from google import genai

load_dotenv()

chroma_client = chromadb.PersistentClient(path="./chroma_db")
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# ── TOOLS ─────────────────────────────────────────
def search_filing(query, ticker="AAPL"):
    """Tool 1: Search the 10-K filing for relevant information"""
    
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
    
    chunks = results['documents'][0]
    return "\n\n".join(chunks)


def calculate_metrics(revenue, net_income, prev_revenue=None):
    """Tool 2: Calculate key financial metrics"""
    
    metrics = {}
    
    # Profit margin
    if revenue and net_income:
        metrics['profit_margin'] = round((net_income / revenue) * 100, 2)
    
    # Revenue growth
    if prev_revenue and revenue:
        metrics['revenue_growth'] = round(((revenue - prev_revenue) / prev_revenue) * 100, 2)
    
    return metrics


def generate_report_section(section_name, context, ticker):
    """Tool 3: Generate a specific section of the analyst report"""
    
    time.sleep(3)
    
    prompts = {
        "business_overview": f"""Based on this 10-K data, write a 3-4 sentence professional 
        business overview of {ticker}. Focus on what the company does and its market position.
        Data: {context}""",
        
        "financial_performance": f"""Based on this 10-K data, write a 3-4 sentence analysis 
        of {ticker}'s financial performance. Include specific revenue numbers and growth rates.
        Data: {context}""",
        
        "risk_assessment": f"""Based on this 10-K data, write a 3-4 sentence risk assessment 
        for {ticker}. Highlight the top 3 risks an investor should know.
        Data: {context}""",
        
        "investment_recommendation": f"""Based on this 10-K data, provide a professional 
        buy/hold/sell recommendation for {ticker} with 3 clear reasons.
        Data: {context}"""
    }
    
    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompts[section_name]
    )
    
    return response.text


# ── AGENT ─────────────────────────────────────────
def run_agent(ticker, company_name):
    """
    Agentic loop - autonomously researches and generates full analyst report
    """
    
    print(f"\n{'='*60}")
    print(f"EQUITY RESEARCH AGENT - {company_name} ({ticker})")
    print('='*60)
    print("Agent starting autonomous research...\n")
    
    report = {}
    
    # Step 1: Business Overview
    print("📊 Step 1/4: Researching business overview...")
    business_data = search_filing("business segments products services revenue streams", ticker)
    report['business_overview'] = generate_report_section("business_overview", business_data, company_name)
    print("  ✅ Done")
    
    # Step 2: Financial Performance
    print("💰 Step 2/4: Analyzing financial performance...")
    financial_data = search_filing("total revenue net income earnings profit growth fiscal year", ticker)
    report['financial_performance'] = generate_report_section("financial_performance", financial_data, company_name)
    print("  ✅ Done")
    
    # Step 3: Risk Assessment
    print("⚠️  Step 3/4: Assessing risks...")
    risk_data = search_filing("risk factors competition regulatory cybersecurity market", ticker)
    report['risk_assessment'] = generate_report_section("risk_assessment", risk_data, company_name)
    print("  ✅ Done")
    
    # Step 4: Investment Recommendation
    print("🎯 Step 4/4: Generating investment recommendation...")
    all_context = f"""
    Business: {report['business_overview']}
    Financials: {report['financial_performance']}
    Risks: {report['risk_assessment']}
    """
    report['investment_recommendation'] = generate_report_section("investment_recommendation", all_context, company_name)
    print("  ✅ Done")
    
    # Generate final report
    final_report = format_report(report, company_name, ticker)
    
    # Save report
    filename = f"{ticker}_analyst_report.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(final_report)
    
    print(f"\n✅ Report saved to {filename}")
    print("\n" + final_report)
    
    return final_report


def format_report(report, company_name, ticker):
    """Format the final analyst report"""
    
    return f"""
╔══════════════════════════════════════════════════════════════╗
║         EQUITY RESEARCH REPORT - {ticker:<10}               ║
║         AI-Powered Analysis | Source: SEC 10-K Filing        ║
╚══════════════════════════════════════════════════════════════╝

COMPANY: {company_name}
TICKER:  {ticker}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. BUSINESS OVERVIEW
━━━━━━━━━━━━━━━━━━━━
{report['business_overview']}

2. FINANCIAL PERFORMANCE
━━━━━━━━━━━━━━━━━━━━━━━━
{report['financial_performance']}

3. RISK ASSESSMENT
━━━━━━━━━━━━━━━━━━
{report['risk_assessment']}

4. INVESTMENT RECOMMENDATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{report['investment_recommendation']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DISCLAIMER: This report is AI-generated from SEC filings for 
educational purposes only. Not financial advice.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


# ── Run the agent ──────────────────────────────────
if __name__ == "__main__":
    run_agent("AAPL", "Apple Inc.")