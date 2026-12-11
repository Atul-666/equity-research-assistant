"""Streamlit dashboard. Run with: streamlit run app.py"""
import streamlit as st

from agent import DISCLAIMER, TITLES, render_markdown, run_agent
from config import COMPANIES
from ingest import ingest_company
from rag import QuotaExhausted, ask, index_company, index_path

st.set_page_config(page_title="AI Equity Research Assistant", page_icon="📈", layout="wide")
st.title("AI Equity Research Assistant")
st.caption("Reports and answers are generated from SEC 10-K filings using RAG and an agent.")


def ensure_ready(ticker, status):
    """Load the saved index. Only downloads and embeds if no index is saved yet."""
    if not index_path(ticker).exists():
        status.write(f"No saved index for {ticker}. Downloading and indexing the 10-K...")
        ingest_company(ticker)
    status.write("Loading the filing index...")
    index_company(ticker)


ticker = st.selectbox(
    "Company",
    list(COMPANIES),
    format_func=lambda t: f"{t}: {COMPANIES[t][0]}",
)

tab_report, tab_ask = st.tabs(["Analyst report", "Ask a question"])

with tab_report:
    if st.button("Generate report", type="primary"):
        with st.status("Running research agent...", expanded=True) as status:
            try:
                ensure_ready(ticker, status)
                report = run_agent(ticker, progress=status.write)
                status.update(label="Report ready", state="complete")
            except QuotaExhausted as err:
                status.update(label="Daily Gemini quota used up", state="error")
                st.error(str(err))
                st.stop()
            except Exception as err:
                status.update(label="Something went wrong", state="error")
                st.error(str(err))
                st.stop()

        for key, title in TITLES.items():
            st.subheader(title)
            st.markdown(report["sections"][key])

        with st.expander("Source excerpts used"):
            for key, excerpts in report["sources"].items():
                st.markdown(f"**{TITLES[key]}**")
                for text in excerpts:
                    st.text(text[:400] + ("..." if len(text) > 400 else ""))

        st.download_button(
            "Download report (.md)",
            data=render_markdown(report),
            file_name=f"{ticker}_report.md",
            mime="text/markdown",
        )
        st.caption(DISCLAIMER)

with tab_ask:
    question = st.text_input("Ask about this company's 10-K", placeholder="What are the main risk factors?")
    if st.button("Ask") and question.strip():
        with st.spinner("Searching the filing..."):
            try:
                ensure_ready(ticker, st)
                answer, excerpts = ask(ticker, question)
            except QuotaExhausted as err:
                st.error(str(err))
                st.stop()
            except Exception as err:
                st.error(str(err))
                st.stop()
        st.markdown(answer)
        with st.expander("Excerpts used"):
            for text in excerpts:
                st.text(text[:400] + ("..." if len(text) > 400 else ""))
