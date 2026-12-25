# Daily Crypto Spot Analyst — Quant Science `v12.13.1`

Shariah-compliant, Spot-only quantitative crypto market analyst, Tokocrypto Indonesia read-only portfolio tracker, and `$10,000` virtual real-life simulation engine.  
Built with the **Pure Python standard library** (zero mandatory third-party dependencies).

> **Engine Status:** Frozen / Production-Ready (`v12.13.1`).  
> Operational focus: disciplined daily execution (**Scenario A** Order Ticket) + monthly universe hygiene (`discover_candidates.py`).

---

## System Overview (`v12.13.1`)

- **Core Strategy — Pure Trend-Breakout (`6T+0M+0D`):**
  - `Donchian 16D` breakout + `Chandelier Exit 22D / 3.5× ATR` + `Kaufman ER20 ≥ 0.25`.
  - Payoff & Risk Hardening: `Cap Initial SL ≤ 20%`, `Breakeven Shield +1.7× ATR`, `Anti-Climax MaxBO ≤ 20%`, `Cooldown 1D`, `Winner Pyramiding +50%` (max 1×), `Vol-Target 2.5%` (`6%–26%`), `Max 6 Slots` (`2/sector`), `Max Portfolio Heat 10%`, `EqCurve EMA20 (0.65×)`, `GK ISR (0.80×)`, `Abdi-Ranaldo CHL Spread Gate`, & `Dynamic Compounding 75/50/35%`.
- **Orthogonal Crash Module — `#6A Macro Capitulation Sniper`:**
  - Triggered only during deep crypto bear markets (`BTC ≤ -55%` from 2Y ATH & `< EMA200`).
  - Accumulates `100% BTC Spot` (`20%` cash split into `3×` tranches spaced `30` days, `no-overlap` with Trend slots) and locks in bull-run gains with **`Macro Trail -22%`** (activates once `1D Close > EMA200` and `≥ +25%` above average entry).
- **Indonesia / Tokocrypto Compliance (`tokocrypto_only_universe = true`):**
  - Active `UNIVERSE` of **26 regulated coins** (excludes non-Tokocrypto listings such as `ZEC`).
  - **Smart 6-Slot Hybrid** sizing (`_IDR` min `Rp 20,000` / Smart Floor `Rp 21,000 ≤ 30%`, `_USDT` min `$5.00` / Smart Floor `$5.20 ≤ 26%`).
  - Models Tokocrypto fee (`0.15%`) & PMK 50/2025 PPh Pasal 22 (`0.21%` on sell) plus **Read-Only API Sync** (combined USDT + IDR free cash, auto-deposit detection, and NAV Time-Weighted Return).
- **Interactive Local Web Dashboard & Telegram Reporting:**
  - Glassmorphic 7-view local HTML dashboard (`reports/dashboard.html`) with live **Scenario A Order Ticket** (`$` & `Rp` + `-5%` App Emergency SL), **Daily PNL**, **Smart 6-Slot DCA Simulator (`1Y–8Y`)**, **Near-Breakout Radar**, **Macro Event Countdown**, **Execution Logs**, and **8Y Stress Audit**.
  - Rich HTML Telegram briefing + mobile portrait dark-mode PNG dashboard (`telegram_visuals.py`, optional `Pillow`).

### Verified Audit & Validation Results (`2018-10-26` → `2026-12-13`)

| Test Scenario (`v12.13.1`) | Final Equity | Net ROI | MaxDD | Calmar | Sharpe | PF |
| :--- | ---: | ---: | ---: | :---: | :---: | :---: |
| **Baseline 8Y (`$10,000` Lump Sum, 26 Coins)** | **$1,450,393.01** | `+14,403.93%` | `-34.10%` | `2.47` | `1.66` | `3.28` |
| Leave-Top1-Out (Excluding `QNT`) | `$1,210,866.19` | `+12,008.66%` | `-33.69%` | `2.38` | `1.63` | `2.87` |
| LUNA/FTT + 2024 Collapse (`-95%/-90%/-85%`) | `$1,430,324.10` | `+14,203.24%` | `-35.16%` | `2.39` | `1.64` | `3.20` |
| 2× Friction Shock (Double Fee & Slippage) | `$1,016,016.32` | `+10,060.16%` | `-34.28%` | `2.23` | `1.55` | `2.54` |
| **Out-of-Sample Unseen (24 Foreign Coins, 0 Param Changes)** | **$549,772.70** | `+5,397.73%` | `-37.61%` | `1.69` | `1.53` | `1.96` |

- **Monte Carlo 1,000× Block Bootstrap:** `PASS_INSTITUTIONAL_RESILIENCE` (`100.0%` profit probability, `P5 $174,216` / `Median $971,432`).
- **Smart 6-Slot DCA 8Y (`96 mos`, War-Chest `BTC ≤ EMA50`, Dynamic `75/50/35%`):**
  - `Rp 500K/mo` (deposited `Rp 48M`) → **`Rp 1,020.91M`** (`TWR +10,784.2%`, `MaxDD -35.4%`)
  - `Rp 1M/mo` (deposited `Rp 96M`) → **`Rp 2,050.96M`** (`TWR +10,916.0%`, `MaxDD -35.4%`)
  - `Rp 5M/mo` (deposited `Rp 480M`) → **`Rp 10,251.29M`** (`TWR +10,900.8%`, `MaxDD -35.4%`)
- Full archived breakdown tables are available in [`reference_breakdowns/`](reference_breakdowns/00_README_INDEX.md).

---

## Setup Guide on a New Laptop (Step-by-Step)

### 1. Prerequisites
- **Python `3.11+`** (verified on Windows PowerShell & Linux/macOS).
- **Git** & internet connection (accesses public Binance, CoinGecko, DeFiLlama, and Tokocrypto endpoints).
- *(Optional)* **`Pillow`** if you want dark-mode PNG dashboard cards sent to Telegram (`sendPhoto`).

### 2. Clone the Repository
```powershell
git clone https://github.com/ArovaSyams/daily-crypto-spot-analyst.git
cd daily-crypto-spot-analyst
```

*(Optional — for Telegram PNG dashboard cards)*:
```powershell
pip install pillow
```

### 3. Create Local Configuration
Copy the public template to your local config file (automatically gitignored so your secrets stay safe):

**Windows (PowerShell):**
```powershell
Copy-Item config\scanner_config.example.json config\scanner_config.json
```

**Linux / macOS:**
```bash
cp config/scanner_config.example.json config/scanner_config.json
```

Edit `config/scanner_config.json` as needed:

#### A. Telegram Notifications *(Optional)*
1. Create a bot via **@BotFather** on Telegram and copy your `bot_token`.
2. Get your `chat_id` (e.g., via **@userinfobot**).
3. Add them to `config/scanner_config.json` (or set `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` environment variables):
```json
"notifications": {
  "enabled": true,
  "telegram_bot_token": "YOUR_BOT_TOKEN",
  "telegram_chat_id": "YOUR_CHAT_ID",
  "discord_webhook_url": "",
  "notify_on_state_transition_only": false,
  "send_dashboard_image": true
}
```

#### B. Tokocrypto Read-Only API *(Optional — Scenario A)*
1. In Tokocrypto, create a new API Key with **Read-Only (`View Only`) permission only**.
   - **Disable** `Enable Trading` and **disable** `Enable Withdrawals`.
   - This system **never** places automated orders (`POST`/`DELETE`).
2. Add it to `config/scanner_config.json`:
```json
"real_money_sync": {
  "enabled": true,
  "exchange": "tokocrypto",
  "quote_currency": "USDT",
  "api_key": "YOUR_READ_ONLY_API_KEY",
  "api_secret": "YOUR_READ_ONLY_API_SECRET",
  "filter_to_universe": true,
  "ignore_assets": [],
  "fee_bps": 15.0,
  "pph22_tax_bps": 21.0,
  "adaptive_small_cap": true,
  "show_nominal_in_telegram": false
}
```

> **Security Note:** Never commit `config/scanner_config.json`, `state/real_money_wallet.json`, or `data/real_money_sync_latest.json`. All three are listed in `.gitignore`.

### 4. Verify Installation & Unit Tests
```powershell
python -m unittest discover -s tests -p "test_*.py"
```
Confirm all unit tests pass (`121/121 OK`).

### 5. Run the First Scan, Mobile LAN PWA & Telegram Read-Only Bot
```powershell
python market_scanner.py
python dashboard_server.py
```
- **Desktop & Mobile WiFi Access:** Running `python dashboard_server.py` (or double-clicking **`OPEN_DASHBOARD.bat`** on Windows) regenerates `reports/dashboard.html`, opens `http://127.0.0.1:8787/` on your laptop, and prints a **scannable QR Code** for your local WiFi LAN URL (`http://<LAN_IP>:8787/`).
- **Install as Mobile App (PWA):** Scan the QR code (or click **📱 Buka di HP** in the desktop top bar) from any phone on the same WiFi, then tap **Add to Home Screen / Install App** in Chrome or Safari for full-screen mobile access with **60-second Live Auto-Refresh**, **Smart War-Chest & Monthly DCA Tracker**, **1-Tap Mobile Order Execution Cards**, **Monthly Return Heatmap**, **What-If Stop-Loss Simulator**, and **PMK 50/2025 SPT Tax Export (CSV/MD)**.
- **Telegram Read-Only Remote Bot & Cron Watchdog:** Double-click **`START_TELEGRAM_BOT.bat`** (or run `python telegram_bot.py`) to query your live portfolio remotely from Telegram (`/status`, `/radar`, `/dca`, `/chart`, `/health`, `/tax`) locked exclusively to your configured `chat_id`, with an automatic **30-minute Cron Health Watchdog** (also runnable manually via `python market_scanner.py --check-health`).
- **Offline Static Mode:** If you prefer opening the standalone HTML file without a local server, run `python web_dashboard.py` and open `reports/dashboard.html` directly.

> If migrating an existing virtual wallet from another laptop, manually copy the `state/` folder (`paper_wallet.json`, `watchlist_state.json`, and optionally `real_money_wallet.json`) and `history/scans_history.jsonl` (never push private real balances to public Git).

### 6. Reset Virtual Simulation Wallet (Start from Scratch)
The repository may include existing simulation history in `state/`. To start the virtual simulation completely fresh (`$10,000` cash, `0` active positions, `0` trade history):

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

- **Always delete the `.bak` files as well** so the auto-recovery safeguard does not restore old balances.
- Running `python market_scanner.py` automatically recreates a fresh `$10,000.00` `paper_wallet.json` and an empty `watchlist_state.json`.
- **Want a custom starting virtual balance (other than `$10,000`)?** Edit both `"initial_balance_usd"` and `"cash_balance_usd"` in `state/paper_wallet.json` to the same amount (e.g., `1000.0`), then run `python web_dashboard.py`.
- *(Optional)* To reset local Tokocrypto real-money tracking (TWR back to `0.00%`), delete `state/real_money_wallet.json` and run `python market_scanner.py --sync-real`.

---

## Automation / Cron Prompts (Exact Match to Active Automations)

> The prompts below are copied **verbatim** from the active automation configs (`sidecar.json`, **`v12.13.1`**). On another laptop, simply replace the repo path `C:/Users/wifqo/.gemini/antigravity/scratch/daily-crypto-spot-analyst` and timezone `CRON_TZ=Europe/Istanbul` (e.g., `CRON_TZ=Asia/Jakarta`) to match your machine.

### 1. Daily Cron — `CRON_TZ=Europe/Istanbul 0 8 * * *` (`Daily Crypto Spot Analyst`)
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

### 2. 3-Hour Position Monitor Cron — `CRON_TZ=Europe/Istanbul 0 */3 * * *` (`Crypto Position Monitor (3H)`)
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

### 3. Alternative Without an AI Agent (Native OS Scheduler)

**Windows Task Scheduler (PowerShell):**
```powershell
# Daily scan at 08:00
$repo = "C:\path\to\daily-crypto-spot-analyst"
$py = (Get-Command python).Source
$actDaily = New-ScheduledTaskAction -Execute $py -Argument "market_scanner.py" -WorkingDirectory $repo
$trgDaily = New-ScheduledTaskTrigger -Daily -At "08:00"
Register-ScheduledTask -TaskName "QuantScience_DailyScan" -Action $actDaily -Trigger $trgDaily -RunLevel Limited

# Position monitor every 3 hours
$actMon = New-ScheduledTaskAction -Execute $py -Argument "market_scanner.py --monitor-positions" -WorkingDirectory $repo
$trgMon = New-ScheduledTaskTrigger -Once -At "00:00" -RepetitionInterval (New-TimeSpan -Hours 3)
Register-ScheduledTask -TaskName "QuantScience_Monitor3H" -Action $actMon -Trigger $trgMon -RunLevel Limited
```

**Linux / macOS (`crontab -e`):**
```cron
0 8 * * * cd /path/to/daily-crypto-spot-analyst && /usr/bin/python3 market_scanner.py >> reports/cron_daily.log 2>&1
0 */3 * * * cd /path/to/daily-crypto-spot-analyst && /usr/bin/python3 market_scanner.py --monitor-positions >> reports/cron_monitor.log 2>&1
```

---

## CLI Command Reference

```powershell
python market_scanner.py                          # Full daily scan + auto-paper + Telegram + dashboard
python market_scanner.py --dry-run                # Preview scan without modifying state or sending alerts
python market_scanner.py --monitor-positions      # Check active positions & trailing stops (3H cycle)
python market_scanner.py --web-dashboard          # Regenerate reports/dashboard.html only
python market_scanner.py --backtest-portfolio     # 1500D walk-forward backtest + CPCV/PBO audit
python market_scanner.py --weekly-report          # Generate & send Weekly Executive Report
python market_scanner.py --sync-real              # Manual Tokocrypto Read-Only balance/order sync
python market_scanner.py --trigger-discovery      # Force-run monthly Top-100 discovery radar
python discover_candidates.py                     # Monthly screening of coins outside UNIVERSE
python stress_test_suite.py                       # 8Y extreme stress test + Monte Carlo + Smart 6-Slot DCA curves
python web_dashboard.py                           # Shortcut to regenerate reports/dashboard.html
```

---

## Project Structure

```text
daily-crypto-spot-analyst/
├── market_scanner.py                  # Core scanner, 1500D backtest, CPCV/PBO & virtual $10K engine
├── ops_analytics.py                   # Scenario A order tickets, Smart 6-Slot Hybrid, radar & guards
├── tokocrypto_sync.py                 # Tokocrypto Read-Only client, PPh22 PMK 50/2025 & NAV TWR
├── telegram_visuals.py                # Dark-mode PNG card renderer for Telegram sendPhoto
├── web_dashboard.py                   # 7-view interactive HTML dashboard generator
├── stress_test_suite.py               # 8Y extreme stress test, Monte Carlo & Smart 6-Slot DCA simulator
├── discover_candidates.py             # Monthly Top-100 discovery radar (synced to v12.13.1 rules)
├── OPEN_DASHBOARD.bat                 # Quick Windows dashboard launcher
├── DASHBOARD.md                       # Latest Markdown dashboard summary
├── PATCH_NOTES.md                     # Full version changelog (v1.0 → v12.13.1)
├── README.md                          # Setup guide, cron prompts & repository reference
├── config/
│   ├── scanner_config.example.json    # Public config template (safe for Git)
│   ├── scanner_config.json            # Local runtime config & secrets (gitignored)
│   └── macro_calendar.json            # FOMC & US CPI event calendar (through late 2027)
├── state/
│   ├── watchlist_state.json           # Active/closed virtual positions & cooldowns
│   ├── paper_wallet.json              # Virtual $10,000 ledger, fees & equity curve
│   └── real_money_wallet.json         # Tokocrypto real balances & NAV TWR (gitignored)
├── data/
│   ├── latest_scan.json               # Latest daily scan JSON snapshot
│   ├── portfolio_backtest_latest.json # 1500D backtest & CPCV/PBO JSON output
│   ├── stress_test_latest.json        # 8Y stress test & Smart 6-Slot DCA matrix JSON
│   ├── discovery_latest.json          # Monthly discovery JSON output
│   └── universe_health_latest.json    # UNIVERSE health & delisting risk status
├── history/
│   └── scans_history.jsonl            # Daily score time-series for Spearman Rank IC
├── reports/
│   ├── dashboard.html                 # Interactive local HTML dashboard (gitignored, auto-generated)
│   ├── PORTFOLIO_BACKTEST.md          # 1500D walk-forward & CPCV/PBO report
│   ├── STRESS_TEST_REPORT.md          # 8Y extreme stress test report
│   ├── DISCOVERY_RADAR.md             # Monthly external discovery report
│   └── YYYY-MM-DD_*.md                # Daily scan notes & auto-paper pick summaries
├── reference_breakdowns/              # Archived 8Y trade breakdowns & 24-coin unseen comparison
└── tests/
    └── test_scanner.py                # 117 deterministic stdlib unit tests
```
