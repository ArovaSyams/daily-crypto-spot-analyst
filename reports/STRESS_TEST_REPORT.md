# 🧪 Quant Science v12.8.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-09T16:24:58+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-22` → `2026-12-08` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.8.0`)** | **\$942,960.56** | **+9329.6%** | **+74.8%** | **-33.03%** | **2.27** | **1.61** | `-17.1%` |
| **Leave-ZEC-Out** *(tanpa kontributor #1)* | \$463,422.31 | +4534.2% | +60.2% | -33.07% | 1.82 | 1.46 | `-17.3%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$896,056.14 | +8860.6% | +73.8% | -36.14% | 2.04 | 1.59 | `-18.6%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$616,100.16 | +6061.0% | +65.9% | -38.58% | 1.71 | 1.49 | `-18.8%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$132,032.68** | `-55.49%` | `1.09` |
| **P25 (Konservatif)** | \$359,081.73 | — | — |
| **P50 (Median)** | **\$665,268.02** | `-39.13%` | `1.69` |
| **P75 (Optimis)** | \$1,352,824.44 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$3,668,907.51 | `-28.19%` | `2.3` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `25.9%` | Peluang `MaxDD <= -55%` = `5.7%`
