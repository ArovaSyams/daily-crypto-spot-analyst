# 🧪 Quant Science v12.6.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-09T09:42:15+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-22` → `2026-12-08` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.6.0`)** | **\$751,972.80** | **+7419.7%** | **+70.0%** | **-35.34%** | **1.98** | **1.59** | `-15.5%` |
| **Leave-ZEC-Out** *(tanpa kontributor #1)* | \$494,706.38 | +4847.1% | +61.5% | -35.55% | 1.73 | 1.49 | `-15.2%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$729,140.57 | +7191.4% | +69.4% | -36.26% | 1.91 | 1.58 | `-17.0%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$580,252.83 | +5702.5% | +64.7% | -38.60% | 1.68 | 1.51 | `-16.6%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$115,441.31** | `-54.38%` | `1.07` |
| **P25 (Konservatif)** | \$302,286.95 | — | — |
| **P50 (Median)** | **\$546,648.28** | `-38.14%` | `1.67` |
| **P75 (Optimis)** | \$1,082,259.56 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$2,828,747.67 | `-27.38%` | `2.28` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `22.6%` | Peluang `MaxDD <= -55%` = `4.6%`
