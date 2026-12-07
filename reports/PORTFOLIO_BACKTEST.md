# 📈 Quant Science v12.1.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-19` → `2026-12-06` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Dual-Engine (6T+2D Donchian/Chandelier + IsoHeat 3.0% + Dip BTC>EMA50)`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$22,166.17`** (`+121.66%`, CAGR `+22.20%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -21.40%` | `Ulcer 12.08` | `Calmar 1.04` | `Sharpe 0.99` (`t=1.97`, `PSR 97.9%`) | `True Sortino 1.62` | `Profit Factor 1.67`
- **Statistik Trade & Biaya:** `258` trade selesai | `Win Rate 42.6%` | `Avg Hold 18.3d` | `Avg Capital Deployed 22.8%` | Fee `$699.24` • Slippage `$900.59` | Disaring Causal EV<0 (`n≥3`): `845` • AR-CHL Spread Gate: `1761` • DCA Freeze: `3` • DD Circuit Breaker aktif: `370` hari
- **Breakdown Exit:** `TP1 Parsial 27` • `TP2 Penuh 13` • `Trailing Profit 92` • `Breakeven 6` • `Stop-Loss 147` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -22.91% , +522.38% ]` | Sharpe `[ -0.20 , 2.00 ]` | Tail 95% MaxDD `-43.63%`
- **Kontributor PnL Terbesar:** `SOL` ($+2,707.66), `XRP` ($+2,203.52), `ZEC` ($+2,202.08), `ICP` ($+2,148.61), `SUI` ($+1,245.48)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.1.0 (Net Fee+Slippage)** | **+121.66%** | **+22.20%** | **-21.40%** | **1.04** | **0.99** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +46.09% | +10.01% | -72.18% | 0.14 | 0.48 |
| Bitcoin (BTC Buy & Hold) | +182.43% | +29.89% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+67.02%`** | `2024`: **`+29.62%`** | `2025`: **`+1.31%`** | `2026`: **`+1.07%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+331.13%` | Sharpe `2.43`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-48.59%` | Sharpe `-3.21`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `192` | `43.8%` | `+4.73%` | `1.78` | `$+10,169.31` |
| `PULLBACK_EMA200_TO_EMA50` | `26` | `53.8%` | `+9.58%` | `2.25` | `$+2,395.65` |
| `FULL_BEAR_BELOW_EMA200` | `40` | `30.0%` | `+0.16%` | `0.88` | `$-398.79` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `208` | `40.4%` | `+5.36%` | `1.84` | `$+12,114.42` |
| `DIP_REVERSION` | `50` | `52.0%` | `+0.98%` | `1.01` | `$+51.75` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`73.3%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.29` → Mean OOS `0.81` (Degradasi `37.2%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
