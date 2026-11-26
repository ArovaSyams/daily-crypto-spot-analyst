# 📈 Quant Science v11.0 — Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-08` → `2026-11-25` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Modal Awal → Akhir (Net After-Fee `12.5 bps`):** **`$10,000.00`** → **`$15,925.82`** (`+59.26%`, CAGR `12.44%`)
- **Risk-Adjusted:** `MaxDD -26.04%` | `Calmar 0.48` | `Sharpe 0.62` | `Sortino 0.59` | `Profit Factor 1.31`
- **Statistik Trade:** `195` trade selesai | `Win Rate 53.3%` | Total Fee `$732.12` | Disaring Causal EV<0 (`n≥3`): `12126` sinyal | BTC Stress Haircut: `0.55x` • GK ISR>1.30 Haircut: `0.80x`
- **Breakdown Exit:** `TP1 Parsial 104` • `TP2 Penuh 46` • `Trailing Profit 36` • `Breakeven 22` • `Stop-Loss 89` • `Time-Stop 0`
- **Kontributor PnL Terbesar:** `TAO` ($+2,461.98), `ZEC` ($+2,072.65), `NEAR` ($+1,015.75), `BCH` ($+783.47), `XLM` ($+763.29)

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `5` bars | Strategi kandidat diuji: `8`
- **Probability of Backtest Overfitting (PBO):** **`26.7%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.59` → Mean OOS `0.43` (Degradasi `27.1%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`
