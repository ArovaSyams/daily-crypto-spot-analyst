# 📊 Daily Crypto Spot Analyst — Quant Science v11.0

**Update Terakhir:** `2026-11-23T21:01:59+03:00` &nbsp;|&nbsp; **Status Hari Ini:** 🟢 SIAP PANTAU & DCA SPOT

> [!TIP]
> **Mode Pasar `NORMAL_SPOT_SCAN`:** NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss.

## 🌐 Kondisi Pasar & Kompas Makro

| Indikator | Nilai Saat Ini | Catatan Singkat |
| :--- | :--- | :--- |
| **Fear & Greed Index** | **11 (Extreme Fear)** (`+0` 1d) | Sentimen pasar kripto global |
| **Bitcoin (BTC)** | **$61,748** | 1D RSI `26.61` • Z-Score `-2.1` • ADX `48.93` |
| **Ethereum (ETH)** | **$1,746** | 1D RSI `29.79` • Z-Score `-1.92` |
| **Dominasi & Likuiditas** | BTC.D `57.93%` • Stablecoin.D `11.39%` | Kompas rotasi modal BTC vs Altcoin |
| **Arus Fiat Stablecoin (Nominal)** | `$243.82B` (7D `-0.34%` • 30D `-4.12%` • `LIQUIDITY_DRAIN_BURN`) | Mint vs Burn riil `USDT+USDC` lintas-chain (bebas bias harga BTC) |
| **Market Breadth (25 Altcoin)** | `SELECTIVE_ROTATION` (EMA50 `0.0%` • Knife `64.0%` • Reclaim `100.0%`) | Partisipasi tren vs rasio *Falling Knife* & *Seller-Exhaustion Reclaim* |
| **Regime HMM (BTC 2-State)** | 🔴 `HIGH_STRESS` (P(Stress) `99.9%`, mult `0.55x`) | Hidden Markov 2-state transmisi tenang vs stres volatilitas |
| **Sentimen Leverage (Info)** | Funding `0.0051%` (`NEUTRAL_FUNDING`) | Termometer crowding saja (trading tetap 100% Spot Halal) |
| **Event Makro Terdekat** | **H-16** (2026-12-09) — FOMC Interest Rate Decision & Dot Plot (Dec 8-9, 2026) | Blackout otomatis aktif pada H-2 |

## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko

| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |
| :--- | :--- | :--- |
| **Total Ekuitas (Gross / Net)** | 🟢 **`$10,017.12` (`+0.17%`)** | Setelah biaya fee: **`$10,016.24` (`+0.16%`)** |
| **Sisa Kas Menganggur** | **`$9,300.00`** | `█████████░` 93.0% |
| **Modal Aktif di Koin** | Cost `$700.00` → Nilai `$717.12` | Unrealized PnL `$+17.12` • Fee tercatat `$0.88` |
| **Profit / Loss Terealisasi** | **`$+0.00`** (`+$0.00` / `-$0.00`) | Net After-Fee `$-0.88` • Profit Factor `Pending` • MaxDD `0.00%` |
| **Riwayat Exit Algoritmik** | `3` eksekusi tercatat | TP1 Parsial `0` • Trailing `0` • TP2 `0` • Breakeven `0` • SL `0` • Time-Stop `0` |

| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |
| :--- | :--- | :--- |
| **Portfolio Heat ($10,000 Virtual)** | **`3.1%` / `6.0%` max** | `█████░░░░░` 51.7% • Sisa kapasitas `2.9%` |
| **Posisi Simulasi Terpantau** | Total **3** (**3** Aktif) | Win Rate `Pending` • Brier Score `Pending` • Kalibrasi `INSUFFICIENT_SAMPLE (<5)` (Shift `+0.00%`) |
| **Batas Sektor Aktif** | Cap maks `2` per sektor | `INFRA_COMPUTE_STORAGE` **1/2** (Aman) • `L1_ENTERPRISE_PAY` **1/2** (Aman) • `L1_HIGH_PERF` **1/2** (Aman) |
| **Risiko Ekor & Circuit Breaker** | 🟢 Normal (DD `-0.0%`) | CVaR95 `-16.49%` • BTC R² `0.531` • Turb 🟢 Normal `D²=0.41` (`P45.0%`) |
| **Spectral Absorption (Ledoit–Wolf)** | 🟢 Normal | 🟢 Normal `AR=0.703` (`z=0.99`, LW `δ=1.0`) (`25` altcoin PCA) |
| **Bobot HRP & Regime HMM** | HMM `HIGH_STRESS` (`99.9%`) | Top HRP: TRX `55.6%`, RENDER `9.3%`, ARB `7.3%`, AVAX `10.4%`, NEAR `3.9%` |
| **Audit Faktor (Spearman Rank IC)** | `COLLECTING_HISTORY (<10 matured)` (`0/10` snap) | Mean IC `None` • W: T `1.0` • Tok `1.0` • OC `1.0` • Liq `1.0` |

## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)

| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |
| :--- | :---: | :--- | :--- |
| **1. Kompas Makro & Turbulence** | 🟢 LOLOS | Regime `NORMAL_SPOT_SCAN` • Turb `D²=0.41` (`P45.0%`, Shock: `False`) • CB `False` | Kondisi makro aman untuk mencari entri spot selektif |
| **2. Teknikal, Orderflow & SFP/Squeeze** | 🟢 AKTIF | Diuji `27` aset • SFP `17` • TTM BullFire `1` • BullDiv `8` • POC+AVWAP `0` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |
| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | 🟢 ADA | Stat-Sig (FDR/DSR): `1` • `DSR >= 0.75`: `1` • FF3 Pure Alpha+: `7` • Stationary OU: `10` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |
| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC 0/10` | `Consensus >= 2/4`: `27` • `PostWin >= 55%`: `10` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |
| **5. Eligibility, 4H & Microstructure Gate** | 🟢 LOLOS | Lolos: **`4`** (`Top3: 3`) dari `24` non-cooldown | **Penolakan:** WATCH_FALLING_KNIFE: `18`, Quarter-Kelly / Heat 0%: `18`, Posterior Win Prob < 55%: `17`, Expectancy historis negatif: `4` → Verdict: **`QUALIFIED_SPOT_CANDIDATES`** |

## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)

| Rank | Aset | Skor, Conviction & Peluang | Syariah, 4H & Sinyal v10 | Alokasi Modal Virtual & HRP | Zona Beli DCA (T1 / T2 / T3) | Cut-Loss & Estimasi OU | Target Profit (`TP1` / `TP2`) |
| :---: | :--- | :---: | :--- | :---: | :--- | :---: | :--- |
| **#1** | **NEAR** (NEAR Protocol) | **72.1/100** (Conv `65.48`)<br>Win `68.6%` | `Tier-1 Pure`<br>4H: `BULL_BOS_CONFIRMED` • `SFP✅` • Sqz `NEUTRAL` | **`3.5%`** (`$350`)<br>HRP `3.9%` | T1: `2.9949–3.0823`<br>T2: `2.8508–2.9517`<br>T3: `2.6922–2.8075` | **$2.331**<br>OU ~`30d` (No Auto-TS) | **TP1:** $4.017 (`+30.98%`, cair `40.0%`)<br>**TP2:** $5.367 (`+75.0%`, sisa `60.0%`) |
| **#2** | **QNT** (Quant) | **71.0/100** (Conv `63.09`)<br>Win `65.1%` | `Tier-1 Pure`<br>4H: `BULL_BOS_CONFIRMED` • `SFP-` • Sqz `NEUTRAL` | **`3.5%`** (`$350`)<br>HRP `1.2%` | T1: `158.8511–163.1115`<br>T2: `151.9534–156.7818`<br>T3: `144.3658–149.8841` | **$123.35**<br>OU ~`30d` (No Auto-TS) | **TP1:** $213.63 (`+31.63%`, cair `35.0%`)<br>**TP2:** $277.96 (`+71.26%`, sisa `65.0%`) |
| **#3** | **ZRO** (LayerZero) | **56.4/100** (Conv `62.32`)<br>Win `73.5%` | `Tier-2 Neutral`<br>4H: `BULL_BOS_CONFIRMED` • `SFP✅` • Sqz `NEUTRAL` | **`2.8%`** (`$280`) | T1: `1.2043–1.2392`<br>T2: `1.147–1.1871`<br>T3: `1.0839–1.1298` | **$0.9371**<br>OU ~`30d` (No Auto-TS) | **TP1:** $1.628 (`+32.0%`, cair `40.0%`)<br>**TP2:** $2.158 (`+75.0%`, sisa `60.0%`) |

<details>
<summary>🔬 Lihat Metrik Kuantitatif Lanjutan Finalis v10.0 (Conviction, Regime EV, FlushRes, CLV, 4H BOS, P/F, CMF20, Amihud30D, Kalman, 1W R:R, CS-Alpha, HMM, Vol Cone, Conformal, HRP, VPIN, DSR, FF3)</summary>

| Rank | Aset | Skor / Conviction / HRP | Teknikal, Kalman, 1W & Vol Cone | POC / CMF / Amihud / CLV | Backtest 1500D (45D) & Regime EV | p (Block) / FDR-q / Stable | FF3 / CS-Alpha / FlushRes / P/F | TailRisk, Bayes & Conformal | 4H BOS / OB / VPIN / Disp / Dev / TVL |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | **NEAR** | **72.1/100** (Conv `65.48`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `3.9%` | RSI `35.96` • Z `-1.73` • H `0.701`<br>`SFP✅` • Sqz `NEUTRAL` • ER `0.325`<br>Kalman `-1.6%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `1.63x`)<br>VolCone: 30D `108.8%` (`P70.4%`, `NORMAL_VOL`) • GK ISR `1.178` | POC `-6.48%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.0409`<br>Amihud30 `0.0451` • CLV `0.3084` (Exh `True`) | `24` sigs, EV `10.42%` (B `6.51%` / S `10.23%` • RegEV `6.51%`)<br>Sharpe `0.502` • DSR `0.6387` • Hold `21.2d` | `0.23` / `0.51` / `True` | FF3 `116.74%/yr` (R² `0.671`) • CS-Z `0.76`<br>FlushRes `-4.1%` (`1/5d`) • Peer Z `1.14` • HL `19.6d`<br>P/F `3466.3x` • Yield `0.03%` (`OVERVALUED_HYPE_MULTIPLE`) | Win `68.6%` (Bkt `4/4`) • CVaR `-35.9%`<br>Q-Kelly `14.0%` • TailCorr `0.442`<br>Conf TP1 `$3.433` • SL `$2.352` | 4H: `BULL_BOS_CONFIRMED` (RSI `52.22`, BOS `True`, TB `52.9%`)<br>OB: `3.26` bps • Bid `$1.10M` • OBI `-0.076` (`BALANCED`)<br>VPIN: `0.0944` (Sell `0.0305`, `BALANCED`) • Disp `3.26` bps<br>Dev: `ACTIVE` (`None`c) • TVL Δ `-2.72%` |
| #2 | **QNT** | **71.0/100** (Conv `63.09`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `1.2%` | RSI `35.53` • Z `-1.77` • H `0.647`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.555`<br>Kalman `-1.712%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_UPTREND_HH_HL` (R:R `1.25x`)<br>VolCone: 30D `95.8%` (`P79.4%`, `NORMAL_VOL`) • GK ISR `1.066` | POC `-17.77%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.158`<br>Amihud30 `0.3901` • CLV `0.7893` (Exh `True`) | `25` sigs, EV `6.91%` (B `9.03%` / S `7.35%` • RegEV `9.03%`)<br>Sharpe `0.526` • DSR `0.6925` • Hold `23.5d` | `0.16` / `0.51` / `True` | FF3 `300.0%/yr` (R² `0.207`) • CS-Z `1.0`<br>FlushRes `-2.32%` (`1/5d`) • Peer Z `0.94` • HL `36.4d`<br>P/F `Nonex` • Yield `None%` (`NO_FEE_DATA`) | Win `65.1%` (Bkt `3/4`) • CVaR `-27.42%`<br>Q-Kelly `12.6%` • TailCorr `0.575`<br>Conf TP1 `$157.16` • SL `$121.08` | 4H: `BULL_BOS_CONFIRMED` (RSI `64.32`, BOS `True`, TB `51.7%`)<br>OB: `3.08` bps • Bid `$123.4K` • OBI `0.299` (`STRONG_BID_ABSORPTION`)<br>VPIN: `0.0941` (Sell `0.0248`, `BALANCED`) • Disp `15.42` bps<br>Dev: `UNAVAILABLE` (`None`c) • TVL Δ `None%` |
| #3 | **ZRO** | **56.4/100** (Conv `62.32`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `-` | RSI `32.71` • Z `-2.2` • H `0.574`<br>`SFP✅` • Sqz `NEUTRAL` • ER `0.484`<br>Kalman `-2.547%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `2.41x`)<br>VolCone: 30D `118.1%` (`P52.9%`, `NORMAL_VOL`) • GK ISR `1.314` | POC `-12.69%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.0888`<br>Amihud30 `0.598` • CLV `0.5273` (Exh `True`) | `12` sigs, EV `6.52%` (B `-21.39%` / S `7.09%` • RegEV `7.09%`)<br>Sharpe `0.31` • DSR `0.3594` • Hold `19d` | `0.312` / `0.51` / `True` | FF3 `131.39%/yr` (R² `0.456`) • CS-Z `1.55`<br>FlushRes `-3.77%` (`1/5d`) • Peer Z `0.34` • HL `17.3d`<br>P/F `95.6x` • Yield `1.05%` (`NEUTRAL_VALUATION`) | Win `73.5%` (Bkt `4/4`) • CVaR `-40.26%`<br>Q-Kelly `15.7%` • TailCorr `0.773`<br>Conf TP1 `$1.400` • SL `$0.9036` | 4H: `BULL_BOS_CONFIRMED` (RSI `48.6`, BOS `True`, TB `51.7%`)<br>OB: `8.11` bps • Bid `$255.3K` • OBI `0.138` (`BALANCED`)<br>VPIN: `0.1038` (Sell `0.0376`, `BALANCED`) • Disp `4.06` bps<br>Dev: `STALE` (`None`c) • TVL Δ `None%` |

</details>

## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)

| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |
| 2026-11-23 | **ZEC** (Zcash)<br>🧪 H+0d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $140.00 (T1) | $789.48 → **$820.89** | SL $600.00<br>TP1 $1,042 (40%) • TP2 $1,382 | 🟢 **+$5.57** (`+3.98%`) | ⏳ 5 hr | [📄 Buka](reports/2026-11-23_ZEC.md) |
| 2026-11-22 | **RENDER** (Render)<br>🧪 H+1d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $236.00 (T1) | $1.312 → **$1.339** | SL $1.073<br>TP1 $1.645 (45%) • TP2 $2.082 | 🟢 **+$4.86** (`+2.06%`) | ⏳ 4 hr | [📄 Buka](reports/2026-11-22_RENDER.md) |
| 2026-11-21 | **TRX** (TRON)<br>🧪 H+2d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $324.00 (T1) | $0.3053 → **$0.3116** | SL $0.2607<br>TP1 $0.3611 (55%) • TP2 $0.3977 | 🟢 **+$6.69** (`+2.06%`) | ⏳ 3 hr | [📄 Buka](reports/2026-11-21_TRX_AUTO.md) |

## 🔔 Peringatan & Sinyal Radar

### ⚡ Aksi & Peringatan Penting
- [HMM STRESS REGIME] BTC Hidden Markov P(Stress) = 99.9% (>= 55%, state `HIGH_STRESS`) — Alokasi posisi baru dipangkas 45% otomatis!
- [SFP SPRING ALERT - BTC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.02x, Sweep $57,778).
- [SFP SPRING ALERT - ZEC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.07x, Sweep $726.49).
- [SFP SPRING ALERT - SOL] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.78x, Sweep $67.15).
- [SFP SPRING ALERT - LINK] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 8.41x, Sweep $8.246).
- [SFP SPRING ALERT - ADA] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 8.25x, Sweep $0.1379).
- [SFP SPRING ALERT - NEAR] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 7.17x, Sweep $2.764).
- [SFP SPRING ALERT - BCH] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.96x, Sweep $187.80).
- [SFP SPRING ALERT - XLM] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.53x, Sweep $0.1249).
- [SFP SPRING ALERT - LTC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.85x, Sweep $39.45).
- [SFP SPRING ALERT - TAO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.12x, Sweep $173.20).
- [SFP SPRING ALERT - SUI] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 20.17x, Sweep $0.6317).
- [SFP SPRING ALERT - HBAR] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 34.14x, Sweep $0.0500).
- [SFP SPRING ALERT - DOT] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.62x, Sweep $0.6500).
- [SFP SPRING ALERT - RENDER] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.74x, Sweep $1.231).
- [SFP SPRING ALERT - ETC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 34.61x, Sweep $5.320).
- [SFP SPRING ALERT - ZRO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 5.28x, Sweep $1.137).
- [SFP SPRING ALERT - ALGO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.8x, Sweep $0.0712).

### 💰 Posisi Dekat Zona Beli / Target
- [PRICE ALERT - RENDER] Mendekati (±3%) zona DCA Tranche 1 ($1.2746–$1.3186)
- [PRICE ALERT - TRX] Mendekati (±3%) zona DCA Tranche 1 ($0.2988–$0.3068)

<details>
<summary>📈 Deteksi Bullish 1D RSI Divergence (10 sinyal terpantau)</summary>

- [DIVERGENCE ALERT - RENDER] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - TRX] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - XRP] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 29.15).
- [DIVERGENCE ALERT - SOL] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 28.14).
- [DIVERGENCE ALERT - TRX] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 38.75).
- [DIVERGENCE ALERT - NEAR] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 35.96).
- [DIVERGENCE ALERT - BCH] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 29.57).
- [DIVERGENCE ALERT - XLM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 29.43).
- [DIVERGENCE ALERT - RENDER] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 39.08).
- [DIVERGENCE ALERT - ATOM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 30.82).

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
