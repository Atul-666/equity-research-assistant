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
| AAPL (Apple) | Second report | Saved as `examples/AAPL_report_sample.md`. Rating is Buy, not Hold | Downloaded |
| GOOGL (Alphabet) | Report | Saved as `examples/GOOGL_report_sample.md`. Rating is Buy | Downloaded |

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
- **Ratings change between runs.** Apple got Hold in the first run and Buy in a later run, from similar figures. Treat the rating as unstable.
- **Two net income figures are close.** Alphabet's FY2025 net income in its report is $132,170M, and Apple's FY2026 net income is $132,175M. That could be coincidence, but it's worth checking on sec.gov.
- **Ratings use text only.** The Buy and Hold ratings come from the filing text. There is no valuation, share price, or cash flow analysis behind them.
- **Q&A answers can be broader than the filing.** The risk list for Microsoft includes items like climate and hardware demand. Check each one against the risk factors section.

## Alphabet (GOOGL), from the sample report

- Revenue: $402,836M for FY2025, +15%
- Net income: $132,170M for FY2025, +32% (prior year $100,118M)
- Recommendation: Buy

## Amazon (AMZN) and Tesla (TSLA), from the sample reports

Generated 2026-12-31. Saved as `examples/AMZN_report_sample.md` and `examples/TSLA_report_sample.md`.
Figures are as reported by the app and not yet checked against the filings. Growth rates match the figures given.

| Item (FY2025) | Amazon | Tesla |
|---|---|---|
| Revenue / net sales | $716,924M, +12% | $94,827M, -2.9% |
| Net income | $77,670M, +31% (rate calculated here; the report did not give it) | $3,855M, -46.1% |
| Recommendation | Buy | Sell (the report also mentions Hold) |

The Tesla rating is hedged: it says Sell, or Hold depending on AI and Robotaxi optimism.

Reports are now saved for five of the six companies. Meta is the one left.

## Next steps

- Check the headline figures for Apple and Microsoft on sec.gov.
- Test a third company (for example GOOGL) to confirm ingestion works for all tickers.
- Add a visible note in the app that ratings come from filing text alone.
