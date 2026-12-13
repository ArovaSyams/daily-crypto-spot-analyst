# 🧪 Quant Science v12.11.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-13T07:11:48+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-26` → `2026-12-12` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.11.0`)** | **\$925,372.90** | **+9153.7%** | **+74.4%** | **-35.08%** | **2.12** | **1.56** | `-23.5%` |
| **Leave-QNT-Out** *(tanpa kontributor #1)* | \$801,145.56 | +7911.5% | +71.4% | -37.11% | 1.92 | 1.53 | `-25.9%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$879,570.49 | +8695.7% | +73.4% | -38.79% | 1.89 | 1.54 | `-27.9%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$591,797.23 | +5818.0% | +65.1% | -39.76% | 1.64 | 1.44 | `-24.7%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$120,963.22** | `-57.55%` | `1.04` |
| **P25 (Konservatif)** | \$338,238.00 | — | — |
| **P50 (Median)** | **\$637,895.17** | `-40.65%` | `1.64` |
| **P75 (Optimis)** | \$1,322,842.16 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$3,685,810.83 | `-29.33%` | `2.25` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `31.6%` | Peluang `MaxDD <= -55%` = `7.9%`
