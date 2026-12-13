# 🧪 Quant Science v12.10.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-13T05:44:28+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-25` → `2026-12-11` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.10.0`)** | **\$644,022.29** | **+6340.2%** | **+66.8%** | **-31.73%** | **2.11** | **1.53** | `-13.8%` |
| **Leave-QNT-Out** *(tanpa kontributor #1)* | \$592,381.80 | +5823.8% | +65.1% | -31.91% | 2.04 | 1.52 | `-15.0%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$631,777.86 | +6217.8% | +66.5% | -31.89% | 2.08 | 1.52 | `-15.3%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$416,543.49 | +4065.4% | +58.1% | -33.83% | 1.72 | 1.42 | `-14.4%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$98,413.45** | `-55.41%` | `1.01` |
| **P25 (Konservatif)** | \$258,181.00 | — | — |
| **P50 (Median)** | **\$467,445.41** | `-38.93%` | `1.61` |
| **P75 (Optimis)** | \$926,675.60 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$2,426,510.14 | `-27.89%` | `2.22` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`99.9%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `25.2%` | Peluang `MaxDD <= -55%` = `5.7%`
