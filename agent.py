"""Step 3: an agent that researches a company in four steps and writes a report.

Usage:
    python agent.py AAPL
"""
import sys
from datetime import date
from pathlib import Path

from config import COMPANIES, REPORT_DIR
from rag import generate, retrieve_many

DISCLAIMER = (
    "AI-generated from SEC 10-K filings for educational purposes only. "
    "Not financial advice. Verify every figure against the original filing."
)

TITLES = {
    "business_overview": "1. Business Overview",
    "financial_performance": "2. Financial Performance",
    "risk_assessment": "3. Risk Assessment",
    "investment_recommendation": "4. Investment Recommendation",
}

# Each section runs several searches so that related figures are not missed.
# The old version used one query per section, which is why revenue was missing.
RESEARCH = {
    "business_overview": {
        "queries": [
            "business overview products and services",
            "segments and geographic operating segments",
        ],
        "instruction": "Write a 3-4 sentence business overview: what the company does and its market position.",
    },
    "financial_performance": {
        "queries": [
            "total net sales revenue compared to prior year",
            "net income operating income fiscal year results",
            "gross margin percentage",
        ],
        "instruction": (
            "Write a 3-4 sentence analysis of financial performance. Include total revenue, "
            "net income and growth rates with fiscal years."
        ),
    },
    "risk_assessment": {
        "queries": [
            "risk factors competition",
            "cybersecurity and data privacy risks",
            "regulatory legal and supply chain risks",
        ],
        "instruction": "Write a 3-4 sentence risk assessment naming the top three risks an investor should know.",
    },
}


def _research_section(key, ticker, company, progress):
    spec = RESEARCH[key]
    excerpts = retrieve_many(ticker, spec["queries"], k=4)
    context = "\n\n---\n\n".join(excerpts)
    prompt = f"""You are a professional equity research analyst writing about {company} ({ticker}).
Use ONLY the 10-K excerpts below. {spec['instruction']}
If a figure is not in the excerpts, say it was not found in the retrieved text rather than estimating.

10-K EXCERPTS:
{context}
"""
    progress(f"  retrieved {len(excerpts)} excerpts, writing...")
    return generate(prompt), excerpts


def run_agent(ticker, progress=print):
    """Run the four-step research loop and return a report dictionary."""
    company, _ = COMPANIES[ticker]
    sections, sources = {}, {}

    for i, key in enumerate(["business_overview", "financial_performance", "risk_assessment"], 1):
        progress(f"Step {i}/4: {TITLES[key][3:]}")
        sections[key], sources[key] = _research_section(key, ticker, company, progress)

    progress("Step 4/4: Investment recommendation")
    summary = "\n\n".join(f"{TITLES[k]}\n{sections[k]}" for k in
                          ["business_overview", "financial_performance", "risk_assessment"])
    prompt = f"""Based on these sections of {company}'s 10-K analysis, give a Buy, Hold or Sell
recommendation with three clear reasons. Then name one limitation of relying only on a 10-K.

{summary}
"""
    sections["investment_recommendation"] = generate(prompt)

    return {
        "ticker": ticker,
        "company": company,
        "generated": date.today().isoformat(),
        "sections": sections,
        "sources": sources,
    }


def render_markdown(report):
    lines = [
        f"# Equity Research Report: {report['company']} ({report['ticker']})",
        f"Generated {report['generated']} | Source: SEC 10-K filing",
        "",
    ]
    for key, title in TITLES.items():
        lines += [f"## {title}", "", report["sections"][key], ""]
    lines += ["---", f"*{DISCLAIMER}*", ""]
    return "\n".join(lines)


def save_report(report):
    Path(REPORT_DIR).mkdir(exist_ok=True)
    path = Path(REPORT_DIR) / f"{report['ticker']}_report.md"
    path.write_text(render_markdown(report), encoding="utf-8")
    return path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    t = sys.argv[1].upper()
    report = run_agent(t)
    path = save_report(report)
    print(render_markdown(report))
    print(f"Saved to {path}")
