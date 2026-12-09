# 📈 Quant Science v12.6.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-21` → `2026-12-08` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$31,270.15`** (`+212.70%`, CAGR `+33.27%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -39.04%` | `Ulcer 23.42` | `Calmar 0.85` | `Sharpe 0.93` (`t=1.85`, `PSR 96.9%`) | `True Sortino 1.43` | `Profit Factor 1.63`
- **Statistik Trade & Biaya:** `273` trade selesai | `Win Rate 34.4%` | `Avg Hold 21.1d` | `Avg Capital Deployed 45.4%` | Fee `$1,365.61` • Slippage `$1,727.84` | Disaring Causal EV<0 (`n≥3`): `671` • AR-CHL Spread Gate: `1677` • DCA Freeze: `4` • DD Circuit Breaker aktif: `851` hari
- **Breakdown Exit:** `TP1 Parsial 23` • `TP2 Penuh 14` • `Trailing Profit 66` • `Breakeven 4` • `Stop-Loss 158` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -22.61% , +1494.48% ]` | Sharpe `[ 0.01 , 1.95 ]` | Tail 95% MaxDD `-62.91%`
- **Kontributor PnL Terbesar:** `ZEC` ($+14,342.06), `SUI` ($+4,452.07), `ICP` ($+4,395.41), `BCH` ($+2,247.34), `BTC` ($+2,144.93)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.6.0 (Net Fee+Slippage)** | **+212.70%** | **+33.27%** | **-39.04%** | **0.85** | **0.93** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.70% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +181.30% | +29.76% | -65.44% | 0.45 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+111.14%`** | `2024`: **`+9.93%`** | `2025`: **`+24.48%`** | `2026`: **`+8.23%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+795.88%` | Sharpe `2.35`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-65.10%` | Sharpe `-2.14`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `207` | `37.2%` | `+1.07%` | `1.46` | `$+11,512.92` |
| `PULLBACK_EMA200_TO_EMA50` | `25` | `36.0%` | `+27.95%` | `5.82` | `$+12,965.52` |
| `FULL_BEAR_BELOW_EMA200` | `41` | `19.5%` | `-5.41%` | `0.48` | `$-3,208.30` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `176` | `34.1%` | `+4.11%` | `1.99` | `$+22,498.78` |
| `MOM_ROTATION` | `49` | `22.4%` | `-0.14%` | `0.86` | `$-770.88` |
| `DIP_REVERSION` | `48` | `47.9%` | `-0.35%` | `0.92` | `$-457.75` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`66.7%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.32` → Mean OOS `0.89` (Degradasi `32.6%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
