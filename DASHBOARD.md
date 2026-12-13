# 📊 Daily Crypto Spot Analyst — Quant Science v12.10.0

**Update Terakhir:** `2026-12-13T08:00:44+03:00` &nbsp;|&nbsp; **Status Hari Ini:** 🔴 TAHAN KAS (STAND ASIDE)

> [!WARNING]
> **Mode Pasar `NORMAL_SPOT_SCAN`:** NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss.

## 🌐 Kondisi Pasar & Kompas Makro

| Indikator | Nilai Saat Ini | Catatan Singkat |
| :--- | :--- | :--- |
| **Fear & Greed Index** | **7 (Extreme Fear)** (`+0` 1d) | Sentimen pasar kripto global |
| **Bitcoin (BTC)** | **$48,270** | 1D RSI `32.06` • Z-Score `-1.57` • ADX `50.47` |
| **Ethereum (ETH)** | **$1,479** | 1D RSI `34.53` • Z-Score `-1.34` |
| **Dominasi & Likuiditas** | BTC.D `54.45%` • Stablecoin.D `13.59%` | Kompas rotasi modal BTC vs Altcoin |
| **Arus Fiat Stablecoin (Nominal)** | `$242.04B` (7D `+0.59%` • 30D `-1.23%` • `MILD_LIQUIDITY_CONTRACTION`) | Mint vs Burn riil `USDT+USDC` lintas-chain (bebas bias harga BTC) |
| **Market Breadth (25 Altcoin)** | `SELECTIVE_ROTATION` (EMA50 `0.0%` • Knife `36.0%` • Reclaim `24.0%`) | Partisipasi tren vs rasio *Falling Knife* & *Seller-Exhaustion Reclaim* |
| **Regime HMM (BTC 2-State)** | 🔴 `HIGH_STRESS` (P(Stress) `100.0%`, mult `0.55x`) | Hidden Markov 2-state transmisi tenang vs stres volatilitas |
| **Sentimen Leverage (Info)** | Funding `0.0036%` (`NEUTRAL_FUNDING`) | Termometer crowding saja (trading tetap 100% Spot Halal) |
| **Event Makro Terdekat** | **H-31** (2027-01-13) — US CPI Inflation Release (December 2026 data) | Blackout otomatis aktif pada H-2 |

## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko

| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |
| :--- | :--- | :--- |
| **Total Ekuitas (Gross / Net)** | 🔴 **`$9,035.86` (`-9.64%`)** | Setelah biaya fee: **`$9,023.04` (`-9.77%`)** |
| **Sisa Kas Menganggur** | **`$8,520.94`** | `█████████░` 85.2% |
| **Modal Aktif di Koin** | Cost `$540.00` → Nilai `$514.92` | Unrealized PnL `$-25.08` • Fee tercatat `$12.82` |
| **Profit / Loss Terealisasi** | **`$-939.06`** (`+$0.00` / `-$939.06`) | Net After-Fee `$-951.88` • Profit Factor `0.00` • MaxDD `-10.35%` |
| **Riwayat Exit Algoritmik** | `34` eksekusi tercatat | TP1 Parsial `0` • Trailing `0` • TP2 `0` • Breakeven `0` • SL `7` • Time-Stop `0` |

| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |
| :--- | :--- | :--- |
| **Portfolio Heat ($10,000 Virtual)** | **`1.08%` / `10.0%` max** | `█░░░░░░░░░` 10.8% • Sisa kapasitas `8.92%` |
| **Posisi Simulasi Terpantau** | Total **9** (**2 / 8** Aktif) | Win Rate `0.0%` • Brier Score `0.4503` • Kalibrasi `OVERCONFIDENT_SHRUNK` (Shift `-8.00%`) |
| **Batas Sektor Aktif** | Cap maks `2` per sektor | `L1_ENTERPRISE_PAY` **1/2** (Aman) • `L1_HIGH_PERF` **1/2** (Aman) |
| **Risiko Ekor & Circuit Breaker** | 🔴 AKTIF (Alokasi 50%) (90D DD `-10.25%` / `-10%`) | CVaR95 `-30.84%` • BTC R² `0.503` • Turb 🟢 Normal `D²=0.24` (`P36.7%`) |
| **Spectral Absorption (Ledoit–Wolf)** | 🟢 Normal | `AR=0.694` (`z=0.24`, LW `δ=0.836`) (`25` altcoin PCA) |
| **Bobot HRP & Regime HMM** | HMM `HIGH_STRESS` (`100.0%`) | Top HRP: NEAR `6.9%`, SOL `14.2%`, QNT `8.8%`, ZEC `5.2%`, POL `18.1%` |
| **Audit Faktor (Spearman Rank IC)** | `POSITIVE_ALPHA_IC` (`17/10` snap) | Mean IC `0.0722` • W: T `0.991` • Tok `1.089` • OC `0.958` • Liq `0.961` |
| **Backtest Portofolio 1500D** | Net ROI **`+510.50%`** (MaxDD `-32.89%`) | Sharpe `1.39` (PSR `99.8%`) • CPCV PBO `73.3%` (`ROBUST_PLATEAU`) • [📄 Audit](reports/PORTFOLIO_BACKTEST.md) |

## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)

| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |
| :--- | :---: | :--- | :--- |
| **1. Kompas Makro & Turbulence** | 🟢 LOLOS | Regime `NORMAL_SPOT_SCAN` • Turb `D²=0.24` (`P36.7%`, Shock: `False`) • CB `True` | Kondisi makro aman untuk mencari entri spot selektif |
| **2. Teknikal, Orderflow & SFP/Squeeze** | 🟢 AKTIF | Diuji `27` aset • SFP `0` • TTM BullFire `0` • BullDiv `10` • POC+AVWAP `0` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |
| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | 🟢 ADA | Stat-Sig (FDR/DSR): `0` • `DSR >= 0.75`: `0` • FF3 Pure Alpha+: `6` • Stationary OU: `21` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |
| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC 17/10` | `Consensus >= 2/4`: `26` • `PostWin >= 55%`: `3` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |
| **5. Eligibility, 4H & Microstructure Gate** | ⛔ TERTAHAN | Lolos: **`0`** (`Top3: 0`) dari `25` non-cooldown | **Penolakan:** BTC di bawah EMA50: `25`, WATCH_FALLING_KNIFE: `9`, Posterior Win Prob < 55%: `23`, Quarter-Kelly / Heat 0%: `13` → Verdict: **`NO_TRADE / STAY_IN_CASH`** |

## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)

> [!WARNING]
> **KEPUTUSAN HARI INI: `NO TRADE / TAHAN 100% KAS`** — 0 dari 25 kandidat siap-beli lolos gerbang TREND_BREAKOUT (Donchian 20D + ER20 >= 0.25 + Microstructure Hard Gate) — tahan 100% kas.

| Kandidat Teratas (Ditolak Gate) | Skor | Peluang Menang | Alasan Penolakan |
| :--- | :---: | :---: | :--- |
| **SOL** | 82.2/100 | 56.1% | BTC di bawah EMA50 (Sleeve 2 Dip-Reversion pause saat tren menengah bear) |
| **QNT** | 73.6/100 | 58.6% | BTC di bawah EMA50 (Sleeve 2 Dip-Reversion pause saat tren menengah bear) |
| **RENDER** | 69.2/100 | 36.8% | BTC di bawah EMA50 (Sleeve 2 Dip-Reversion pause saat tren menengah bear); WATCH_FALLING_KNIFE (ADX kuat berlawanan); Posterior Win Prob 36.8% < 55.0%; Alokasi Quarter-Kelly / Sisa Heat 0.0% |

<details>
<summary>🔬 Lihat Hasil Lengkap Metode Teknikal, Quant & Statistik (Top-3 Kandidat Hari Ini — Status Ditolak Gate)</summary>

| Rank | Aset | Skor / Conviction / HRP | Teknikal, Kalman, 1W & Vol Cone | POC / CMF / Amihud / CLV | Backtest 1500D (45D) & Regime EV | p (Block) / FDR-q / Stable | FF3 / CS-Alpha / FlushRes / P/F | TailRisk, Bayes & Conformal | 4H BOS / OB / VPIN / Disp / Dev / TVL |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | **NEAR** | **72.2/100** (Conv `64.22`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `6.9%` | RSI `32.52` • Z `-1.83` • H `0.615`<br>`SFP-` • Sqz `SQUEEZE_BEAR_BUILD` • ER `0.276`<br>Kalman `-1.82%/d` (`DOWNTREND_PRESSURE`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `1.74x`)<br>VolCone: 30D `110.7%` (`P78.0%`, `NORMAL_VOL`) • GK ISR `1.231` | POC `-37.94%` (`False`)<br>CapAVWAP `False` • CMF20 `0.0455`<br>Amihud30 `0.0492` • CLV `-0.8406` (Exh `False`)<br>AR-CHL `151.2 bps` • CGW `-10.729` (rVol3 `0.43x`) | `25` sigs, EV `9.22%` (B `1.58%` / S `11.94%` • RegEV `11.94%`)<br>Sharpe `0.451` • DSR `0.6135` • Hold `20.2d` | `0.255` / `0.599` / `True` | FF3 `-14.02%/yr` (R² `0.665`) • CS-Z `1.45`<br>FlushRes `2.99%` (`3/5d`) • Peer Z `-1.15` • HL `3.3d`<br>P/F `3169.4x` • Yield `0.03%` (`OVERVALUED_HYPE_MULTIPLE`) | Win `57.0%` (Bkt `4/4`) • CVaR `-31.6%`<br>Q-Kelly `9.8%` • TailCorr `0.713`<br>Conf TP1 `$2.857` • SL `$1.909` | 4H: `N/A` (RSI `N/A`, BOS `None`, TB `N/A`)<br>OB: `N/A` bps • Bid `N/A` • OBI `N/A` (`N/A`)<br>VPIN: `N/A` (Sell `N/A`, `N/A`) • Disp `N/A` bps<br>Dev: `N/A` (`N/A`) • TVL Δ `N/A` |
| #2 | **SOL** | **82.2/100** (Conv `59.18`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `14.2%` | RSI `30.73` • Z `-1.64` • H `0.606`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.406`<br>Kalman `-1.405%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_MACRO_DOWNTREND` (R:R `2.45x`)<br>VolCone: 30D `92.1%` (`P96.0%`, `NORMAL_VOL`) • GK ISR `1.108` | POC `-50.8%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.0372`<br>Amihud30 `0.0121` • CLV `-0.6447` (Exh `False`)<br>AR-CHL `140.1 bps` • CGW `-2.387` (rVol3 `0.76x`) | `22` sigs, EV `3.8%` (B `9.68%` / S `1.74%` • RegEV `1.74%`)<br>Sharpe `0.231` • DSR `0.2255` • Hold `23.0d` | `0.455` / `0.599` / `True` | FF3 `1.2%/yr` (R² `0.908`) • CS-Z `-0.29`<br>FlushRes `1.01%` (`2/5d`) • Peer Z `-0.97` • HL `4.0d`<br>P/F `256.4x` • Yield `0.39%` (`NEUTRAL_VALUATION`) | Win `56.1%` (Bkt `4/4`) • CVaR `-33.53%`<br>Q-Kelly `10.0%` • TailCorr `0.678`<br>Conf TP1 `$60.99` • SL `$47.17` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `40.71`, BOS `False`, TB `45.1%`)<br>OB: `1.71` bps • Bid `$2.01M` • OBI `0.149` (`BALANCED`)<br>VPIN: `0.1043` (Sell `0.0698`, `BALANCED`) • Disp `65.28` bps<br>Dev: `ACTIVE` (`30c`) • TVL Δ `5.69%` |
| #3 | **QNT** | **73.6/100** (Conv `56.33`)<br>`HIGH_CONVICTION (3/4)`<br>HRP `8.8%` | RSI `40.31` • Z `-1.28` • H `0.633`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.255`<br>Kalman `-1.061%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `1.81x`)<br>VolCone: 30D `99.1%` (`P90.0%`, `NORMAL_VOL`) • GK ISR `1.208` | POC `-42.79%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.1131`<br>Amihud30 `0.5679` • CLV `0.0858` (Exh `True`)<br>AR-CHL `112.1 bps` • CGW `0.503` (rVol3 `0.76x`) | `26` sigs, EV `4.94%` (B `0.47%` / S `7.21%` • RegEV `0.47%`)<br>Sharpe `0.352` • DSR `0.4254` • Hold `22.7d` | `0.225` / `0.599` / `True` | FF3 `79.5%/yr` (R² `0.677`) • CS-Z `-0.33`<br>FlushRes `0.94%` (`4/5d`) • Peer Z `-1.15` • HL `10.2d`<br>P/F `N/A` • Yield `N/A` (`NO_FEE_DATA`) | Win `58.6%` (Bkt `3/4`) • CVaR `-33.13%`<br>Q-Kelly `10.5%` • TailCorr `0.791`<br>Conf TP1 `$134.75` • SL `$100.42` | 4H: `STABILIZING` (RSI `52.28`, BOS `False`, TB `51.7%`)<br>OB: `4.98` bps • Bid `$103.5K` • OBI `0.07` (`BALANCED`)<br>VPIN: `0.0921` (Sell `0.0289`, `BALANCED`) • Disp `18.24` bps<br>Dev: `UNAVAILABLE` (`N/A`) • TVL Δ `N/A` |

</details>

## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)

| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |
| 2026-12-06 | **NEAR** (NEAR Protocol)<br>🧪 DIP H+7d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $190.00 (T1+T2+T3) | $2.699 → **$2.512** | SL $2.155<br>TP1 $3.744 (35%) • TP2 $4.963 | 🔴 **-$13.18** (`-6.94%`) | ✅ Siap | [📄 Buka](reports/2026-12-06_NEAR.md) |
| 2026-11-29 | **ETH** (Ethereum)<br>🧪 DIP H+14d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $660.00 (T1+T2+T3) | $1,586 → **$1,479** | SL $1,411<br>TP1 $2,103 (35%) • TP2 $2,505 | 🔴 **-$106.52** (`-16.14%`) | ✅ Siap | [📄 Buka](reports/2026-11-29_ETH.md) |
| 2026-11-28 | **ICP** (Internet Computer)<br>🧪 DIP H+15d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $1,290.00 (T1+T2+T3) | $1.919 → **$1.521** | SL $1.704<br>TP1 $2.466 (45%) • TP2 $2.999 | 🔴 **-$277.83** (`-21.54%`) | ✅ Siap | [📄 Buka](reports/2026-11-28_ICP.md) |
| 2026-11-27 | **POL** (POL (ex-MATIC))<br>🧪 DIP H+16d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $880.00 (T1+T2+T3) | $0.0757 → **$0.0630** | SL $0.0651<br>TP1 $0.0950 (55%) • TP2 $0.1124 | 🔴 **-$167.00** (`-18.98%`) | ✅ Siap | [📄 Buka](reports/2026-11-27_POL.md) |
| 2026-11-25 | **XRP** (XRP)<br>🧪 DIP H+18d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $630.00 (T1+T2+T3) | $0.8813 → **$0.7869** | SL $0.7732<br>TP1 $1.200 (55%) • TP2 $1.438 | 🔴 **-$104.18** (`-16.54%`) | ✅ Siap | [📄 Buka](reports/2026-11-25_XRP.md) |
| 2026-11-24 | **SOL** (Solana)<br>🧪 DIP H+19d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $460.00 (T1+T2+T3) | $68.60 → **$58.02** | SL $57.66<br>TP1 $91.99 (35%) • TP2 $111.50 | 🔴 **-$73.71** (`-16.02%`) | ✅ Siap | [📄 Buka](reports/2026-11-24_SOL.md) |
| 2026-11-23 | **ZEC** (Zcash)<br>🧪 DIP H+20d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $350.00 (T1+T2+T3) | $750.38 → **$724.87** | SL $600.00<br>TP1 $1,042 (40%) • TP2 $1,382 | 🔴 **-$11.90** (`-3.40%`) | ✅ Siap | [📄 Buka](reports/2026-11-23_ZEC.md) |
| 2026-11-22 | **RENDER** (Render)<br>🧪 DIP H+21d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $590.00 (T1+T2+T3) | $1.250 → **$1.066** | SL $1.073<br>TP1 $1.645 (45%) • TP2 $2.082 | 🔴 **-$101.30** (`-17.17%`) | ✅ Siap | [📄 Buka](reports/2026-11-22_RENDER.md) |
| 2026-11-21 | **TRX** (TRON)<br>🧪 DIP H+22d (Spot Pure) | `STOPPED_OUT`<br>`STOPPED_OUT` | $810.00 (T1+T2+T3) | $0.2946 → **$0.2744** | SL $0.2607<br>TP1 $0.3611 (55%) • TP2 $0.3977 | 🔴 **-$108.52** (`-13.40%`) | ✅ Siap | [📄 Buka](reports/2026-11-21_TRX_AUTO.md) |

## 🔔 Peringatan & Sinyal Radar

### ⚡ Aksi & Peringatan Penting
- [STAND ASIDE — NO TRADE] 0 dari 25 kandidat siap-beli lolos gerbang TREND_BREAKOUT (Donchian 20D + ER20 >= 0.25 + Microstructure Hard Gate) — tahan 100% kas.
- [HMM STRESS REGIME] BTC Hidden Markov P(Stress) = 100.0% (>= 55%, state `HIGH_STRESS`) — Monitoring rezim stres BTC (alokasi Trend dikawal Vol-Target & EqCurve EMA30).
- [CIRCUIT BREAKER ACTIVE] Drawdown ekuitas (-10.25%) menyentuh batas <= -10.0% — Alokasi posisi baru dipangkas 50% otomatis!

<details>
<summary>📈 Deteksi Bullish 1D RSI Divergence (10 sinyal terpantau)</summary>

- [DIVERGENCE ALERT - ETH] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - SOL] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - ADA] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 30.58).
- [DIVERGENCE ALERT - AVAX] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 35.41).
- [DIVERGENCE ALERT - SUI] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 33.29).
- [DIVERGENCE ALERT - UNI] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 32.18).
- [DIVERGENCE ALERT - HBAR] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 37.61).
- [DIVERGENCE ALERT - QNT] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 40.31).
- [DIVERGENCE ALERT - ARB] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 32.15).
- [DIVERGENCE ALERT - ZRO] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 27.22).

</details>

---
<details>
<summary>📖 Panduan Singkat Membaca Istilah Dashboard (Untuk Pemula)</summary>

- **`DCA T1 / T2 / T3`:** Beli bertahap menjadi 3 cicilan (`40%` / `35%` / `25%` budget) agar rata-rata harga beli lebih aman saat pasar bergejolak.
- **`Cut-Loss (1D Close)`:** Batas rugi maksimal. Sistem menunggu penutupan candle harian (`00:00 UTC`), bukan *wick* sesaat, agar tidak mudah terkena jebakan turun sebentar.
- **`TP1` & `Trailing Stop`:** Begitu harga menyentuh `TP1`, sebagian posisi dicairkan otomatis dan stop-loss sisanya naik ke **impas (breakeven)**. Jika harga naik lagi ≥50% menuju `TP2`, **ATR Trailing Stop** aktif mengunci profit di atas `TP1`.
- **`Portfolio Heat` & `Sector Cap`:** Rem risiko real-life pada **dompet simulasi virtual `$10,000`** — maksimal `10.0%` risiko paralel, batas `8` posisi aktif, dan maksimal `2` koin aktif di sektor yang sama.
- **`Tier-1 Pure` vs `Tier-2 Neutral`:** Klasifikasi pra-screening Syariah — `Tier-1` utilitas murni halal, `Tier-2` infrastruktur netral (wajib *hold spot murni*, tanpa staking/lending ribawi).
- **`Wyckoff SFP & TTM Squeeze`:** `SFP` mendeteksi sapuan stop-loss di bawah low 30 hari yang langsung direbut kembali oleh pembeli; `TTM Squeeze` menandai ledakan volatilitas naik setelah fase kompresi sempit (`BB < KC`).
- **`FF3 Alpha, CS-Alpha & DSR`:** `FF3 Alpha` dan `CS-Alpha` mengukur kelebihan performa lintas-koin bebas bias korelasi BTC; `DSR` mencegah overfitting; `Politis-Romano Block Bootstrap` & `Bayes 4-Bucket` meredam inflasi sinyal kembar; `Estimasi OU` (`No Auto-TS`) memandu durasi pantulan tanpa jual paksa otomatis.
- **`Fundamental P/F, CMF20, Amihud & Kalman:`** `P/F` menilai kewajaran valuasi terhadap agregat fee nyata (`parentProtocol`); `CMF20` menangkap absorpsi order *limit bid* pasif; `Amihud30D` mengukur dampak harga per `$1M`; `Kalman Slope` melacak kecepatan tren log-harga adaptif + struktur `1W` EMA20.
- **`Abdi-Ranaldo CHL & CGW VolRev`:** `AR-CHL` (Abdi & Ranaldo, *RFS* 2017) mengestimasi spread efektif harian dari harga Close-High-Low untuk memblokir aset berlikuiditas ekstrem (`>=250 bps`); `CGW` (Campbell–Grossman–Wang, *QJE* 1993) mengidentifikasi koreksi bervolume tinggi (kapitulasi likuidasi) yang cenderung memantul lebih kuat.
- **`Dual-Engine (Donchian 20D + Chandelier Exit)`:** Portofolio dibagi 2 mesin komplementer — **Sleeve 1 (`TREND_BREAKOUT`, maks 5 slot)** menangkap breakout 20D High tanpa batas TP tetap dengan *trailing stop* Chandelier (`HighestHigh_22 - 3×ATR`), dan **Sleeve 2 (`DIP_REVERSION`, maks 3 slot)** menangkap pantulan *oversold* 4-pilar.
- **`Turbulence Index & Tail Corr`:** Mengukur guncangan korelasi lintas aset saat pasar panik; jika memuncak, sistem memangkas porsi beli baru otomatis.

</details>
