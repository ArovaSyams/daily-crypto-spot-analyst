# 📈 Quant Science v9.0 — Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-04` → `2026-11-21` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Modal Awal → Akhir (Net After-Fee `12.5 bps`):** **`$10,000.00`** → **`$13,720.54`** (`+37.21%`, CAGR `8.29%`)
- **Risk-Adjusted:** `MaxDD -26.91%` | `Calmar 0.31` | `Sharpe 0.49` | `Sortino 0.45` | `Profit Factor 1.25`
- **Statistik Trade:** `164` trade selesai | `Win Rate 50.6%` | Total Fee `$590.48` | Disaring Causal EV<0 (`n≥3`): `10546` sinyal | BTC Stress Haircut: `0.55x` kausal
- **Breakdown Exit:** `TP1 Parsial 83` • `TP2 Penuh 38` • `Trailing Profit 26` • `Breakeven 19` • `Stop-Loss 79` • `Time-Stop 0`
- **Kontributor PnL Terbesar:** `ZEC` ($+1,919.12), `TAO` ($+1,529.55), `AVAX` ($+1,040.09), `BCH` ($+725.88), `NEAR` ($+521.03)

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `5` bars | Strategi kandidat diuji: `8`
- **Probability of Backtest Overfitting (PBO):** **`33.3%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.43` → Mean OOS `0.08` (Degradasi `81.4%`, Split OOS Positif `60.0%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`
