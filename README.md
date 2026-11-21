# Daily Crypto Spot Analyst — Quant Science v8.0

Shariah-compliant Spot-only quantitative crypto market analyst & 100% virtual `$10,000` real-life simulation engine (`Python stdlib` only, zero external runtime dependencies).

## Core Capabilities (`v8.0.0`)

- **Microstructure & Liquidity Hard Gates:** Equal-volume `1H` Binance **VPIN Sell Toxicity** (`calc_vpin_toxicity`), **Binance vs Bybit/OKX Cross-Exchange Dispersion** (`fetch_multi_exchange_dispersion`), live orderbook spread/depth, organic DeFiLlama TVL flow, & `4H` waterfall guard.
- **Probabilistic Regime & Volatility Term Structure:** **2-State Gaussian BTC HMM** (`calc_btc_hmm_regime` via Baum-Welch EM), **Realized Vol Cone** (`5D/14D/30D/90D` + `1Y` percentile), & **Causal Out-of-Sample Mahalanobis Turbulence Index**.
- **Institutional Portfolio Risk & Targets:** **López de Prado HRP Risk-Parity** weights (`calc_hrp_portfolio_weights`), **Distribution-Free Conformal TP1/SL Intervals** (`calc_conformal_price_intervals`), **True Quarter-Kelly** sizing, **Left-Tail Crash Correlation**, live dollar-at-risk **Portfolio Heat (`6.0% max`)**, & sector caps.
- **Statistical & Anti-Overfitting Validation:** **Crypto 3-Factor OLS Alpha** (leave-one-out + t-stat), **Benjamini-Hochberg FDR**, **Cross-Sectional Deflated Sharpe Ratio (DSR)**, dynamic OU half-life hold horizon, **Spearman Rank IC** adaptive pillar weights, & **CPCV / PBO** (`C(6,2)=15` purged/embargoed splits).
- **100% Virtual `$10,000` Real-Life Simulation:** Realistic `12.5 bps` per-side fees, Day-1+ intraday low limit DCA fills, breakeven stop move after partial TP1, ATR profit-lock trailing stops, Bayesian self-calibration, and Telegram reporting.

## Quick Setup

1. Copy `scanner_config.example.json` to `scanner_config.json` and optionally add your `telegram_bot_token` and `telegram_chat_id` under `"notifications"`.
2. Run unit tests:
   ```bash
   python -m unittest discover -p "test_*.py" -v
   ```
3. Run live market scan or 1500D portfolio backtest + CPCV/PBO audit:
   ```bash
   python market_scanner.py
   python market_scanner.py --monitor-positions
   python market_scanner.py --backtest-portfolio
   python discover_candidates.py
   ```
