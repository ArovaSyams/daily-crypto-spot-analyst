# 📈 Quant Science v11.5.0 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-11` → `2026-11-28` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$14,760.83`** (`+47.61%`, CAGR `+10.31%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -22.93%` | `Ulcer 11.68` | `Calmar 0.45` | `Sharpe 0.58` (`t=1.16`, `PSR 87.8%`) | `True Sortino 0.87` | `Profit Factor 1.28`
- **Statistik Trade & Biaya:** `195` trade selesai | `Win Rate 53.3%` | `Avg Hold 20.4d` | `Avg Capital Deployed 23.0%` | Fee `$628.86` • Slippage `$478.41` | Disaring Causal EV<0 (`n≥3`): `10798` • AR-CHL Spread Gate: `13` • DD Circuit Breaker aktif: `296` hari
- **Breakdown Exit:** `TP1 Parsial 102` • `TP2 Penuh 49` • `Trailing Profit 36` • `Breakeven 17` • `Stop-Loss 89` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -32.67% , +250.83% ]` | Sharpe `[ -0.40 , 1.65 ]` | Tail 95% MaxDD `-49.78%`
- **Kontributor PnL Terbesar:** `TAO` ($+1,637.50), `RENDER` ($+985.24), `NEAR` ($+912.23), `ZRO` ($+890.98), `AVAX` ($+886.04)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v11.5.0 (Net Fee+Slippage)** | **+47.61%** | **+10.31%** | **-22.93%** | **0.45** | **0.58** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +43.73% | +9.56% | -71.60% | 0.13 | 0.47 |
| Bitcoin (BTC Buy & Hold) | +247.52% | +36.86% | -52.97% | 0.70 | 0.91 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`-6.04%`** | `2023`: **`+26.53%`** | `2024`: **`+26.82%`** | `2025`: **`+10.50%`** | `2026`: **`-11.38%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `818` hari):** Cum Return `+189.42%` | Sharpe `2.60`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `631` hari):** Cum Return `-48.99%` | Sharpe `-1.66`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `56` | `48.2%` | `+1.41%` | `1.11` | `$+704.84` |
| `PULLBACK_EMA200_TO_EMA50` | `71` | `52.1%` | `+3.55%` | `1.46` | `$+2,566.48` |
| `FULL_BEAR_BELOW_EMA200` | `68` | `58.8%` | `+5.28%` | `1.3` | `$+1,489.51` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars (selaras *avg hold*) | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO):** **`13.3%`** (Verdict: **`LOW_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.58` → Mean OOS `0.46` (Degradasi `20.7%`, Split OOS Positif `73.3%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
