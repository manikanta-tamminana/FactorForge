# Decision 0004: daily-bar execution and risk assumptions

Status: accepted for MVP.

Signals calculated using a session close queue an order for the next observed open. Orders at the final observed close remain unfilled. A stop crossed by a daily low fills at the stop with adverse slippage unless the opening price is worse, in which case the opening price is used. A stop takes precedence over the close signal. Daily bars cannot establish exact intraday sequence. Sizing is bounded by cash and a per-trade NAV risk budget. Commission and slippage are charged on fills. A daily target blocks new entries when the target is already reached at the next open, and an overall peak-to-trough drawdown breaker latches and exits at the next available open. Gaps, liquidity, market impact and real execution may make losses larger.
