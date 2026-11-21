# 📈 Quant Science v8.0 — Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-03` → `2026-11-20` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Modal Awal → Akhir (Net After-Fee `12.5 bps`):** **`$10,000.00`** → **`$10,556.97`** (`+5.57%`, CAGR `1.37%`)
- **Risk-Adjusted:** `MaxDD -35.09%` | `Calmar 0.04` | `Sharpe 0.19` | `Sortino 0.17` | `Profit Factor 1.03`
- **Statistik Trade:** `207` trade selesai | `Win Rate 47.8%` | Total Fee `$708.73`
- **Breakdown Exit:** `TP1 Parsial 99` • `TP2 Penuh 42` • `Trailing Profit 31` • `Breakeven 26` • `Stop-Loss 103` • `Time-Stop 0`
- **Kontributor PnL Terbesar:** `RENDER` ($+1,209.14), `NEAR` ($+1,006.76), `AVAX` ($+937.18), `ZEC` ($+826.76), `ARB` ($+776.37)

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `5` bars | Strategi kandidat diuji: `8`
- **Probability of Backtest Overfitting (PBO):** **`33.3%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.45` → Mean OOS `0.1` (Degradasi `77.8%`, Split OOS Positif `60.0%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`
