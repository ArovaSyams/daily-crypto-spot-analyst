# 📈 Quant Science v12.10.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-25` → `2026-12-12` (`1449` hari, `24` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | EqCurve EMA30 (0.65x) | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze | Dual-Engine (6T+0D Donchian/Ch3.5x + VolRisk 2.5% + Winner Pyramid + IsoHeat 3.0% + Dip BTC>EMA50) | DynComp 75/50/35% | BTC/ETH Trend | ER20>=0.25 + MaxSL<=20% + BE1.7x`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$49,167.95`** (`+391.68%`, CAGR `+49.36%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -35.75%` | `Ulcer 22.06` | `Calmar 1.38` | `Sharpe 1.25` (`t=2.50`, `PSR 99.6%`) | `True Sortino 2.21` | `Profit Factor 2.54`
- **Statistik Trade & Biaya:** `175` trade selesai | `Win Rate 28.6%` | `Avg Hold 21.5d` | `Avg Capital Deployed 32.8%` | Fee `$1,283.73` • Slippage `$1,830.90` | Disaring Causal EV<0 (`n≥3`): `0` • AR-CHL Spread Gate: `1624` • DCA Freeze: `0` • DD Circuit Breaker aktif: `956` hari
- **Breakdown Exit:** `TP1 Parsial 0` • `TP2 Penuh 0` • `Trailing Profit 50` • `Breakeven 0` • `Stop-Loss 125` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -1.97% , +3968.32% ]` | Sharpe `[ 0.16 , 2.34 ]` | Tail 95% MaxDD `-52.24%`
- **Kontributor PnL Terbesar:** `XLM` ($+9,996.36), `QNT` ($+7,873.14), `NEAR` ($+5,818.13), `XRP` ($+5,251.28), `SOL` ($+4,129.06)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v12.10.0 (Net Fee+Slippage)** | **+391.68%** | **+49.36%** | **-35.75%** | **1.38** | **1.25** |
| Equal-Weight 24 Altcoins (Buy & Hold) | +22.28% | +5.19% | -77.54% | 0.07 | 0.41 |
| Bitcoin (BTC Buy & Hold) | +182.94% | +29.95% | -65.44% | 0.46 | 0.79 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`+0.00%`** | `2023`: **`+127.09%`** | `2024`: **`+73.31%`** | `2025`: **`-14.15%`** | `2026`: **`+45.52%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `823` hari):** Cum Return `+820.02%` | Sharpe `2.27`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `626` hari):** Cum Return `-46.56%` | Sharpe `-3.28`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `137` | `30.7%` | `+7.91%` | `2.96` | `$+40,169.48` |
| `PULLBACK_EMA200_TO_EMA50` | `11` | `27.3%` | `-3.68%` | `0.78` | `$-257.18` |
| `FULL_BEAR_BELOW_EMA200` | `27` | `18.5%` | `-3.96%` | `0.8` | `$-744.35` |

### 🚀 Breakdown Dual-Engine Portfolio (`TREND_BREAKOUT` vs `DIP_REVERSION`)
| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `TREND_BREAKOUT` | `175` | `28.6%` | `+5.35%` | `2.54` | `$+39,167.95` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** Engine `TREND_BREAKOUT_DONCHIAN_CHANDELIER` | `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`80.0%`** | Plateau Full-Sample Sharpe `[ 0.79 .. 0.99 ]` (Verdict: **`ROBUST_PLATEAU`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `1.11` → Mean OOS `0.64` (Degradasi `42.3%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Don20_Ch2.5`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
