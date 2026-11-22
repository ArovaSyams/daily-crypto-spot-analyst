# 📈 Quant Science v8.0 — Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-04` → `2026-11-21` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Modal Awal → Akhir (Net After-Fee `12.5 bps`):** **`$10,000.00`** → **`$12,605.47`** (`+26.05%`, CAGR `6.01%`)
- **Risk-Adjusted:** `MaxDD -26.43%` | `Calmar 0.23` | `Sharpe 0.38` | `Sortino 0.35` | `Profit Factor 1.17`
- **Statistik Trade:** `170` trade selesai | `Win Rate 51.8%` | Total Fee `$601.65` | Disaring Causal EV<0 (`n≥3`): `9621` sinyal | BTC Stress Haircut: `0.55x` kausal
- **Breakdown Exit:** `TP1 Parsial 87` • `TP2 Penuh 39` • `Trailing Profit 26` • `Breakeven 22` • `Stop-Loss 80` • `Time-Stop 0`
- **Kontributor PnL Terbesar:** `ZEC` ($+1,868.74), `AVAX` ($+1,334.12), `TAO` ($+1,214.75), `NEAR` ($+625.49), `RENDER` ($+390.26)

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `5` bars | Strategi kandidat diuji: `8`
- **Probability of Backtest Overfitting (PBO):** **`33.3%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.43` → Mean OOS `0.08` (Degradasi `81.4%`, Split OOS Positif `60.0%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`
