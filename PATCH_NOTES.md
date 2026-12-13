# 📋 Patch Notes — Daily Crypto Spot Analyst (Quant Science)

Ringkasan kronologis seluruh pembaruan **major** dan **minor** sistem *Shariah-compliant Spot Market Scanner & Virtual `$10,000` Real-Life Simulation* (`v1.0` → `v12.13.1`).

---

## `v12.13.1` (Minor — `2026-12-13`)
*Fokus: Smart 6-Slot Hybrid (`_IDR min Rp 20rb` + `_USDT min \$5 ≤ 26%`), Order Ticket Skenario A 2-Mata Uang (`\$` & `Rp` + SL Darurat App), & Simulasi DCA Harian Riil di Web Dashboard.*
- **Smart 6-Slot Hybrid Menggantikan Tahap 1/2 Over-Concentration (`ops_analytics.py`, `tokocrypto_sync.py`, `web_dashboard.py`):**
  - Menghapus paksaan konsentrasi `35%–50%` (Tahap 1) dan `20%–25%` (Tahap 2) yang terbukti menurunkan Win Rate 2Y rolling (`88% → 80%`) dan memperburuk Worst MaxDD (`-57.6%`).
  - Mempertahankan rumus **Vol-Target `2.5% ÷ Jarak SL` (`6%–26%`, maks 6 slot)** sejak modal kecil via deteksi otomatis 12 pair `_IDR` Tokocrypto (`min Rp 20.000`, Smart Floor `Rp 21.000 ≤ 30%`) dan `_USDT` (`min \$5.00`, Smart Floor `\$5.20 ≤ 26%`).
- **Order Ticket Skenario A Ringkas & Siap Eksekusi (`ops_analytics.py`, `market_scanner.py`, `web_dashboard.py`):** Menampilkan pair rekomendasi (`IDR ✅` / `USDT`), Entry & SL `1D-Close` dalam **`$` sekaligus `Rp`**, plus **SL Darurat App (`-5%` di bawah SL 1D)** agar aman dari *wick* intraday, serta menyelaraskan metadata `daily_schedule_time_local` ke `"08:00"`.
- **Simulasi DCA Harian Riil di Web (`stress_test_suite.py`, `web_dashboard.py`):** Menyimpan kurva simulasi harian riil Smart 6-Slot Hybrid (`dca_daily_smart6`) untuk 3 tier setoran (`500rb`, `1jt`, `≥ 2jt/bln`) × 3 mode compounding × 2 strategi setor (`War-Chest` & `Reguler`) × `1–8` tahun.

---

## `v12.13.0` (Major — `2026-12-13`)
*Fokus: Bounty Hunter Round 2 `R6` (`Donchian 16D` 24/7 Crypto Plateau + `#6A Cap Sniper 100% BTC Spot` Membebaskan ETH untuk Trend Breakout) dengan Paritas Penuh Scan Harian, Monitor 3 Jam, & Simulasi DCA.*
- **2 Kalibrasi *Plateau* Anti-Overfit `R6` (`market_scanner.py`, `stress_test_suite.py`, `web_dashboard.py`):**
  1. **`trend_donchian_days = 16`:** Menyesuaikan jendela Donchian dari `20D` (warisan bursa saham 5-hari) ke **`16D`** (tengah *plateau* mulus `15D–19D` untuk pasar kripto 24/7) di live scan harian, monitor 3 jam-an, backtest 1500D, dan stress audit 8Y.
  2. **`cap_sniper_targets = ["BTC"]` (`100% BTC Spot`):** Mengalihkan `#6A Macro Capitulation Sniper` ke **100% BTC Spot** (20% kas dalam 3× cicilan per 30 hari saat BTC ≤ `-55%` ATH 2Y & `< EMA200`) sehingga `ETH` bebas dieksekusi oleh `TREND_BREAKOUT` saat *Altseason*.
- **Hasil Audit Resmi Terverifikasi 26-Koin (`PASS_INSTITUTIONAL_RESILIENCE`):** **Baseline 8Y `\$1,450,393.01`** (`MaxDD -34.10%`, `Calmar 2.47`, `Sharpe 1.66`), **Leave-Top1-Out `\$1,210,866.19` (`MaxDD -33.69%`, `Calmar 2.38`)**, **LUNA/FTT -95% `\$1,430,324.10` (`MaxDD -35.16%`, `Calmar 2.39`)**, **2× Friction Shock menembus `\$1,016,016.32` (`Calmar 2.23`)**, **Monte Carlo 1.000× `100.0%` profit** (`P5 \$174,216` / `Median \$971,432`), dan **1500D Walk-Forward (`2022–2026`) `\$60,201.68`** (`+502.02%`, CAGR `+57.13%`, `Calmar 1.52`, `Sharpe 1.36`, `PSR 99.8%`, `PF 2.88`, `2025: -7.96%`).

---

## `v12.12.0` (Major — `2026-12-13`)
*Fokus: Bounty Hunter Structural Hardening `B5` (`Cap Sniper No-Overlap`, `Cooldown 1d`, `Anti-Climax MaxBO ≤ 20%`) dengan 100% Paritas Live, Virtual `\$10K`, Real-Money Tokocrypto, & Simulator DCA.*
- **3 Perbaikan Struktural Anti-Overfit `B5` (`market_scanner.py`, `web_dashboard.py`):**
  1. **`cap_sniper_no_overlap = true`:** Mencegah *double-booking* slot BTC/ETH oleh Trend Breakout saat `#6A Macro Capitulation Sniper` sudah memegang/memicu BTC & ETH, sehingga slot penuh dialokasikan ke *altcoin leaders*.
  2. **`trend_exit_cooldown_days = 1`:** Memangkas cooldown pasca-exit dari `3d → 1d` (terverifikasi *plateau* `0–2d`) agar mesin dapat masuk kembali setelah *fake shakeout* yang langsung mencetak High 20D baru.
  3. **`trend_max_breakout_pct = 20.0`:** *Anti-Climax Guard* (terverifikasi *plateau* `18–22%`) yang menolak sinyal breakout yang sudah terbang `> 20%` di atas High 20D dalam satu hari — disinkronkan identik di backtest, live scanner (`evaluate_trend_breakout_eligibility`), virtual `\$10k`, dan order ticket Tokocrypto.
- **Hasil Audit Resmi Terverifikasi 26-Koin (`PASS_INSTITUTIONAL_RESILIENCE`):** **Baseline 8Y menembus `\$1,274,217.10`** (`MaxDD -34.28%`, `Calmar 2.38`, `Sharpe 1.62`), **Leave-Top1-Out `\$936,705.75` (`Calmar 2.10`)**, **LUNA/FTT -95% `\$1,202,220.82` (`MaxDD -35.80%`, `Calmar 2.24`)**, **2× Friction Shock `\$795,518.26` (`MaxDD -34.08%`, `Calmar 2.09`)**, **Monte Carlo 1.000× `100.0%` profit** (`P5 \$153,855` / `Median \$854,996`), dan **1500D Walk-Forward (`2022–2026`) `\$58,450.34`** (`+484.50%`, CAGR `+55.96%`, `Calmar 1.49`, `Sharpe 1.34`, `PSR 99.8%`, `PF 2.80`).

---

## `v12.11.0` (Major — `2026-12-13`)
*Fokus: 100% Universe Regulasi Indonesia/Tokocrypto (26 Koin tanpa ZEC), `#6A Macro Capitulation Sniper` (BTC+ETH Spot saat Crash ≤ `-55%` ATH 2Y), & Simulator DCA Akurat Berbasis Return Asli + `Smart DCA War-Chest`.*
- **100% Regulasi Indonesia / Tokocrypto-Only Universe (`tokocrypto_only_universe = true`, 26 Koin):** Menghapus koin non-listing Tokocrypto (`ZEC`) dari `UNIVERSE`, backtest harian/8Y, stress test (`Leave-Top1-Out`), sinyal live, serta screening bulanan (`discover_candidates.py`).
- **`#6A Macro Capitulation Sniper` (`cap_sniper_enabled = true`, `cap_sniper_dd_pct = -55.0`, `cap_sniper_alloc_pct = 0.20`, `cap_sniper_trail_pct = 0.22`) & Anti-Overfit Plateau Tuning `T4` (`vol_target_max_alloc_pct = 26.0`, `equity_curve_ema_days = 20`):** Menambahkan modul ortogonal khusus crash ekstrem siklus kripto (`BTC <= -55%` ATH 2Y & `< EMA200`, 3× cicilan 20% kas ke 50% BTC + 50% ETH Spot, *Macro Trail -22%*) serta men-tuning 2 celah *plateau* anti-overfit pada mesin eksisting (menaikkan plafon alokasi Vol-Target dari `22% → 26%` agar koin bervolatilitas rendah seperti BTC/ETH/BNB tidak terpotong, dan mempercepat *Equity-Curve EMA* dari `30 → 20` hari). Hasil audit terverifikasi 26-koin (`PASS_INSTITUTIONAL_RESILIENCE`): **Baseline 8Y `\$925,372.90`** (`MaxDD -35.08%`, `Calmar 2.12`), **Leave-Top1-Out `\$801,145.56`**, **LUNA/FTT -95% `\$879,570.49`**, **2× Friction `\$591,797.23` (`Calmar 1.64`)**, **Monte Carlo 1.000× `100.0%` profit** (`P5 \$120,963` / `Median \$637,895`), dan **1500D Walk-Forward `\$51,537.83`** (`+415.38%`, `Calmar 1.39`, `Sharpe 1.26`, `PSR 99.6%`, `CPCV OOS Positif 86.7%`).
- **Simulator DCA Akurat (`View 7: Simulasi DCA`) & `Smart DCA War-Chest` (`stress_test_suite.py`, `web_dashboard.py`):** Menghapus bias pengali linier pada mode `Full 100%` & `Tanpa Compound 0%` dengan menyimpan 3 seri return bulanan asli (`monthly_returns_8y`, `monthly_returns_8y_full`, `monthly_returns_8y_none`), menambahkan dropdown **`Strategi Setor: Smart War-Chest (Parkir Bear, Tembak Bull)`** vs `DCA Reguler`, serta banner live **Macro Capitulation Sniper & Panduan Setoran Kas DCA** di Dashboard Overview & Telegram harian.

---

## `v12.10.0` (Major — `2026-12-12`)
*Fokus: Pure Trend-Breakout `6T+0M+0D`, Optimasi Payoff (`Cap Initial SL <= 20%` + `Breakeven 1.7x ATR`), Tokocrypto Real-Money Sync & Deposit-Aware Dynamic Compounding, serta Dashboard Glassmorphic 6 View.*
- **Pure Trend-Breakout (`6T+0M+0D`) & Optimasi Payoff (`cap_initial_stop_price()`, `trend_max_initial_sl_pct = 20.0`, `trend_breakeven_shield_atr = 1.7`):** Menonaktifkan sleeve `MOM_ROTATION` yang ber-EV negatif, membatasi jarak Cut-Loss awal maksimal `-20%` di mesin live, backtest, dan order ticket Tokocrypto, serta mempercepat *Breakeven Shield* ke `+1.7× ATR`. Hasil audit terbaru (`PASS_INSTITUTIONAL_RESILIENCE`): **8Y (`2018–2026`) `\$719,597.10`** (`MaxDD -30.68%`, `Calmar 2.25`), **Leave-ZEC-Out `\$644,022.29`**, **LUNA/FTT Collapse `\$705,952.61`**, **2× Friction `\$508,793.71`**, **Monte Carlo 1.000× `100.0%` profit** (`P5 \$109,841` / `Median \$522,103`), dan **1500D Walk-Forward `\$61,370.58`** (`+513.71%`, `Calmar 1.76`, `MaxDD -32.86%`).
- **Tokocrypto Read-Only Sync, TWR & Deposit-Aware Dynamic Compounding (`tokocrypto_sync.py`, `calc_real_money_compounding_base()`):** Integrasi saldo spot/fiat IDR & order Tokocrypto (*read-only* HMAC-SHA256 + audit `canWithdraw`), pajak **PMK 50/2025 (PPh 22 `0.21%`)**, deteksi otomatis top-up/withdraw + **NAV Time-Weighted Return (TWR)**, Mode Auto-Adaptif Modal Kecil (`Stage 1/2/3`, min `\$5`), substitusi otomatis koin non-listing `_USDT` (mis. `ZEC`), serta *Dynamic Compounding* (`75% Bull / 50% Neutral / 35% Bear`) yang menjaga `100%` akumulasi setoran sebagai modal pokok di Stage 3 (`>\$500`).
- **Dashboard Web Interaktif Glassmorphic (`web_dashboard.py` → `reports/dashboard.html`):** UI Obsidian-Teal 6 tab (`Overview`, `Virtual $10K`, `Real Money`, `Breakout Radar`, `Riwayat Eksekusi`, `Stress Audit 8Y`), tombol `Mask Saldo`, **PNL Harian** (Virtual & Cashflow-Adjusted Real Money + Riwayat 15 Hari), distribusi Monte Carlo & 1500D CPCV audit, auto-refresh setiap scan harian & monitor 3 jam-an beserta link klik langsung di laporan.
- **Guard Operasional & Otomasi Universe:** Menambahkan **Universe Health & Delisting Guard** (`FREEZE_ENTRY`), **Live Edge Health** (`GREEN/AMBER/RED/EARLY_SAMPLE`), **Near-Breakout Radar** (`<=5% DC20`), **Macro Event Countdown** (FOMC & US CPI resmi BLS/The Fed), **Catastrophic Intraday/Depeg Guard**, serta **Automated Monthly Top-100 Discovery & Auto-Universe Rebalance** (`discover_candidates.py`).

---

## `v12.8.0 – v12.9.0` (Minor — `2026-12-08` s/d `2026-12-10`)
*Fokus: Anti-Noise Gate, Live-Parity Backtest & Hardening Operasional.*
- **Kaufman `ER_20 >= 0.25` & `Breakeven Shield`:** Memblokir breakout chop dengan efisiensi tren rendah dan mengunci stop ke impas (`+0.2%`) saat profit mencapai ambang ATR.
- **100% Live-Parity Entry Cap & Hardening:** Menyamakan batas `auto_paper_top_n = 2` di backtest, menambahkan *Outlier Price Sanity Guard* (`>35%`), *Data Uncertainty Haircut* (`0.75×`), serta *Pre-Macro H-0 Profit Shield* (`1.0× ATR`).

---

## `v11.4.0` (Minor — `2026-11-26`)
*Fokus: Penyeragaman Penuh Backtest Harian (`Per-Aset` + `Discovery` + `Auto-Sync Portofolio 1500D`) dengan Realisme `v11.3`.*
- **Paritas Realisme Backtest Per-Aset & Discovery (`_simulate_3tranche_trade`, `run_walk_forward_backtest`, `analyze_asset`, `discover_candidates.py`):** Menyamakan mesin backtest 1500 hari per koin yang berjalan setiap scan harian dan screening bulanan dengan standar realistis `v11.3`: eksekusi **Next-Bar `Open[t+1]`**, *slippage* asimetris (`backtest_entry_slippage_bps = 10.0`, `backtest_sl_slippage_bps = 25.0`), urutan intra-bar pesimis (melarang pengisian `DCA -> TP1` dan `TP1 -> TP2` dalam satu candle yang sama), serta penyesuaian biaya *round-trip* pada *null bootstrap*.
- **Auto-Sync `PORTFOLIO_BACKTEST.md` di Setiap Scan Harian (`generate_portfolio_backtest_artifacts`, `auto_portfolio_backtest_in_scan = true`):** Setiap eksekusi harian `run_scan()` kini otomatis menjalankan ulang `run_portfolio_walk_forward_backtest` + `run_cpcv_pbo_audit` menggunakan candle 1500D yang sudah ditarik (**0 request API tambahan**), memperbarui `reports/PORTFOLIO_BACKTEST.md` & `data/portfolio_backtest_latest.json`, menyimpan ringkasan ke `latest_scan.json`, serta menampilkan ringkasannya di konsol (tersedia flag `--no-portfolio-backtest` jika ingin dilewati).

---

## `v11.3.1` (Minor — `2026-11-26`)
*Fokus: Kalibrasi Rolling-90D Drawdown Circuit Breaker (`-10.0%`, `0.50x`) & Autopsi Trade Berbasis Rezim Entry.*
- **Rolling-90D Peak Circuit Breaker (`drawdown_circuit_breaker_pct = -10.0`, `drawdown_circuit_breaker_window_days = 90`):** Menggantikan perhitungan *forever-ATH `-5.0%`* yang sebelumnya menjebak portofolio di ukuran setengah selama `76.5%` hari (`1.109/1.449` hari) di kedua mesin *live* (`apply_portfolio_correlation_and_heat`) & *backtest* (`run_portfolio_walk_forward_backtest`). Hasil uji realistis 1500D (`Open[t+1]` + `10/25 bps` slippage): Net ROI melonjak **`+24.27%` → `+44.70%`**, CAGR **`+5.63%` → `+9.75%`**, Calmar **`0.28` → `0.42`**, Sharpe **`0.40` → `0.56`** (`PSR 86.8%`, `True Sortino 0.83`), PF **`1.19` → `1.27`**, Ulcer **`11.39`**, MaxDD **`-23.19%`**, dan waktu CB aktif turun drastis ke **`25.2%`** (`365` hari).
- **Autopsi Trade Berbasis Rezim Entry (`entry_regime_breakdown`):** Menambahkan tabel rincian performa trade menurut rezim BTC saat entry (`BULL_ABOVE_EMA50`, `PULLBACK_EMA200_TO_EMA50`, `FULL_BEAR_BELOW_EMA200`) pada `PORTFOLIO_BACKTEST.md` — membuktikan secara empiris bahwa entry *contrarian* di bawah `EMA50/EMA200` menghasilkan `~81%` total PnL (`PF 1.33–1.34`, `WR 51.4%–56.9%`) sehingga filter *hard-block* `BTC <= EMA50` ditolak secara ilmiah.

---

## `v11.3.0` (Minor — `2026-11-26`)
*Fokus: Institutional-Grade Backtest Realism (`Next-Bar Open[t+1]`, Slippage Asimetris, Urutan Intra-Bar Pesimis) & Audit Statistik Lengkap.*
- **Eksekusi Backtest Realistis (`run_portfolio_walk_forward_backtest`):** Menghapus bias *same-bar close execution* dengan antrean eksekusi `Open[t+1]`, menambahkan slippage asimetris (`backtest_entry_slippage_bps = 10.0`, `backtest_sl_slippage_bps = 25.0`), urutan intra-bar pesimis (melarang pengisian `DCA -> TP1` maupun `TP1 -> TP2` di satu candle yang sama), serta sinkronisasi *Drawdown Circuit Breaker* (`-5.0% -> 0.50x`).
- **Koreksi `True Sortino` & Metrik Signifikansi Institusi:** Memperbaiki pembagi *downside semi-deviation* Sortino ke seluruh observasi `N`, menambahkan `Sharpe t-stat`, **Probabilistic Sharpe Ratio (`PSR %`, Bailey & López de Prado 2012)**, `Ulcer Index`, `Avg Hold Days`, `Avg Capital Deployed %`, dan **Circular Block Bootstrap 95% CI** (`400x`, blok `20` hari).
- **Benchmark, Yearly & Regime Breakdown + Transparansi Bias (`PORTFOLIO_BACKTEST.md`):** Menambahkan perbandingan periode identik terhadap **BTC Buy & Hold** dan **Equal-Weight 25 Altcoins**, rincian ROI per tahun (`2022–2026`), pemisahan rezim **Bull (`BTC > EMA50`) vs Bear (`BTC <= EMA50`)**, serta catatan eksplisit *survivorship bias* dan *model fidelity*.
- **CPCV/PBO Hold-Aligned Embargo (`run_cpcv_pbo_audit`):** Meningkatkan embargo bawaan dari `5` bar menjadi **`20` bar** (selaras rata-rata durasi hold `~19.4d`) dengan eksekusi `Open[t+1]` + slippage (`PBO 13.3%`, `LOW_OVERFIT_RISK`).

---

## `v11.2.1` (Minor — `2026-11-26`)
*Fokus: Kalibrasi Empiris Kapasitas Portofolio Optimal (`8` Posisi / `10.0%` Portfolio Heat / `2` per Sektor) & Unhardcode Konfigurasi Heat.*
- **Kalibrasi Sweet Spot 1500 Hari (`max_active_paper_positions = 8`, `max_portfolio_heat_pct = 10.0%`, `max_positions_per_sector = 2`):** Berdasarkan *grid search* `126` kombinasi *walk-forward* 1500 hari pada 25 altcoin syariah, konfigurasi ini meraih puncak global terbaik pada ROI (`+40.63%` → **`+59.26%`**), CAGR (`+8.97%` → **`+12.44%`**), Calmar (`0.398` → **`0.48`**), Sharpe (`0.536` → **`0.62`**), Sortino (`0.488` → **`0.59`**), dan Profit Factor (`1.27` → **`1.31`**) dengan MaxDD terkendali (`-26.04%`), `0` sinyal terblokir slot, dan CPCV/PBO `26.7%` (`80.0%` OOS positif).
- **Unhardcode `max_portfolio_heat_pct` Menyeluruh:** Menambahkan `max_portfolio_heat_pct` ke `DEFAULT_CONFIG`, `scanner_config.example.json`, dan `scanner_config.json`, serta menyatukan pembacaan dinamisnya pada `apply_portfolio_correlation_and_heat`, `_compute_active_heat_and_sectors`, `run_position_monitor`, `_format_position_monitor_report`, dan `run_portfolio_walk_forward_backtest`.

---

## `v11.2.0` (Minor — `2026-11-24`)
*Fokus: Ketahanan Sistem (Resilience Hardening), Fail-Closed Safety Gates & Homogenitas Statistik.*
- **Unique `.tmp` + Auto `.bak` & JSON Corruption Recovery (`atomic_write_text`, `save_json`, `load_json`):** Menggunakan nama file temporer unik per proses & thread (`pid.tid.tmp`) agar bebas *race condition* antar jadwal scan/monitor, otomatis membuat snapshot `.bak` valid sebelum menimpa `watchlist_state.json` & `paper_wallet.json`, serta memulihkan otomatis dari `.bak` apabila file utama terkorupsi.
- **Dual-Host Binance Fallback & Fail-Closed Microstructure Gate (`fetch_orderbook_metrics`, `fetch_4h_entry_confirmation`, `fetch_vpin_metrics`, `apply_microstructure_hard_gate`):** Seluruh *endpoint* mikrostruktur Binance kini otomatis *fallback* antara `data-api.binance.vision` dan `api.binance.com`; apabila Orderbook dan `4H` sama-sama tidak tersedia, gerbang mikrostruktur kini bersifat *fail-closed* (menolak entry buta).
- **Stale Cache (`>24h`) Guard, `open_time` Cache Persistence & Missing-BTC Fail-Safe (`fetch_binance_klines`, `analyze_asset`, `evaluate_macro_regime`):** Menyimpan `open_time` pada baris cache (kompatibel penuh dengan cache lama 6 elemen), menandai cache `>24 jam` sebagai `local_cache_stale` (`data_stale=True` + `[STALE CACHE WARNING >24h]`), serta mengaktifkan `btc_risk_off=True` (Stand-Aside defensif) apabila telemetri benchmark BTC tidak tersedia.
- **Blokir `data_degraded` & `data_stale` (`evaluate_trade_eligibility`):** Aset dengan histori `<200` candle `1D` atau data cache usang `>24 jam` kini otomatis ditolak sebelum masuk finalis.
- **Strict Pure-Spot Cash Guard (`_maybe_fill_paper_dca`, `auto_register_daily_paper_picks`):** Memastikan simulasi 100% Pure Spot bebas *overflow*/margin virtual dengan membatasi DCA T2/T3 sesuai sisa kas tunai (`min $25`) dan mewajibkan kas cukup sebelum membuka posisi baru (`Auto-Sim Quant Science v11.2`).
- **Homogenitas Horizon `7–21` Hari pada `Spearman Rank IC` (`calc_spearman_rank_ic_and_weights`):** Membatasi *fallback* harga live hanya pada snapshot berusia `7–21` hari agar korelasi peringkat tidak tercampur lintas horizon ekstrem.

---

## `v11.1.0` (Minor — `2026-11-24`)
*Fokus: Audit & Perbaikan 7 Celah Matematika, State Machine Simulasi, Kebersihan Radar & Dashboard UI.*
- **Ledoit–Wolf Exact Off-Diagonal Shrinkage (`_ledoit_wolf_shrink_cov`):** Menghapus inflasi diagonal pada $\hat{\pi}$ (Ledoit–Wolf 2004: $\hat{\pi}_{ii}-\hat{\rho}_{ii}=0$) sehingga `LW δ` pada *Spectral Absorption Ratio* tidak lagi terkunci di `1.0` saat $p=25, T=30$.
- **Prioritas `hrp_pool` Berbasis Eligible & `Conviction Index`:** Memprioritaskan kandidat non-*falling-knife* ber-probabilitas $\ge 55\%$ dan `conviction_index` tertinggi agar seluruh finalis Top-3 selalu memperoleh bobot HRP.
- **Anti-*Failed Spring* & Anti-*Doji* pada `calc_wyckoff_sfp`:** Mewajibkan penutupan terbaru masih bertahan di atas `prior_low_30`, *lower wick* $\ge 40\%$ rentang bar, lantai body `0.5%`, serta menandai usia sweep (`sfp_bars_ago`).
- **Anti-*Double-Debit* pada `register_pick()`:** Mempertahankan seluruh state akuntansi virtual (`sim_initialized`, `tranches_filled`, `invested_usd`, `remaining_qty`) saat memperbarui metadata posisi di hari yang sama.
- **Simulasi *Intraday High* (`TP1`/`TP2`/Trailing) & Guard `H+0` Stop-Loss:** Menggunakan `high_24h` untuk `age_days >= 1` pada limit sell `TP1`/`TP2` dan puncak *ATR Trailing Stop*, serta mencegah stop-loss `H+0` dari penutupan kemarin.
- **Kebersihan Radar & Dashboard UI:** Menyaring `[PRICE ALERT]` untuk tranche DCA yang sudah terisi, mendeduplikasi `[DIVERGENCE ALERT]` per simbol, memperbaiki *key mismatch* `commits_14d_sampled` (bukan `Nonec`), format `N/A` bersih tanpa `Nonex`/`None%`/`-0.0%`, serta pembaruan label `v11.1`.

---

## `v11.0.0` (Major — `2026-11-23`)
*Fokus: Priority-1 Scientifically Verified Risk & Microstructure Engines (Garman–Klass, Ledoit–Wolf PCA Absorption Ratio, Distance-Decayed L2 OBI) + Telegram Ringkas.*
- **Garman–Klass Range Volatility & Intraday Stress Sizing (`calc_garman_klass_volatility`):** Mengukur volatilitas rentang OHLC 14 hari (efisiensi statistik 7.4x vs *close-to-close*) dan rasio stres intraday (`ISR`); memangkas porsi posisi baru `0.80x` saat `ISR > 1.30` tanpa merusak ranking kandidat (uji 1449D: `MaxDD` turun `-26.00%` $\rightarrow$ **`-23.11%`**, `Calmar 0.44`, `Sharpe 0.60`, `Sortino 0.55`, `PF 1.33`, `WR 53.3%`).
- **Ledoit–Wolf Analytical Shrinkage + Spectral Absorption Ratio (`_ledoit_wolf_shrink_cov`, `calc_spectral_absorption_ratio`):** Menstabilkan matriks kovarians **HRP Risk-Parity** dan **Mahalanobis Turbulence $D^2$** secara analitik terhadap *noise* sampel pendek, serta memantau fraksi varians *top-2 eigenvalue* lintas-altcoin (`[SPECTRAL ABSORPTION ALERT]`, pemangkasan `0.65x` saat `AR >= 0.72` & `z >= 1.25`).
- **Distance-Decayed L2 Orderbook Imbalance (`obi_decayed`):** Bobot eksponensial $e^{-100 d_i}$ pada 100 level orderbook Binance agar tidak tertipu *spoof wall* jauh di $\pm 2\%$, terintegrasi lembut ke `Composite Conviction Index`.
- **Format Chat Telegram Ringkas (`_format_telegram_html`):** Menyederhanakan laporan Telegram menjadi ringkasan instan berisi saldo **Cash**, modal **Di Aset** (+ floating `%` aktif), **P/L Kumulatif**, dan rincian seluruh aset aktif satu per satu.

---

## `v10.0.0` (Major — `2026-11-22`)
*Fokus: High-Conviction Asymmetric Ranking, Active-Regime EV Matching, Cross-Sectional Market Breadth, BTC Flush Resilience & Micro-Structure Reclaim.*
- **Active-Regime Conditional EV Matching:** Evaluasi *expectancy* historis khusus pada rezim `SMA200` yang sedang aktif (`bt_regime_signals`, `bt_regime_ev_pct`, `bt_regime_edge_positive`); menolak aset dengan `bt_regime_ev_pct <= -1.0%` (`n>=6`) meskipun EV totalnya positif.
- **Composite Conviction Index (`0–100`):** Menggantikan pengurutan murni `scores["total"]` dengan indeks komposit (`45%` Total Score + `35%` 4-Bucket Bayesian Win Prob + `20%` Risk-Adjusted Payoff Asymmetry & katalis *reversal*/`4H BOS`).
- **Seller-Exhaustion Pinbar / CLV Reclaim & Causal Backtest Ranking:** Perhitungan *Close Location Value* (`CLV`), rasio *lower-wick rejection*, dan prioritas backtest kausal `CLV + Relative Resilience vs BTC` (1449D Net ROI meningkat dari `+37.21%` ke **`+50.37%`**, Win Rate `53.0%`, Profit Factor `1.34`, Sharpe `0.62`, MaxDD `-25.52%`).
- **Cross-Sectional Market Breadth & Waterfall Tightening:** Mengukur `% > EMA50`, `% Falling Knife`, dan `% Reclaim` seluruh `UNIVERSE`; otomatis menaikkan syarat minimum *Bayesian Win Probability* dari `55.0%` ke `57.5%` saat `BROAD_ALT_WATERFALL` (`>=65%` *falling knife*).
- **BTC Flush-Day Resilience Alpha:** Mengukur rata-rata *excess return* altcoin terhadap BTC pada 5 hari penurunan harian terburuk BTC dalam 30 hari terakhir (`flush_resilience_pct`, `flush_win_days_5/5`).
- **4H Micro-Structure Break of Structure (`BULL_BOS_CONFIRMED`):** Konfirmasi *breakout* penutupan `4H` di atas *5-bar swing high* disertai rasio *12h 4H Taker Buy* `>= 51.0%`.

---

## `v9.0.0` (Major — `2026-11-22`, Commit `4fe21e7`)
*Fokus: Ortogonalitas 4 Pilar (Fundamental, Teknikal, Quantitative, Statistics) tanpa multikolinearitas.*
- **Fundamental — DeFiLlama Parent-Protocol & P/F Valuation:** Agregasi otomatis sub-modul `parentProtocol` (`uniswap`, `chainlink`, `layerzero`), perhitungan `P/F`, `FDV/PF`, dan `Fee Yield %` pada skor on-chain (netral bagi koin non-EVM/PoW).
- **Fundamental — Arus Fiat Nominal `USDT+USDC`:** Pelacakan *mint/burn* suplai dolar beredar (`7D` & `30D`) dari DeFiLlama Stablecoins untuk menyingkirkan distorsi denominator pada metrik dominasi.
- **Teknikal — `CMF20` & Struktur `1W`:** Deteksi absorpsi *limit bid* pasif via *20D Chaikin Money Flow*, penyelarasan tren `1W EMA20 + Higher-Low`, serta *Technical Structural R:R* terhadap resistensi terdekat.
- **Quantitative — Kalman, Amihud & Cross-Sectional Alpha:** *2-State Log-Price Kalman Trend Filter*, *30D Amihud Illiquidity* (`%/$1M`), faktor *Fama-MacBeth Cross-Sectional Residual* (`5D Reversal + 60D Mom`), serta ranking backtest portofolio kausal `CMF20 + Amihud30D` (1449D ROI meningkat ke `+37.21%`, Sharpe `0.49`).
- **Statistics — Block Bootstrap & 4-Bucket Bayes:** Horizon backtest `45D` (*Pure Spot*), *Politis-Romano Circular Block Bootstrap* untuk p-value bebas autokorelasi, serta agregasi probabilitas *4-Bucket Orthogonal Bayesian* dengan *intra-bucket correlation damping* ($\rho=0.25$).

---

## `v8.1.0` (Minor — `2026-11-22`, Commit `34fb70b`)
- **Filter SFP Lebih Ketat:** `calc_wyckoff_sfp` mewajibkan konfirmasi rasio *lower wick* dan lonjakan volume untuk menyaring *fake sweep* lemah.
- **Backtest Portofolio Kausal EV + Stress:** Penyaringan sinyal historis EV<0 kausal (`n>=3`) dan *haircut* alokasi stres BTC `0.55x` (`+26.05%` ROI 1449D).
- **Sinkronisasi Monitor & Posisi:** Penyelarasan label `v8` pada `--monitor-positions` serta pencatatan entri virtual `RENDER`.

---

## `v8.0.1` — Kebijakan Pure Spot (Minor — `2026-11-21`, Commit `3cc11af`)
- **Nonaktifkan Auto-Sell Time-Stop:** `auto_sell_time_stop_enabled: false` — posisi spot tidak dijual paksa karena durasi hold; exit hanya via `SL 1D-Close`, `TP1`, `TP2`, atau `ATR Trailing Stop`.
- **Stagnation Alert Pasif:** Pengingat stagnasi dipindah ke `>=45` hari dalam bentuk informasi saja (`[TIME-STAGNATION INFO]`), sementara `OU Hold Max` berfungsi sebagai estimasi kecepatan pantulan.

---

## `v8.0.0` (Major — `2026-11-21`, Commit `97445bd`)
*Fokus: Mikrostruktur Likuiditas, Regime HMM & Anti-Overfitting Institusional.*
- **Mikrostruktur & Dispersi:** *1H VPIN Sell Toxicity*, *Cross-Exchange Dispersion* (`Binance` vs `Bybit/OKX`), dan *Hard Gate* orderbook/TVL organik.
- **Regime & Vol Cone:** *2-State Gaussian BTC HMM* (Baum-Welch EM) untuk mendeteksi `HIGH_STRESS`, serta *Realized Volatility Term-Structure Cone* (`5D/14D/30D/90D` + persentil 1Y).
- **Risk-Parity & Audit Overfit:** Bobot portofolio *Hierarchical Risk Parity (HRP)*, target *Conformal Prediction TP1/SL*, serta audit *Combinatorial Purged Cross-Validation (CPCV / PBO)* `C(6,2)=15` splits.

---

## `v7.x` (Major & Minor — Pra-GitHub Baseline, Teruji di `TestQuantScienceV7AdvancedEngines`)
- **`v7.0` (Major):** Penambahan `Wyckoff SFP`, `POC Migration + Capitulation AVWAP`, `TTM Squeeze + Kaufman ER(14)`, `Crypto 3-Factor OLS Alpha (FF3)`, `Deflated Sharpe Ratio (DSR)`, `Left-Tail Crash Correlation`, `Mahalanobis Turbulence Index`, `Dynamic OU Hold Days`, dan bobot adaptif `Spearman Rank IC`.
- **`v7.1+` (Minor Refinement):** Perbaikan kausalitas *Turbulence Index* & t-stat FF3, *True Quarter-Kelly dollar heat* + floor on-chain adil untuk koin non-TVL, simulasi isi *limit DCA* via intraday low (`Day-1+` guard), trigger `[MACRO RECOVERY SIGNAL]` & `[UNIVERSE DRIFT AUDIT]`, auto-bootstrap discovery dari nol, Telegram HTML auto-chunking, serta mode CLI `--monitor-positions` dan `--backtest-portfolio`.

---

## `v6.x` (Major & Minor — Baseline Ketangguhan, Teruji di `TestQuantScienceV6Robustness`)
- **Trailing Stop & Batas Portofolio:** *ATR Trailing Stop* pengunci profit pasca `TP1`, batas maksimal `2` aset aktif per sektor (`Sector Cap`), serta `Drawdown Circuit Breaker` (`50%` pemangkasan alokasi).
- **Kalibrasi & Akuntansi Simulasi:** *Bayesian Self-Calibration* berbasis Brier Score, deteksi *Long-Crowding* derivatif + *Microstructure Hard Gate*, pendaftaran otomatis finalis harian (`Auto-Paper`), serta pemotongan biaya transaksi realistis (`12.5 bps`).

---

## `v5.x` (Major & Minor — Baseline Ekonometrika, Teruji di `TestQuantScienceV5Engines`)
- **Statistik & Probabilitas:** Walk-forward backtest 3-tranche *purged* (embargo 5 bar) dengan bootstrap p-value, uji stabilitas dua epoch (`H1/H2`), `Benjamini-Hochberg FDR`, dan *Bayesian Posterior Win Probability* dengan penalti anti-*overconfidence*.
- **Sizing & Regime Makro:** *Vol-Scaled Monte Carlo VaR/CVaR 95%*, *Dynamic-Payoff Quarter-Kelly*, `EWMA Volatility Clustering`, `Sector Peer Cointegration + OU Half-Life`, `TP1/TP2` algoritmik, filter *Overheated Bull Peak*, dan deteksi keusangan `macro_calendar.json`.

---

## `v4.0` (Major — Baseline Alpha Kuantitatif, Teruji di `TestQuantAlphaV4Engines`)
- **Orderflow & Faktor Alpha Dasar:** Peluncuran `Spot CVD` & *7D Taker Buy*, `Anchored VWAP` (`90D High` / `52W Low`), `ADX(14) + BBW Squeeze`, `Z-Score(50D) + Hurst(100D)`, *Idiosyncratic Alpha + Asymmetric Beta*, Walk-Forward Backtest awal, korelasi Pearson, dan `4-Dim Consensus Gate`.

---

## `v1.0 – v3.0` (Foundation — Teruji di `TestTechnicalIndicators` & `TestPortfolioStateMachineAndIO`)
- **Mesin Inti & State Machine:** Indikator dasar (`RSI`, `SMA`, `EMA`, `MACD`, `ATR`, `Relative Strength`, `Bullish RSI Divergence`), skoring 4 pilar (`Technical`, `Tokenomics/Syariah`, `On-Chain`, `Liquidity`), *Atomic I/O JSON*, mekanisme `Wick Warning` + konfirmasi *1D Close Cut-Loss*, eksekusi parsial `TP1`/`TP2` dengan *cooldown*, dompet simulasi virtual `$10,000`, serta modul `discover_candidates.py`.
