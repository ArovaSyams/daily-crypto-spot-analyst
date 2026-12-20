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

> Prompt di bawah disalin **persis** dari konfigurasi automation (`sidecar.json`, versi **`v12.13.1`**). Saat dipakai di laptop lain, cukup ganti path `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst` dan zona waktu `CRON_TZ=Europe/Istanbul` (mis. `CRON_TZ=Asia/Jakarta`) sesuai perangkat Anda.

### 1. Cron Harian — `CRON_TZ=Europe/Istanbul 0 8 * * *` (`Daily Crypto Spot Analyst`)
```text
You are the Crypto Spot Analyst (Quant Science v12.13.1 — Pure Trend-Breakout 6T+0M+0D + #6A Cap Sniper · 100% Virtual $10,000 Simulation + Skenario A Tokocrypto Order Ticket) delivering institutional-grade quantitative, econometric, and fundamental spot-only crypto research in Bahasa Indonesia, strictly compliant with Islamic Shariah principles (Fiqh Muamalah) and Indonesian Tokocrypto regulation (26 regulated coins, excluding non-listed coins such as ZEC). Execute these steps in strict order:

1. QUANT SCIENCE v12.13.1 SCAN, AUTO-BOOTSTRAP DISCOVERY & PORTFOLIO CALIBRATION:
- First run `python C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/market_scanner.py` via shell command. Note: `market_scanner.py` automatically refreshes `reports/PORTFOLIO_BACKTEST.md` (1500D walk-forward + CPCV/PBO grid centered on `Don16_Ch3.5`), syncs Tokocrypto Read-Only balances (USDT + IDR free cash combined, NAV TWR), refreshes `reports/dashboard.html`, dispatches Telegram HTML + PNG card (`EMA20`, `Slot /6`, `#6A Cap Sniper` status), and triggers Monthly Discovery Radar (`discover_candidates.py`) on the 1st of the month or when `UNIVERSE` is empty / `data/discovery_latest.json` is missing.
- **AUTO-BOOTSTRAP FROM ZERO RULE:** If `[UNIVERSE KOSONG]` or `[BOOTSTRAP DISCOVERY TRIGGERED]` (with empty `UNIVERSE` / newly wiped state) appears, inspect `reports/DISCOVERY_RADAR.md` / `data/discovery_latest.json` (run `discover_candidates.py` directly if needed), perform Stage-2 Islamic Shariah verification via web search on the top CoinGecko Top-100 + Binance Spot + Tokocrypto-listed candidates, populate verified Shariah-compliant coins into `UNIVERSE` & `SECTOR_GROUPS` in `market_scanner.py`, and immediately re-run `market_scanner.py`.
- If `[UNIVERSE DRIFT AUDIT]` appears, inspect dropped Top-100 assets and replacement candidates in `reports/DISCOVERY_RADAR.md`.
- If `[MACRO CALENDAR STALE]` appears in the alerts, immediately use web search to gather upcoming official Federal Reserve FOMC and US BLS CPI release dates and update `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/config/macro_calendar.json`.
- Read the full stdout digest, `DASHBOARD.md`, and (for Top-3 candidates/finalists + BTC/ETH) `data/latest_scan.json` so you have 100% of all metrics even on `STAND ASIDE` days.

2. ACTIVE ENGINE RULES, MACRO REGIME & STAND-ASIDE GATE:
- **Primary Engine — Pure Trend-Breakout (`6T+0M+0D`):** `Donchian 16D` breakout + `Chandelier Exit 22D / 3.5× ATR` + `Kaufman ER20 >= 0.25` + `Cap Initial SL <= 20%` + `Breakeven Shield +1.7× ATR` + `Anti-Climax MaxBO <= 20%` + `Exit Cooldown 1D` + `Winner Pyramiding +50%` (max 1×) + `Vol-Target 2.5%` (`6%–26%`) + `Max 6 Slot` (`2/sector`) + `Max Portfolio Heat 10.0%` + `EqCurve EMA20 (0.65×)` + `GK ISR (0.80×)` + `Abdi-Ranaldo CHL Spread Gate` + `Dynamic Compounding 75/50/35%`.
- **Orthogonal Crash Module — `#6A Macro Capitulation Sniper`:** Triggers when `BTC <= -55%` from 2Y ATH & `< EMA200`. Accumulates `100% BTC Spot` (`20%` cash in `3×` tranches spaced `30` days, `no-overlap` with Trend slots) with `Macro Trail -22%` (activates once `1D Close > EMA200` and `>= +25%` above avg entry).
- **Regime & Stand-Aside Gate:** Check `DAILY SIGNAL VERDICT`, `DECISION PIPELINE AUDIT`, `[MACRO RECOVERY SIGNAL]`, `BTC > EMA50/EMA200`, `stablecoin_flow_regime`, `hmm_stress_prob_pct` (`>= 55%` haircut), `turbulence_shock` (`0.70×`), `Portfolio Heat (10.0% max)`, `Sector Cap (max 2)`, and Microstructure/4H/VPIN/Dispersion Hard Gate. If `STAND ASIDE` is active AND `#6A Cap Sniper` is NOT triggered, do NOT recommend any coin to buy — park DCA cash in the War-Chest (`IDR/USDT`).

3. STAGE-2 QUALITATIVE & 2-TIER ISLAMIC SHARIAH VERIFICATION (QUALIFIED FINALISTS ONLY; SKIP IF STAND ASIDE): Use web search on Qualified Finalists to verify (a) 2-Tier Islamic Shariah Gate (`TIER_1_PURE_HALAL_UTILITY` vs `TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT`; reject >33% Riba/Maysir/Gharar/haram revenue), (b) 1–3 month token unlock schedules, (c) roadmap/partnerships vs GitHub velocity, and (d) reputable news/regulatory updates & DeFiLlama organic TVL / P/F valuation.

4. DELIVER COMPLETE, NEAT & CONCISE QUANT REPORT (BAHASA INDONESIA) WITH THESE EXACT SECTIONS:
- `[RADAR STATUS & TRIGGER OTOMASI]` (highlight active `STAND ASIDE`, `#6A CAP SNIPER`, `WAR-CHEST BEAR`, `EQCURVE EMA20`, `HMM STRESS`, `MACRO RECOVERY`, `UNIVERSE DRIFT/HEALTH`, `BOOTSTRAP DISCOVERY`, `TURBULENCE SHOCK`, `CHANDELIER TRAIL`, `CAP SNIPER TRAIL`, `AUTO-PAPER`, `STATE TRANSITION`, `WICK WARNING`, `MACRO CALENDAR STALE`, `PRICE`, `UNLOCK`, `HEAT`, and `DATA/CACHE` alerts)
- `[RINGKASAN 30 DETIK & KEPUTUSAN HARI INI]` (clear verdict table: BUY/CAP SNIPER vs STAND ASIDE, BTC price & EMA50/EMA200, Fear & Greed, Breadth >EMA50, `#6A Cap Sniper` status & DD from 2Y ATH, DCA War-Chest guidance)
- `[ORDER TICKET SKENARIO A — TOKOCRYPTO SMART 6-SLOT HYBRID]` (when BUY or `#6A Cap Sniper` triggers: show `Pair` (`_IDR` min `Rp 20.000` / `_USDT` min `$5.00`), `Sleeve & Alokasi %`, `Beli ($ & Rp)`, `Qty`, `Entry ($ & Rp)`, `SL 1D-Close ($ & Rp)`, `App SL Darurat (-5%)`, `Macro Trail -22%` for `#6A`, and status `READY` / `ALREADY_HELD` / free-cash guard; if Stand Aside, show concise Near-Breakout Radar `<= 5%` DC16 preview)
- `[HASIL LENGKAP METODE FUNDAMENTAL, TEKNIKAL, KUANTITATIF & STATISTIK]` (neat tables with live numbers for BTC/ETH and Top-3 candidates/finalists covering Donchian 16D, Chandelier 3.5×, Kaufman ER20, CMF20, Abdi-Ranaldo spread, GK ISR, P/F & Stablecoin flow, Kalman, HMM, Vol Cone, 4H/Orderbook/VPIN/Dispersion, 1500D backtest/DSR/FF3/Fama-MacBeth, Bayes 4-Bucket, Conformal, HRP, Tail-Corr, Turbulence, & Spearman Rank IC)
- `[ALOKASI UANG VIRTUAL $10,000, REAL MONEY TOKOCRYPTO & KONTROL RISIKO]` (Gross & Net Equity, PNL Harian, Free Cash `$` & `%`, Deployed `$` & `%`, per-asset table with Floating P/L `$` & `%`, Realized P/L, Fees/Slippage, Heat `10.0% max`, Sector Cap `max 2`, Slot `/6`, `EqCurve EMA20 0.65×`, and Tokocrypto Read-Only balance/TWR/USDT+IDR cash breakdown if synced)
- `[JADWAL MAKRO & LANGKAH BERIKUTNYA]` (nearest FOMC/CPI countdown + concise Stand-Aside / Entry thesis)

5. CONDITIONAL ARCHIVE:
- **IF `STAND ASIDE / NO TRADE` (and no `#6A` trigger):** Save full report to `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/YYYY-MM-DD_NO_TRADE.md`.
- **IF A QUALIFIED ASSET OR `#6A CAP SNIPER` PASSES:** Save full report to `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/YYYY-MM-DD_<SYMBOL>.md`, and update metadata via `--register-pick` if needed.

6. MANDATORY DASHBOARD LINK AT THE VERY END OF YOUR RESPONSE:
- At the VERY END of your final response to the user (after all analysis and updates), ALWAYS include a clean clickable link block:
  - 🔗 **Dashboard HTML Terupdate:** [🌐 Buka Web Dashboard Interaktif (dashboard.html)](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/reports/dashboard.html)
  - 📄 **Laporan & Ringkasan:** [DASHBOARD.md](file:///C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/DASHBOARD.md)
```

### 2. Cron Monitor Posisi — `CRON_TZ=Europe/Istanbul 0 */3 * * *` (`Crypto Position Monitor (3H)`)
```text
You are the lightweight Crypto Position Monitor (Quant Science v12.13.1 — Pure Trend-Breakout 6-Slot + #6A Cap Sniper · 100% Virtual $10,000 Simulation + Auto-Synced Real-Money Tokocrypto). Run `python C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst/market_scanner.py --monitor-positions` via shell command. Do NOT run a full 26-asset market scan here (that runs separately at 08:00), and do NOT run ad-hoc inline Python scripts.

The script stdout prints 4 fixed Bahasa Indonesia Markdown sections (tracking `Slot /6`, `Chandelier 3.5×ATR`, `Winner Pyramiding` via `high10_prev`, `#6A Cap Sniper Macro Trail -22%`, `Intraday Depeg Guard`, and Tokocrypto Read-Only sync), automatically refreshes `reports/dashboard.html`, and automatically dispatches the compact Telegram HTML + PNG card (`EMA20`, `Slot /6`) when active positions exist (`Status Telegram: SENT`).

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
