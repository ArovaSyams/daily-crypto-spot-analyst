# 🧪 Quant Science v12.9.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-09T17:07:17+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-22` → `2026-12-08` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.9.0`)** | **\$894,399.48** | **+8844.0%** | **+73.7%** | **-35.06%** | **2.1** | **1.61** | `-18.0%` |
| **Leave-ZEC-Out** *(tanpa kontributor #1)* | \$483,056.40 | +4730.6% | +61.0% | -34.34% | 1.78 | 1.48 | `-18.1%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$880,857.75 | +8708.6% | +73.4% | -36.05% | 2.04 | 1.61 | `-19.5%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$689,278.73 | +6792.8% | +68.2% | -38.22% | 1.79 | 1.54 | `-19.5%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$128,829.40** | `-55.03%` | `1.09` |
| **P25 (Konservatif)** | \$346,289.00 | — | — |
| **P50 (Median)** | **\$636,776.95** | `-38.75%` | `1.69` |
| **P75 (Optimis)** | \$1,284,217.81 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$3,443,334.87 | `-27.90%` | `2.3` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `25.0%` | Peluang `MaxDD <= -55%` = `5.1%`
