# 📈 Quant Science v12.4.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-21` → `2026-12-08` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50) | Comp 50%`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$41,360.92`** (`+313.61%`, CAGR `+42.99%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -31.50%` | `Ulcer 18.76` | `Calmar 1.36` | `Sharpe 1.20` (`t=2.40`, `PSR 99.2%`) | `True Sortino 1.89` | `Profit Factor 2.08`
- **Statistik Trade & Biaya:** `266` trade selesai | `Win Rate 35.0%` | `Avg Hold 20.7d` | `Avg Capital Deployed 36.4%` | Fee `$1,252.11` • Slippage `$1,575.39` | Disaring Causal EV<0 (`n≥3`): `606` • AR-CHL Spread Gate: `1609` • DCA Freeze: `3` • DD Circuit Breaker aktif: `788` hari
- **Breakdown Exit:** `TP1 Parsial 24` • `TP2 Penuh 16` • `Trailing Profit 59` • `Breakeven 3` • `Stop-Loss 154` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ +11.14% , +1756.70% ]` | Sharpe `[ 0.25 , 2.17 ]` | Tail 95% MaxDD `-54.62%`
- **Kontributor PnL Terbesar:** `ZEC` ($+14,717.88), `SUI` ($+3,467.67), `ICP` ($+3,318.52), `LINK` ($+3,017.44), `UNI` ($+2,468.23)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.4.0 (Net Fee+Slippage)** | **+313.61%** | **+42.99%** | **-31.50%** | **1.36** | **1.20** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.70% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +181.30% | +29.76% | -65.44% | 0.45 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+99.94%`** | `2024`: **`+34.25%`** | `2025`: **`+32.53%`** | `2026`: **`+16.26%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+769.86%` | Sharpe `2.52`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-52.45%` | Sharpe `-1.86`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `202` | `37.6%` | `+3.12%` | `2.0` | `$+20,361.34` |
| `PULLBACK_EMA200_TO_EMA50` | `25` | `36.0%` | `+27.95%` | `5.91` | `$+12,883.17` |
| `FULL_BEAR_BELOW_EMA200` | `39` | `20.5%` | `-5.06%` | `0.69` | `$-1,883.59` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `163` | `30.7%` | `+5.10%` | `2.4` | `$+26,699.75` |
| `MOM_ROTATION` | `56` | `33.9%` | `+4.35%` | `1.95` | `$+4,549.98` |
| `DIP_REVERSION` | `47` | `51.1%` | `+1.19%` | `1.02` | `$+111.19` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`66.7%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.32` → Mean OOS `0.89` (Degradasi `32.6%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
