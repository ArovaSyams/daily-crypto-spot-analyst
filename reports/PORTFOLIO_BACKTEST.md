# 📈 Quant Science v12.8.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-21` → `2026-12-08` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + BE1.8x`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$28,580.11`** (`+185.80%`, CAGR `+30.28%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -40.55%` | `Ulcer 22.24` | `Calmar 0.75` | `Sharpe 0.89` (`t=1.78`, `PSR 96.5%`) | `True Sortino 1.40` | `Profit Factor 1.76`
- **Statistik Trade & Biaya:** `261` trade selesai | `Win Rate 32.2%` | `Avg Hold 18.8d` | `Avg Capital Deployed 41.8%` | Fee `$1,095.56` • Slippage `$1,399.94` | Disaring Causal EV<0 (`n≥3`): `1215` • AR-CHL Spread Gate: `1811` • DCA Freeze: `5` • DD Circuit Breaker aktif: `920` hari
- **Breakdown Exit:** `TP1 Parsial 24` • `TP2 Penuh 14` • `Trailing Profit 51` • `Breakeven 4` • `Stop-Loss 163` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -32.21% , +1513.15% ]` | Sharpe `[ -0.10 , 1.88 ]` | Tail 95% MaxDD `-63.38%`
- **Kontributor PnL Terbesar:** `ZEC` ($+12,963.00), `XLM` ($+3,943.54), `LINK` ($+3,518.37), `BTC` ($+2,200.84), `ADA` ($+1,625.60)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.8.0 (Net Fee+Slippage)** | **+185.80%** | **+30.28%** | **-40.55%** | **0.75** | **0.89** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.70% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +181.30% | +29.76% | -65.44% | 0.45 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+49.54%`** | `2024`: **`+30.06%`** | `2025`: **`+18.63%`** | `2026`: **`+23.87%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+582.72%` | Sharpe `2.11`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-58.14%` | Sharpe `-2.23`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `217` | `34.6%` | `+1.61%` | `1.61` | `$+12,252.88` |
| `PULLBACK_EMA200_TO_EMA50` | `14` | `21.4%` | `+37.33%` | `8.44` | `$+7,467.42` |
| `FULL_BEAR_BELOW_EMA200` | `30` | `20.0%` | `-4.52%` | `0.66` | `$-1,140.19` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `158` | `26.6%` | `+3.41%` | `2.13` | `$+17,272.50` |
| `MOM_ROTATION` | `51` | `35.3%` | `+4.08%` | `1.59` | `$+2,445.62` |
| `DIP_REVERSION` | `52` | `46.2%` | `-0.20%` | `0.78` | `$-1,138.01` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`66.7%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.32` → Mean OOS `0.89` (Degradasi `32.6%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
