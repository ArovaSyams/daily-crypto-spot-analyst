# 📈 Quant Science v12.2.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-19` → `2026-12-06` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Chandelier + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50)`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$25,840.26`** (`+158.40%`, CAGR `+27.02%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -26.35%` | `Ulcer 13.55` | `Calmar 1.03` | `Sharpe 1.02` (`t=2.03`, `PSR 98.2%`) | `True Sortino 1.68` | `Profit Factor 1.69`
- **Statistik Trade & Biaya:** `320` trade selesai | `Win Rate 34.7%` | `Avg Hold 15.8d` | `Avg Capital Deployed 25.7%` | Fee `$995.80` • Slippage `$1,249.76` | Disaring Causal EV<0 (`n≥3`): `809` • AR-CHL Spread Gate: `1731` • DCA Freeze: `2` • DD Circuit Breaker aktif: `377` hari
- **Breakdown Exit:** `TP1 Parsial 27` • `TP2 Penuh 15` • `Trailing Profit 75` • `Breakeven 6` • `Stop-Loss 188` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -18.06% , +815.07% ]` | Sharpe `[ -0.05 , 1.99 ]` | Tail 95% MaxDD `-46.66%`
- **Kontributor PnL Terbesar:** `ZEC` ($+3,399.18), `ICP` ($+2,934.07), `XRP` ($+2,876.40), `NEAR` ($+2,235.33), `ADA` ($+1,462.19)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.2.0 (Net Fee+Slippage)** | **+158.40%** | **+27.02%** | **-26.35%** | **1.03** | **1.02** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +46.09% | +10.01% | -72.18% | 0.14 | 0.48 |
| Bitcoin (BTC Buy & Hold) | +182.43% | +29.89% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+88.83%`** | `2024`: **`+32.74%`** | `2025`: **`+1.12%`** | `2026`: **`+1.95%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+393.30%` | Sharpe `2.24`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-47.62%` | Sharpe `-3.09`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `253` | `35.2%` | `+2.13%` | `1.72` | `$+12,657.77` |
| `PULLBACK_EMA200_TO_EMA50` | `27` | `44.4%` | `+6.41%` | `3.0` | `$+3,607.87` |
| `FULL_BEAR_BELOW_EMA200` | `40` | `25.0%` | `-1.99%` | `0.89` | `$-425.39` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `201` | `31.8%` | `+2.45%` | `1.99` | `$+14,926.98` |
| `MOM_ROTATION` | `70` | `30.0%` | `+0.88%` | `1.15` | `$+669.92` |
| `DIP_REVERSION` | `49` | `53.1%` | `+1.62%` | `1.07` | `$+243.35` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`73.3%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.29` → Mean OOS `0.81` (Degradasi `37.2%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
