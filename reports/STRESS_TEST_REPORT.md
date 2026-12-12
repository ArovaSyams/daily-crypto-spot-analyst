# 🧪 Quant Science v12.10.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-12T06:39:02+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-25` → `2026-12-11` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.10.0`)** | **\$498,151.54** | **+4881.5%** | **+61.7%** | **-28.89%** | **2.13** | **1.56** | `-13.4%` |
| **Leave-ZEC-Out** *(tanpa kontributor #1)* | \$532,802.44 | +5228.0% | +63.0% | -30.60% | 2.06 | 1.55 | `-13.3%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$488,969.59 | +4789.7% | +61.3% | -30.19% | 2.03 | 1.55 | `-15.0%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$368,210.00 | +3582.1% | +55.8% | -34.19% | 1.63 | 1.45 | `-14.8%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$91,420.85** | `-51.84%` | `1.04` |
| **P25 (Konservatif)** | \$222,091.92 | — | — |
| **P50 (Median)** | **\$383,024.84** | `-35.99%` | `1.64` |
| **P75 (Optimis)** | \$718,954.47 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$1,746,383.85 | `-25.66%` | `2.25` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `15.9%` | Peluang `MaxDD <= -55%` = `2.4%`
