# 📈 Quant Science v11.5.1 — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)

- **Periode:** `2022-12-18` → `2026-12-05` (`1449` hari, `25` aset) | **Time-Stop:** `OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)`
- **Model Eksekusi Realistis:** `Next-Bar Open[t+1] | Entry Slip 10bps / SL Slip 25bps | Pessimistic Intra-Bar | Rolling-90D DD CB -10.0% | Abdi-Ranaldo CHL <250bps + CGW VolRev | Macro-Aware DCA Freeze`
- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`$10,000.00`** → **`$13,463.23`** (`+34.63%`, CAGR `+7.78%`)
- **Risk-Adjusted & Signifikansi:** `MaxDD -23.49%` | `Ulcer 12.26` | `Calmar 0.33` | `Sharpe 0.47` (`t=0.94`, `PSR 82.6%`) | `True Sortino 0.70` | `Profit Factor 1.21`
- **Statistik Trade & Biaya:** `199` trade selesai | `Win Rate 51.3%` | `Avg Hold 20.4d` | `Avg Capital Deployed 23.5%` | Fee `$589.03` • Slippage `$459.07` | Disaring Causal EV<0 (`n≥3`): `10297` • AR-CHL Spread Gate: `13` • DCA Freeze: `40` • DD Circuit Breaker aktif: `399` hari
- **Breakdown Exit:** `TP1 Parsial 103` • `TP2 Penuh 49` • `Trailing Profit 38` • `Breakeven 15` • `Stop-Loss 96` • `Time-Stop 0`
- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ -40.79% , +248.26% ]` | Sharpe `[ -0.57 , 1.54 ]` | Tail 95% MaxDD `-53.44%`
- **Kontributor PnL Terbesar:** `TAO` ($+1,109.57), `RENDER` ($+982.84), `ZRO` ($+914.85), `ZEC` ($+750.81), `SOL` ($+553.56)

## 📊 Perbandingan Benchmark (Periode Identik)
| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Quant Science v11.5.1 (Net Fee+Slippage)** | **+34.63%** | **+7.78%** | **-23.49%** | **0.33** | **0.47** |
| Equal-Weight 25 Altcoins (Buy & Hold) | +38.91% | +8.62% | -72.18% | 0.12 | 0.46 |
| Bitcoin (BTC Buy & Hold) | +157.37% | +26.89% | -65.44% | 0.41 | 0.74 |

## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)
- **Yearly Net ROI:** `2022`: **`-3.48%`** | `2023`: **`+24.30%`** | `2024`: **`+20.45%`** | `2025`: **`-3.27%`** | `2026`: **`-3.68%`**
- **Daily MTM Rezim Bull (`BTC > EMA50`, `820` hari):** Cum Return `+195.48%` | Sharpe `2.60`
- **Daily MTM Rezim Bear (`BTC <= EMA50`, `629` hari):** Cum Return `-54.43%` | Sharpe `-2.02`

### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)
| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |
| :--- | :---: | :---: | :---: | :---: | ---: |
| `BULL_ABOVE_EMA50` | `61` | `45.9%` | `+0.94%` | `1.04` | `$+311.76` |
| `PULLBACK_EMA200_TO_EMA50` | `67` | `50.7%` | `+2.64%` | `1.31` | `$+1,503.43` |
| `FULL_BEAR_BELOW_EMA200` | `71` | `56.3%` | `+4.88%` | `1.35` | `$+1,648.04` |

## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit

- **Desain CPCV:** `C(6, 2) = 15` kombinasi purged splits | Embargo `20` bars (selaras *avg hold*) | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `8`
- **Probability of Backtest Overfitting (PBO):** **`26.7%`** (Verdict: **`MODERATE_OVERFIT_RISK`**)
- **IS vs OOS Sharpe Ratio:** Mean IS `0.44` → Mean OOS `0.19` (Degradasi `56.8%`, Split OOS Positif `53.3%`)
- **Strategi Terpilih Dominan IS:** `Value_RSI30_TP2.0`

## ⚠️ Catatan Metodologi & Transparansi Bias
- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.
- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.
