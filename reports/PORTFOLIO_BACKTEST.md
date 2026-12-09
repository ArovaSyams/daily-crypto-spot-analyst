# 📈 Quant Science v12.8.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-21` → `2026-12-08` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+2D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + BE1.8x`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$29,124.23`** (`+191.24%`, CAGR `+30.90%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -39.85%` | `Ulcer 21.11` | `Calmar 0.78` | `Sharpe 0.92` (`t=1.83`, `PSR 96.7%`) | `True Sortino 1.41` | `Profit Factor 1.79`
- **Statistik Trade & Biaya:** `266` trade selesai | `Win Rate 31.2%` | `Avg Hold 18.7d` | `Avg Capital Deployed 42.1%` | Fee `$1,149.04` • Slippage `$1,459.83` | Disaring Causal EV<0 (`n≥3`): `1173` • AR-CHL Spread Gate: `1824` • DCA Freeze: `2` • DD Circuit Breaker aktif: `909` hari
- **Breakdown Exit:** `TP1 Parsial 26` • `TP2 Penuh 15` • `Trailing Profit 51` • `Breakeven 3` • `Stop-Loss 169` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -26.62% , +1371.08% ]` | Sharpe `[ -0.04 , 1.90 ]` | Tail 95% MaxDD `-60.58%`
- **Kontributor PnL Terbesar:** `ZEC` ($+12,834.80), `LINK` ($+4,247.69), `XRP` ($+2,186.39), `ADA` ($+2,092.69), `BTC` ($+1,796.54)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.8.0 (Net Fee+Slippage)** | **+191.24%** | **+30.90%** | **-39.85%** | **0.78** | **0.92** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.70% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +181.30% | +29.76% | -65.44% | 0.45 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+61.53%`** | `2024`: **`+10.59%`** | `2025`: **`+24.98%`** | `2026`: **`+30.45%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+537.69%` | Sharpe `2.07`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-54.33%` | Sharpe `-2.01`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `222` | `33.3%` | `+1.43%` | `1.62` | `$+12,388.62` |
| `PULLBACK_EMA200_TO_EMA50` | `14` | `21.4%` | `+37.12%` | `7.85` | `$+7,254.41` |
| `FULL_BEAR_BELOW_EMA200` | `30` | `20.0%` | `-4.39%` | `0.84` | `$-518.80` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `161` | `24.8%` | `+3.22%` | `2.14` | `$+17,118.74` |
| `MOM_ROTATION` | `52` | `32.7%` | `+3.16%` | `1.4` | `$+1,830.50` |
| `DIP_REVERSION` | `53` | `49.1%` | `+0.43%` | `1.04` | `$+174.99` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`66.7%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.32` → Mean OOS `0.89` (Degradasi `32.6%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
