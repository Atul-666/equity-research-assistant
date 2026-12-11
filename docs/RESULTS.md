# Test Results and Notes

Live app: https://equity-research-assistant-f62vfx5tngaf6avpqwhrg5.streamlit.app/

This page records the first runs of the deployed app, what each one produced, and what still needs checking.

## Runs so far

| Company | Action | Output | Status |
|---|---|---|---|
| AAPL (Apple) | Generate report | Business overview, financials, risks, Hold | Ran end to end |
| AAPL (Apple) | Ask: "what are the main risk factors?" | Grouped list of risks with excerpts | Ran end to end |
| MSFT (Microsoft) | Generate report | Business overview, financials, risks, Buy | Ran end to end; see note on net income |
| MSFT (Microsoft) | Ask: "what are the main risk factors?" | Grouped list of risks with excerpts | Ran end to end |
| MSFT (Microsoft) | Download .md | Saved as `examples/MSFT_report_sample.md` | Downloaded |

## Figures reported by the app (not yet checked against the filings)

**Apple (FY2026 10-K, as reported by the app)**
- Total net sales: $478,834M, growth 15% (prior year $416,161M, growth 6%)
- Net income: $132,175M (prior years $112,010M and $93,736M)
- Recommendation: Hold

**Microsoft (FY2026 10-K, as reported by the app)**
- Total revenue: $331,839M, growth 18% (prior year $281,724M)
- Operating income: $155,237M, growth 21% (prior year $128,528M)
- Net income: $133,749M (in the second run; the first run said it was not found)
- Recommendation: Buy

The growth percentages match the figures given. The figures themselves still need checking against the filings on sec.gov.

## Issues found

- **Inconsistent retrieval.** The first Microsoft run said net income "was not found," but a later run reported $133,749M. The same question can return different results, so every figure needs checking.
- **Ratings use text only.** The Buy and Hold ratings come from the filing text. There is no valuation, share price, or cash flow analysis behind them.
- **Q&A answers can be broader than the filing.** The risk list for Microsoft includes items like climate and hardware demand. Check each one against the risk factors section.

## Next steps

- Check the headline figures for Apple and Microsoft on sec.gov.
- Test a third company (for example GOOGL) to confirm ingestion works for all tickers.
- Add a visible note in the app that ratings come from filing text alone.
