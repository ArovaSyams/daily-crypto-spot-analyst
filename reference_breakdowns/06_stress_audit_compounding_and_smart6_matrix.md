# Ringkasan Lengkap Stress Audit 8 Tahun, Compounding & Matriks Smart 6-Slot DCA

- **Sumber Data:** `data/stress_test_latest.json` (`generated_at`: `2026-12-13T13:57:29+00:00` · `v12.13.0` · Regulasi Tokocrypto tanpa `ZEC`).
- **Verdict Institutional Resilience:** **`PASS_INSTITUTIONAL_RESILIENCE`** · Kurs DCA Dashboard: `Rp 18,495 / USD`.

## 1. Extreme Stress-Test Audit (8 Tahun Lump-Sum `\$10,000`)

| Skenario Uji | Ekuitas Akhir | Net ROI | CAGR/thn | MaxDD | Calmar | Sharpe | Sortino | PF | Trade |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 8Y (`Dynamic 75/50/35%`)** | \$1,450,393.01 | +14,403.93% | +84.35% | -34.10% | 2.47 | 1.66 | 2.88 | 3.28 | 291 |
| **Leave-Top1-Out (Tanpa `QNT`)** | \$1,210,866.19 | +12,008.66% | +80.30% | -33.69% | 2.38 | 1.63 | 2.79 | 2.87 | 284 |
| **LUNA/FTT + 2024 Collapse Shock (`-95%/-90%/-85%`)** | \$1,430,324.10 | +14,203.24% | +84.03% | -35.16% | 2.39 | 1.64 | 2.82 | 3.2 | 290 |
| **2× Friction Shock (Double Fee & Slippage)** | \$1,016,016.32 | +10,060.16% | +76.46% | -34.28% | 2.23 | 1.55 | 2.64 | 2.54 | 300 |

## 2. Perbandingan Strategi Compounding 8 Tahun (`\$10,000` Lump Sum)

| Mode Compounding | Ekuitas Akhir | Net ROI | CAGR | MaxDD | Calmar | Sharpe | Profit Factor | Trade |
| :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dynamic 75/50/35% (Aktif)** | \$1,450,393.01 | +14,403.93% | +84.35% | -34.10% | 2.47 | 1.66 | 3.28 | 291 |
| **Full 100% Compounding** | \$1,172,823.90 | +11,628.24% | +79.60% | -39.72% | 2.0 | 1.53 | 2.04 | 267 |
| **None 0% (Modal Pokok Saja)** | \$129,500.70 | +1,195.01% | +36.99% | -21.34% | 1.73 | 1.51 | 5.23 | 302 |

## 3. Monte Carlo Circular Block Bootstrap (`1,000×` Simulasi Acak, Block `15` Hari)

- **Probabilitas Profit:** `100.0%` · **Probabilitas ≥ 2× Modal:** `100.0%`
- **Ekuitas Persentil:** `P5 Worst` = **`\$174,215.52`** · `P25` = `\$503,978.37` · **`Median P50`** = **`\$971,432.02`** · `P95` = `\$5,942,194.13`
- **Drawdown & Sharpe:** `MaxDD P5 Worst` = `-56.99%` · `MaxDD Median` = `-40.6%` · `Sharpe P5/Median/P95` = `1.14 / 1.74 / 2.35`

## 4. Matriks Lengkap Simulasi DCA Smart 6-Slot Hybrid (1Y – 8Y, `Dynamic Compounding` + `War-Chest`)

| Nominal DCA / Bln | Horizon | Total Setor | Backtest Sistem | Est. Realistis (OOS -37%) | DCA BTC Saja | TWR | MaxDD TWR | War-Chest |
| :--- | :---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| **Rp 500rb** | 1Y (12 bln) | Rp 6.00 jt | **Rp 7.33 jt** | Rp 6.48 jt | Rp 4.83 jt | +17.1% | -18.9% | 6× |
| **Rp 500rb** | 2Y (24 bln) | Rp 12.00 jt | **Rp 13.97 jt** | Rp 11.93 jt | Rp 8.41 jt | -7.4% | -41.7% | 8× |
| **Rp 500rb** | 3Y (36 bln) | Rp 18.00 jt | **Rp 24.96 jt** | Rp 18.62 jt | Rp 14.78 jt | +94.0% | -41.0% | 12× |
| **Rp 500rb** | 4Y (48 bln) | Rp 24.00 jt | **Rp 51.98 jt** | Rp 31.34 jt | Rp 29.17 jt | +396.3% | -39.8% | 16× |
| **Rp 500rb** | 5Y (60 bln) | Rp 30.00 jt | **Rp 73.87 jt** | Rp 40.70 jt | Rp 41.43 jt | +262.0% | -39.4% | 20× |
| **Rp 500rb** | 6Y (72 bln) | Rp 36.00 jt | **Rp 153.89 jt** | Rp 63.72 jt | Rp 50.73 jt | +2,430.8% | -38.6% | 21× |
| **Rp 500rb** | 7Y (84 bln) | Rp 42.00 jt | **Rp 569.15 jt** | Rp 130.11 jt | Rp 90.15 jt | +10,532.0% | -34.8% | 25× |
| **Rp 500rb** | 8Y (96 bln) | Rp 48.00 jt | **Rp 1,020.91 jt** | Rp 191.41 jt | Rp 154.09 jt | +10,784.2% | -35.4% | 28× |
| **Rp 1 Jt** | 1Y (12 bln) | Rp 12.00 jt | **Rp 14.72 jt** | Rp 13.02 jt | Rp 9.65 jt | +19.2% | -17.6% | 6× |
| **Rp 1 Jt** | 2Y (24 bln) | Rp 24.00 jt | **Rp 28.00 jt** | Rp 23.91 jt | Rp 16.81 jt | -3.1% | -36.6% | 8× |
| **Rp 1 Jt** | 3Y (36 bln) | Rp 36.00 jt | **Rp 50.61 jt** | Rp 37.51 jt | Rp 29.55 jt | +113.9% | -39.2% | 12× |
| **Rp 1 Jt** | 4Y (48 bln) | Rp 48.00 jt | **Rp 103.21 jt** | Rp 62.42 jt | Rp 58.33 jt | +386.4% | -39.9% | 16× |
| **Rp 1 Jt** | 5Y (60 bln) | Rp 60.00 jt | **Rp 147.73 jt** | Rp 81.38 jt | Rp 82.87 jt | +262.6% | -39.4% | 20× |
| **Rp 1 Jt** | 6Y (72 bln) | Rp 72.00 jt | **Rp 303.76 jt** | Rp 127.13 jt | Rp 101.46 jt | +2,131.2% | -38.6% | 21× |
| **Rp 1 Jt** | 7Y (84 bln) | Rp 84.00 jt | **Rp 1,150.38 jt** | Rp 261.11 jt | Rp 180.30 jt | +10,912.7% | -34.8% | 25× |
| **Rp 1 Jt** | 8Y (96 bln) | Rp 96.00 jt | **Rp 2,050.96 jt** | Rp 384.19 jt | Rp 308.18 jt | +10,916.0% | -35.4% | 28× |
| **Rp 5 Jt** | 1Y (12 bln) | Rp 60.00 jt | **Rp 73.62 jt** | Rp 65.12 jt | Rp 48.27 jt | +19.2% | -17.5% | 6× |
| **Rp 5 Jt** | 2Y (24 bln) | Rp 120.00 jt | **Rp 139.93 jt** | Rp 119.49 jt | Rp 84.06 jt | -5.5% | -39.1% | 8× |
| **Rp 5 Jt** | 3Y (36 bln) | Rp 180.00 jt | **Rp 253.01 jt** | Rp 187.60 jt | Rp 147.76 jt | +112.9% | -39.0% | 12× |
| **Rp 5 Jt** | 4Y (48 bln) | Rp 240.00 jt | **Rp 516.13 jt** | Rp 312.16 jt | Rp 291.66 jt | +386.0% | -39.9% | 16× |
| **Rp 5 Jt** | 5Y (60 bln) | Rp 300.00 jt | **Rp 738.69 jt** | Rp 406.90 jt | Rp 414.34 jt | +262.7% | -39.4% | 20× |
| **Rp 5 Jt** | 6Y (72 bln) | Rp 360.00 jt | **Rp 1,530.11 jt** | Rp 637.12 jt | Rp 507.32 jt | +2,250.1% | -38.6% | 21× |
| **Rp 5 Jt** | 7Y (84 bln) | Rp 420.00 jt | **Rp 5,730.24 jt** | Rp 1,303.60 jt | Rp 901.49 jt | +10,840.2% | -34.8% | 25× |
| **Rp 5 Jt** | 8Y (96 bln) | Rp 480.00 jt | **Rp 10,251.29 jt** | Rp 1,920.91 jt | Rp 1,540.90 jt | +10,900.8% | -35.4% | 28× |

## 5. Perbandingan Mode DCA 8 Tahun (War-Chest vs Setor Langsung · Dynamic vs Full vs None)

| Nominal DCA / Bln | Mode Compounding | Mode Kas | Ekuitas Akhir (8Y) | Est. OOS (-37%) | TWR | MaxDD |
| :--- | :--- | :--- | ---: | ---: | :---: | :---: |
| **Rp 500rb** | Dynamic 75/50/35% | War-Chest BTC<=EMA50 | **Rp 1,020.91 jt** | Rp 191.41 jt | +10,784.2% | -35.4% |
| **Rp 500rb** | Dynamic 75/50/35% | Langsung Kas | **Rp 1,022.62 jt** | Rp 191.19 jt | +10,155.4% | -35.4% |
| **Rp 500rb** | Full 100% | War-Chest BTC<=EMA50 | **Rp 760.92 jt** | Rp 125.29 jt | +8,154.6% | -42.0% |
| **Rp 500rb** | Full 100% | Langsung Kas | **Rp 762.79 jt** | Rp 125.21 jt | +7,684.3% | -42.0% |
| **Rp 500rb** | None 0% | War-Chest BTC<=EMA50 | **Rp 245.93 jt** | Rp 96.96 jt | +2,106.4% | -23.7% |
| **Rp 500rb** | None 0% | Langsung Kas | **Rp 245.94 jt** | Rp 96.79 jt | +1,974.9% | -23.9% |
| **Rp 1 Jt** | Dynamic 75/50/35% | War-Chest BTC<=EMA50 | **Rp 2,050.96 jt** | Rp 384.19 jt | +10,916.0% | -35.4% |
| **Rp 1 Jt** | Dynamic 75/50/35% | Langsung Kas | **Rp 2,060.01 jt** | Rp 384.23 jt | +10,434.1% | -35.4% |
| **Rp 1 Jt** | Full 100% | War-Chest BTC<=EMA50 | **Rp 1,521.86 jt** | Rp 250.58 jt | +8,155.1% | -42.0% |
| **Rp 1 Jt** | Full 100% | Langsung Kas | **Rp 1,531.22 jt** | Rp 250.82 jt | +7,807.7% | -42.0% |
| **Rp 1 Jt** | None 0% | War-Chest BTC<=EMA50 | **Rp 492.68 jt** | Rp 194.41 jt | +2,143.6% | -21.6% |
| **Rp 1 Jt** | None 0% | Langsung Kas | **Rp 492.93 jt** | Rp 194.10 jt | +2,037.5% | -21.7% |
| **Rp 5 Jt** | Dynamic 75/50/35% | War-Chest BTC<=EMA50 | **Rp 10,251.29 jt** | Rp 1,920.91 jt | +10,900.8% | -35.4% |
| **Rp 5 Jt** | Dynamic 75/50/35% | Langsung Kas | **Rp 10,296.17 jt** | Rp 1,921.14 jt | +10,418.4% | -35.4% |
| **Rp 5 Jt** | Full 100% | War-Chest BTC<=EMA50 | **Rp 7,609.25 jt** | Rp 1,252.90 jt | +8,155.0% | -42.0% |
| **Rp 5 Jt** | Full 100% | Langsung Kas | **Rp 7,656.12 jt** | Rp 1,254.09 jt | +7,808.1% | -42.0% |
| **Rp 5 Jt** | None 0% | War-Chest BTC<=EMA50 | **Rp 2,461.59 jt** | Rp 972.01 jt | +2,100.3% | -21.3% |
| **Rp 5 Jt** | None 0% | Langsung Kas | **Rp 2,462.35 jt** | Rp 970.44 jt | +1,993.1% | -21.4% |