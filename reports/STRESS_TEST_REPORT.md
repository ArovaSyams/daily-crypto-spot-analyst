# 🧪 Quant Science v12.8.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-09T16:50:52+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-22` → `2026-12-08` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.8.0`)** | **\$895,598.27** | **+8856.0%** | **+73.7%** | **-35.39%** | **2.08** | **1.59** | `-19.3%` |
| **Leave-ZEC-Out** *(tanpa kontributor #1)* | \$362,438.63 | +3524.4% | +55.5% | -35.27% | 1.57 | 1.41 | `-19.4%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$892,592.21 | +8825.9% | +73.7% | -36.33% | 2.03 | 1.59 | `-20.8%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$679,553.32 | +6695.5% | +68.0% | -39.93% | 1.7 | 1.51 | `-21.0%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$125,043.07** | `-55.94%` | `1.07` |
| **P25 (Konservatif)** | \$340,429.06 | — | — |
| **P50 (Median)** | **\$631,133.47** | `-39.47%` | `1.67` |
| **P75 (Optimis)** | \$1,284,361.91 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$3,486,790.00 | `-28.36%` | `2.28` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `26.2%` | Peluang `MaxDD <= -55%` = `6.1%`
