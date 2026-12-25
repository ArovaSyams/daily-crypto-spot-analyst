"""Quant Science v12.13.1 — Interactive Read-Only Telegram Command Bot & Background Cron Watchdog.

100% Python stdlib (zero third-party libraries). 100% Read-Only (zero trade execution or write API calls).
Strictly locked to the single authorized owner `chat_id` configured in `config/scanner_config.json` or env vars.

Supported Commands:
  /status      - Virtual ($10K) + Tokocrypto Real-Money summary, open positions, heat & guard
  /radar       - Near-Breakout Radar (<=5% DC16), FOMC/CPI countdown, Cap Sniper & Universe Health
  /dca         - Smart War-Chest directive, monthly DCA progress & Skenario A order tickets
  /chart       - Render & send live Dark-Mode PNG Dashboard Card
  /health      - Cron Health Watchdog diagnostics (Daily 08:00, 3H Monitor, Tokocrypto API, Backup)
  /tax [year]  - Indonesian PMK 50/2025 Crypto Tax summary (PPh Pasal 22 Final 0.21%)
  /help        - List available read-only commands

Usage:
  python telegram_bot.py                     # Continuous long-polling + 30-min Watchdog loop
  python telegram_bot.py --once              # Process pending messages once & check watchdog, then exit
  python telegram_bot.py --dry-command /status  # Render command response locally without network
"""
from __future__ import annotations

import argparse
import html
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
BOT_STATE_PATH = BASE_DIR / "state" / "telegram_bot_state.json"

BOT_COMMANDS = [
    {"command": "status", "description": "Saldo Virtual & Real TKO, posisi aktif, heat & guard"},
    {"command": "radar", "description": "Near-Breakout Radar <=5% DC16, Macro FOMC/CPI & Cap Sniper"},
    {"command": "dca", "description": "Status Smart War-Chest, progres DCA bulan ini & Order Ticket"},
    {"command": "chart", "description": "Kirim kartu gambar PNG Dashboard terbaru"},
    {"command": "health", "description": "Audit Cron Watchdog (Harian 08:00, 3H, API & Backup)"},
    {"command": "tax", "description": "Rekap Pajak Kripto RI (PMK 50/2025 PPh 22 Final 0.21%)"},
    {"command": "help", "description": "Daftar perintah Read-Only Bot"},
]


def _load_json_safe(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json_atomic(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _resolve_creds(base_dir: Path) -> tuple[bool, str, str, dict[str, Any]]:
    import market_scanner as ms

    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})
    if not cfg:
        cfg = dict(ms.DEFAULT_CONFIG)
    enabled, token, chat_id = ms._resolve_telegram_credentials(cfg)
    return enabled, token, chat_id, cfg


def _tg_api_json(token: str, method: str, payload: dict[str, Any] | None = None, timeout: int = 35) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_html_message(token: str, chat_id: str, text: str) -> bool:
    import market_scanner as ms

    chunks = ms._split_telegram_chunks(text, max_len=3800) if hasattr(ms, "_split_telegram_chunks") else [text]
    ok_all = True
    for ch in chunks:
        try:
            _tg_api_json(
                token,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": ch,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                timeout=15,
            )
        except Exception:
            ok_all = False
    return ok_all


def send_png_photo(token: str, chat_id: str, png_bytes: bytes, caption: str = "") -> bool:
    import market_scanner as ms

    try:
        ms._send_telegram_photo(token, chat_id, png_bytes, caption=caption)
        return True
    except Exception:
        return False


def register_bot_commands(token: str) -> bool:
    try:
        res = _tg_api_json(token, "setMyCommands", {"commands": BOT_COMMANDS}, timeout=12)
        return bool(res.get("ok"))
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Pure Read-Only Command Formatters (100% Testable Offline)
# ---------------------------------------------------------------------------
def build_help_reply(version: str = "12.13.1") -> str:
    return (
        f"🤖 <b>Quant Science Spot Bot — Read-Only Remote</b> (<code>v{html.escape(version)}</code>)\n"
        "<i>100% Read-Only • Terkunci khusus Chat ID pemilik • Tanpa akses eksekusi order.</i>\n\n"
        "<b>Perintah Tersedia:</b>\n"
        "• /status — Saldo Virtual ($10K) &amp; Real Tokocrypto, posisi aktif, Heat &amp; Guard\n"
        "• /radar — Near-Breakout Radar (≤5% DC16), FOMC/CPI &amp; Cap Sniper #6A\n"
        "• /dca — Arahan Smart War-Chest, progres DCA bulan ini &amp; Order Ticket\n"
        "• /chart — Render &amp; kirim kartu gambar PNG Dashboard terbaru\n"
        "• /health — Cek Cron Health Watchdog (Harian 08:00, 3-Jam, API, Backup)\n"
        "• /tax — Rekap Pajak Kripto RI PMK 50/2025 (opsional: <code>/tax 2026</code>)\n"
        "• /help — Tampilkan panduan ini"
    )


def build_status_reply(base_dir: Path) -> str:
    pw = _load_json_safe(base_dir / "state" / "paper_wallet.json", {})
    wl = _load_json_safe(base_dir / "state" / "watchlist_state.json", {})
    rw = _load_json_safe(base_dir / "state" / "real_money_wallet.json", {})
    scan = _load_json_safe(base_dir / "data" / "latest_scan.json", {})
    guard = _load_json_safe(base_dir / "data" / "intraday_guard_latest.json", {})
    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})

    ver = str(cfg.get("version") or "12.13.1")
    init_bal = float(pw.get("initial_balance_usd", 10000.0))
    cash_bal = float(pw.get("cash_balance_usd", init_bal))
    curve = pw.get("equity_curve") or []
    live_eq = float(curve[-1].get("equity_usd", init_bal)) if curve else init_bal
    live_roi = ((live_eq / init_bal) - 1.0) * 100.0 if init_bal > 0 else 0.0
    prev_eq = float(curve[-2].get("equity_usd", live_eq)) if len(curve) >= 2 else live_eq
    day_diff = live_eq - prev_eq
    day_pct = ((live_eq / prev_eq) - 1.0) * 100.0 if prev_eq > 0 else 0.0

    # EqCurve EMA20
    ema_span = max(1, int(cfg.get("equity_curve_ema_days", 20)))
    eq_vals = [float(p.get("equity_usd", init_bal)) for p in curve] or [init_bal]
    alpha = 2.0 / (ema_span + 1.0)
    ema_v = eq_vals[0]
    for v in eq_vals[1:]:
        ema_v = alpha * v + (1.0 - alpha) * ema_v
    eq_state = "ABOVE EMA20 (100%)" if live_eq >= ema_v else "BELOW EMA20 (0.65×)"

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    open_pos = [p for p in (wl.get("positions") or []) if p.get("status") in open_statuses and not p.get("closed_at")]
    live_px = {str(a.get("symbol") or "").upper(): float(a.get("price") or 0.0) for a in (scan.get("assets") or []) if a.get("price")}
    for ap in scan.get("audited_positions") or []:
        asym = str(ap.get("symbol") or "").upper()
        apx = float(ap.get("live_price") or 0.0)
        if asym and apx > 0 and asym not in live_px:
            live_px[asym] = apx

    max_slots = int(cfg.get("trend_sleeve_max_slots", 6)) + int(cfg.get("dip_sleeve_max_slots", 0))
    heat_info = scan.get("portfolio_heat") or {}
    cur_heat = float(heat_info.get("current_heat_pct") or 0.0)
    max_heat = float(cfg.get("max_portfolio_heat_pct", 10.0))

    # Real-money Tokocrypto summary
    fx = float(rw.get("usd_to_idr") or cfg.get("usd_to_idr_rate") or 16500.0)
    rm_curve = rw.get("equity_curve") or []
    rm_eq_u = float(rm_curve[-1].get("equity_usd", 0.0)) if rm_curve else 0.0
    rm_eq_i = int(round(rm_eq_u * fx))
    rm_nav = float(rw.get("nav_index") or 100.0)
    rm_twr = rm_nav - 100.0
    rm_usdt = float(rw.get("usdt_free") or 0.0)
    rm_idr = int(round(float(rw.get("idr_free") or 0.0)))

    guard_alert = bool(guard.get("alert_triggered"))
    guard_txt = "🚨 ALERT" if guard_alert else "🛡️ SAFE"
    sc_px = guard.get("usdc_usdt_price") or (guard.get("stablecoin_prices") or {}).get("USDCUSDT")
    sc_str = f" (USDC {float(sc_px):.4f})" if sc_px else ""

    lines = [
        f"📊 <b>QUANT SCIENCE STATUS</b> (<code>v{html.escape(ver)}</code>)",
        f"• Guard: <b>{guard_txt}</b>{sc_str} · EqCurve: <code>{eq_state}</code>",
        "",
        "🧪 <b>VIRTUAL PORTFOLIO ($10K Paper)</b>",
        f"• Equity: <b>${live_eq:,.2f}</b> (<code>{live_roi:+.2f}%</code>) · Hari Ini: <code>{day_diff:+,.2f}$ ({day_pct:+.2f}%)</code>",
        f"• Kas Bebas: <code>${cash_bal:,.2f}</code> ({(cash_bal / max(1.0, live_eq)) * 100:.1f}%) · Slot: <code>{len(open_pos)}/{max_slots}</code> · Heat: <code>{cur_heat:.2f}%/{max_heat:.0f}%</code>",
    ]
    if open_pos:
        lines.append("• <b>Posisi Aktif:</b>")
        for p in open_pos[:6]:
            sym = str(p.get("symbol") or "").upper()
            slv = str(p.get("strategy_sleeve") or "LEGACY").upper()
            ae = float(p.get("avg_entry_price") or p.get("reference_spot_price") or 0.0)
            px = float(live_px.get(sym) or p.get("last_price") or ae)
            qty = float(p.get("remaining_qty") or 0.0)
            cost = float(p.get("cost_basis_remaining_usd") or 0.0)
            pnl = (qty * px - cost) if (qty > 0 and px > 0) else 0.0
            pnl_p = (pnl / cost * 100.0) if cost > 0 else 0.0
            sl = float(p.get("cut_loss") or 0.0)
            sl_s = f"SL ${sl:g}" if sl > 0 else ("Trail -22%" if slv == "CAP_SNIPER" else "SL -")
            lines.append(f"  - <b>{html.escape(sym)}</b> [<code>{html.escape(slv)}</code>]: <code>{pnl:+.2f}$ ({pnl_p:+.1f}%)</code> · {sl_s}")
    else:
        lines.append("• Posisi Aktif: <i>0 (100% Kas Aman)</i>")

    lines.extend(
        [
            "",
            "💳 <b>REAL MONEY (TOKOCRYPTO READ-ONLY)</b>",
            f"• Ekuitas: <b>Rp {rm_eq_i:,}</b> (<code>${rm_eq_u:,.2f}</code>) · TWR: <code>{rm_twr:+.2f}%</code>",
            f"• Kas Bebas: USDT <code>${rm_usdt:,.2f}</code> + IDR <code>Rp {rm_idr:,}</code> (Kurs Rp {int(round(fx)):,})",
        ]
    )
    return "\n".join(lines)


def build_radar_reply(base_dir: Path) -> str:
    import ops_analytics as oa

    scan = _load_json_safe(base_dir / "data" / "latest_scan.json", {})
    wl = _load_json_safe(base_dir / "state" / "watchlist_state.json", {})
    uh = scan.get("universe_health") or _load_json_safe(base_dir / "data" / "universe_health_latest.json", {})
    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})
    ver = str(cfg.get("version") or "12.13.1")

    macro = scan.get("macro_status") or {}
    sa = scan.get("stand_aside") or {}
    cap = scan.get("macro_capitulation_sniper") or {}
    held = {str(p.get("symbol") or "").upper() for p in (wl.get("positions") or []) if not p.get("closed_at")}
    near_bo = scan.get("near_breakout_radar")
    if near_bo is None:
        near_bo = oa.compute_near_breakout_radar(scan.get("assets") or [], held_symbols=held, max_dist_pct=5.0, min_er=0.25, top_n=5)
    macro_cd = oa.get_upcoming_macro_countdown(base_dir, limit=3)

    verdict = "⏸️ STAND ASIDE" if sa.get("active") else "🟢 AKTIF / SCAN"
    cap_txt = "🎯 TRIGGERED (20% BTC)" if cap.get("triggered") else "🛡️ STANDBY"
    cap_dd = cap.get("btc_dd_from_ath_pct")
    cap_dd_s = f" ({float(cap_dd):+.1f}% ATH)" if cap_dd is not None else ""

    lines = [
        f"🔭 <b>BREAKOUT RADAR &amp; MAKRO</b> (<code>v{html.escape(ver)}</code>)",
        f"• Rezim: <code>{html.escape(str(macro.get('regime') or 'N/A'))}</code> · Keputusan: <b>{verdict}</b>",
        f"• Cap Sniper #6A: <b>{cap_txt}</b>{cap_dd_s}",
        f"• Universe Health: <code>{uh.get('healthy_count', 0)}/{uh.get('total_audited', 0)} HEALTHY</code> · Watch <code>{uh.get('watch_count', 0)}</code> · Frozen <code>{uh.get('freeze_count', 0)}</code>",
        "",
        "<b>Near-Breakout Radar (≤ 5% DC16 · ER ≥ 0.25):</b>",
    ]
    if near_bo:
        for nb in near_bo[:5]:
            sym = html.escape(str(nb.get("symbol") or ""))
            dist = float(nb.get("dist_to_dc20_pct") or 0.0)
            px = nb.get("price")
            dc_h = nb.get("dc20_high")
            tier = html.escape(str(nb.get("tier") or "WATCH"))
            lines.append(f"• <b>{sym}</b> [{tier}]: <code>-{dist:.2f}%</code> ke BO (Live ${px} · DC16 ${dc_h})")
    else:
        lines.append("• <i>Belum ada kandidat yang mendekati breakout ≤ 5% DC16.</i>")

    lines.append("\n<b>Jadwal Event Makro (FOMC / US CPI):</b>")
    if macro_cd:
        for ev in macro_cd[:3]:
            d_left = int(ev.get("days_until", 0))
            lines.append(f"• <code>H-{d_left}</code> ({html.escape(str(ev.get('date') or ''))}): {html.escape(str(ev.get('event') or ''))}")
    else:
        lines.append("• <i>Kalender makro kosong — cek config/macro_calendar.json.</i>")
    return "\n".join(lines)


def build_dca_reply(base_dir: Path) -> str:
    import ops_analytics as oa

    rw = _load_json_safe(base_dir / "state" / "real_money_wallet.json", {})
    scan = _load_json_safe(base_dir / "data" / "latest_scan.json", {})
    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})
    wc = oa.compute_dca_war_chest_status(rw, scan, cfg)
    tickets = scan.get("real_money_order_tickets") or []

    lines = [
        f"🏦 <b>SMART WAR-CHEST &amp; DCA BULANAN</b> (<code>{html.escape(str(wc['month']))}</code>)",
        f"• Status: <b>{html.escape(str(wc['badge']))}</b>",
        f"• Arahan: <i>{html.escape(str(wc['advice']))}</i>",
        "",
        f"• Setoran Bulan Ini: <b>Rp {wc['deposited_this_month_idr']:,}</b> / Rp {wc['target_idr']:,} (<code>{wc['progress_pct']:.1f}%</code>)",
        f"• Kas War-Chest (TKO): <b>Rp {wc['war_chest_idr']:,}</b> (USDT <code>${wc['usdt_free']:,.2f}</code> + IDR <code>Rp {wc['idr_free']:,}</code>)",
        f"• Streak Disiplin: <code>{wc['streak_months']} bulan</code> · Total aktif: <code>{wc['active_months_total']} bln</code>",
    ]
    if tickets:
        lines.append(f"\n🎯 <b>Order Ticket Skenario A Hari Ini ({len(tickets)}):</b>")
        for tk in tickets[:4]:
            pair = html.escape(str(tk.get("pair") or tk.get("symbol") or ""))
            slv = html.escape(str(tk.get("sleeve") or ""))
            b_u = float(tk.get("buy_now_usd") or 0.0)
            b_i = int(round(float(tk.get("buy_now_idr") or 0.0)))
            st = html.escape(str(tk.get("tokocrypto_status") or ""))
            lines.append(f"• <b>{pair}</b> [<code>{slv}</code>]: Rp {b_i:,} (<code>${b_u:.2f}</code>) · <code>{st}</code>")
    else:
        lines.append("\n⏸️ <i>Tidak ada Order Ticket BUY hari ini (STAND ASIDE).</i>")
    return "\n".join(lines)


def build_health_reply(base_dir: Path) -> str:
    import ops_analytics as oa

    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})
    ver = str(cfg.get("version") or "12.13.1")
    rep = oa.evaluate_cron_health_watchdog(base_dir)
    return oa.format_watchdog_telegram_alert(rep, version=ver)


def build_tax_reply(base_dir: Path, year_arg: str = "") -> str:
    import ops_analytics as oa

    rw = _load_json_safe(base_dir / "state" / "real_money_wallet.json", {})
    yr = year_arg.strip() if year_arg.strip().isdigit() and len(year_arg.strip()) == 4 else None
    rep = oa.build_pmk50_tax_report(rw, year=yr)
    yr_lbl = rep["year_filter"]
    lines = [
        f"🧾 <b>REKAP PAJAK KRIPTO RI (PMK 50/2025)</b> — <code>{html.escape(str(yr_lbl))}</code>",
        "<i>PPh Pasal 22 Final 0.21% atas penjualan aset kripto (dipotong final oleh Tokocrypto).</i>",
        "",
        f"• Total Beli (BUY): <code>Rp {round(rep['total_buy_idr']):,}</code> ({rep['buy_count']} fill)",
        f"• Total Jual Bruto (SELL): <code>Rp {round(rep['total_sell_idr']):,}</code> ({rep['sell_count']} fill)",
        f"• <b>PPh 22 Final (0.21%): Rp {round(rep['total_pph22_idr']):,}</b>",
        f"• Total Fee Bursa: <code>Rp {round(rep['total_fee_idr']):,}</code>",
    ]
    if rep["available_years"]:
        lines.append(f"\nTahun tersedia: <code>{', '.join(rep['available_years'])}</code> (export CSV lengkap ada di tab Real Money Web Dashboard).")
    return "\n".join(lines)


def build_chart_png_bytes(base_dir: Path) -> tuple[bytes | None, str]:
    import telegram_visuals as tv

    pw = _load_json_safe(base_dir / "state" / "paper_wallet.json", {})
    wl = _load_json_safe(base_dir / "state" / "watchlist_state.json", {})
    scan = _load_json_safe(base_dir / "data" / "latest_scan.json", {})
    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})
    ver = str(cfg.get("version") or "12.13.1")
    init_bal = float(pw.get("initial_balance_usd", 10000.0))
    curve = pw.get("equity_curve") or []
    live_eq = float(curve[-1].get("equity_usd", init_bal)) if curve else init_bal
    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    active_pos = [p for p in (wl.get("positions") or []) if p.get("status") in open_statuses and not p.get("closed_at")]
    max_slots = int(cfg.get("trend_sleeve_max_slots", 6)) + int(cfg.get("dip_sleeve_max_slots", 0))
    now_str = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")

    btc_asset = next((a for a in (scan.get("assets") or []) if str(a.get("symbol") or "").upper() == "BTC"), None)
    png = tv.render_dashboard_png(
        now_str=now_str,
        version=ver,
        macro_status=scan.get("macro_status") or {},
        stand_aside_info=scan.get("stand_aside") or {},
        paper_summary={
            "initial_balance_usd": init_bal,
            "total_equity_usd": live_eq,
            "cash_balance_usd": float(pw.get("cash_balance_usd", init_bal)),
        },
        audited_positions=scan.get("audited_positions") or active_pos,
        portfolio_heat=scan.get("portfolio_heat") or {},
        fng=scan.get("fng") or {},
        btc=btc_asset,
        equity_curve=curve,
        macro_cap_sniper=scan.get("macro_capitulation_sniper") or {},
        ema_span=int(cfg.get("equity_curve_ema_days", 20)),
        max_slots=max_slots,
    )
    cap = f"📊 Quant Science v{ver} Live Snapshot ({now_str})"
    return png, cap


def dispatch_command(base_dir: Path, raw_text: str) -> dict[str, Any]:
    """Parse a Telegram text command and return {'type': 'html'|'photo'|'ignore', ...}."""
    txt = (raw_text or "").strip()
    if not txt.startswith("/"):
        return {"type": "ignore"}
    parts = txt.split()
    cmd = parts[0].split("@")[0].lower()
    arg = parts[1] if len(parts) > 1 else ""
    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})
    ver = str(cfg.get("version") or "12.13.1")

    if cmd in ("/start", "/help"):
        return {"type": "html", "text": build_help_reply(ver)}
    if cmd == "/status":
        return {"type": "html", "text": build_status_reply(base_dir)}
    if cmd == "/radar":
        return {"type": "html", "text": build_radar_reply(base_dir)}
    if cmd == "/dca":
        return {"type": "html", "text": build_dca_reply(base_dir)}
    if cmd == "/health":
        return {"type": "html", "text": build_health_reply(base_dir)}
    if cmd == "/tax":
        return {"type": "html", "text": build_tax_reply(base_dir, arg)}
    if cmd == "/chart":
        png, cap = build_chart_png_bytes(base_dir)
        if png:
            return {"type": "photo", "png": png, "caption": cap}
        return {"type": "html", "text": "⚠️ Modul gambar Pillow belum terpasang. Gunakan /status untuk ringkasan teks."}
    return {
        "type": "html",
        "text": f"❓ Perintah <code>{html.escape(cmd)}</code> tidak dikenal. Ketik /help untuk daftar perintah Read-Only.",
    }


def check_and_alert_watchdog(base_dir: Path, token: str, chat_id: str, version: str = "12.13.1") -> dict[str, Any]:
    """Run Cron Health Watchdog and send Telegram alert if anomaly detected outside cooldown."""
    import ops_analytics as oa

    rep = oa.evaluate_cron_health_watchdog(base_dir)
    if rep.get("should_alert") and token and chat_id:
        msg = oa.format_watchdog_telegram_alert(rep, version=version)
        if send_html_message(token, chat_id, msg):
            oa.mark_watchdog_alert_sent(base_dir)
            rep["alert_dispatched"] = True
    return rep


def run_bot_loop(
    base_dir: Path | None = None,
    once: bool = False,
    poll_timeout: int = 25,
    watchdog_interval_sec: int = 1800,
) -> None:
    root = base_dir or BASE_DIR
    enabled, token, allowed_chat, cfg = _resolve_creds(root)
    if not token or not allowed_chat:
        print("[TELEGRAM BOT] Token atau Chat ID belum dikonfigurasi di config/scanner_config.json atau env vars.")
        return
    ver = str(cfg.get("version") or "12.13.1")
    state_path = root / "state" / "telegram_bot_state.json"
    st = _load_json_safe(state_path, {"last_update_id": 0})
    offset = int(st.get("last_update_id") or 0) + 1 if st.get("last_update_id") else 0

    register_bot_commands(token)
    print("=" * 62)
    print(f"  Quant Science Spot v{ver} — Telegram Read-Only Command Bot")
    print("=" * 62)
    print(f"  Mode         : 100% Read-Only (Owner Chat ID Whitelisted)")
    print(f"  Commands     : /status /radar /dca /chart /health /tax /help")
    print(f"  Watchdog     : Aktif setiap {watchdog_interval_sec // 60} menit")
    print("  Stop Bot     : Tekan Ctrl+C")
    print("=" * 62)

    last_wd_check = 0.0
    while True:
        now_m = time.monotonic()
        if now_m - last_wd_check >= watchdog_interval_sec:
            try:
                wd_res = check_and_alert_watchdog(root, token, allowed_chat, version=ver)
                if wd_res.get("alert_dispatched"):
                    print(f"[WATCHDOG] Alert {wd_res['status']} terkirim ke Telegram.")
            except Exception as exc:
                print(f"[WATCHDOG WARN] {exc}")
            last_wd_check = now_m

        try:
            params: dict[str, Any] = {"timeout": 1 if once else poll_timeout, "allowed_updates": ["message"]}
            if offset > 0:
                params["offset"] = offset
            resp = _tg_api_json(token, "getUpdates", params, timeout=(10 if once else poll_timeout + 10))
            for upd in resp.get("result") or []:
                uid = int(upd.get("update_id") or 0)
                if uid >= offset:
                    offset = uid + 1
                    st["last_update_id"] = uid
                    _save_json_atomic(state_path, st)

                msg = upd.get("message") or {}
                chat_id = str((msg.get("chat") or {}).get("id") or "").strip()
                text = str(msg.get("text") or "").strip()
                # STRICT SECURITY: Ignore any message not from the configured owner chat_id
                if chat_id != str(allowed_chat).strip():
                    continue
                if not text:
                    continue

                action = dispatch_command(root, text)
                if action.get("type") == "html":
                    send_html_message(token, allowed_chat, str(action["text"]))
                elif action.get("type") == "photo":
                    send_png_photo(token, allowed_chat, action["png"], caption=str(action.get("caption") or ""))
        except KeyboardInterrupt:
            print("\n[TELEGRAM BOT] Dihentikan dengan aman.")
            break
        except Exception as exc:
            if once:
                print(f"[TELEGRAM BOT WARN] {exc}")
                break
            time.sleep(5)

        if once:
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="Quant Science Read-Only Telegram Command Bot & Cron Watchdog")
    parser.add_argument("--once", action="store_true", help="Process pending commands & watchdog once then exit")
    parser.add_argument("--dry-command", default="", help="Render a command offline in terminal (e.g. '/status')")
    args = parser.parse_args()

    if args.dry_command:
        res = dispatch_command(BASE_DIR, args.dry_command)
        if res.get("type") == "html":
            print(res["text"])
        elif res.get("type") == "photo":
            print(f"[PNG PHOTO READY] {len(res['png'])} bytes — {res.get('caption')}")
        else:
            print("[IGNORED]")
        return

    run_bot_loop(BASE_DIR, once=args.once)


if __name__ == "__main__":
    main()
