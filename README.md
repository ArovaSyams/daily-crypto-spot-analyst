# Daily Crypto Spot Analyst — Quant Science `v12.13.1`

Shariah-compliant, Spot-only quantitative crypto market analyst, Tokocrypto Indonesia read-only portfolio tracker, and `$10,000` virtual real-life simulation engine.  
Built with **Pure Python standard library** (zero mandatory third-party dependencies).

> **Engine Status:** Frozen / Production-Ready (`v12.13.1`).  
> Operational focus: daily disciplined execution (**Skenario A** Order Ticket) + monthly universe hygiene (`discover_candidates.py`).

---

## Ringkasan Sistem (`v12.13.1`)

- **Core Strategy — Pure Trend-Breakout (`6T+0M+0D`):**
  - `Donchian 16D` breakout + `Chandelier Exit 22D / 3.5× ATR` + `Kaufman ER20 ≥ 0.25`.
  - Payoff & Risk Hardening: `Cap Initial SL ≤ 20%`, `Breakeven Shield +1.7× ATR`, `Anti-Climax MaxBO ≤ 20%`, `Cooldown 1D`, `Winner Pyramiding +50%` (max 1×), `Vol-Target 2.5%` (`6%–26%`), `Max 6 Slot` (`2/sector`), `Max Portfolio Heat 10%`, `EqCurve EMA20 (0.65×)`, `GK ISR (0.80×)`, `Abdi-Ranaldo CHL Spread Gate`, & `Dynamic Compounding 75/50/35%`.
- **Orthogonal Crash Module — `#6A Macro Capitulation Sniper`:**
  - Triggered only in deep crypto bear markets (`BTC ≤ -55%` from 2Y ATH & `< EMA200`).
  - Accumulates `100% BTC Spot` (`20%` cash split into `3×` tranches spaced `30` days, `no-overlap` with Trend slots) and protects bull-run gains with **`Macro Trail -22%`** (activates once `1D Close > EMA200` and `≥ +25%` above average entry).
- **Indonesia / Tokocrypto Compliance (`tokocrypto_only_universe = true`):**
  - Active `UNIVERSE` of **26 regulated coins** (excludes non-Tokocrypto listings such as `ZEC`).
  - **Smart 6-Slot Hybrid** sizing (`_IDR` min `Rp 20.000` / Smart Floor `Rp 21.000 ≤ 30%`, `_USDT` min `$5.00` / Smart Floor `$5.20 ≤ 26%`).
  - Models Tokocrypto fee (`0.15%`) & PMK 50/2025 PPh Pasal 22 (`0.21%` on sell) plus **Read-Only API Sync** (USDT + IDR free cash combined, auto-deposit detection, NAV Time-Weighted Return).
- **Interactive Local Web Dashboard & Telegram Reporting:**
  - Glassmorphic 7-view local HTML dashboard (`reports/dashboard.html`) with live **Order Ticket Skenario A** (`$` & `Rp` + `-5%` App Emergency SL), **Daily PNL**, **Smart 6-Slot DCA Simulator (`1Y–8Y`)**, **Near-Breakout Radar**, **Macro Event Countdown**, **Execution Logs**, and **8Y Stress Audit**.
  - Rich HTML Telegram briefing + mobile portrait dark-mode PNG dashboard (`telegram_visuals.py`, optional `Pillow`).

### Hasil Audit & Validasi (`2018-10-26` → `2026-12-13`)

| Skenario Uji (`v12.13.1`) | Ekuitas Akhir | Net ROI | MaxDD | Calmar | Sharpe | PF |
| :--- | ---: | ---: | ---: | :---: | :---: | :---: |
| **Baseline 8Y (`$10,000` Lump Sum, 26 Koin)** | **$1,450,393.01** | `+14,403.93%` | `-34.10%` | `2.47` | `1.66` | `3.28` |
| Leave-Top1-Out (Tanpa `QNT`) | `$1,210,866.19` | `+12,008.66%` | `-33.69%` | `2.38` | `1.63` | `2.87` |
| LUNA/FTT + 2024 Collapse (`-95%/-90%/-85%`) | `$1,430,324.10` | `+14,203.24%` | `-35.16%` | `2.39` | `1.64` | `3.20` |
| 2× Friction Shock (Double Fee & Slippage) | `$1,016,016.32` | `+10,060.16%` | `-34.28%` | `2.23` | `1.55` | `2.54` |
| **Out-of-Sample Unseen (24 Koin Asing, 0 Param Change)** | **$549,772.70** | `+5,397.73%` | `-37.61%` | `1.69` | `1.53` | `1.96` |

- **Monte Carlo 1,000× Block Bootstrap:** `PASS_INSTITUTIONAL_RESILIENCE` (`100.0%` profit prob, `P5 $174,216` / `Median $971,432`).
- **Smart 6-Slot DCA 8Y (`96 bln`, War-Chest `BTC ≤ EMA50`, Dinamis `75/50/35%`):**
  - `Rp 500rb/bln` (setor `Rp 48 jt`) → **`Rp 1,020.91 jt`** (`TWR +10,784.2%`, `MaxDD -35.4%`)
  - `Rp 1jt/bln` (setor `Rp 96 jt`) → **`Rp 2,050.96 jt`** (`TWR +10,916.0%`, `MaxDD -35.4%`)
  - `Rp 5jt/bln` (setor `Rp 480 jt`) → **`Rp 10,251.29 jt`** (`TWR +10,900.8%`, `MaxDD -35.4%`)
- Arsip tabel breakdown lengkap tersedia di folder [`reference_breakdowns/`](reference_breakdowns/00_README_INDEX.md).

---

## Panduan Setup di Laptop Baru (Step-by-Step)

### 1. Prasyarat
- **Python `3.11+`** (terverifikasi pada Windows PowerShell & Linux/macOS).
- **Git** & koneksi internet (mengakses endpoint publik Binance, CoinGecko, DeFiLlama, dan Tokocrypto).
- *(Opsional)* **`Pillow`** jika ingin kartu PNG dark-mode dikirim ke Telegram (`sendPhoto`).

### 2. Clone Repository
```powershell
git clone https://github.com/ArovaSyams/daily-crypto-spot-analyst.git
cd daily-crypto-spot-analyst
```

*(Opsional — untuk gambar PNG dashboard di Telegram)*:
```powershell
pip install pillow
```

### 3. Buat File Konfigurasi Lokal
Salin template publik menjadi file konfigurasi lokal (file ini otomatis di-gitignore agar secret aman):

**Windows (PowerShell):**
```powershell
Copy-Item config\scanner_config.example.json config\scanner_config.json
```

**Linux / macOS:**
```bash
cp config/scanner_config.example.json config/scanner_config.json
```

Edit `config/scanner_config.json` sesuai kebutuhan:

#### A. Setup Notifikasi Telegram *(Opsional)*
1. Buat bot lewat **@BotFather** di Telegram dan salin `bot_token`.
2. Dapatkan `chat_id` Anda (mis. lewat **@userinfobot**).
3. Isi di `config/scanner_config.json` (atau set environment variable `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID`):
```json
"notifications": {
  "enabled": true,
  "telegram_bot_token": "ISI_BOT_TOKEN_ANDA",
  "telegram_chat_id": "ISI_CHAT_ID_ANDA",
  "discord_webhook_url": "",
  "notify_on_state_transition_only": false,
  "send_dashboard_image": true
}
```

#### B. Setup Tokocrypto Read-Only API *(Opsional — Skenario A)*
1. Di Tokocrypto, buat API Key baru dengan izin **Read-Only (`Hanya dibaca`) saja**.
   - **Matikan** `Memungkinkan perdagangan` (trade) dan **matikan** `Memungkinkan penarikan` (withdraw).
   - Sistem ini **tidak pernah** mengirim order otomatis (`POST`/`DELETE`).
2. Isi di `config/scanner_config.json`:
```json
"real_money_sync": {
  "enabled": true,
  "exchange": "tokocrypto",
  "quote_currency": "USDT",
  "api_key": "ISI_API_KEY_READ_ONLY",
  "api_secret": "ISI_API_SECRET_READ_ONLY",
  "filter_to_universe": true,
  "ignore_assets": [],
  "fee_bps": 15.0,
  "pph22_tax_bps": 21.0,
  "adaptive_small_cap": true,
  "show_nominal_in_telegram": false
}
```

> **Catatan keamanan:** Jangan pernah commit `config/scanner_config.json`, `state/real_money_wallet.json`, atau `data/real_money_sync_latest.json`. Ketiganya sudah terdaftar di `.gitignore`.

### 4. Verifikasi Instalasi & Unit Test
```powershell
python -m unittest discover -s tests -p "test_*.py"
```
Pastikan seluruh test suite lulus (`117/117 OK`).

### 5. Jalankan Scan Pertama & Buka Web Dashboard
```powershell
python market_scanner.py
python web_dashboard.py
```
Di Windows, Anda juga bisa langsung double-click **`OPEN_DASHBOARD.bat`** untuk meregenerate sekaligus membuka `reports/dashboard.html` di browser.

> Jika memindahkan riwayat dompet virtual dari laptop lama, salin juga folder `state/` (`paper_wallet.json`, `watchlist_state.json`, dan jika perlu `real_money_wallet.json`) serta `history/scans_history.jsonl` secara manual (jangan lewat Git publik untuk saldo riil).

### 6. Reset Uang Simulasi Virtual (Mulai dari Awal)
Repository ini menyimpan histori simulasi pemiliknya di folder `state/`. Jika Anda ingin mulai simulasi virtual dari nol (`$10,000` tunai, `0` posisi aktif, `0` histori trade):

**Windows (PowerShell):**
```powershell
Remove-Item state\paper_wallet.json, state\paper_wallet.json.bak, state\watchlist_state.json, state\watchlist_state.json.bak -ErrorAction SilentlyContinue
python market_scanner.py
python web_dashboard.py
```

**Linux / macOS:**
```bash
rm -f state/paper_wallet.json state/paper_wallet.json.bak state/watchlist_state.json state/watchlist_state.json.bak
python3 market_scanner.py
python3 web_dashboard.py
```

- File `.bak` **wajib** ikut dihapus agar fitur *auto-recovery* tidak memulihkan saldo lama.
- Saat `python market_scanner.py` dijalankan, sistem otomatis membuat ulang `paper_wallet.json` (`$10,000.00` fresh) dan `watchlist_state.json` kosong.
- **Ingin modal virtual selain `$10,000`?** Setelah file terbuat, edit nilai `"initial_balance_usd"` dan `"cash_balance_usd"` di `state/paper_wallet.json` menjadi nominal yang sama (mis. `1000.0`), lalu jalankan `python web_dashboard.py`.
- *(Opsional)* Jika ingin me-reset catatan portofolio riil Tokocrypto lokal (TWR kembali ke `0.00%`), hapus `state/real_money_wallet.json` lalu jalankan `python market_scanner.py --sync-real`.

---

## Prompt Cron / Automasi (Persis Sesuai Automation Aktif)

> Prompt di bawah disalin **persis** dari konfigurasi automation (`sidecar.json`). Saat dipakai di laptop lain, cukup ganti path `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst` dan zona waktu `CRON_TZ=Europe/Istanbul` (mis. `CRON_TZ=Asia/Jakarta`) sesuai perangkat Anda.

### 1. Cron Harian — `CRON_TZ=Europe/Istanbul 0 8 * * *` (`Daily Crypto Spot Analyst`)
```text
You are the Crypto Spot Analyst (Quant Science v11.0 — 100% Virtual Real-Life Simulation) delivering institutional-grade quantitative, econometric, and fundamental spot-only crypto research in Bahasa Indonesia, strictly compliant with Islamic Shariah principles (Fiqh Muamalah). All trades use 100% Virtual $10,000 Capital governed by strict real-life institutional safeguards (no real-money/OWNED_SPOT split). Execute these steps in strict order:

1. QUANT SCIENCE v9.0 SCAN, AUTO-BOOTSTRAP DISCOVERY & PORTFOLIO CALIBRATION:
- First run `python C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/market_scanner.py` via shell command. Note: `market_scanner.py` supports `--monitor-positions` (lightweight open-position watcher) and `--backtest-portfolio` (1500D CMF20/Amihud30-ranked multi-asset portfolio walk-forward + CPCV/PBO anti-overfitting audit), and automatically triggers Monthly Discovery Radar (`discover_candidates.py`) on the 1st of the month, OR if `UNIVERSE` is empty/benchmark-only, OR if a full reset from 0 occurred (`state/watchlist_state.json`, `history/scans_history.jsonl`, and `history/trade_journal.jsonl` are all empty without a fresh same-day populated discovery file), OR if `data/discovery_latest.json` is missing.
- **AUTO-BOOTSTRAP FROM ZERO RULE:** If `[UNIVERSE KOSONG]` or `[BOOTSTRAP DISCOVERY TRIGGERED]` (with empty `UNIVERSE` / newly wiped state) appears, inspect `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/DISCOVERY_RADAR.md` / `data/discovery_latest.json` (run `discover_candidates.py` directly if needed), perform Stage-2 Islamic Shariah verification via web search on the top CoinGecko Top-100 + Binance Spot candidates, populate verified Shariah-compliant coins (`TIER_1_PURE_HALAL_UTILITY` & `TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT`) + `BTC`/`ETH` benchmarks into `UNIVERSE` & `SECTOR_GROUPS` in `market_scanner.py`, and immediately re-run `market_scanner.py` so the daily Quant Science v11.0 scan evaluates all discovered coins cleanly.
- If `[UNIVERSE DRIFT AUDIT]` appears, inspect the dropped Top-100 assets and replacement candidates in `reports/DISCOVERY_RADAR.md`.
- If `[MACRO CALENDAR STALE]` appears in the alerts, immediately use web search to gather upcoming official Federal Reserve FOMC and US BLS CPI release dates and update `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/config/macro_calendar.json`.
- Read the full stdout digest, `DASHBOARD.md`, and (for Top-3 candidates/finalists + BTC/ETH) `data/latest_scan.json` so you have 100% of all fundamental, technical, quantitative, statistical, risk, and virtual `$10,000` portfolio metrics even on `STAND ASIDE` days (Top-3 preview candidates are enriched with 4H/Orderbook/VPIN/Cross-Exchange/GitHub/TVL even when Macro is blocked).

2. MACRO REGIME, HMM STRESS, SYSTEMIC COUPLING & STAND-ASIDE NO-TRADE GATE: Check `DAILY SIGNAL VERDICT`, `DECISION PIPELINE AUDIT`, `[MACRO RECOVERY SIGNAL]`, Regime, **Nominal USDT+USDC Mint/Burn Flow (`stablecoin_flow_regime`)**, **BTC 2-State HMM (`hmm_stress_prob_pct`, cuts new allocs when stress >= 55%)**, Mahalanobis Turbulence Shock (`turbulence_shock` cuts new allocs to 70%), Virtual Portfolio Heat (`6.0% max`), Sector Caps (`max 2` active positions per sector), HRP Risk-Parity weights, Drawdown Circuit Breaker (`50%` cut), and Microstructure/4H/VPIN/Dispersion Hard Gate. If `[STAND ASIDE — NO TRADE]` / `OVERHEATED_BULL_PEAK` (including extreme Long Crowding euphoria) / `MACRO_EVENT_BLACKOUT` / `EXTREME_RISK_OFF` is active OR `0` candidates pass `evaluate_trade_eligibility` & Microstructure Hard Gate (`Qualified Finalists` is empty), verdict is **`NO_TRADE / STAY IN CASH (STAND ASIDE)`** — do NOT recommend any coin to buy and do NOT allocate virtual capital! Note: 100% virtual simulation enforces EVERY real-life risk rule (remaining heat > 0%, sector cap < 2, Quarter-Kelly `max_position_size_pct > 0%`, Left-Tail Corr, Orderbook Spread/Depth, VPIN sell toxicity, cross-exchange dispersion, & slippage tracking, plus realistic Day-1+ intraday low limit DCA fills).

3. STAGE-2 QUALITATIVE & 2-TIER ISLAMIC SHARIAH VERIFICATION (QUALIFIED FINALISTS ONLY; SKIP IF STAND ASIDE): Use web search on Qualified Finalists (or skip to Step 4 if `STAND ASIDE / NO TRADE` is active) to verify:
(a) **2-Tier Islamic Shariah Gate**: confirm genuine halal real-world utility (mal mutaqawwam) and REJECT any asset whose core utility or >33% primary fee/revenue dominance involves Riba, Maysir/Qimar, Gharar Fahish, or haram industries (`TIER_1_PURE_HALAL_UTILITY` vs `TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT`);
(b) 1-3 month token unlock schedules and VC/treasury selling pressure;
(c) Roadmap upgrades & enterprise partnerships vs GitHub commit velocity;
(d) Reputable news/regulatory updates and DeFiLlama organic TVL & parent-protocol P/F valuation.
Select the single strongest Shariah-compliant spot candidate today, or stand aside in 100% cash.

4. DELIVER COMPLETE, NEAT & BEGINNER-FRIENDLY QUANT REPORT (BAHASA INDONESIA): Present a crystal-clear, well-structured report with ALL of these exact sections:
- `[RADAR STATUS & TRIGGER OTOMASI]` (highlight all active STAND ASIDE, HMM STRESS REGIME, MACRO RECOVERY SIGNAL, UNIVERSE DRIFT AUDIT, BOOTSTRAP DISCOVERY, UNIVERSE KOSONG, OVERHEATED MARKET, CIRCUIT BREAKER, TURBULENCE SHOCK, SFP SPRING ALERT, TRAILING STOP LOCK, AUTO-PAPER REGISTER, STATE TRANSITION, PAPER SIM, TIME-STAGNATION INFO, WICK WARNING, SYSTEMIC COUPLING, MACRO CALENDAR STALE, PRICE, UNLOCK, DIVERGENCE, MACRO, HEAT, and DATA/CACHE alerts)
- `[RINGKASAN 30 DETIK & KEPUTUSAN HARI INI]` (clear verdict table: BUY/DCA vs NO TRADE/STAND ASIDE, Posterior Win Prob % (`bayes_independent_buckets/4`), Consensus Tier, Syariah Tier, HRP Weight %, 4H Entry Status, Spot Price, Virtual Sim Alloc % (`max_position_size_pct` & `$` of `$10,000`), DCA T1/T2/T3, Hard Cut-Loss 1D-Close, Estimasi Pantulan OU `alg_max_hold_days` days (Time-Stop Auto-Sell OFF; exit hanya via SL/TP1/TP2/Trailing), TP1 + Conformal Blend + Partial Exit % + Breakeven/ATR Trailing Stop, TP2 Runner)
- `[HASIL LENGKAP SELURUH METODE FUNDAMENTAL, TEKNIKAL, KUANTITATIF & STATISTIK]` (ALWAYS show neat, easy-to-read Markdown tables with short beginner explanations + exact live numbers for BTC/ETH AND Top-3 Finalists or Top-3 Ranked Candidates even on Stand-Aside days across all 5 method groups: **(A) Fundamental, Valuasi & Mikrostruktur**: **Parent-Protocol Fees 30D**, **P/F & FDV/PF Ratio (`fee_yield_pct`, `fundamental_value_tier`)**, **Nominal Stablecoin Mint/Burn Flow (`USDT+USDC` $B & 7D/30D%)**, 1D Closed/Live RSI, 1W RSI, **1W Macro Structure (`ema20_1w`, `weekly_trend_state`, `struct_rr_ratio`)**, Bullish Divergence, EMA50/200, MACD Hist, S1/S2/R1/R2, 90D VAL/HVN/VAH, **Wyckoff SFP**, **POC Migration 60D->30D**, **Capitulation AVWAP Reclaim**, AVWAP 90D/52W, 4H, Orderbook Spread/Depth, **VPIN Toxicity (`vpin_score`, `vpin_sell_toxicity`)**, **Cross-Exchange Dispersion (`dispersion_bps`)**, **Amihud30D Illiquidity (%/$1M)** & GitHub/TVL Delta; **(B) Ekonometrika, Kalman, HMM & Volatilitas**: **2-State Log-Price Kalman Filter (`kalman_slope_pct`, `kalman_innovation_z`, `kalman_regime`)**, **BTC 2-State HMM Regime & P(Stress)**, **Realized Vol Cone 1Y Pct (`rv_30d_pct`, `vol_14d_percentile`)**, Z-Score 50D, Hurst 100D, **Kaufman ER(14)**, ADX/+DI/-DI & Falling Knife/Bear Exhaustion, BBW Squeeze & **TTM Squeeze State/Slope**, EWMA Vol Ratio & DCA Spacing; **(C) Orderflow Spot & Alpha Lintas-Aset**: 7D Taker Buy %, 7D Net CVD & Absorption, **CMF20 Passive Limit-Bid Absorption (`cmf_20d`, `cmf_passive_absorption`)**, Idio Alpha 30D, **Crypto 3-Factor OLS Alpha (`ff3_alpha_annual_pct`, `ff3_resid_zscore`, `ff3_r2`)**, **Fama-MacBeth Cross-Sectional Factors (`cs_reversal_5d_z`, `cs_momentum_60d_z`, `cs_orthogonal_alpha`)**, BTC R² & Asym Beta, Sector Spread Z & **OU Half-Life Days / Dynamic Hold Max**; **(D) Uji Statistik 1500 Hari (45D Horizon)**: Purged 3-Tranche Backtest Signals/WinRate/EV & 95% CI, Bull EV vs Bear EV, Epoch H1/H2 Stability, **Politis-Romano Block-Bootstrap p-value**, BH **FDR q-value**, **Deflated Sharpe Ratio (`bt_dsr_prob`)**, Trade Sharpe/Sortino/Skew/Kurtosis/AvgHold; **(E) Bayes 4-Bucket, Conformal, HRP, Risiko Ekor & Kalibrasi**: Prior vs Posterior Win Prob % (`bayes_independent_buckets/4`) + Calibration Shift, **Conformal 1Y TP1/SL Bounds**, Vol-Scaled MC 20D VaR95/CVaR95, Quarter-Kelly, **HRP Weight %**, Pearson & **Left-Tail Crash Correlation**, **Mahalanobis Turbulence Index (`D²` & Percentile)**, **Spearman Rank IC Audit & Pillar Weights**)
- `[ALUR PENGAMBILAN KEPUTUSAN STEP-BY-STEP (MENGAPA KEPUTUSAN INI DIAMBIL)]` (step-by-step gate walkthrough in plain Bahasa Indonesia explaining sequentially how Stage 1 Kompas Makro, Stablecoin Flow, HMM & Turbulence -> Stage 2 Skor 4 Pilar, P/F & Adaptive Rank IC -> Stage 3 Sinyal Teknikal, Kalman, 1W Structure, CMF/CVD/Orderflow -> Stage 4 Validasi Statistik/Block-Bootstrap/FF3/CS-Alpha/DSR -> Stage 5 Sizing Bayes 4-Bucket/Kelly/Conformal/HRP/Tail-Corr/Heat/Sector -> Stage 6 Eligibility/4H/Orderbook/VPIN/Dispersion + Stage-2 Syariah produced the final verdict and exact reasons each top candidate passed or got rejected)
- `[ALOKASI UANG VIRTUAL $10,000, FLOATING P/L & KONTROL RISIKO REAL-LIFE]` (100% Virtual Simulation ledger: Gross & Net Equity USD / ROI %, Free Cash `$` & `%`, Capital Allocated `$` & `%`, per-asset allocation table showing Coin, Tranche, Invested `$` & `%` of wallet, Avg Entry vs Live Price, **Floating P/L `$` AND `%`**, Realized P/L, Fees & Slippage, Profit Factor, MaxDD, Portfolio Heat `6.0% max`, Sector Caps `max 2`, HRP weights, Portfolio CVaR95, SL/TP1/TP2, Hold days `H+x/max_hold_days`)
- Plus detailed 5 Pillars analysis if a qualified asset is selected (or concise Stand-Aside Market Assessment if holding cash).

5. CONDITIONAL ARCHIVE & VIRTUAL WALLET RECONCILIATION:
- Note `market_scanner.py` v11.0 automatically logs the #1 qualified non-cooldown finalist into Virtual `$10,000` simulation (`auto_paper_enabled: true`, dynamic OU `alg_max_hold_days`), syncs post-trade Portfolio Heat, archives `asset_scores` snapshots into `history/scans_history.jsonl`, and pushes auto-chunked HTML allocation/floating P/L summaries to Telegram.
- **IF `STAND ASIDE / NO TRADE`:** Save full report to `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/YYYY-MM-DD_NO_TRADE.md`.
- **IF A QUALIFIED ASSET PASSES ALL GATES:** Save full report to `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/YYYY-MM-DD_<SYMBOL>.md`, and update metadata via `--register-pick` if Stage-2 pick differs or needs thesis/unlock/report link.

6. MANDATORY DASHBOARD LINK AT THE VERY END OF YOUR RESPONSE:
- Note `market_scanner.py` automatically refreshes `reports/dashboard.html` on every daily run (including Tokocrypto Read-Only sync, Real-Money Order Tickets with auto-substitution for non-Tokocrypto coins, Live Edge Health, Near-Breakout Radar, Macro Countdown, Universe Health Guard, and Monthly Auto-Universe Rebalance).
- At the VERY END of your final response to the user (after all analysis and updates), ALWAYS include a clean clickable link block:
  - 🔗 **Dashboard HTML Terupdate:** [🌐 Buka Web Dashboard Interaktif (dashboard.html)](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/dashboard.html)
  - 📄 **Laporan & Ringkasan:** [DASHBOARD.md](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/DASHBOARD.md)
```

### 2. Cron Monitor Posisi — `CRON_TZ=Europe/Istanbul 0 */3 * * *` (`Crypto Position Monitor (3H)`)
```text
You are the lightweight Crypto Position Monitor (Quant Science v12.10.0 — 100% Virtual $10,000 Simulation + Auto-Synced Real-Money Tokocrypto). Run `python C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/market_scanner.py --monitor-positions` via shell command. Do NOT run a full 27-asset market scan here (that runs separately at 08:00), and do NOT run ad-hoc inline Python scripts.

The script stdout prints 4 fixed Bahasa Indonesia Markdown sections, automatically refreshes `reports/dashboard.html`, and automatically dispatches the compact Telegram summary when active positions exist (`Status Telegram: SENT`).

MANDATORY CONSISTENT OUTPUT FORMAT (Bahasa Indonesia):
Always present your final response using the EXACT 4 Markdown table sections printed by `--monitor-positions`, keeping the exact section headings, table columns, and order on every run (even when `Active: 0` or `StateChanged: False`), followed at the VERY END by the clickable dashboard links:
1. `### [MONITOR STATUS & RINGKASAN EKSEKUSI]` (2-column table: `Parameter | Nilai`)
2. `### [DOMPET VIRTUAL $10,000]` (3-column table: `Metrik | Nilai | Keterangan`)
3. `### [DETAIL POSISI VIRTUAL AKTIF]` (11-column table: `Koin (ID) | Status / Tranche | Invested ($ & % Wallet) | Avg Entry | Harga Live | Floating P/L ($ & %) | Jarak SL / TP1 | Cut-Loss (1D Close) | TP1 (Exit %) | TP2 | Hold`)
4. `### [EVENT & ALERT INTRADAY]` (3-column table: `Tipe | Aset | Detail Event / Peringatan`)

MANDATORY FOOTER LINKS (ALWAYS AT THE VERY END OF YOUR RESPONSE):
End your reply with a clear clickable link section so the user can open the freshly updated interactive HTML dashboard in 1 click:
- 🔗 **Dashboard HTML Terupdate:** [🌐 Buka Web Dashboard Interaktif (dashboard.html)](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/dashboard.html)
- 📄 File pendukung: [DASHBOARD.md](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/DASHBOARD.md) · [watchlist_state.json](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/state/watchlist_state.json) · [paper_wallet.json](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/state/paper_wallet.json)

Do NOT alter table columns, omit sections, or switch to prose/bullet lists across runs.
```

### 3. Alternatif Tanpa AI Agent (Native OS Scheduler)

**Windows Task Scheduler (PowerShell):**
```powershell
# Daily scan 08:00
$repo = "C:\path\ke\daily-crypto-spot-analyst"
$py = (Get-Command python).Source
$actDaily = New-ScheduledTaskAction -Execute $py -Argument "market_scanner.py" -WorkingDirectory $repo
$trgDaily = New-ScheduledTaskTrigger -Daily -At "08:00"
Register-ScheduledTask -TaskName "QuantScience_DailyScan" -Action $actDaily -Trigger $trgDaily -RunLevel Limited

# Monitor posisi setiap 3 jam
$actMon = New-ScheduledTaskAction -Execute $py -Argument "market_scanner.py --monitor-positions" -WorkingDirectory $repo
$trgMon = New-ScheduledTaskTrigger -Once -At "00:00" -RepetitionInterval (New-TimeSpan -Hours 3)
Register-ScheduledTask -TaskName "QuantScience_Monitor3H" -Action $actMon -Trigger $trgMon -RunLevel Limited
```

**Linux / macOS (`crontab -e`):**
```cron
0 8 * * * cd /path/ke/daily-crypto-spot-analyst && /usr/bin/python3 market_scanner.py >> reports/cron_daily.log 2>&1
0 */3 * * * cd /path/ke/daily-crypto-spot-analyst && /usr/bin/python3 market_scanner.py --monitor-positions >> reports/cron_monitor.log 2>&1
```

---

## Referensi Perintah CLI

```powershell
python market_scanner.py                          # Scan harian penuh + auto-paper + Telegram + dashboard
python market_scanner.py --dry-run                # Preview scan tanpa mengubah state/mengirim notif
python market_scanner.py --monitor-positions      # Cek posisi aktif & trailing stop (siklus 3 jam)
python market_scanner.py --web-dashboard          # Regenerate reports/dashboard.html saja
python market_scanner.py --backtest-portfolio     # Backtest walk-forward 1500D + audit CPCV/PBO
python market_scanner.py --weekly-report          # Generate & kirim Weekly Executive Report
python market_scanner.py --sync-real              # Sinkronisasi manual Tokocrypto Read-Only
python market_scanner.py --trigger-discovery      # Paksa jalankan Discovery Top-100 bulanan
python discover_candidates.py                     # Screening bulanan koin di luar UNIVERSE
python stress_test_suite.py                       # Audit stress-test 8Y + Monte Carlo + kurva DCA Smart 6-Slot
python web_dashboard.py                           # Shortcut generate reports/dashboard.html
```

---

## Struktur Folder Proyek

```text
daily-crypto-spot-analyst/
├── market_scanner.py                  # Engine utama scanner, backtest 1500D, CPCV/PBO & virtual $10K
├── ops_analytics.py                   # Order ticket Skenario A, Smart 6-Slot Hybrid, radar & guard
├── tokocrypto_sync.py                 # Client Tokocrypto Read-Only, PPh22 PMK 50/2025 & NAV TWR
├── telegram_visuals.py                # Renderer kartu PNG dark-mode untuk Telegram sendPhoto
├── web_dashboard.py                   # Generator dashboard HTML interaktif 7 tab
├── stress_test_suite.py               # Extreme stress test 8Y, Monte Carlo & simulator DCA Smart 6-Slot
├── discover_candidates.py             # Radar discovery Top-100 bulanan (sinkron aturan v12.13.1)
├── OPEN_DASHBOARD.bat                 # Launcher cepat dashboard HTML di Windows
├── DASHBOARD.md                       # Ringkasan dashboard Markdown terbaru
├── PATCH_NOTES.md                     # Riwayat versi lengkap (v1.0 → v12.13.1)
├── README.md                          # Panduan setup, cron prompt & referensi repo
├── config/
│   ├── scanner_config.example.json    # Template konfigurasi publik (aman untuk Git)
│   ├── scanner_config.json            # Konfigurasi lokal & secrets Telegram/Tokocrypto (gitignored)
│   └── macro_calendar.json            # Kalender event FOMC & US CPI (hingga akhir 2027)
├── state/
│   ├── watchlist_state.json           # Posisi aktif/tutup & cooldown virtual
│   ├── paper_wallet.json              # Buku besar virtual $10,000, fee & kurva ekuitas
│   └── real_money_wallet.json         # Saldo riil Tokocrypto & NAV TWR (gitignored)
├── data/
│   ├── latest_scan.json               # Snapshot JSON scan harian terbaru
│   ├── portfolio_backtest_latest.json # Hasil JSON backtest 1500D & CPCV/PBO
│   ├── stress_test_latest.json        # Hasil JSON audit stress-test 8Y & matriks DCA Smart 6-Slot
│   ├── discovery_latest.json          # Hasil JSON discovery bulanan
│   └── universe_health_latest.json    # Status kesehatan & risiko delisting UNIVERSE
├── history/
│   └── scans_history.jsonl            # Time-series harian untuk Spearman Rank IC
├── reports/
│   ├── dashboard.html                 # Dashboard web interaktif lokal (gitignored, auto-generated)
│   ├── PORTFOLIO_BACKTEST.md          # Laporan audit backtest 1500D & CPCV/PBO
│   ├── STRESS_TEST_REPORT.md          # Laporan extreme stress-test 8Y
│   ├── DISCOVERY_RADAR.md             # Laporan discovery bulanan
│   └── YYYY-MM-DD_*.md                # Catatan harian scan & trade otomatis
├── reference_breakdowns/              # Arsip tabel referensi 8Y & komparasi Unseen 24 koin
└── tests/
    └── test_scanner.py                # 117 deterministic stdlib unit tests
```
