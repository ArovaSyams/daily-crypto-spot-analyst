# 📈 Quant Science v12.5.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-21` → `2026-12-08` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50) | Comp 50%`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$42,233.42`** (`+322.33%`, CAGR `+43.75%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -35.14%` | `Ulcer 21.35` | `Calmar 1.24` | `Sharpe 1.14` (`t=2.27`, `PSR 98.9%`) | `True Sortino 1.78` | `Profit Factor 1.94`
- **Statistik Trade & Biaya:** `264` trade selesai | `Win Rate 34.1%` | `Avg Hold 20.8d` | `Avg Capital Deployed 40.1%` | Fee `$1,390.75` • Slippage `$1,743.82` | Disaring Causal EV<0 (`n≥3`): `590` • AR-CHL Spread Gate: `1604` • DCA Freeze: `3` • DD Circuit Breaker aktif: `839` hari
- **Breakdown Exit:** `TP1 Parsial 24` • `TP2 Penuh 16` • `Trailing Profit 58` • `Breakeven 3` • `Stop-Loss 154` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ +5.78% , +2080.98% ]` | Sharpe `[ 0.23 , 2.14 ]` | Tail 95% MaxDD `-58.04%`
- **Kontributor PnL Terbesar:** `ZEC` ($+18,000.46), `SUI` ($+3,743.91), `ICP` ($+3,355.02), `LINK` ($+3,236.98), `SOL` ($+3,006.65)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.5.0 (Net Fee+Slippage)** | **+322.33%** | **+43.75%** | **-35.14%** | **1.24** | **1.14** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.70% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +181.30% | +29.76% | -65.44% | 0.45 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+103.87%`** | `2024`: **`+33.99%`** | `2025`: **`+36.27%`** | `2026`: **`+13.46%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+901.01%` | Sharpe `2.48`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-57.81%` | Sharpe `-1.89`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `200` | `36.5%` | `+3.03%` | `1.86` | `$+20,139.12` |
| `PULLBACK_EMA200_TO_EMA50` | `25` | `36.0%` | `+27.74%` | `6.11` | `$+15,977.86` |
| `FULL_BEAR_BELOW_EMA200` | `39` | `20.5%` | `-5.06%` | `0.49` | `$-3,883.56` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `163` | `30.7%` | `+5.31%` | `2.26` | `$+28,485.88` |
| `MOM_ROTATION` | `54` | `29.6%` | `+3.35%` | `1.62` | `$+3,417.63` |
| `DIP_REVERSION` | `47` | `51.1%` | `+1.19%` | `1.05` | `$+329.91` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`66.7%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.32` → Mean OOS `0.89` (Degradasi `32.6%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
