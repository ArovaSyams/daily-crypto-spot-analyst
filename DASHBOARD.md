# 📊 Daily Crypto Spot Analyst — Quant Science v11.0

**Update Terakhir:** `2026-11-24T20:19:58+03:00` &nbsp;|&nbsp; **Status Hari Ini:** 🟢 SIAP PANTAU & DCA SPOT

> [!TIP]
> **Mode Pasar `NORMAL_SPOT_SCAN`:** NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss.

## 🌐 Kondisi Pasar & Kompas Makro

| Indikator | Nilai Saat Ini | Catatan Singkat |
| :--- | :--- | :--- |
| **Fear & Greed Index** | **11 (Extreme Fear)** (`+0` 1d) | Sentimen pasar kripto global |
| **Bitcoin (BTC)** | **$59,753** | 1D RSI `26.61` • Z-Score `-1.98` • ADX `49.02` |
| **Ethereum (ETH)** | **$1,675** | 1D RSI `29.21` • Z-Score `-1.89` |
| **Dominasi & Likuiditas** | BTC.D `57.89%` • Stablecoin.D `11.71%` | Kompas rotasi modal BTC vs Altcoin |
| **Arus Fiat Stablecoin (Nominal)** | `$243.74B` (7D `-0.37%` • 30D `-4.10%` • `LIQUIDITY_DRAIN_BURN`) | Mint vs Burn riil `USDT+USDC` lintas-chain (bebas bias harga BTC) |
| **Market Breadth (25 Altcoin)** | `BREADTH_THRUST_EXPANSION` (EMA50 `0.0%` • Knife `44.0%` • Reclaim `76.0%`) | Partisipasi tren vs rasio *Falling Knife* & *Seller-Exhaustion Reclaim* |
| **Regime HMM (BTC 2-State)** | 🔴 `HIGH_STRESS` (P(Stress) `92.6%`, mult `0.6x`) | Hidden Markov 2-state transmisi tenang vs stres volatilitas |
| **Sentimen Leverage (Info)** | Funding `0.0064%` (`NEUTRAL_FUNDING`) | Termometer crowding saja (trading tetap 100% Spot Halal) |
| **Event Makro Terdekat** | **H-15** (2026-12-09) — FOMC Interest Rate Decision & Dot Plot (Dec 8-9, 2026) | Blackout otomatis aktif pada H-2 |

## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko

| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |
| :--- | :--- | :--- |
| **Total Ekuitas (Gross / Net)** | 🔴 **`$9,974.58` (`-0.25%`)** | Setelah biaya fee: **`$9,973.21` (`-0.27%`)** |
| **Sisa Kas Menganggur** | **`$8,906.00`** | `█████████░` 89.1% |
| **Modal Aktif di Koin** | Cost `$1,094.00` → Nilai `$1,068.58` | Unrealized PnL `$-25.42` • Fee tercatat `$1.37` |
| **Profit / Loss Terealisasi** | **`$+0.00`** (`+$0.00` / `-$0.00`) | Net After-Fee `$-1.37` • Profit Factor `Pending` • MaxDD `-0.42%` |
| **Riwayat Exit Algoritmik** | `6` eksekusi tercatat | TP1 Parsial `0` • Trailing `0` • TP2 `0` • Breakeven `0` • SL `0` • Time-Stop `0` |

| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |
| :--- | :--- | :--- |
| **Portfolio Heat ($10,000 Virtual)** | **`3.91%` / `6.0%` max** | `███████░░░` 65.2% • Sisa kapasitas `2.09%` |
| **Posisi Simulasi Terpantau** | Total **4** (**4** Aktif) | Win Rate `Pending` • Brier Score `Pending` • Kalibrasi `INSUFFICIENT_SAMPLE (<5)` (Shift `+0.00%`) |
| **Batas Sektor Aktif** | Cap maks `2` per sektor | `INFRA_COMPUTE_STORAGE` **1/2** (Aman) • `L1_ENTERPRISE_PAY` **1/2** (Aman) • `L1_HIGH_PERF` **2/2** (Penuh) |
| **Risiko Ekor & Circuit Breaker** | 🟢 Normal (DD `-0.18%`) | CVaR95 `-17.62%` • BTC R² `0.526` • Turb 🟢 Normal `D²=0.67` (`P66.7%`) |
| **Spectral Absorption (Ledoit–Wolf)** | 🟢 Normal | 🟢 Normal `AR=0.7` (`z=0.98`, LW `δ=1.0`) (`25` altcoin PCA) |
| **Bobot HRP & Regime HMM** | HMM `HIGH_STRESS` (`92.6%`) | Top HRP: RENDER `5.7%`, ZEC `5.1%`, SOL `12.4%`, TRX `56.9%`, NEAR `2.4%` |
| **Audit Faktor (Spearman Rank IC)** | `COLLECTING_HISTORY (<10 matured)` (`0/10` snap) | Mean IC `None` • W: T `1.0` • Tok `1.0` • OC `1.0` • Liq `1.0` |

## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)

| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |
| :--- | :---: | :--- | :--- |
| **1. Kompas Makro & Turbulence** | 🟢 LOLOS | Regime `NORMAL_SPOT_SCAN` • Turb `D²=0.67` (`P66.7%`, Shock: `False`) • CB `False` | Kondisi makro aman untuk mencari entri spot selektif |
| **2. Teknikal, Orderflow & SFP/Squeeze** | 🟢 AKTIF | Diuji `27` aset • SFP `17` • TTM BullFire `1` • BullDiv `9` • POC+AVWAP `0` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |
| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | 🟢 ADA | Stat-Sig (FDR/DSR): `1` • `DSR >= 0.75`: `1` • FF3 Pure Alpha+: `7` • Stationary OU: `9` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |
| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC 0/10` | `Consensus >= 2/4`: `27` • `PostWin >= 55%`: `12` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |
| **5. Eligibility, 4H & Microstructure Gate** | 🟢 LOLOS | Lolos: **`3`** (`Top3: 3`) dari `23` non-cooldown | **Penolakan:** WATCH_FALLING_KNIFE: `13`, Quarter-Kelly / Heat 0%: `16`, Sector Cap penuh untuk sektor ini: `5`, Posterior Win Prob < 55%: `15` → Verdict: **`QUALIFIED_SPOT_CANDIDATES`** |

## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)

| Rank | Aset | Skor, Conviction & Peluang | Syariah, 4H & Sinyal v11 | Alokasi Modal Virtual & HRP | Zona Beli DCA (T1 / T2 / T3) | Cut-Loss & Estimasi OU | Target Profit (`TP1` / `TP2`) |
| :---: | :--- | :---: | :--- | :---: | :--- | :---: | :--- |
| **#1** | **TAO** (Bittensor) | **68.7/100** (Conv `64.18`)<br>Win `73.1%` | `Tier-1 Pure`<br>4H: `STABILIZING` • `SFP✅` • Sqz `NEUTRAL` | **`5.0%`** (`$500`)<br>HRP `6.1%` | T1: `177.632–182.91`<br>T2: `168.896–175.0112`<br>T3: `159.2864–166.2752` | **$152.91**<br>OU ~`10d` (No Auto-TS) | **TP1:** $233.26 (`+28.17%`, cair `45.0%`)<br>**TP2:** $283.45 (`+55.74%`, sisa `55.0%`) |
| **#2** | **ZRO** (LayerZero) | **60.8/100** (Conv `64.18`)<br>Win `68.9%` | `Tier-2 Neutral`<br>4H: `STABILIZING` • `SFP✅` • Sqz `NEUTRAL` | **`3.0%`** (`$300`)<br>HRP `3.8%` | T1: `1.0098–1.0382`<br>T2: `0.9633–0.9958`<br>T3: `0.9121–0.9493` | **$0.7851**<br>OU ~`30d` (No Auto-TS) | **TP1:** $1.364 (`+32.0%`, cair `40.0%`)<br>**TP2:** $1.808 (`+75.0%`, sisa `60.0%`) |
| **#3** | **ICP** (Internet Computer) | **72.1/100** (Conv `62.15`)<br>Win `61.6%` | `Tier-1 Pure`<br>4H: `STABILIZING` • `SFP-` • Sqz `NEUTRAL` | **`7.0%`** (`$700`)<br>HRP `7.6%` | T1: `1.9547–2.02`<br>T2: `1.8442–1.9216`<br>T3: `1.7226–1.811` | **$1.654**<br>OU ~`10d` (No Auto-TS) | **TP1:** $2.535 (`+26.13%`, cair `45.0%`)<br>**TP2:** $3.247 (`+61.53%`, sisa `55.0%`) |

<details>
<summary>🔬 Lihat Metrik Kuantitatif Lanjutan Finalis v11.1 (GK ISR, Spectral AR, L2 OBI, Conviction, Regime EV, FlushRes, CLV, 4H BOS, P/F, CMF20, Amihud30D, Kalman, 1W R:R, CS-Alpha, HMM, Vol Cone, Conformal, HRP, VPIN, DSR, FF3)</summary>

| Rank | Aset | Skor / Conviction / HRP | Teknikal, Kalman, 1W & Vol Cone | POC / CMF / Amihud / CLV | Backtest 1500D (45D) & Regime EV | p (Block) / FDR-q / Stable | FF3 / CS-Alpha / FlushRes / P/F | TailRisk, Bayes & Conformal | 4H BOS / OB / VPIN / Disp / Dev / TVL |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| #1 | **TAO** | **68.7/100** (Conv `64.18`)<br>`MEDIUM_CONVICTION (2/4)`<br>HRP `6.1%` | RSI `37.34` • Z `-1.48` • H `0.485`<br>`SFP✅` • Sqz `NEUTRAL` • ER `0.349`<br>Kalman `-0.825%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `2.35x`)<br>VolCone: 30D `84.6%` (`P74.2%`, `NORMAL_VOL`) • GK ISR `1.141` | POC `-37.55%` (`False`)<br>CapAVWAP `False` • CMF20 `0.0256`<br>Amihud30 `0.2113` • CLV `-0.6287` (Exh `False`) | `18` sigs, EV `10.71%` (B `32.78%` / S `4.61%` • RegEV `4.61%`)<br>Sharpe `0.477` • DSR `0.5803` • Hold `21.4d` | `0.235` / `0.515` / `True` | FF3 `12.78%/yr` (R² `0.84`) • CS-Z `-0.48`<br>FlushRes `-2.19%` (`1/5d`) • Peer Z `0.77` • HL `2.5d`<br>P/F `N/A` • Yield `N/A` (`NO_FEE_DATA`) | Win `73.1%` (Bkt `4/4`) • CVaR `-30.3%`<br>Q-Kelly `15.8%` • TailCorr `0.824`<br>Conf TP1 `$211.60` • SL `$146.06` | 4H: `STABILIZING` (RSI `44.36`, BOS `False`, TB `47.2%`)<br>OB: `5.49` bps • Bid `$462.8K` • OBI `0.176` (`BALANCED`)<br>VPIN: `0.1016` (Sell `0.0433`, `BALANCED`) • Disp `12.63` bps<br>Dev: `STALE` (`0c`) • TVL Δ `N/A` |
| #2 | **ZRO** | **60.8/100** (Conv `64.18`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `3.8%` | RSI `31.12` • Z `-2.26` • H `0.574`<br>`SFP✅` • Sqz `NEUTRAL` • ER `0.466`<br>Kalman `-2.596%/d` (`DOWNTREND_PRESSURE`) • `1W` `WEEKLY_BASE_HIGHER_LOW` (R:R `3.69x`)<br>VolCone: 30D `117.4%` (`P52.3%`, `NORMAL_VOL`) • GK ISR `1.38` | POC `-12.69%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.19`<br>Amihud30 `0.5878` • CLV `-0.7348` (Exh `False`) | `12` sigs, EV `6.52%` (B `-21.39%` / S `7.09%` • RegEV `7.09%`)<br>Sharpe `0.31` • DSR `0.3575` • Hold `19d` | `0.315` / `0.515` / `True` | FF3 `142.05%/yr` (R² `0.465`) • CS-Z `2.27`<br>FlushRes `-3.77%` (`1/5d`) • Peer Z `-0.37` • HL `15.6d`<br>P/F `80.5x` • Yield `1.24%` (`NEUTRAL_VALUATION`) | Win `68.9%` (Bkt `4/4`) • CVaR `-40.05%`<br>Q-Kelly `14.1%` • TailCorr `0.773`<br>Conf TP1 `$1.346` • SL `$0.8691` | 4H: `STABILIZING` (RSI `33.0`, BOS `False`, TB `49.3%`)<br>OB: `19.36` bps • Bid `$294.0K` • OBI `0.177` (`BALANCED`)<br>VPIN: `0.1247` (Sell `0.0788`, `BALANCED`) • Disp `6.77` bps<br>Dev: `STALE` (`0c`) • TVL Δ `N/A` |
| #3 | **ICP** | **72.1/100** (Conv `62.15`)<br>`HIGH_CONVICTION (4/4)`<br>HRP `7.6%` | RSI `39.15` • Z `-1.63` • H `0.475`<br>`SFP-` • Sqz `NEUTRAL` • ER `0.2`<br>Kalman `-1.756%/d` (`DECELERATING_DOWNTREND`) • `1W` `WEEKLY_MACRO_DOWNTREND` (R:R `2.72x`)<br>VolCone: 30D `100.0%` (`P87.3%`, `NORMAL_VOL`) • GK ISR `0.909` | POC `-17.93%` (`False`)<br>CapAVWAP `False` • CMF20 `-0.1079`<br>Amihud30 `0.747` • CLV `0.1718` (Exh `True`) | `24` sigs, EV `5.31%` (B `-4.46%` / S `5.27%` • RegEV `5.27%`)<br>Sharpe `0.269` • DSR `0.2279` • Hold `24.7d` | `0.343` / `0.515` / `True` | FF3 `20.19%/yr` (R² `0.462`) • CS-Z `0.29`<br>FlushRes `-2.8%` (`1/5d`) • Peer Z `-0.54` • HL `2.3d`<br>P/F `N/A` • Yield `N/A` (`NO_FEE_DATA`) | Win `61.6%` (Bkt `4/4`) • CVaR `-34.09%`<br>Q-Kelly `11.7%` • TailCorr `0.68`<br>Conf TP1 `$2.339` • SL `$1.639` | 4H: `STABILIZING` (RSI `44.3`, BOS `False`, TB `56.6%`)<br>OB: `4.97` bps • Bid `$315.8K` • OBI `0.143` (`BALANCED`)<br>VPIN: `0.0882` (Sell `0.0146`, `BALANCED`) • Disp `9.96` bps<br>Dev: `ACTIVE` (`30c`) • TVL Δ `14.21%` |

</details>

## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)

| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |
| 2026-11-24 | **SOL** (Solana)<br>🧪 H+0d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $184.00 (T1) | $71.54 → **$69.30** | SL $57.66<br>TP1 $91.99 (35%) • TP2 $111.50 | 🔴 **-$5.76** (`-3.13%`) | ⏳ 5 hr | [📄 Buka](reports/2026-11-24_SOL.md) |
| 2026-11-23 | **ZEC** (Zcash)<br>🧪 H+1d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $350.00 (T1+T2+T3) | $750.38 → **$711.81** | SL $600.00<br>TP1 $1,042 (40%) • TP2 $1,382 | 🔴 **-$17.99** (`-5.14%`) | ⏳ 4 hr | [📄 Buka](reports/2026-11-23_ZEC.md) |
| 2026-11-22 | **RENDER** (Render)<br>🧪 H+2d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $236.00 (T1) | $1.312 → **$1.288** | SL $1.073<br>TP1 $1.645 (45%) • TP2 $2.082 | 🔴 **-$4.32** (`-1.83%`) | ⏳ 3 hr | [📄 Buka](reports/2026-11-22_RENDER.md) |
| 2026-11-21 | **TRX** (TRON)<br>🧪 H+3d (Spot Pure) | `PAPER_TRACKED`<br>`OPEN` | $324.00 (T1) | $0.3053 → **$0.3078** | SL $0.2607<br>TP1 $0.3611 (55%) • TP2 $0.3977 | 🟢 **+$2.65** (`+0.82%`) | ⏳ 2 hr | [📄 Buka](reports/2026-11-21_TRX_AUTO.md) |

## 🔔 Peringatan & Sinyal Radar

### ⚡ Aksi & Peringatan Penting
- [HMM STRESS REGIME] BTC Hidden Markov P(Stress) = 92.6% (>= 55%, state `HIGH_STRESS`) — Alokasi posisi baru dipangkas 40% otomatis!
- [UNIVERSE DRIFT AUDIT] 1 aset UNIVERSE keluar dari Top-100 CoinGecko: ZRO(#105) — tinjau reports/DISCOVERY_RADAR.md untuk rotasi pengganti.
- [PAPER SIM DCA - ZEC] Tranche 3 terbeli otomatis via intraday-limit ($87.50 @ $704.88, Avg baru $750.38)
- [SFP SPRING ALERT - BTC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.02x, Sweep $57,778, H-2d).
- [SFP SPRING ALERT - ZEC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.07x, Sweep $726.49, H-2d).
- [SFP SPRING ALERT - SOL] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.78x, Sweep $67.15, H-2d).
- [SFP SPRING ALERT - LINK] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 8.41x, Sweep $8.246, H-2d).
- [SFP SPRING ALERT - XLM] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.53x, Sweep $0.1249, H-2d).
- [SFP SPRING ALERT - ADA] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 8.25x, Sweep $0.1379, H-2d).
- [SFP SPRING ALERT - BCH] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.96x, Sweep $187.80, H-2d).
- [SFP SPRING ALERT - LTC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.85x, Sweep $39.45, H-2d).
- [SFP SPRING ALERT - NEAR] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 7.17x, Sweep $2.764, H-2d).
- [SFP SPRING ALERT - TAO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 3.12x, Sweep $173.20, H-2d).
- [SFP SPRING ALERT - SUI] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 18.65x, Sweep $0.6317, H-2d).
- [SFP SPRING ALERT - HBAR] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 13.66x, Sweep $0.0500, H-2d).
- [SFP SPRING ALERT - DOT] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 4.62x, Sweep $0.6500, H-2d).
- [SFP SPRING ALERT - RENDER] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.74x, Sweep $1.231, H-2d).
- [SFP SPRING ALERT - ETC] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 13.84x, Sweep $5.320, H-2d).
- [SFP SPRING ALERT - ALGO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 2.8x, Sweep $0.0712, H-2d).
- [SFP SPRING ALERT - ZRO] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick 5.28x, Sweep $1.137, H-2d).

### 💰 Posisi Dekat Zona Beli / Target
- [PRICE ALERT - SOL] Mendekati (±3%) zona DCA Tranche 2 ($65.8526–$68.5067)
- [PRICE ALERT - RENDER] Mendekati (±3%) zona DCA Tranche 2 ($1.1998–$1.2522)

<details>
<summary>📈 Deteksi Bullish 1D RSI Divergence (9 sinyal terpantau)</summary>

- [DIVERGENCE ALERT - SOL] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - ZEC] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - RENDER] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - TRX] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!
- [DIVERGENCE ALERT - XRP] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 31.37).
- [DIVERGENCE ALERT - XLM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 32.61).
- [DIVERGENCE ALERT - BCH] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 30.5).
- [DIVERGENCE ALERT - NEAR] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 36.02).
- [DIVERGENCE ALERT - ATOM] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI 42.45).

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
