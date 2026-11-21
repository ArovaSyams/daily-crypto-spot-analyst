# 📊 Daily Crypto Spot Analyst — Quant Science v8.0

**Update Terakhir:** `2026-11-21T20:03:12+03:00` &nbsp;|&nbsp; **Status Hari Ini:** 🟢 SIAP PANTAU & DCA SPOT

> [!TIP]
> **Mode Pasar `NORMAL_SPOT_SCAN`:** NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss.

## 🌐 Kondisi Pasar & Kompas Makro

| Indikator | Nilai Saat Ini | Catatan Singkat |
| :--- | :--- | :--- |
| **Fear & Greed Index** | **12 (Extreme Fear)** (`+0` 1d) | Sentimen pasar kripto global |
| **Bitcoin (BTC)** | **$60,218** | 1D RSI `17.35` • Z-Score `-2.85` • ADX `44.28` |
| **Ethereum (ETH)** | **$1,687** | 1D RSI `19.25` • Z-Score `-2.66` |
| **Dominasi & Likuiditas** | BTC.D `57.89%` • Stablecoin.D `11.65%` | Kompas rotasi modal BTC vs Altcoin |
| **Regime HMM (BTC 2-State)** | 🔴 `HIGH_STRESS` (P(Stress) `99.3%`, mult `0.55x`) | Hidden Markov 2-state transmisi tenang vs stres volatilitas |
| **Sentimen Leverage (Info)** | Funding `0.001%` (`NEUTRAL_FUNDING`) | Termometer crowding saja (trading tetap 100% Spot Halal) |
| **Event Makro Terdekat** | **H-18** (2026-12-09) — FOMC Interest Rate Decision & Dot Plot (Dec 8-9, 2026) | Blackout otomatis aktif pada H-2 |

## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko

| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |
| :--- | :--- | :--- |
| **Total Ekuitas (Gross / Net)** | 🟢 **`$10,000.53` (`+0.01%`)** | Setelah biaya fee: **`$10,000.12` (`+0.00%`)** |
| **Sisa Kas Menganggur** | **`$9,676.00`** | `██████████` 96.8% |
| **Modal Aktif di Koin** | Cost `$324.00` → Nilai `$324.53` | Unrealized PnL `$+0.53` • Fee tercatat `$0.41` |
| **Profit / Loss Terealisasi** | **`$+0.00`** (`+$0.00` / `-$0.00`) | Net After-Fee `$-0.41` • Profit Factor `Pending` • MaxDD `0.00%` |
| **Riwayat Exit Algoritmik** | `1` eksekusi tercatat | TP1 Parsial `0` • Trailing `0` • TP2 `0` • Breakeven `0` • SL `0` • Time-Stop `0` |

| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |
| :--- | :--- | :--- |
| **Portfolio Heat ($10,000 Virtual)** | **`1.18%` / `6.0%` max** | `██░░░░░░░░` 19.7% • Sisa kapasitas `4.82%` |
| **Posisi Simulasi Terpantau** | Total **1** (**1** Aktif) | Win Rate `Pending` • Brier Score `Pending` • Kalibrasi `INSUFFICIENT_SAMPLE (<5)` (Shift `+0.00%`) |
| **Batas Sektor Aktif** | Cap maks `2` per sektor | `L1_HIGH_PERF` **1/2** (Aman) |
| **Risiko Ekor & Circuit Breaker** | 🟢 Normal (DD `0.0%`) | CVaR95 `-11.7%` • BTC R² `0.547` • Turb 🚨 SHOCK (Alloc 70%) `D²=2.26` (`P93.3%`) |
| **Bobot HRP & Regime HMM** | HMM `HIGH_STRESS` (`99.3%`) | Top HRP: TRX `70.7%`, AVAX `4.4%`, QNT `1.5%`, ATOM `9.2%`, RENDER `4.0%` |
| **Audit Faktor (Spearman Rank IC)** | `COLLECTING_HISTORY (<10 matured)` (`0/10` snap) | Mean IC `None` • W: T `1.0` • Tok `1.0` • OC `1.0` • Liq `1.0` |

## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)

| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |
| :--- | :---: | :--- | :--- |
| **1. Kompas Makro & Turbulence** | 🟢 LOLOS | Regime `NORMAL_SPOT_SCAN` • Turb `D²=2.26` (`P93.3%`, Shock: `True`) • CB `False` | Kondisi makro aman untuk mencari entri spot selektif |
| **2. Teknikal, Orderflow & SFP/Squeeze** | 🟢 AKTIF | Diuji `27` aset • SFP `1` • TTM BullFire `0` • BullDiv `9` • POC+AVWAP `0` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |
| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | 🟢 ADA | Stat-Sig (FDR/DSR): `4` • `DSR >= 0.75`: `3` • FF3 Pure Alpha+: `8` • Stationary OU: `9` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |
| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC 0/10` | `Consensus >= 2/4`: `25` • `PostWin >= 55%`: `10` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |
| **5. Eligibility, 4H & Microstructure Gate** | 🟢 LOLOS | Lolos: **`7`** (`Top3: 3`) dari `26` non-cooldown | **Penolakan:** Posterior Win Prob < 55%: `17`, Expectancy historis negatif: `5`, Quarter-Kelly / Heat 0%: `18`, WATCH_FALLING_KNIFE: `17` → Verdict: **`QUALIFIED_SPOT_CANDIDATES`** |

## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)

| Rank | Aset | Skor & Peluang | Syariah, 4H & Sinyal v8 | Alokasi Modal Virtual & HRP | Zona Beli DCA (T1 / T2 / T3) | Cut-Loss & Estimasi OU | Target Profit (`TP1` / `TP2`) |
| :---: | :--- | :---: | :--- | :---: | :--- | :---: | :--- |
| **#1** | **AVAX** (Avalanche) | **81.2/100**<br>Win `59.9%` | `Tier-1 Pure`<br>4H: `BULL_BOUNCE_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`3.1%`** (`$310`)<br>HRP `4.4%` | T1: `6.443–6.6652`<br>T2: `6.065–6.3296`<br>T3: `5.6491–5.9516` | **$5.402**<br>OU ~`10d` (No Auto-TS) | **TP1:** $8.754 (`+32.0%`, cair `45.0%`)<br>**TP2:** $10.11 (`+52.43%`, sisa `55.0%`) |
| **#2** | **QNT** (Quant) | **77.5/100**<br>Win `71.1%` | `Tier-1 Pure`<br>4H: `BULL_BOUNCE_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`2.4%`** (`$240`)<br>HRP `1.5%` | T1: `138.0625–141.7653`<br>T2: `132.0674–136.264`<br>T3: `125.4729–130.2689` | **$107.21**<br>OU ~`30d` (No Auto-TS) | **TP1:** $186.20 (`+32.0%`, cair `35.0%`)<br>**TP2:** $246.85 (`+75.0%`, sisa `65.0%`) |
| **#3** | **RENDER** (Render) | **76.3/100**<br>Win `63.5%` | `Tier-1 Pure`<br>4H: `BULL_BOUNCE_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`4.6%`** (`$460`)<br>HRP `4.0%` | T1: `1.2623–1.3085`<br>T2: `1.1829–1.2385`<br>T3: `1.0955–1.159` | **$1.052**<br>OU ~`17d` (No Auto-TS) | **TP1:** $1.639 (`+25.9%`, cair `45.0%`)<br>**TP2:** $2.069 (`+58.92%`, sisa `55.0%`) |

<details>
<summary>🔬 Lihat Metrik Kuantitatif Lanjutan Finalis v8.0 (HMM, Vol Cone, Conformal TP/SL, HRP, VPIN, Cross-Exch Disp, DSR, FF3 Alpha)</summary>

| Rank | Aset | Skor / Consensus / HRP | Teknikal, SFP/Sqz & Vol Cone | POC / Cap AVWAP | Backtest 1500D & DSR | p / FDR-q / Stable | FF3 Alpha / Peer Z / OU HL | TailRisk & Conformal | 4H / OB / VPIN / Disp / Dev / TVL |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | **AVAX** | **81.2/100**<br>`HIGH_CONVICTION (4/4)`<br>HRP `4.4%` | RSI `28.74` • Z `-2.29` • H `0.529`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.423`<br>VolCone: 30D `83.1%` (`P91.1%`, `NORMAL_VOL`) | POC `-24.59%` (`False`)<br>CapAVWAP Reclaim: `False` | `26` sigs, EV `2.26%` (B `-2.43%` / S `2.27%`)<br>Sharpe `0.148` • DSR `0.1027` • Hold `15.5d` | `0.273` / `0.434` / `True` | FF3 `-17.62%/yr` (R² `0.688`)<br>Peer Z `0.63` • HL `2.2d` (Max `10d`) | Win `59.9%` • CVaR `-32.93%`<br>Q-Kelly `10.7%` • TailCorr `-0.034`<br>Conf TP1 `$7.013` • SL `$5.384` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `38.88`)<br>OB: `1.51` bps • Bid `$213.9K`<br>VPIN: `0.1238` (Sell `0.1`, `BALANCED`) • Disp `1.51` bps<br>Dev: `ACTIVE` (`None`c) • TVL Δ `16.94%` |
| #2 | **QNT** | **77.5/100**<br>`HIGH_CONVICTION (4/4)`<br>HRP `1.5%` | RSI `32.52` • Z `-2.14` • H `0.647`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.602`<br>VolCone: 30D `99.0%` (`P77.7%`, `NORMAL_VOL`) | POC `-17.67%` (`False`)<br>CapAVWAP Reclaim: `False` | `30` sigs, EV `6.26%` (B `9.71%` / S `6.32%`)<br>Sharpe `0.564` • DSR `0.8376` • Hold `17.2d` | `0.0` / `0.0` / `True` | FF3 `300.0%/yr` (R² `0.207`)<br>Peer Z `1.06` • HL `40.1d` (Max `30d`) | Win `71.1%` • CVaR `-28.57%`<br>Q-Kelly `14.9%` • TailCorr `-0.205`<br>Conf TP1 `$152.25` • SL `$117.80` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `40.02`)<br>OB: `3.54` bps • Bid `$120.8K`<br>VPIN: `0.1196` (Sell `0.0403`, `BALANCED`) • Disp `2.84` bps<br>Dev: `UNAVAILABLE` (`None`c) • TVL Δ `None%` |
| #3 | **RENDER** | **76.3/100**<br>`HIGH_CONVICTION (4/4)`<br>HRP `4.0%` | RSI `34.01` • Z `-2.15` • H `0.534`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.379`<br>VolCone: 30D `91.6%` (`P79.9%`, `NORMAL_VOL`) | POC `-17.14%` (`False`)<br>CapAVWAP Reclaim: `False` | `18` sigs, EV `2.97%` (B `None%` / S `2.96%`)<br>Sharpe `0.168` • DSR `0.1741` • Hold `15.8d` | `0.128` / `0.346` / `True` | FF3 `35.97%/yr` (R² `0.618`)<br>Peer Z `-0.02` • HL `8.3d` (Max `17d`) | Win `63.5%` • CVaR `-34.91%`<br>Q-Kelly `11.9%` • TailCorr `-0.21`<br>Conf TP1 `$1.417` • SL `$1.024` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `39.04`)<br>OB: `7.7` bps • Bid `$382.3K`<br>VPIN: `0.0822` (Sell `0.1124`, `BALANCED`) • Disp `23.07` bps<br>Dev: `STALE` (`None`c) • TVL Δ `None%` |

</details>

## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)

| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |
| 2026-11-21 | **TRX** (TRON)<br>🧪 H+0d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $324.00 (T1) | $0.3053 → **$0.3058** | SL $0.2607<br>TP1 $0.3611 (55%) • TP2 $0.3977 | 🟢 **+$0.53** (`+0.16%`) | ⏳ 5 hr | [📄 Buka](reports/2026-11-21_TRX_AUTO.md) |

## 🔔 Peringatan & Sinyal Radar

### ⚡ Aksi & Peringatan Penting
- [HMM STRESS REGIME] BTC Hidden Markov P(Stress) = 99.3% (>= 55%, state `HIGH_STRESS`) — Alokasi posisi baru dipangkas 45% otomatis!
- [TURBULENCE SHOCK ALERT] Mahalanobis Turbulence Index = 2.26 (93.3th pct) — Alokasi posisi baru dipangkas 30% otomatis!
- [UNIVERSE DRIFT AUDIT] 1 aset UNIVERSE keluar dari Top-100 CoinGecko: ZRO(#102) — tinjau DISCOVERY_RADAR.md untuk rotasi pengganti.
- [SFP SPRING ALERT - ZRO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 9.07x, Sweep $1.342).

### 💰 Posisi Dekat Zona Beli / Target
- [PRICE ALERT - TRX] Berada di zona DCA Tranche 1 ($0.2988–$0.3068)

<details>
<summary>📈 Deteksi Bullish 1D RSI Divergence (10 sinyal terpantau)</summary>

- [DIVERGENCE ALERT - TRX] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - TRX] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 33.75).
- [DIVERGENCE ALERT - XRP] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 25.55).
- [DIVERGENCE ALERT - XLM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 28.21).
- [DIVERGENCE ALERT - BCH] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 25.8).
- [DIVERGENCE ALERT - NEAR] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 32.03).
- [DIVERGENCE ALERT - QNT] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 32.52).
- [DIVERGENCE ALERT - RENDER] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 34.01).
- [DIVERGENCE ALERT - ZRO] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 29.93).
- [DIVERGENCE ALERT - ATOM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 33.42).

</details>

---
<details>
<summary>📖 Panduan Singkat Membaca Istilah Dashboard (Untuk Pemula)</summary>

- **`DCA T1 / T2 / T3`:** Beli bertahap menjadi 3 cicilan (`40%` / `35%` / `25%` budget) agar rata-rata harga beli lebih aman saat pasar bergejolak.
- **`Cut-Loss (1D Close)`:** Batas rugi maksimal. Sistem menunggu penutupan candle harian (`00:00 UTC`), bukan *wick* sesaat, agar tidak mudah terkena jebakan turun sebentar.
- **`TP1` & `Trailing Stop`:** Begitu harga menyentuh `TP1`, sebagian posisi dicairkan otomatis dan stop-loss sisanya naik ke **impas (breakeven)**. Jika harga naik lagi ≥50% menuju `TP2`, **ATR Trailing Stop** aktif mengunci profit di atas `TP1`.
- **`Portfolio Heat` & `Sector Cap`:** Rem risiko real-life pada **dompet simulasi virtual `$10,000`** — maksimal `6.0%` risiko paralel dan maksimal `2` koin aktif di sektor yang sama.
- **`Tier-1 Pure` vs `Tier-2 Neutral`:** Klasifikasi pra-screening Syariah — `Tier-1` utilitas murni halal, `Tier-2` infrastruktur netral (wajib *hold spot murni*, tanpa staking/lending ribawi).
- **`Wyckoff SFP & TTM Squeeze`:** `SFP` mendeteksi sapuan stop-loss di bawah low 30 hari yang langsung direbut kembali oleh pembeli; `TTM Squeeze` menandai ledakan volatilitas naik setelah fase kompresi sempit (`BB < KC`).
- **`FF3 Alpha, DSR & Estimasi OU`:** `FF3 Alpha` mengukur kelebihan cuan murni di luar pasar/ukuran/momentum; `DSR` mencegah overfitting banyak koin; `Estimasi OU` (`No Auto-TS`) sekadar perkiraan kecepatan pantulan dari `OU Half-Life` tanpa memaksa jual otomatis (kecuali `[TIME-STAGNATION INFO]` di ≥45 hari).
- **`Turbulence Index & Tail Corr`:** Mengukur guncangan korelasi lintas aset saat pasar panik; jika memuncak, sistem memangkas porsi beli baru otomatis.

</details>
