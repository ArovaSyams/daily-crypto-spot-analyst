# 📈 Quant Science v12.13.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-24` → `2026-12-12` (`1450` hari, `24` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA20 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Dual-Engine (6T+0D Donchian16D/Ch3.5x + VolRisk 2.5% + Winner Pyramid + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + MaxSL<=20% + BE1.7x + MaxBO<=20% + CD1d + CapSniper20%(-55%/BTC/NoOv)`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$60,201.68`** (`+502.02%`, CAGR `+57.13%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -37.58%` | `Ulcer 20.74` | `Calmar 1.52` | `Sharpe 1.36` (`t=2.71`, `PSR 99.8%`) | `True Sortino 2.41` | `Profit Factor 2.88`
- **Statistik Trade & Biaya:** `172` trade selesai | `Win Rate 30.2%` | `Avg Hold 22.3d` | `Avg Capital Deployed 34.5%` | Fee `$1,458.78` • Slippage `$2,075.74` | Disaring Causal EV<0 (`n≥3`): `0` • AR-CHL Spread Gate: `1661` • DCA Freeze: `0` • DD Circuit Breaker aktif: `908` hari
- **Breakdown Exit:** `TP1 Parsial 0` • `TP2 Penuh 0` • `Trailing Profit 52` • `Breakeven 0` • `Stop-Loss 120` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -11.08% , +4741.04% ]` | Sharpe `[ 0.08 , 2.41 ]` | Tail 95% MaxDD `-54.32%`
- **Kontributor PnL Terbesar:** `XLM` ($+10,120.63), `QNT` ($+9,435.55), `XRP` ($+7,662.07), `NEAR` ($+7,111.92), `LINK` ($+4,595.14)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.13.0 (Net Fee+Slippage)** | **+502.02%** | **+57.13%** | **-37.58%** | **1.52** | **1.36** |
| Equal-Weight 24 Altcoins (Buy & Hold) | +21.90% | +5.11% | -77.54% | 0.07 | 0.41 |
| Bitcoin (BTC Buy & Hold) | +182.88% | +29.92% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+145.84%`** | `2024`: **`+79.43%`** | `2025`: **`-7.96%`** | `2026`: **`+48.29%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+1015.96%` | Sharpe `2.39`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `630` hari):** Cum Return `-46.05%` | Sharpe `-3.15`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `135` | `32.6%` | `+8.87%` | `3.31` | `$+50,877.93` |
| `PULLBACK_EMA200_TO_EMA50` | `9` | `33.3%` | `-1.71%` | `1.12` | `$+107.20` |
| `FULL_BEAR_BELOW_EMA200` | `28` | `17.9%` | `-3.19%` | `0.91` | `$-370.53` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `172` | `30.2%` | `+6.35%` | `2.88` | `$+50,614.61` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`73.3%`** | Plateau Full-Sample Sharpe `[ 0.79 .. 0.99 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.11` → Mean OOS `0.65` (Degradasi `41.4%`, Split OOS Positif `86.7%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch2.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
