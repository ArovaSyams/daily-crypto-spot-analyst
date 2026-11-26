# Daily Crypto Spot Analyst — Quant Science v11.4

Shariah-compliant Spot-only quantitative crypto market analyst & 100% virtual `$10,000` real-life simulation engine (`Python stdlib` only, zero external runtime dependencies).

## Core Capabilities (`v11.4.0`)

- **Unified Daily Backtest Parity & Auto-Synced Portfolio Audit (`v11.4.0`):**
  - *Per-Asset & Discovery Backtest Parity:* `_simulate_3tranche_trade` and `run_walk_forward_backtest` (called inside every daily `analyze_asset` and monthly `discover_candidates.py` run) now enforce the exact `v11.3` realism model (`Next-Bar Open[t+1]` execution, `10/25 bps` entry/SL slippage, and pessimistic intra-bar ordering).
  - *Auto-Synced Daily Portfolio Backtest:* Every daily `run_scan()` automatically refreshes `reports/PORTFOLIO_BACKTEST.md` and `data/portfolio_backtest_latest.json` (`auto_portfolio_backtest_in_scan: true`) using the already-fetched 1500D klines with zero extra API requests (`--no-portfolio-backtest` to skip).
- **Institutional Backtest Realism, Rolling-90D Circuit Breaker & Statistical Validation (`v11.3.1`):**
  - *Rolling-90D Drawdown Circuit Breaker (`-10.0%`, `0.50x`):* Replaces the forever-ATH `-5.0%` trap across both live scanner and backtest, boosting realistic `Open[t+1]` + slippage 1500D Net ROI from `+24.27%` to **`+44.70%`** (`CAGR +9.75%`, `Calmar 0.42`, `Sharpe 0.56`, `PSR 86.8%`, `True Sortino 0.83`, `PF 1.27`, `MaxDD -23.19%`, `Ulcer 11.39`) while cutting CB lock time from `76.5%` to `25.2%`.
  - *Next-Bar `Open[t+1]` Execution, Asymmetric Slippage & Pessimistic Intra-Bar Ordering:* Eliminates same-bar close bias and optimistic same-candle `DCA -> TP1` / `TP1 -> TP2` fills, adds `10 bps` market entry / `25 bps` stop-loss slippage, and adds Entry-Regime Trade Autopsy (`BULL_ABOVE_EMA50` / `PULLBACK_EMA200_TO_EMA50` / `FULL_BEAR_BELOW_EMA200`).
  - *True Sortino, PSR, Block Bootstrap 95% CI & Benchmarks:* Adds Bailey & López de Prado Probabilistic Sharpe Ratio (`PSR %`), `Sharpe t-stat`, `Ulcer Index`, deterministic Circular Block Bootstrap 95% CI (`400x`, `20d` blocks), BTC & Equal-Weight Altcoin benchmarks, yearly/regime breakdowns, and hold-aligned `20`-bar embargo CPCV/PBO (`PBO 13.3%`, `LOW_OVERFIT_RISK`).
- **Resilience Hardening & Optimal Portfolio Capacity (`v11.2.1`):**
  - *Empirically Calibrated Portfolio Capacity (`8` slots / `10.0%` Portfolio Heat / `2` per sector):* Unhardcoded `max_portfolio_heat_pct` across live scanner, intraday monitor, and walk-forward backtester, lifting 1500D Net ROI from `+40.63%` to **`+59.26%`** (`CAGR 12.44%`, `Calmar 0.48`, `Sharpe 0.62`, `Sortino 0.59`, `PF 1.31`, `MaxDD -26.04%`, `CPCV PBO 26.7%` with `80%` positive OOS splits) while keeping strict `2`-per-sector left-tail correlation discipline.
  - *Process/Thread-Unique Atomic Writes & `.bak` Corruption Recovery:* Eliminates concurrent `.tmp` collisions across scheduled jobs and automatically restores `watchlist_state.json` / `paper_wallet.json` from `.bak` if a primary file is truncated or corrupted.
  - *Dual-Host Binance Fallback & Fail-Closed Microstructure / Missing-BTC Guards:* Automatic failover across `data-api.binance.vision` and `api.binance.com` for Orderbook, `4H`, and VPIN feeds; rejects entries fail-closed when both Orderbook and `4H` are unavailable or when BTC benchmark telemetry is missing.
  - *Stale Cache (`>24h`) & Degraded Data Blocking + Strict Pure-Spot Cash Guard:* Blocks `<200`-bar degraded histories and `>24h` stale cache fallbacks, enforces strict cash-only spot accounting (`$0` virtual overflow debt), and enforces a homogeneous `7–21` day horizon in `Spearman Rank IC`.

- **Priority-1 Institutional Risk & Microstructure Engines (`v11.0`):**
  - *Garman–Klass Range Volatility & Intraday Stress Sizing (`calc_garman_klass_volatility`):* 14D range-based volatility estimator (`7.4x` statistical efficiency vs close-to-close) and Intraday Stress Ratio (`ISR = sigma_GK / sigma_CC`); applies a defensive `0.80x` sizing haircut when `ISR > 1.30`, reducing 1500D portfolio MaxDD from `-26.00%` to **`-23.11%`** while lifting `Calmar 0.44`, `Sharpe 0.60`, `Sortino 0.55`, `Profit Factor 1.33`, and `Win Rate 53.3%`.
  - *Ledoit–Wolf Analytical Shrinkage & Kritzman Spectral Absorption Ratio (`_ledoit_wolf_shrink_cov`, `calc_spectral_absorption_ratio`):* Stabilizes short-window covariance matrices for **HRP Risk-Parity** and **Mahalanobis Turbulence $D^2$**, and tracks top-2 eigenvalue variance concentration across the altcoin universe (`0.65x` systemic fragility guard when `AR >= 0.72` & `z >= 1.25`).
  - *Distance-Decayed L2 Orderbook Imbalance (`obi_decayed`):* Exponentially distance-weighted 100-level Binance orderbook imbalance ($e^{-100 d_i}$) to filter out distant spoof walls near $\pm 2\%$.
  - *Compact Telegram Portfolio Summary:* Clean mobile-first Telegram digest showing free Cash, Deployed Assets (+ active `%`), Cumulative P/L, and per-asset holdings & `%` P/L.
- **High-Conviction & Regime-Consistent Decision Engines (`v10.0`):**
  - *Active-Regime Conditional EV Matching:* Evaluates each asset's historical walk-forward expectancy specifically inside its active `SMA200` regime (`BULL_ABOVE_SMA200` vs `BEAR_BELOW_SMA200`), rewarding regime-consistent positive EV (`+0.08` Bayesian Bucket 4) and rejecting negative active-regime expectancy (`bt_regime_signals >= 6` and `bt_regime_ev_pct <= -1.0%`).
  - *Composite Conviction Index (`0–100`):* Ranks candidates and Top-3 finalists by combining `45%` Total Score + `35%` 4-Bucket Bayesian Win Probability + `20%` Risk-Adjusted Payoff Asymmetry (`Active-Regime EV * Structural R:R / |CVaR95|` + reversal/BOS catalyst bonuses).
  - *Seller-Exhaustion Pinbar / CLV Reclaim & Causal Backtest Ranking:* Measures daily Close Location Value (`CLV in [-1, +1]`), lower-wick rejection ratio, and `seller_exhaustion_reclaim`, boosting 1500D portfolio walk-forward Net ROI to **`+50.37%`** (`53.0%` Win Rate, `1.34` Profit Factor, `0.62` Sharpe).
  - *Cross-Sectional Market Breadth & Waterfall Tightening:* Tracks universe `% > EMA50`, `% Falling Knife`, and `% Reclaim`, automatically raising minimum required Bayesian Win Probability from `55.0%` to `57.5%` during `BROAD_ALT_WATERFALL` (`>=65%` falling knives).
  - *BTC Flush-Day Resilience Alpha:* Evaluates each altcoin's mean excess return vs BTC across BTC's 5 worst daily drop days in the trailing 30D window (`flush_resilience_pct`, `flush_win_days_5/5`).
  - *4H Micro-Structure Break of Structure (`BULL_BOS_CONFIRMED`):* Detects 4H candle closes breaking above the prior 5-bar 4H swing high accompanied by `>=51.0%` 12h 4H taker-buy ratio.
- **Orthogonal 4-Pillar Quant Architecture (`v9.0`):**
  - *Fundamental:* DeFiLlama `parentProtocol` fee aggregation (`uniswap`, `chainlink`, `layerzero`), nominal `USDT+USDC` fiat mint/burn flow, and `P/F` / `FDV/PF` / `Fee Yield %` valuation.
  - *Teknikal:* `20D` Chaikin Money Flow passive limit-bid absorption (`CMF20`), `1W EMA20` Higher-Low structural state, & Technical Structural `R:R`.
  - *Quantitative:* 2-State log-price Kalman trend filter, `30D` Amihud illiquidity (`%/$1M`), & Fama-MacBeth cross-sectional residual alpha.
  - *Statistics:* `45D` Pure Spot walk-forward horizon with Politis-Romano Circular Block Bootstrap, & 4-Bucket Orthogonal Bayesian probability aggregation ($\rho=0.25$ intra-bucket damping).
- **Microstructure & Liquidity Hard Gates:** Equal-volume `1H` Binance **VPIN Sell Toxicity** (`calc_vpin_toxicity`), **Binance vs Bybit/OKX Cross-Exchange Dispersion** (`fetch_multi_exchange_dispersion`), live orderbook spread/depth, organic DeFiLlama TVL flow, & `4H` waterfall guard.
- **Probabilistic Regime & Volatility Term Structure:** **2-State Gaussian BTC HMM** (`calc_btc_hmm_regime` via Baum-Welch EM), **Realized Vol Cone** (`5D/14D/30D/90D` + `1Y` percentile), & **Causal Out-of-Sample Mahalanobis Turbulence Index**.
- **Institutional Portfolio Risk & Targets:** **López de Prado HRP Risk-Parity** weights (`calc_hrp_portfolio_weights`), **Distribution-Free Conformal TP1/SL Intervals**, **True Quarter-Kelly** sizing, **Left-Tail Crash Correlation**, live dollar-at-risk **Portfolio Heat (`10.0% max`)**, & sector caps (`2/sector`, `8` max active positions).
- **Statistical & Anti-Overfitting Validation:** **Crypto 3-Factor OLS Alpha** (leave-one-out + t-stat), **Benjamini-Hochberg FDR**, **Cross-Sectional Deflated Sharpe Ratio (DSR)**, dynamic OU half-life hold horizon, **Spearman Rank IC** adaptive pillar weights, & **CPCV / PBO** (`C(6,2)=15` purged/embargoed splits).
- **100% Virtual `$10,000` Real-Life Simulation:** Pure Spot exits (`SL 1D-Close`, `TP1`, `TP2`, `ATR Trailing Stop`; Time-Stop auto-sell OFF), realistic `12.5 bps` per-side fees, Day-1+ intraday low limit DCA fills, Bayesian self-calibration, and Telegram reporting.

## Project Structure

```text
daily-crypto-spot-analyst/
├── market_scanner.py                  # Main CLI scanner & virtual simulation engine
├── discover_candidates.py             # Monthly Top-100 external discovery radar
├── DASHBOARD.md                       # Latest live Quant Science dashboard
├── PATCH_NOTES.md                     # Version history changelog (v1.0 -> v11.4.0)
├── README.md                          # Project overview & quick setup
├── config/
│   ├── scanner_config.example.json    # Public template configuration
│   ├── scanner_config.json            # Local runtime config & Telegram secrets (gitignored)
│   └── macro_calendar.json            # Upcoming FOMC & US CPI event calendar
├── state/
│   ├── watchlist_state.json           # Active/closed virtual positions & cooldowns
│   └── paper_wallet.json              # Virtual $10,000 ledger, fees & equity curve
├── data/
│   ├── latest_scan.json               # Raw JSON snapshot from latest universe scan
│   ├── discovery_latest.json          # Structured Monthly Discovery output
│   └── portfolio_backtest_latest.json # Structured 1500D backtest & CPCV/PBO JSON
├── history/
│   └── scans_history.jsonl            # Daily score timeseries for Spearman Rank IC
├── reports/
│   ├── PORTFOLIO_BACKTEST.md          # 1500D portfolio walk-forward & CPCV report
│   ├── DISCOVERY_RADAR.md             # Monthly external discovery & drift report
│   └── YYYY-MM-DD_*.md                # Daily research notes & auto-paper pick summaries
├── tests/
│   ├── __init__.py
│   └── test_scanner.py                # 82 deterministic stdlib unit tests
└── cache/                             # Local API resilience cache (gitignored)
```

## Quick Setup

1. Copy `config/scanner_config.example.json` to `config/scanner_config.json` and optionally add your `telegram_bot_token` and `telegram_chat_id` under `"notifications"`.
2. Run unit tests:
   ```powershell
   python -m unittest discover -s tests -p "test_*.py" -v
   ```
3. Run live market scan or 1500D portfolio backtest + CPCV/PBO audit:
   ```powershell
   python market_scanner.py
   python market_scanner.py --monitor-positions
   python market_scanner.py --backtest-portfolio
   python discover_candidates.py
   ```
