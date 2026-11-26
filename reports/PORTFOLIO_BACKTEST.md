# 📈 Quant Science v11.4 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-08` → `2026-11-25` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0%`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$14,469.70`** (`+44.70%`, CAGR `+9.75%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -23.19%` | `Ulcer 11.39` | `Calmar 0.42` | `Sharpe 0.56` (`t=1.11`, `PSR 86.8%`) | `True Sortino 0.83` | `Profit Factor 1.27`
- **Statistik Trade & Biaya:** `192` trade selesai | `Win Rate 52.1%` | `Avg Hold 19.4d` | `Avg Capital Deployed 21.3%` | Fee `$606.62` • Slippage `$463.13` | Disaring Causal EV<0 (`n≥3`): `13128` • DD Circuit Breaker aktif: `365` hari
- **Breakdown Exit:** `TP1 Parsial 100` • `TP2 Penuh 47` • `Trailing Profit 35` • `Breakeven 18` • `Stop-Loss 90` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -35.54% , +262.76% ]` | Sharpe `[ -0.50 , 1.57 ]` | Tail 95% MaxDD `-50.31%`
- **Kontributor PnL Terbesar:** `TAO` ($+2,332.52), `ZEC` ($+1,220.61), `NEAR` ($+1,175.84), `BCH` ($+601.56), `XRP` ($+534.29)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v11.4 (Net Fee+Slippage)** | **+44.70%** | **+9.75%** | **-23.19%** | **0.42** | **0.56** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +47.94% | +10.36% | -71.60% | 0.14 | 0.48 |
| Bitcoin (BTC Buy & Hold) | +251.01% | +37.20% | -52.97% | 0.70 | 0.92 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`-5.65%`** | `2023`: **`+27.91%`** | `2024`: **`+23.32%`** | `2025`: **`+1.75%`** | `2026`: **`-4.43%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `818` hari):** Cum Return `+179.13%` | Sharpe `2.43`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `631` hari):** Cum Return `-48.16%` | Sharpe `-1.67`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `53` | `47.2%` | `+0.45%` | `1.14` | `$+852.94` |
| `PULLBACK_EMA200_TO_EMA50` | `74` | `51.4%` | `+2.31%` | `1.34` | `$+1,918.25` |
| `FULL_BEAR_BELOW_EMA200` | `65` | `56.9%` | `+6.40%` | `1.33` | `$+1,698.52` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars (selaras *avg hold*) | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO):** **`13.3%`** (Verdict: **`LOW_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.59` → Mean OOS `0.43` (Degradasi `27.1%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
