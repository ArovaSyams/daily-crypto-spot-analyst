# 📈 Quant Science v12.0.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-19` → `2026-12-06` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Dual-Engine (5T+3D Donchian/Chandelier)`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$17,800.48`** (`+78.00%`, CAGR `+15.63%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -27.79%` | `Ulcer 14.21` | `Calmar 0.56` | `Sharpe 0.73` (`t=1.46`, `PSR 93.1%`) | `True Sortino 1.14` | `Profit Factor 1.34`
- **Statistik Trade & Biaya:** `303` trade selesai | `Win Rate 44.9%` | `Avg Hold 18.7d` | `Avg Capital Deployed 26.5%` | Fee `$791.53` • Slippage `$917.11` | Disaring Causal EV<0 (`n≥3`): `8401` • AR-CHL Spread Gate: `1743` • DCA Freeze: `24` • DD Circuit Breaker aktif: `503` hari
- **Breakdown Exit:** `TP1 Parsial 68` • `TP2 Penuh 30` • `Trailing Profit 92` • `Breakeven 14` • `Stop-Loss 167` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -36.55% , +408.45% ]` | Sharpe `[ -0.41 , 1.79 ]` | Tail 95% MaxDD `-54.32%`
- **Kontributor PnL Terbesar:** `ZEC` ($+3,112.46), `SOL` ($+2,244.23), `ALGO` ($+1,949.48), `ICP` ($+1,463.76), `SUI` ($+1,038.22)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.0.0 (Net Fee+Slippage)** | **+78.00%** | **+15.63%** | **-27.79%** | **0.56** | **0.73** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +46.09% | +10.01% | -72.18% | 0.14 | 0.48 |
| Bitcoin (BTC Buy & Hold) | +182.43% | +29.89% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`-0.28%`** | `2023`: **`+53.79%`** | `2024`: **`+27.53%`** | `2025`: **`-3.18%`** | `2026`: **`-5.99%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+319.39%` | Sharpe `2.44`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-57.56%` | Sharpe `-3.06`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `162` | `40.7%` | `+4.05%` | `1.48` | `$+6,247.91` |
| `PULLBACK_EMA200_TO_EMA50` | `66` | `51.5%` | `+4.55%` | `1.4` | `$+1,865.81` |
| `FULL_BEAR_BELOW_EMA200` | `75` | `48.0%` | `+3.19%` | `0.94` | `$-313.23` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `169` | `40.2%` | `+6.21%` | `1.88` | `$+10,184.15` |
| `DIP_REVERSION` | `134` | `50.7%` | `+1.08%` | `0.8` | `$-2,383.67` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars (selaras *avg hold*) | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO):** **`33.3%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.42` → Mean OOS `0.05` (Degradasi `88.1%`, Split OOS Positif `53.3%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
