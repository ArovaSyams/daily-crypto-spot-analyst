# 🧪 Quant Science v12.13.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-13T12:02:36+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-26` → `2026-12-12` (`2970` hari, `26` koin regulasi Tokocrypto tanpa `ZEC`, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.13.0`)** | **\$1,450,393.01** | **+14403.9%** | **+84.3%** | **-34.10%** | **2.47** | **1.66** | `-24.9%` |
| **Leave-QNT-Out** *(tanpa kontributor #1)* | \$1,210,866.19 | +12008.7% | +80.3% | -33.69% | 2.38 | 1.63 | `-27.3%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$1,430,324.10 | +14203.2% | +84.0% | -35.16% | 2.39 | 1.64 | `-29.1%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$1,016,016.32 | +10060.2% | +76.5% | -34.28% | 2.23 | 1.55 | `-26.0%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$174,215.52** | `-56.99%` | `1.14` |
| **P25 (Konservatif)** | \$503,978.37 | — | — |
| **P50 (Median)** | **\$971,432.02** | `-40.60%` | `1.74` |
| **P75 (Optimis)** | \$2,063,423.39 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$5,942,194.13 | `-29.28%` | `2.35` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `30.8%` | Peluang `MaxDD <= -55%` = `7.8%`
