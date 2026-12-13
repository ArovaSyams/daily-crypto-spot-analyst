# 📈 Quant Science v12.11.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-24` → `2026-12-12` (`1450` hari, `24` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA20 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Dual-Engine (6T+0D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + MaxSL<=20% + BE1.7x + CapSniper20%(-55%)`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$51,537.83`** (`+415.38%`, CAGR `+51.10%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -36.76%` | `Ulcer 22.29` | `Calmar 1.39` | `Sharpe 1.26` (`t=2.51`, `PSR 99.6%`) | `True Sortino 2.22` | `Profit Factor 2.6`
- **Statistik Trade & Biaya:** `175` trade selesai | `Win Rate 28.6%` | `Avg Hold 21.5d` | `Avg Capital Deployed 34.1%` | Fee `$1,382.51` • Slippage `$1,963.49` | Disaring Causal EV<0 (`n≥3`): `0` • AR-CHL Spread Gate: `1624` • DCA Freeze: `0` • DD Circuit Breaker aktif: `935` hari
- **Breakdown Exit:** `TP1 Parsial 0` • `TP2 Penuh 0` • `Trailing Profit 50` • `Breakeven 0` • `Stop-Loss 125` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -13.24% , +3754.30% ]` | Sharpe `[ 0.02 , 2.30 ]` | Tail 95% MaxDD `-55.66%`
- **Kontributor PnL Terbesar:** `XLM` ($+10,001.64), `QNT` ($+8,316.49), `NEAR` ($+5,952.96), `XRP` ($+5,275.50), `SOL` ($+4,181.75)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.11.0 (Net Fee+Slippage)** | **+415.38%** | **+51.10%** | **-36.76%** | **1.39** | **1.26** |
| Equal-Weight 24 Altcoins (Buy & Hold) | +21.90% | +5.11% | -77.54% | 0.07 | 0.41 |
| Bitcoin (BTC Buy & Hold) | +182.88% | +29.92% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+124.69%`** | `2024`: **`+82.27%`** | `2025`: **`-12.49%`** | `2026`: **`+43.82%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+867.76%` | Sharpe `2.27`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `630` hari):** Cum Return `-46.74%` | Sharpe `-3.16`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `136` | `30.9%` | `+8.00%` | `3.07` | `$+43,094.40` |
| `PULLBACK_EMA200_TO_EMA50` | `10` | `30.0%` | `-4.03%` | `0.79` | `$-256.56` |
| `FULL_BEAR_BELOW_EMA200` | `29` | `17.2%` | `-3.73%` | `0.78` | `$-950.34` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `175` | `28.6%` | `+5.37%` | `2.6` | `$+41,887.50` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`73.3%`** | Plateau Full-Sample Sharpe `[ 0.79 .. 0.99 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.11` → Mean OOS `0.65` (Degradasi `41.4%`, Split OOS Positif `86.7%`)
- **Strategi Terpilih Dominan IS:** `Don10_Ch3.0`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
