# 🧪 Quant Science v12.12.0 — Extreme Stress-Test & Survival Audit (8 Tahun)

- **Generated:** `2026-12-13T07:44:04+00:00` | **Verdict:** **`PASS_INSTITUTIONAL_RESILIENCE`**
- **Periode Uji:** `2018-10-26` → `2026-12-12` (`2970` hari, Modal Awal `\$10,000`)

## 1. Tabel Perbandingan Skenario Ekstrem (Net After-Fee & Slippage)
| Skenario Stress Test | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Bear 2022 |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`v12.12.0`)** | **\$1,274,217.10** | **+12642.2%** | **+81.4%** | **-34.28%** | **2.38** | **1.62** | `-24.2%` |
| **Leave-QNT-Out** *(tanpa kontributor #1)* | \$936,705.75 | +9267.1% | +74.7% | -35.59% | 2.1 | 1.55 | `-28.3%` |
| **LUNA/FTT Collapse** *(`SOL -95%`, `AVAX -90%`, `UNI -85%`)* | \$1,202,220.82 | +11922.2% | +80.1% | -35.80% | 2.24 | 1.6 | `-28.5%` |
| **2× Friction Shock** *(Fee `25 bps`, Slip `20/50 bps`)* | \$795,518.26 | +7855.2% | +71.2% | -34.08% | 2.09 | 1.49 | `-25.2%` |

## 2. Distribusi 1.000× Monte Carlo Block Bootstrap (`block = 15 hari`)
| Persentil / Metrik | Ekuitas Akhir (dari `\$10,000`) | Max Drawdown | Sharpe Ratio |
| :--- | ---: | :---: | :---: |
| **P5 (Skenario Sangat Sial — 5% Terburuk)** | **\$153,855.11** | `-57.59%` | `1.1` |
| **P25 (Konservatif)** | \$444,160.67 | — | — |
| **P50 (Median)** | **\$854,996.09** | `-40.88%` | `1.7` |
| **P75 (Optimis)** | \$1,813,455.78 | — | — |
| **P95 (Skenario Sangat Beruntung)** | \$5,211,886.30 | `-29.59%` | `2.31` |

- **Probabilitas Profit (Akhir > `\$10,000`):** **`100.0%`** | **Probabilitas `>= 2×` Modal:** **`100.0%`**
- **Risiko Ekor (*Tail Risk*):** Peluang `MaxDD <= -45%` = `32.9%` | Peluang `MaxDD <= -55%` = `8.3%`
