# 🧪 Quant Science v12.10.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-12T07:52:51+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-25` → `2026-12-11` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.10.0`)** | **\$719,597.10** | **+7096.0%** | **+69.1%** | **-30.68%** | **2.25** | **1.57** | `-13.8%` |
| **Leave-ZEC-Out** *(tanpa kontributor #1)* | \$644,022.29 | +6340.2% | +66.8% | -31.73% | 2.11 | 1.53 | `-13.8%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$705,952.61 | +6959.5% | +68.7% | -31.89% | 2.16 | 1.56 | `-15.3%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$508,793.71 | +4987.9% | +62.1% | -32.38% | 1.92 | 1.49 | `-14.5%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$109,841.16** | `-54.91%` | `1.05` |
| **P25 (Konservatif)** | \$288,288.24 | — | — |
| **P50 (Median)** | **\$522,102.86** | `-38.48%` | `1.65` |
| **P75 (Optimis)** | \$1,035,353.12 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$2,712,252.29 | `-27.58%` | `2.26` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `23.6%` | Peluang `MaxDD <= -55%` = `4.9%`
