# 📈 Quant Science v12.3.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-19` → `2026-12-06` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50)`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$31,642.61`** (`+216.43%`, CAGR `+33.66%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -25.83%` | `Ulcer 15.18` | `Calmar 1.30` | `Sharpe 1.12` (`t=2.23`, `PSR 98.8%`) | `True Sortino 1.78` | `Profit Factor 2.18`
- **Statistik Trade & Biaya:** `273` trade selesai | `Win Rate 34.8%` | `Avg Hold 20.0d` | `Avg Capital Deployed 29.5%` | Fee `$831.74` • Slippage `$1,040.41` | Disaring Causal EV<0 (`n≥3`): `670` • AR-CHL Spread Gate: `1698` • DCA Freeze: `4` • DD Circuit Breaker aktif: `603` hari
- **Breakdown Exit:** `TP1 Parsial 23` • `TP2 Penuh 15` • `Trailing Profit 62` • `Breakeven 4` • `Stop-Loss 153` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -5.19% , +1095.01% ]` | Sharpe `[ 0.12 , 2.09 ]` | Tail 95% MaxDD `-49.58%`
- **Kontributor PnL Terbesar:** `ZEC` ($+7,606.08), `ICP` ($+3,809.81), `ADA` ($+2,427.95), `LINK` ($+2,372.45), `TRX` ($+1,532.88)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.3.0 (Net Fee+Slippage)** | **+216.43%** | **+33.66%** | **-25.83%** | **1.30** | **1.12** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +46.09% | +10.01% | -72.18% | 0.14 | 0.48 |
| Bitcoin (BTC Buy & Hold) | +182.43% | +29.89% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+110.19%`** | `2024`: **`+11.99%`** | `2025`: **`+21.69%`** | `2026`: **`+10.46%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+450.84%` | Sharpe `2.24`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-42.56%` | Sharpe `-1.97`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `209` | `36.4%` | `+2.21%` | `2.1` | `$+14,595.71` |
| `PULLBACK_EMA200_TO_EMA50` | `26` | `42.3%` | `+27.20%` | `5.16` | `$+7,801.10` |
| `FULL_BEAR_BELOW_EMA200` | `38` | `21.1%` | `-5.14%` | `0.77` | `$-754.19` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `166` | `33.1%` | `+5.57%` | `2.81` | `$+20,700.89` |
| `MOM_ROTATION` | `57` | `29.8%` | `+1.28%` | `1.45` | `$+1,471.12` |
| `DIP_REVERSION` | `50` | `46.0%` | `-0.48%` | `0.85` | `$-529.40` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`73.3%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.29` → Mean OOS `0.81` (Degradasi `37.2%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
