# 📈 Quant Science v8.0 — Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-03` → `2026-11-20` (`1449` hari, `25` aset)
- **Modal Awal → Akhir (Net After-Fee `12.5 bps`):** **`$10,000.00`** → **`$5,942.28`** (`-40.58%`, CAGR `-12.29%`)
- **Risk-Adjusted:** `MaxDD -60.42%` | `Calmar -0.2` | `Sharpe -0.21` | `Sortino -0.17` | `Profit Factor 0.81`
- **Statistik Trade:** `254` trade selesai | `Win Rate 48.8%` | Total Fee `$881.58`
- **Breakdown Exit:** `TP1 Parsial 96` • `TP2 Penuh 37` • `Trailing Profit 30` • `Breakeven 29` • `Stop-Loss 88` • `Time-Stop 65`
- **Kontributor PnL Terbesar:** `NEAR` ($+1,283.27), `TAO` ($+577.11), `BCH` ($+537.04), `XLM` ($+358.18), `TRX` ($+345.75)

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `5` bars | Strategi kandidat diuji: `8`
- **Probability of Backtest Overfitting (PBO):** **`33.3%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.47` → Mean OOS `0.08` (Degradasi `83.0%`, Split OOS Positif `53.3%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`
