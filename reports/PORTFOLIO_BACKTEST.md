# 📈 Quant Science v12.9.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-21` → `2026-12-08` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Tri-Engine (6T+2M+0D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + SharpeMomRot + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + BE1.8x`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$49,291.54`** (`+392.92%`, CAGR `+49.45%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -35.77%` | `Ulcer 20.19` | `Calmar 1.38` | `Sharpe 1.28` (`t=2.55`, `PSR 99.5%`) | `True Sortino 2.07` | `Profit Factor 2.58`
- **Statistik Trade & Biaya:** `224` trade selesai | `Win Rate 29.5%` | `Avg Hold 18.5d` | `Avg Capital Deployed 34.4%` | Fee `$1,255.98` • Slippage `$1,735.74` | Disaring Causal EV<0 (`n≥3`): `0` • AR-CHL Spread Gate: `1828` • DCA Freeze: `0` • DD Circuit Breaker aktif: `885` hari
- **Breakdown Exit:** `TP1 Parsial 0` • `TP2 Penuh 0` • `Trailing Profit 51` • `Breakeven 0` • `Stop-Loss 143` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ +13.97% , +2589.83% ]` | Sharpe `[ 0.26 , 2.29 ]` | Tail 95% MaxDD `-57.22%`
- **Kontributor PnL Terbesar:** `ZEC` ($+20,267.53), `XRP` ($+4,946.50), `ADA` ($+4,221.80), `LINK` ($+4,211.79), `BTC` ($+3,266.51)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.9.0 (Net Fee+Slippage)** | **+392.92%** | **+49.45%** | **-35.77%** | **1.38** | **1.28** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.70% | +9.56% | -72.18% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +181.30% | +29.76% | -65.44% | 0.45 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+95.40%`** | `2024`: **`+44.22%`** | `2025`: **`+34.85%`** | `2026`: **`+29.71%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+638.82%` | Sharpe `2.18`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-33.28%` | Sharpe `-1.14`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `181` | `31.5%` | `+7.50%` | `3.24` | `$+41,594.94` |
| `PULLBACK_EMA200_TO_EMA50` | `13` | `23.1%` | `-6.27%` | `0.47` | `$-714.19` |
| `FULL_BEAR_BELOW_EMA200` | `30` | `20.0%` | `-4.52%` | `0.68` | `$-1,589.22` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `171` | `29.2%` | `+6.27%` | `3.08` | `$+40,379.18` |
| `MOM_ROTATION` | `53` | `30.2%` | `+1.28%` | `0.8` | `$-1,087.65` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`66.7%`** | Plateau Full-Sample Sharpe `[ 0.98 .. 1.16 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.32` → Mean OOS `0.89` (Degradasi `32.6%`, Split OOS Positif `80.0%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch3.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
