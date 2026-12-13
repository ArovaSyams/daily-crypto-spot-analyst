# 🧪 Quant Science v12.11.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-13T06:31:27+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-25` → `2026-12-11` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.11.0`)** | **\$747,409.74** | **+7374.1%** | **+69.9%** | **-32.12%** | **2.18** | **1.54** | `-22.9%` |
| **Leave-QNT-Out** *(tanpa kontributor #1)* | \$745,209.55 | +7352.1% | +69.9% | -33.17% | 2.11 | 1.54 | `-24.1%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$693,642.53 | +6836.4% | +68.4% | -35.99% | 1.9 | 1.51 | `-27.3%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$516,277.73 | +5062.8% | +62.4% | -33.81% | 1.84 | 1.44 | `-24.0%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$106,696.87** | `-56.40%` | `1.02` |
| **P25 (Konservatif)** | \$287,856.04 | — | — |
| **P50 (Median)** | **\$530,575.40** | `-39.76%` | `1.62` |
| **P75 (Optimis)** | \$1,072,823.92 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$2,886,870.68 | `-28.56%` | `2.23` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `27.4%` | Peluang `MaxDD <= -55%` = `6.7%`
