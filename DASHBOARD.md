# 📊 Daily Crypto Spot Analyst — Quant Science v9.0

**Update Terakhir:** `2026-11-22T11:41:58+03:00` &nbsp;|&nbsp; **Status Hari Ini:** 🟢 SIAP PANTAU & DCA SPOT

> [!TIP]
> **Mode Pasar `NORMAL_SPOT_SCAN`:** NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss.

## 🌐 Kondisi Pasar & Kompas Makro

| Indikator | Nilai Saat Ini | Catatan Singkat |
| :--- | :--- | :--- |
| **Fear & Greed Index** | **11 (Extreme Fear)** (`-1` 1d) | Sentimen pasar kripto global |
| **Bitcoin (BTC)** | **$60,068** | 1D RSI `22.5` • Z-Score `-2.42` • ADX `46.93` |
| **Ethereum (ETH)** | **$1,691** | 1D RSI `25.92` • Z-Score `-2.21` |
| **Dominasi & Likuiditas** | BTC.D `57.77%` • Stablecoin.D `11.69%` | Kompas rotasi modal BTC vs Altcoin |
| **Arus Fiat Stablecoin (Nominal)** | `$243.21B` (7D `-0.49%` • 30D `-4.47%` • `LIQUIDITY_DRAIN_BURN`) | Mint vs Burn riil `USDT+USDC` lintas-chain (bebas bias harga BTC) |
| **Regime HMM (BTC 2-State)** | 🔴 `HIGH_STRESS` (P(Stress) `99.3%`, mult `0.55x`) | Hidden Markov 2-state transmisi tenang vs stres volatilitas |
| **Sentimen Leverage (Info)** | Funding `0.0061%` (`NEUTRAL_FUNDING`) | Termometer crowding saja (trading tetap 100% Spot Halal) |
| **Event Makro Terdekat** | **H-17** (2026-12-09) — FOMC Interest Rate Decision & Dot Plot (Dec 8-9, 2026) | Blackout otomatis aktif pada H-2 |

## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko

| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |
| :--- | :--- | :--- |
| **Total Ekuitas (Gross / Net)** | 🟢 **`$10,005.56` (`+0.06%`)** | Setelah biaya fee: **`$10,004.86` (`+0.05%`)** |
| **Sisa Kas Menganggur** | **`$9,440.00`** | `█████████░` 94.4% |
| **Modal Aktif di Koin** | Cost `$560.00` → Nilai `$565.56` | Unrealized PnL `$+5.56` • Fee tercatat `$0.70` |
| **Profit / Loss Terealisasi** | **`$+0.00`** (`+$0.00` / `-$0.00`) | Net After-Fee `$-0.70` • Profit Factor `Pending` • MaxDD `0.00%` |
| **Riwayat Exit Algoritmik** | `2` eksekusi tercatat | TP1 Parsial `0` • Trailing `0` • TP2 `0` • Breakeven `0` • SL `0` • Time-Stop `0` |

| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |
| :--- | :--- | :--- |
| **Portfolio Heat ($10,000 Virtual)** | **`2.26%` / `6.0%` max** | `████░░░░░░` 37.7% • Sisa kapasitas `3.74%` |
| **Posisi Simulasi Terpantau** | Total **2** (**2** Aktif) | Win Rate `Pending` • Brier Score `Pending` • Kalibrasi `INSUFFICIENT_SAMPLE (<5)` (Shift `+0.00%`) |
| **Batas Sektor Aktif** | Cap maks `2` per sektor | `INFRA_COMPUTE_STORAGE` **1/2** (Aman) • `L1_HIGH_PERF` **1/2** (Aman) |
| **Risiko Ekor & Circuit Breaker** | 🟢 Normal (DD `0.0%`) | CVaR95 `-14.44%` • BTC R² `0.527` • Turb 🟢 Normal `D²=0.65` (`P58.3%`) |
| **Bobot HRP & Regime HMM** | HMM `HIGH_STRESS` (`99.3%`) | Top HRP: TRX `70.1%`, RENDER `3.8%`, QNT `1.6%`, NEAR `1.9%`, AVAX `4.4%` |
| **Audit Faktor (Spearman Rank IC)** | `COLLECTING_HISTORY (<10 matured)` (`0/10` snap) | Mean IC `None` • W: T `1.0` • Tok `1.0` • OC `1.0` • Liq `1.0` |

## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)

| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |
| :--- | :---: | :--- | :--- |
| **1. Kompas Makro & Turbulence** | 🟢 LOLOS | Regime `NORMAL_SPOT_SCAN` • Turb `D²=0.65` (`P58.3%`, Shock: `False`) • CB `False` | Kondisi makro aman untuk mencari entri spot selektif |
| **2. Teknikal, Orderflow & SFP/Squeeze** | 🟢 AKTIF | Diuji `27` aset • SFP `17` • TTM BullFire `0` • BullDiv `9` • POC+AVWAP `0` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |
| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | 🟢 ADA | Stat-Sig (FDR/DSR): `1` • `DSR >= 0.75`: `1` • FF3 Pure Alpha+: `8` • Stationary OU: `9` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |
| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC 0/10` | `Consensus >= 2/4`: `27` • `PostWin >= 55%`: `8` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |
| **5. Eligibility, 4H & Microstructure Gate** | 🟢 LOLOS | Lolos: **`4`** (`Top3: 3`) dari `25` non-cooldown | **Penolakan:** WATCH_FALLING_KNIFE: `17`, Posterior Win Prob < 55%: `19`, Quarter-Kelly / Heat 0%: `18`, Expectancy historis negatif: `4` → Verdict: **`QUALIFIED_SPOT_CANDIDATES`** |

## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)

| Rank | Aset | Skor & Peluang | Syariah, 4H & Sinyal v9 | Alokasi Modal Virtual & HRP | Zona Beli DCA (T1 / T2 / T3) | Cut-Loss & Estimasi OU | Target Profit (`TP1` / `TP2`) |
| :---: | :--- | :---: | :--- | :---: | :--- | :---: | :--- |
| **#1** | **QNT** (Quant) | **72.0/100**<br>Win `67.4%` | `Tier-1 Pure`<br>4H: `STABILIZING` • `SFP-` • Sqz `NEUTRAL` | **`3.4%`** (`$340`)<br>HRP `1.6%` | T1: `136.9173–140.5894`<br>T2: `130.972–135.1337`<br>T3: `124.4322–129.1884` | **$106.32**<br>OU ~`30d` (No Auto-TS) | **TP1:** $184.65 (`+32.0%`, cair `35.0%`)<br>**TP2:** $244.81 (`+75.0%`, sisa `65.0%`) |
| **#2** | **NEAR** (NEAR Protocol) | **71.7/100**<br>Win `63.5%` | `Tier-1 Pure`<br>4H: `STABILIZING` • `SFP✅` • Sqz `NEUTRAL` | **`3.4%`** (`$340`)<br>HRP `1.9%` | T1: `2.8489–2.9366`<br>T2: `2.7029–2.8051`<br>T3: `2.5421–2.659` | **$2.221**<br>OU ~`30d` (No Auto-TS) | **TP1:** $3.857 (`+32.0%`, cair `35.0%`)<br>**TP2:** $5.114 (`+75.0%`, sisa `65.0%`) |
| **#3** | **ZEC** (Zcash) | **67.8/100**<br>Win `59.9%` | `Tier-2 Neutral`<br>4H: `BULL_BOUNCE_CONFIRMED` • `SFP✅` • Sqz `NEUTRAL` | **`3.5%`** (`$350`)<br>HRP `5.7%` | T1: `772.7719–801.6885`<br>T2: `722.9156–757.815`<br>T3: `668.0738–707.9588` | **$606.25**<br>OU ~`17d` (No Auto-TS) | **TP1:** $1,053 (`+32.0%`, cair `40.0%`)<br>**TP2:** $1,396 (`+75.0%`, sisa `60.0%`) |

<details>
<summary>🔬 Lihat Metrik Kuantitatif Lanjutan Finalis v9.0 (P/F, CMF20, Amihud30D, Kalman, 1W R:R, CS-Alpha, HMM, Vol Cone, Conformal, HRP, VPIN, DSR, FF3)</summary>

| Rank | Aset | Skor / Consensus / HRP | Teknikal, Kalman, 1W & Vol Cone | POC / CMF / Amihud | Backtest 1500D (45D) & DSR | p (Block) / FDR-q / Stable | FF3 / CS-Alpha / OU / P/F | TailRisk, Bayes & Conformal | 4H / OB / VPIN / Disp / Dev / TVL |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | **QNT** | **72.0/100**<br>`HIGH_CONVICTION (4/4)`<br>HRP `1.6%` | RSI `35.4` • Z `-1.85` • H `0.647`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.564`<br>Kalman `-1.889%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `2.12x`)<br>VolCone: 30D `96.1%` (`P79.4%`, `NORMAL_VOL`) | POC `-17.77%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.2053`<br>Amihud30 `0.3972` %/$1M | `25` sigs, EV `6.91%` (B `9.03%` / S `7.35%`)<br>Sharpe `0.526` • DSR `0.6943` • Hold `23.5d` | `0.168` / `0.508` / `True` | FF3 `300.0%/yr` (R² `0.21`) • CS-Z `1.04`<br>Peer Z `1.04` • HL `39.6d` (Max `30d`)<br>P/F `Nonex` • Yield `None%` (`NO_FEE_DATA`) | Win `67.4%` (Bkt `3/4`) • CVaR `-27.25%`<br>Q-Kelly `13.6%` • TailCorr `0.568`<br>Conf TP1 `$156.97` • SL `$121.26` | 4H: `STABILIZING` (RSI `39.67`)<br>OB: `2.14` bps • Bid `$156.2K`<br>VPIN: `0.1199` (Sell `0.0438`, `BALANCED`) • Disp `4.29` bps<br>Dev: `UNAVAILABLE` (`None`c) • TVL Δ `None%` |
| #2 | **NEAR** | **71.7/100**<br>`HIGH_CONVICTION (4/4)`<br>HRP `1.9%` | RSI `33.24` • Z `-2.0` • H `0.701`<br>`SFP✅` • Sqz `NEUTRAL` • ER `0.443`<br>Kalman `-1.739%/d` (`DOWNTREND_PRESSURE`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `2.04x`)<br>VolCone: 30D `107.8%` (`P69.3%`, `NORMAL_VOL`) | POC `-25.62%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.1078`<br>Amihud30 `0.0448` %/$1M | `24` sigs, EV `10.42%` (B `6.51%` / S `10.23%`)<br>Sharpe `0.502` • DSR `0.6404` • Hold `21.2d` | `0.228` / `0.508` / `True` | FF3 `132.95%/yr` (R² `0.65`) • CS-Z `0.39`<br>Peer Z `1.19` • HL `20.9d` (Max `30d`)<br>P/F `3274.6x` • Yield `0.03%` (`OVERVALUED_HYPE_MULTIPLE`) | Win `63.5%` (Bkt `3/4`) • CVaR `-34.84%`<br>Q-Kelly `12.2%` • TailCorr `0.288`<br>Conf TP1 `$3.326` • SL `$2.284` | 4H: `STABILIZING` (RSI `38.96`)<br>OB: `3.42` bps • Bid `$1.19M`<br>VPIN: `0.1066` (Sell `0.0612`, `BALANCED`) • Disp `6.85` bps<br>Dev: `ACTIVE` (`None`c) • TVL Δ `0.18%` |
| #3 | **ZEC** | **67.8/100**<br>`HIGH_CONVICTION (4/4)`<br>HRP `5.7%` | RSI `31.29` • Z `-2.6` • H `0.56`<br>`SFP✅` • Sqz `NEUTRAL` • ER `0.64`<br>Kalman `-2.702%/d` (`DOWNTREND_PRESSURE`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `3.08x`)<br>VolCone: 30D `107.6%` (`P51.5%`, `NORMAL_VOL`) | POC `11.95%` (`True`)<br>CapAVWAP `False` • CMF20 `-0.1089`<br>Amihud30 `0.0241` %/$1M | `19` sigs, EV `6.37%` (B `-3.58%` / S `9.72%`)<br>Sharpe `0.304` • DSR `0.3006` • Hold `21.7d` | `0.47` / `0.508` / `True` | FF3 `-78.41%/yr` (R² `0.531`) • CS-Z `0.44`<br>Peer Z `-1.16` • HL `8.3d` (Max `17d`)<br>P/F `Nonex` • Yield `None%` (`NO_FEE_DATA`) | Win `59.9%` (Bkt `3/4`) • CVaR `-48.08%`<br>Q-Kelly `11.0%` • TailCorr `0.159`<br>Conf TP1 `$932.60` • SL `$551.04` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `38.31`)<br>OB: `0.13` bps • Bid `$583.1K`<br>VPIN: `0.0821` (Sell `0.0636`, `BALANCED`) • Disp `6.02` bps<br>Dev: `STALE` (`None`c) • TVL Δ `None%` |

</details>

## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)

| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |
| 2026-11-22 | **RENDER** (Render)<br>🧪 H+0d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $236.00 (T1) | $1.312 → **$1.347** | SL $1.073<br>TP1 $1.645 (45%) • TP2 $2.082 | 🟢 **+$6.30** (`+2.67%`) | ⏳ 5 hr | [📄 Buka](reports/2026-11-22_RENDER.md) |
| 2026-11-21 | **TRX** (TRON)<br>🧪 H+1d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $324.00 (T1) | $0.3053 → **$0.3046** | SL $0.2607<br>TP1 $0.3611 (55%) • TP2 $0.3977 | 🔴 **-$0.74** (`-0.23%`) | ⏳ 4 hr | [📄 Buka](reports/2026-11-21_TRX_AUTO.md) |

## 🔔 Peringatan & Sinyal Radar

### ⚡ Aksi & Peringatan Penting
- [HMM STRESS REGIME] BTC Hidden Markov P(Stress) = 99.3% (>= 55%, state `HIGH_STRESS`) — Alokasi posisi baru dipangkas 45% otomatis!
- [UNIVERSE DRIFT AUDIT] 1 aset UNIVERSE keluar dari Top-100 CoinGecko: ZRO(#102) — tinjau DISCOVERY_RADAR.md untuk rotasi pengganti.
- [SFP SPRING ALERT - BTC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.02x, Sweep $57,778).
- [SFP SPRING ALERT - SOL] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.78x, Sweep $67.15).
- [SFP SPRING ALERT - ZEC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.07x, Sweep $726.49).
- [SFP SPRING ALERT - LINK] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 8.41x, Sweep $8.246).
- [SFP SPRING ALERT - ADA] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 8.25x, Sweep $0.1379).
- [SFP SPRING ALERT - LTC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.85x, Sweep $39.45).
- [SFP SPRING ALERT - BCH] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.96x, Sweep $187.80).
- [SFP SPRING ALERT - NEAR] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 7.17x, Sweep $2.764).
- [SFP SPRING ALERT - XLM] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.53x, Sweep $0.1249).
- [SFP SPRING ALERT - TAO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.12x, Sweep $173.20).
- [SFP SPRING ALERT - SUI] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 20.17x, Sweep $0.6317).
- [SFP SPRING ALERT - HBAR] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 34.14x, Sweep $0.0500).
- [SFP SPRING ALERT - DOT] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.62x, Sweep $0.6500).
- [SFP SPRING ALERT - RENDER] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.74x, Sweep $1.231).
- [SFP SPRING ALERT - ETC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 34.61x, Sweep $5.320).
- [SFP SPRING ALERT - ALGO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.8x, Sweep $0.0712).
- [SFP SPRING ALERT - ZRO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 5.28x, Sweep $1.137).

### 💰 Posisi Dekat Zona Beli / Target
- [PRICE ALERT - RENDER] Mendekati (±3%) zona DCA Tranche 1 ($1.2746–$1.3186)
- [PRICE ALERT - TRX] Berada di zona DCA Tranche 1 ($0.2988–$0.3068)

<details>
<summary>📈 Deteksi Bullish 1D RSI Divergence (11 sinyal terpantau)</summary>

- [DIVERGENCE ALERT - RENDER] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - TRX] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - SOL] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 27.11).
- [DIVERGENCE ALERT - TRX] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 38.33).
- [DIVERGENCE ALERT - XRP] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 29.38).
- [DIVERGENCE ALERT - BCH] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 29.6).
- [DIVERGENCE ALERT - NEAR] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 33.24).
- [DIVERGENCE ALERT - XLM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 30.2).
- [DIVERGENCE ALERT - TAO] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 34.0).
- [DIVERGENCE ALERT - RENDER] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 36.47).
- [DIVERGENCE ALERT - ATOM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 30.46).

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
- **`FF3 Alpha, CS-Alpha & DSR`:** `FF3 Alpha` dan `CS-Alpha` mengukur kelebihan performa lintas-koin bebas bias korelasi BTC; `DSR` mencegah overfitting; `Politis-Romano Block Bootstrap` & `Bayes 4-Bucket` meredam inflasi sinyal kembar; `Estimasi OU` (`No Auto-TS`) memandu durasi pantulan tanpa jual paksa otomatis.
- **`Fundamental P/F, CMF20, Amihud & Kalman:`** `P/F` menilai kewajaran valuasi terhadap agregat fee nyata (`parentProtocol`); `CMF20` menangkap absorpsi order *limit bid* pasif; `Amihud30D` mengukur dampak harga per `$1M`; `Kalman Slope` melacak kecepatan tren log-harga adaptif + struktur `1W` EMA20.
- **`Turbulence Index & Tail Corr`:** Mengukur guncangan korelasi lintas aset saat pasar panik; jika memuncak, sistem memangkas porsi beli baru otomatis.

</details>
