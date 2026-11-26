# 📊 Daily Crypto Spot Analyst — Quant Science v11.0

**Update Terakhir:** `2026-11-26T23:07:36+03:00` &nbsp;|&nbsp; **Status Hari Ini:** 🟢 SIAP PANTAU & DCA SPOT

> [!TIP]
> **Mode Pasar `NORMAL_SPOT_SCAN`:** NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss.

## 🌐 Kondisi Pasar & Kompas Makro

| Indikator | Nilai Saat Ini | Catatan Singkat |
| :--- | :--- | :--- |
| **Fear & Greed Index** | **11 (Extreme Fear)** (`-2` 1d) | Sentimen pasar kripto global |
| **Bitcoin (BTC)** | **$60,747** | 1D RSI `27.19` • Z-Score `-1.86` • ADX `49.87` |
| **Ethereum (ETH)** | **$1,705** | 1D RSI `29.3` • Z-Score `-1.78` |
| **Dominasi & Likuiditas** | BTC.D `57.93%` • Stablecoin.D `11.54%` | Kompas rotasi modal BTC vs Altcoin |
| **Arus Fiat Stablecoin (Nominal)** | `$242.76B` (7D `-0.34%` • 30D `-4.09%` • `LIQUIDITY_DRAIN_BURN`) | Mint vs Burn riil `USDT+USDC` lintas-chain (bebas bias harga BTC) |
| **Market Breadth (25 Altcoin)** | `BREADTH_THRUST_EXPANSION` (EMA50 `0.0%` • Knife `4.0%` • Reclaim `96.0%`) | Partisipasi tren vs rasio *Falling Knife* & *Seller-Exhaustion Reclaim* |
| **Regime HMM (BTC 2-State)** | 🟢 `CALM_EXPANSION` (P(Stress) `42.0%`, mult `0.95x`) | Hidden Markov 2-state transmisi tenang vs stres volatilitas |
| **Sentimen Leverage (Info)** | Funding `0.01%` (`NEUTRAL_FUNDING`) | Termometer crowding saja (trading tetap 100% Spot Halal) |
| **Event Makro Terdekat** | **H-13** (2026-12-09) — FOMC Interest Rate Decision & Dot Plot (Dec 8-9, 2026) | Blackout otomatis aktif pada H-2 |

## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko

| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |
| :--- | :--- | :--- |
| **Total Ekuitas (Gross / Net)** | 🟢 **`$10,018.62` (`+0.19%`)** | Setelah biaya fee: **`$10,016.47` (`+0.16%`)** |
| **Sisa Kas Menganggur** | **`$8,286.50`** | `████████░░` 82.9% |
| **Modal Aktif di Koin** | Cost `$1,713.50` → Nilai `$1,732.12` | Unrealized PnL `$+18.62` • Fee tercatat `$2.15` |
| **Profit / Loss Terealisasi** | **`$+0.00`** (`+$0.00` / `-$0.00`) | Net After-Fee `$-2.15` • Profit Factor `Pending` • MaxDD `-0.42%` |
| **Riwayat Exit Algoritmik** | `9` eksekusi tercatat | TP1 Parsial `0` • Trailing `0` • TP2 `0` • Breakeven `0` • SL `0` • Time-Stop `0` |

| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |
| :--- | :--- | :--- |
| **Portfolio Heat ($10,000 Virtual)** | **`4.67%` / `10.0%` max** | `█████░░░░░` 46.7% • Sisa kapasitas `5.33%` |
| **Posisi Simulasi Terpantau** | Total **5** (**5** Aktif) | Win Rate `Pending` • Brier Score `Pending` • Kalibrasi `INSUFFICIENT_SAMPLE (<5)` (Shift `+0.00%`) |
| **Batas Sektor Aktif** | Cap maks `2` per sektor | `INFRA_COMPUTE_STORAGE` **1/2** (Aman) • `L1_ENTERPRISE_PAY` **2/2** (Penuh) • `L1_HIGH_PERF` **2/2** (Penuh) |
| **Risiko Ekor & Circuit Breaker** | 🟢 Normal (DD `0.00%`) | CVaR95 `-16.49%` • BTC R² `0.534` • Turb 🟢 Normal `D²=0.29` (`P35.0%`) |
| **Spectral Absorption (Ledoit–Wolf)** | 🟢 Normal | 🟢 Normal `AR=0.703` (`z=0.93`, LW `δ=1.0`) (`25` altcoin PCA) |
| **Bobot HRP & Regime HMM** | HMM `CALM_EXPANSION` (`42.0%`) | Top HRP: ZEC `3.2%`, XRP `11.0%`, BCH `7.4%`, POL `9.3%`, ICP `5.4%` |
| **Audit Faktor (Spearman Rank IC)** | `COLLECTING_HISTORY (<10 matured)` (`0/10` snap) | Mean IC `None` • W: T `1.0` • Tok `1.0` • OC `1.0` • Liq `1.0` |

## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)

| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |
| :--- | :---: | :--- | :--- |
| **1. Kompas Makro & Turbulence** | 🟢 LOLOS | Regime `NORMAL_SPOT_SCAN` • Turb `D²=0.29` (`P35.0%`, Shock: `False`) • CB `False` | Kondisi makro aman untuk mencari entri spot selektif |
| **2. Teknikal, Orderflow & SFP/Squeeze** | 🟢 AKTIF | Diuji `27` aset • SFP `1` • TTM BullFire `0` • BullDiv `14` • POC+AVWAP `0` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |
| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | 🟢 ADA | Stat-Sig (FDR/DSR): `1` • `DSR >= 0.75`: `1` • FF3 Pure Alpha+: `8` • Stationary OU: `12` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |
| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC 0/10` | `Consensus >= 2/4`: `26` • `PostWin >= 55%`: `19` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |
| **5. Eligibility, 4H & Microstructure Gate** | 🟢 LOLOS | Lolos: **`5`** (`Top3: 3`) dari `23` non-cooldown | **Penolakan:** Sector Cap penuh untuk sektor ini: `15`, WATCH_FALLING_KNIFE: `3`, Konsensus lemah (< 2/4): `1`, Posterior Win Prob < 55%: `8` → Verdict: **`QUALIFIED_SPOT_CANDIDATES`** |

## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)

| Rank | Aset | Skor, Conviction & Peluang | Syariah, 4H & Sinyal v11 | Alokasi Modal Virtual & HRP | Zona Beli DCA (T1 / T2 / T3) | Cut-Loss & Estimasi OU | Target Profit (`TP1` / `TP2`) |
| :---: | :--- | :---: | :--- | :---: | :--- | :---: | :--- |
| **#1** | **POL** (POL (ex-MATIC)) | **80.5/100** (Conv `68.38`)<br>Win `69.7%` | `Tier-1 Pure`<br>4H: `BULL_BOS_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`9.2%`** (`$920`)<br>HRP `9.3%` | T1: `0.0761–0.0781`<br>T2: `0.0728–0.0751`<br>T3: `0.0691–0.0718` | **$0.0650**<br>OU ~`11d` (No Auto-TS) | **TP1:** $0.0936 (`+20.42%`, cair `55.0%`)<br>**TP2:** $0.1121 (`+44.22%`, sisa `45.0%`) |
| **#2** | **ICP** (Internet Computer) | **73.7/100** (Conv `66.66`)<br>Win `66.4%` | `Tier-1 Pure`<br>4H: `BULL_BOUNCE_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`13.1%`** (`$1,310`)<br>HRP `5.4%` | T1: `1.952–2.01`<br>T2: `1.856–1.9232`<br>T3: `1.7504–1.8272` | **$1.680**<br>OU ~`10d` (No Auto-TS) | **TP1:** $2.491 (`+24.55%`, cair `45.0%`)<br>**TP2:** $3.029 (`+51.46%`, sisa `55.0%`) |
| **#3** | **LINK** (Chainlink) | **78.8/100** (Conv `63.25`)<br>Win `68.4%` | `Tier-1 Pure`<br>4H: `BULL_BOUNCE_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`5.8%`** (`$580`) | T1: `9.075–9.3184`<br>T2: `8.6809–8.9568`<br>T3: `8.2474–8.5627` | **$7.364**<br>OU ~`12d` (No Auto-TS) | **TP1:** $11.66 (`+25.73%`, cair `45.0%`)<br>**TP2:** $14.11 (`+52.2%`, sisa `55.0%`) |

<details>
<summary>🔬 Lihat Metrik Kuantitatif Lanjutan Finalis v11.1 (GK ISR, Spectral AR, L2 OBI, Conviction, Regime EV, FlushRes, CLV, 4H BOS, P/F, CMF20, Amihud30D, Kalman, 1W R:R, CS-Alpha, HMM, Vol Cone, Conformal, HRP, VPIN, DSR, FF3)</summary>

| Rank | Aset | Skor / Conviction / HRP | Teknikal, Kalman, 1W & Vol Cone | POC / CMF / Amihud / CLV | Backtest 1500D (45D) & Regime EV | p (Block) / FDR-q / Stable | FF3 / CS-Alpha / FlushRes / P/F | TailRisk, Bayes & Conformal | 4H BOS / OB / VPIN / Disp / Dev / TVL |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | **POL** | **80.5/100** (Conv `68.38`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `9.3%` | RSI `36.54` • Z `-1.79` • H `0.336`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.356`<br>Kalman `-0.85%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `1.37x`)<br>VolCone: 30D `65.9%` (`P58.6%`, `NORMAL_VOL`) • GK ISR `1.187` | POC `-2.78%` (`False`)<br>CapAVWAP `False` • CMF20 `0.0387`<br>Amihud30 `0.8999` • CLV `0.6403` (Exh `True`) | `20` sigs, EV `1.91%` (B `-6.6%` / S `5.0%` • RegEV `5.0%`)<br>Sharpe `0.119` • DSR `0.0997` • Hold `19.3d` | `0.312` / `0.526` / `True` | FF3 `-50.5%/yr` (R² `0.693`) • CS-Z `0.06`<br>FlushRes `0.02%` (`2/5d`) • Peer Z `-0.74` • HL `3.8d`<br>P/F `44.1x` • Yield `2.27%` (`FAIR_REVENUE_VALUATION`) | Win `69.7%` (Bkt `4/4`) • CVaR `-24.46%`<br>Q-Kelly `13.4%` • TailCorr `0.774`<br>Conf TP1 `$0.0823` • SL `$0.0624` | 4H: `BULL_BOS_CONFIRMED` (RSI `57.43`, BOS `True`, TB `54.3%`)<br>OB: `5.15` bps • Bid `$130.8K` • OBI `0.305` (`STRONG_BID_ABSORPTION`)<br>VPIN: `0.1435` (Sell `0.1238`, `BALANCED`) • Disp `6.43` bps<br>Dev: `ACTIVE` (`30c`) • TVL Δ `0.92%` |
| #2 | **ICP** | **73.7/100** (Conv `66.66`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `5.4%` | RSI `38.11` • Z `-1.68` • H `0.48`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.37`<br>Kalman `-1.434%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_MACRO_DOWNTREND` (R:R `2.87x`)<br>VolCone: 30D `100.5%` (`P84.0%`, `NORMAL_VOL`) • GK ISR `0.935` | POC `-17.95%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.1108`<br>Amihud30 `0.7669` • CLV `0.5286` (Exh `True`) | `24` sigs, EV `5.31%` (B `-4.46%` / S `5.27%` • RegEV `5.27%`)<br>Sharpe `0.269` • DSR `0.2407` • Hold `24.7d` | `0.352` / `0.526` / `True` | FF3 `37.42%/yr` (R² `0.462`) • CS-Z `0.69`<br>FlushRes `-2.8%` (`1/5d`) • Peer Z `-0.66` • HL `2.3d`<br>P/F `N/A` • Yield `N/A` (`NO_FEE_DATA`) | Win `66.4%` (Bkt `4/4`) • CVaR `-32.31%`<br>Q-Kelly `13.2%` • TailCorr `0.682`<br>Conf TP1 `$2.283` • SL `$1.599` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `51.52`, BOS `False`, TB `44.6%`)<br>OB: `5.0` bps • Bid `$375.1K` • OBI `0.267` (`STRONG_BID_ABSORPTION`)<br>VPIN: `0.1096` (Sell `0.0792`, `BALANCED`) • Disp `10.0` bps<br>Dev: `ACTIVE` (`30c`) • TVL Δ `8.95%` |
| #3 | **LINK** | **78.8/100** (Conv `63.25`)<br>`HIGH_CONVICTION (3/4)`<br>HRP `-` | RSI `38.57` • Z `-1.41` • H `0.509`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.308`<br>Kalman `-0.579%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `0.93x`)<br>VolCone: 30D `77.4%` (`P68.4%`, `NORMAL_VOL`) • GK ISR `1.263` | POC `-15.55%` (`False`)<br>CapAVWAP `False` • CMF20 `0.045`<br>Amihud30 `0.1362` • CLV `0.7596` (Exh `True`) | `21` sigs, EV `4.26%` (B `-1.52%` / S `3.02%` • RegEV `3.02%`)<br>Sharpe `0.31` • DSR `0.3119` • Hold `19.2d` | `0.328` / `0.526` / `False` | FF3 `4.35%/yr` (R² `0.59`) • CS-Z `-0.56`<br>FlushRes `-1.95%` (`1/5d`) • Peer Z `0.52` • HL `3.9d`<br>P/F `128.5x` • Yield `0.78%` (`NEUTRAL_VALUATION`) | Win `68.4%` (Bkt `4/4`) • CVaR `-22.24%`<br>Q-Kelly `13.1%` • TailCorr `0.924`<br>Conf TP1 `$9.854` • SL `$7.542` | 4H: `BULL_BOUNCE_CONFIRMED` (RSI `61.34`, BOS `False`, TB `49.0%`)<br>OB: `1.08` bps • Bid `$493.8K` • OBI `-0.008` (`BALANCED`)<br>VPIN: `0.0839` (Sell `0.0155`, `BALANCED`) • Disp `1.08` bps<br>Dev: `ACTIVE` (`30c`) • TVL Δ `N/A` |

</details>

## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)

| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |
| 2026-11-25 | **XRP** (XRP)<br>🧪 H+1d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $252.00 (T1) | $0.9203 → **$0.9524** | SL $0.7732<br>TP1 $1.200 (55%) • TP2 $1.438 | 🟢 **+$8.79** (`+3.49%`) | ⏳ 4 hr | [📄 Buka](reports/2026-11-25_XRP.md) |
| 2026-11-24 | **SOL** (Solana)<br>🧪 H+2d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $345.00 (T1+T2) | $70.09 → **$71.34** | SL $57.66<br>TP1 $91.99 (35%) • TP2 $111.50 | 🟢 **+$6.16** (`+1.79%`) | ⏳ 3 hr | [📄 Buka](reports/2026-11-24_SOL.md) |
| 2026-11-23 | **ZEC** (Zcash)<br>🧪 H+3d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $350.00 (T1+T2+T3) | $750.38 → **$719.20** | SL $600.00<br>TP1 $1,042 (40%) • TP2 $1,382 | 🔴 **-$14.54** (`-4.15%`) | ⏳ 2 hr | [📄 Buka](reports/2026-11-23_ZEC.md) |
| 2026-11-22 | **RENDER** (Render)<br>🧪 H+4d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $442.50 (T1+T2) | $1.281 → **$1.339** | SL $1.073<br>TP1 $1.645 (45%) • TP2 $2.082 | 🟢 **+$19.91** (`+4.50%`) | ⏳ 1 hr | [📄 Buka](reports/2026-11-22_RENDER.md) |
| 2026-11-21 | **TRX** (TRON)<br>🧪 H+5d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $324.00 (T1) | $0.3053 → **$0.3037** | SL $0.2607<br>TP1 $0.3611 (55%) • TP2 $0.3977 | 🔴 **-$1.70** (`-0.52%`) | ✅ Siap | [📄 Buka](reports/2026-11-21_TRX_AUTO.md) |

## 🔔 Peringatan & Sinyal Radar

### ⚡ Aksi & Peringatan Penting
- [UNIVERSE DRIFT AUDIT] 1 aset UNIVERSE keluar dari Top-100 CoinGecko: ZRO(#107) — tinjau reports/DISCOVERY_RADAR.md untuk rotasi pengganti.
- [UNLOCK ALERT - XRP] H-5 menuju potensi unlock (2026-12-01): Circulating 63.52% (63.52B/100B); jadwal rilis escrow Ripple 1 miliar XRP pada 1 Des 2026 (historis ~700M di-re-escrow & ~300M net masuk sirkulasi).
- [SFP SPRING ALERT - ZRO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.87x, Sweep $1.006).

### 💰 Posisi Dekat Zona Beli / Target
- [PRICE ALERT - TRX] Mendekati (±3%) zona DCA Tranche 2 ($0.2858–$0.2949)

<details>
<summary>📈 Deteksi Bullish 1D RSI Divergence (14 sinyal terpantau)</summary>

- [DIVERGENCE ALERT - XRP] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - SOL] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - ZEC] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - TRX] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - LINK] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 38.57).
- [DIVERGENCE ALERT - ADA] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 30.96).
- [DIVERGENCE ALERT - XLM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 34.01).
- [DIVERGENCE ALERT - NEAR] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 39.51).
- [DIVERGENCE ALERT - BCH] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 36.26).
- [DIVERGENCE ALERT - TAO] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 34.04).
- [DIVERGENCE ALERT - QNT] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 38.68).
- [DIVERGENCE ALERT - UNI] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 34.52).
- [DIVERGENCE ALERT - DOT] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 25.92).
- [DIVERGENCE ALERT - ALGO] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 38.36).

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
