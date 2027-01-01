# Three-minute demo script

1. Open the local Research Studio and call out the historical-only banner and the absence of broker connectivity.
2. In Data workspace, select `backend/tests/fixtures/demo_synthetic.csv`. Enter `Deterministic synthetic software fixture` for source and `Synthetic, unadjusted` for adjustment basis. Explain that it covers two calendar years for integration demonstration only and is not market data.
3. Validate the CSV. Point to the symbol, row count, dates, and checksum manifest.
4. Show the five factor cards. Change an entry threshold and run the simulation. Explain that a close-time decision becomes a next-session-open order and that fees, slippage, cash affordability, stops, and drawdown controls are simulated.
5. Walk through NAV, drawdown, benchmark, decision explanations, factor values, and leave-one-factor-out results. Export JSON and CSV.
6. End with limits. A genuine market run requires a lawfully sourced, consistently adjusted dataset and an untouched final test period. A synthetic demo result says nothing about profitability.
