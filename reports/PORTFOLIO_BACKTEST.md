# 📈 Quant Science v11.0 — Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-05` → `2026-11-22` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Modal Awal → Akhir (Net After-Fee `12.5 bps`):** **`$10,000.00`** → **`$14,731.87`** (`+47.32%`, CAGR `10.25%`)
- **Risk-Adjusted:** `MaxDD -23.11%` | `Calmar 0.44` | `Sharpe 0.6` | `Sortino 0.55` | `Profit Factor 1.33`
- **Statistik Trade:** `167` trade selesai | `Win Rate 53.3%` | Total Fee `$577.69` | Disaring Causal EV<0 (`n≥3`): `11138` sinyal | BTC Stress Haircut: `0.55x` • GK ISR>1.30 Haircut: `0.80x`
- **Breakdown Exit:** `TP1 Parsial 89` • `TP2 Penuh 42` • `Trailing Profit 29` • `Breakeven 18` • `Stop-Loss 76` • `Time-Stop 0`
- **Kontributor PnL Terbesar:** `ZEC` ($+1,981.39), `XLM` ($+1,414.94), `TAO` ($+1,064.81), `BCH` ($+697.94), `NEAR` ($+571.72)

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `5` bars | Strategi kandidat diuji: `8`
- **Probability of Backtest Overfitting (PBO):** **`33.3%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.42` → Mean OOS `0.11` (Degradasi `73.8%`, Split OOS Positif `60.0%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`
