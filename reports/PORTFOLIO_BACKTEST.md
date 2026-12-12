# 📈 Quant Science v12.10.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-24` → `2026-12-11` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Dual-Engine (6T+0D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + MaxSL<=20% + BE1.7x`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$61,370.58`** (`+513.71%`, CAGR `+57.94%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -32.86%` | `Ulcer 19.5` | `Calmar 1.76` | `Sharpe 1.39` (`t=2.76`, `PSR 99.8%`) | `True Sortino 2.41` | `Profit Factor 2.62`
- **Statistik Trade & Biaya:** `179` trade selesai | `Win Rate 29.1%` | `Avg Hold 21.8d` | `Avg Capital Deployed 33.6%` | Fee `$1,502.25` • Slippage `$2,146.74` | Disaring Causal EV<0 (`n≥3`): `0` • AR-CHL Spread Gate: `1797` • DCA Freeze: `0` • DD Circuit Breaker aktif: `923` hari
- **Breakdown Exit:** `TP1 Parsial 0` • `TP2 Penuh 0` • `Trailing Profit 52` • `Breakeven 0` • `Stop-Loss 127` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ +17.27% , +4298.79% ]` | Sharpe `[ 0.28 , 2.43 ]` | Tail 95% MaxDD `-52.28%`
- **Kontributor PnL Terbesar:** `ZEC` ($+18,801.81), `XLM` ($+10,565.15), `XRP` ($+8,345.14), `SOL` ($+5,322.62), `LINK` ($+3,985.51)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.10.0 (Net Fee+Slippage)** | **+513.71%** | **+57.94%** | **-32.86%** | **1.76** | **1.39** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.74% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +178.94% | +29.49% | -65.44% | 0.45 | 0.78 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+131.08%`** | `2024`: **`+89.85%`** | `2025`: **`+13.39%`** | `2026`: **`+23.37%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+896.87%` | Sharpe `2.38`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-38.44%` | Sharpe `-1.48`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `135` | `31.1%` | `+7.05%` | `2.69` | `$+39,559.45` |
| `PULLBACK_EMA200_TO_EMA50` | `15` | `26.7%` | `+36.09%` | `9.98` | `$+14,302.47` |
| `FULL_BEAR_BELOW_EMA200` | `29` | `20.7%` | `-4.38%` | `0.63` | `$-2,491.33` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `179` | `29.1%` | `+7.64%` | `2.62` | `$+51,370.58` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`73.3%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.3` → Mean OOS `0.82` (Degradasi `36.9%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
