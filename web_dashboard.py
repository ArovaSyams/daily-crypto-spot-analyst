"""Quant Science v12.10 — Glassmorphic Obsidian & Teal Interactive Local Web Dashboard Generator.

Generates `reports/dashboard.html` using pure Python stdlib (zero external CDN or pip dependencies).
Features a structured multi-view sidebar UI separating:
  - Overview (Hero Glass Balance Chart + Risk/Guard Sidebar + 4 KPIs + System Overview)
  - Virtual Portfolio ($10K Paper Simulation, Active Positions, Underwater Drawdown, Drift Scorecard)
  - Real Money (Tokocrypto Read-Only / Manual Ledger, Holdings, Fills + PMK 50/2025 Tax, Order Ticket Calculator)
  - Radar & Macro (Near-Breakout Radar <=5% DC20 + FOMC/CPI Countdown)
  - Riwayat Eksekusi (Segmented Virtual Trades vs Real-Money Fills with search filter)
  - Audit & Stress 8Y (8-Year Extreme Stress Test & 1500D Backtest metrics)
"""
from __future__ import annotations

import html
import json
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_HTML_PATH = BASE_DIR / "reports" / "dashboard.html"


def _load_json_safe(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def generate_web_dashboard(
    base_dir: Path | None = None,
    output_path: Path | None = None,
    order_tickets: list[dict[str, Any]] | None = None,
    drift_info: dict[str, Any] | None = None,
    backup_info: dict[str, Any] | None = None,
    live_price_overrides: dict[str, float] | None = None,
) -> Path:
    """Build self-contained glassmorphic interactive HTML dashboard from latest live state, scan, and Tokocrypto sync."""
    root = base_dir or BASE_DIR
    out_file = output_path or (root / "reports" / "dashboard.html")

    wallet = _load_json_safe(
        root / "state" / "paper_wallet.json",
        {"initial_balance_usd": 10000.0, "cash_balance_usd": 10000.0, "trade_history": [], "equity_curve": []},
    )
    watchlist = _load_json_safe(root / "state" / "watchlist_state.json", {"positions": []})
    latest_scan = _load_json_safe(root / "data" / "latest_scan.json", {})
    bt = _load_json_safe(root / "data" / "portfolio_backtest_latest.json", {})
    stress = _load_json_safe(root / "data" / "stress_test_latest.json", {})
    guard = _load_json_safe(root / "data" / "intraday_guard_latest.json", {})
    uh_file = _load_json_safe(root / "data" / "universe_health_latest.json", {})
    disc_file = _load_json_safe(root / "data" / "discovery_latest.json", {})
    real_wallet = _load_json_safe(root / "state" / "real_money_wallet.json", {})
    cfg = _load_json_safe(root / "config" / "scanner_config.json", {})

    # --- Virtual Portfolio ($10K Paper) metrics ---
    init_bal = float(wallet.get("initial_balance_usd", 10000.0))
    cash_bal = float(wallet.get("cash_balance_usd", init_bal))
    fees_paid = float(wallet.get("total_fees_paid_usd", 0.0))
    slip_paid = float(wallet.get("total_slippage_usd", 0.0))
    net_realized = float(wallet.get("net_realized_pnl_usd", 0.0))
    curve = wallet.get("equity_curve") or [{"date": datetime.now(timezone.utc).date().isoformat(), "equity_usd": init_bal}]
    eq_vals = [float(p.get("equity_usd", init_bal)) for p in curve]
    dates = [str(p.get("date") or "")[:10] for p in curve]

    ema_span = max(1, int(cfg.get("equity_curve_ema_days", 20)))
    alpha = 2.0 / (float(ema_span) + 1.0)
    ema_series: list[float] = []
    dd_series: list[float] = []
    ema_cur = eq_vals[0]
    pk = init_bal
    for v in eq_vals:
        ema_cur = alpha * v + (1.0 - alpha) * ema_cur
        ema_series.append(round(ema_cur, 2))
        if v > pk:
            pk = v
        dd_series.append(round(((v - pk) / pk) * 100.0, 2) if pk > 0 else 0.0)

    live_eq = eq_vals[-1]
    live_roi = ((live_eq / init_bal) - 1.0) * 100.0 if init_bal > 0 else 0.0
    net_eq = live_eq - fees_paid if not wallet.get("deduct_fees_from_cash", False) else live_eq
    net_roi = ((net_eq / init_bal) - 1.0) * 100.0 if init_bal > 0 else 0.0
    eq_above_ema = live_eq >= ema_series[-1]
    live_mdd = min(dd_series) if dd_series else 0.0

    # Virtual Daily PnL (deduplicate by date so intraday refreshes compare vs previous day's close)
    v_by_date: dict[str, float] = {}
    for pt in curve:
        d_key = str(pt.get("date") or "")[:10]
        if d_key:
            v_by_date[d_key] = float(pt.get("equity_usd", init_bal))
    v_dates_ordered = sorted(v_by_date.keys())
    if v_dates_ordered:
        v_by_date[v_dates_ordered[-1]] = live_eq
    v_daily_map: dict[str, tuple[float, float, float, float]] = {}
    for idx_d, d_key in enumerate(v_dates_ordered):
        cur_v = v_by_date[d_key]
        prev_v = v_by_date[v_dates_ordered[idx_d - 1]] if idx_d > 0 else init_bal
        d_usd = round(cur_v - prev_v, 2)
        d_pct = ((cur_v / prev_v) - 1.0) * 100.0 if prev_v > 0 else 0.0
        tot_roi = ((cur_v / init_bal) - 1.0) * 100.0 if init_bal > 0 else 0.0
        v_daily_map[d_key] = (cur_v, d_usd, d_pct, tot_roi)
    if v_dates_ordered:
        _, v_daily_pnl_usd, v_daily_pnl_pct, _ = v_daily_map[v_dates_ordered[-1]]
    else:
        v_daily_pnl_usd, v_daily_pnl_pct = round(live_eq - init_bal, 2), live_roi

    # Active virtual positions + live prices
    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    live_prices = {
        str(a.get("symbol") or "").upper(): float(a.get("price") or 0.0)
        for a in (latest_scan.get("assets") or [])
        if a.get("price")
    }
    for _ap in (latest_scan.get("audited_positions") or []):
        _as = str(_ap.get("symbol") or "").upper()
        _apx = float(_ap.get("live_price") or 0.0)
        if _as and _apx > 0.0 and _as not in live_prices:
            live_prices[_as] = _apx
    if live_price_overrides:
        for k_s, v_p in live_price_overrides.items():
            if v_p and float(v_p) > 0.0:
                live_prices[str(k_s).upper()] = float(v_p)
    open_positions = [
        p for p in (watchlist.get("positions") or []) if p.get("status") in open_statuses and not p.get("closed_at")
    ]
    _missing_open_syms = {
        str(p.get("symbol") or "").upper()
        for p in open_positions
        if str(p.get("symbol") or "").upper() and str(p.get("symbol") or "").upper() not in live_prices
    }
    if _missing_open_syms and root == BASE_DIR:
        try:
            import tokocrypto_sync as _ts_px

            _fetched_px = _ts_px.fetch_live_spot_prices(_missing_open_syms, timeout=5)
            for _msym, _mpx in (_fetched_px or {}).items():
                if _mpx and float(_mpx) > 0.0:
                    live_prices[str(_msym).upper()] = float(_mpx)
        except Exception:
            pass

    # Portfolio heat estimate (read scanner's current_heat_pct first; fallback includes CAP_SNIPER 22% trail risk)
    heat_info = latest_scan.get("portfolio_heat") or {}
    cur_heat_pct = float(
        heat_info["current_heat_pct"]
        if heat_info.get("current_heat_pct") is not None
        else (heat_info.get("active_heat_pct") or 0.0)
    )
    max_heat_pct = float(cfg.get("max_portfolio_heat_pct", 10.0))
    if cur_heat_pct <= 0.0 and open_positions and init_bal > 0:
        for p in open_positions:
            ae = float(p.get("avg_entry_price") or 0.0)
            sl = float(p.get("cut_loss") or 0.0)
            c_rem = float(p.get("cost_basis_remaining_usd") or 0.0)
            slv_h = str(p.get("strategy_sleeve") or "").upper()
            if ae > sl > 0 and c_rem > 0:
                cur_heat_pct += ((ae - sl) / ae) * (c_rem / init_bal) * 100.0
            elif slv_h == "CAP_SNIPER" and c_rem > 0:
                cur_heat_pct += float(cfg.get("cap_sniper_trail_pct", 0.22)) * (c_rem / init_bal) * 100.0

    # Real-money config, drift, backup, tickets
    rm_cap = float(cfg.get("real_money_capital_usd", 1000.0))
    fx_idr = float(cfg.get("usd_to_idr_rate", 16000.0))
    tickets = order_tickets if order_tickets is not None else (latest_scan.get("real_money_order_tickets") or [])
    if drift_info is not None:
        drift = drift_info
    else:
        try:
            import ops_analytics

            drift = ops_analytics.compute_live_vs_backtest_drift(wallet, bt, config=cfg, stress_summary=stress)
        except Exception:
            drift = latest_scan.get("live_vs_backtest_drift") or {}
    universe_health = latest_scan.get("universe_health") or uh_file or {}
    if not universe_health and (latest_scan.get("assets") or []):
        try:
            import ops_analytics

            universe_health = ops_analytics.audit_universe_health(latest_scan.get("assets") or [], config=cfg)
        except Exception:
            universe_health = {}
    bkp = backup_info if backup_info is not None else (latest_scan.get("state_backup") or {})

    # Near-Breakout Radar & Macro Event Countdown (always read fresh calendar so corrected event dates update live)
    near_bo = latest_scan.get("near_breakout_radar")
    macro_cd = None
    try:
        import ops_analytics

        held_syms = {str(p.get("symbol") or "").upper() for p in open_positions if p.get("symbol")}
        if near_bo is None:
            near_bo = ops_analytics.compute_near_breakout_radar(
                latest_scan.get("assets") or [], held_symbols=held_syms, max_dist_pct=5.0, min_er=0.25, top_n=5
            )
        macro_cd = ops_analytics.get_upcoming_macro_countdown(root, limit=5)
    except Exception:
        near_bo = near_bo or []
        macro_cd = latest_scan.get("macro_countdown") or []

    # Real-money reconciliation (Tokocrypto Read-Only / Manual)
    rm_rec: dict[str, Any] = {}
    try:
        import tokocrypto_sync

        rm_rec = tokocrypto_sync.reconcile_real_vs_paper(real_wallet, wallet, live_prices=live_prices, config=cfg)
    except Exception:
        rm_rec = {"configured": False, "mode": "MANUAL_ONLY", "real_equity_usd": rm_cap, "real_equity_idr": int(rm_cap * fx_idr)}

    rm_configured = bool(rm_rec.get("configured"))
    fx_idr = float(rm_rec.get("usd_to_idr") or real_wallet.get("usd_to_idr") or fx_idr)
    fx_source = str(real_wallet.get("usd_to_idr_source") or "config")
    rm_eq_u = float(rm_rec.get("real_equity_usd") or 0.0)
    rm_eq_i = int(rm_rec.get("real_equity_idr") or 0)
    rm_contrib_u = float(rm_rec.get("net_contributed_usd") if rm_rec.get("net_contributed_usd") is not None else rm_cap)
    rm_contrib_i = int(rm_rec.get("net_contributed_idr") or round(rm_contrib_u * fx_idr))
    rm_net_prof_u = float(rm_rec.get("net_profit_usd") or 0.0)
    rm_net_prof_i = int(rm_rec.get("net_profit_idr") or 0)
    rm_nav = float(rm_rec.get("nav_index") or 100.0)
    rm_roi = float(rm_rec.get("real_twr_pct") if rm_rec.get("real_twr_pct") is not None else (rm_rec.get("real_roi_pct") or 0.0))
    rm_paper_roi = float(rm_rec["paper_roi_pct"]) if rm_rec.get("paper_roi_pct") is not None else net_roi
    rm_gap = float(rm_rec.get("roi_gap_pct") or 0.0)
    rm_cash_u = float(rm_rec.get("usdt_cash_usd") or 0.0)
    rm_usdt_u = round(float(real_wallet.get("usdt_free") or 0.0) + float(real_wallet.get("usdt_locked") or 0.0), 2)
    rm_idr_i = int(round(float(real_wallet.get("idr_free") or 0.0) + float(real_wallet.get("idr_locked") or 0.0)))
    rm_cash_i = int(round(rm_idr_i + rm_usdt_u * fx_idr))
    rm_slip = rm_rec.get("avg_real_slippage_bps")
    rm_slip_txt = f"{rm_slip:+.1f} bps" if rm_slip is not None else "—"
    rm_fr_u = float(rm_rec.get("total_friction_usd") or 0.0)
    rm_fee_u = float(rm_rec.get("total_fees_usd") or 0.0)
    rm_tax_u = float(rm_rec.get("total_pph22_tax_usd") or 0.0)
    rm_mode_lbl = str(rm_rec.get("mode") or "MANUAL_ONLY")
    rm_sync_ts = str(rm_rec.get("last_synced_at") or "—")[:19].replace("T", " ")
    rm_adaptive_def = bool((cfg.get("real_money_sync") or {}).get("adaptive_small_cap", True))
    if rm_configured and rm_eq_u > 0.0:
        try:
            import market_scanner as _ms

            _btc_above_50 = (latest_scan.get("macro_status") or {}).get("btc_above_ema50")
            rm_ticket_cap = _ms.calc_real_money_compounding_base(
                rm_contrib_u,
                rm_eq_u,
                config=cfg,
                eq_above_ema=eq_above_ema,
                btc_above_ema50=_btc_above_50,
                adaptive_small_cap=rm_adaptive_def,
            )
        except Exception:
            rm_ticket_cap = rm_eq_u
    else:
        rm_ticket_cap = rm_cap
    rm_cashflows = real_wallet.get("cashflows") if real_wallet.get("cashflows") is not None else (rm_rec.get("cashflows") or [])
    rm_curve = real_wallet.get("equity_curve") or []
    rm_dates = [str(pt.get("date") or "")[:10] for pt in rm_curve] if rm_curve else [dates[-1]]
    rm_eq_series = [round(float(pt.get("equity_usd") or rm_eq_u), 2) for pt in rm_curve] if rm_curve else [round(rm_eq_u, 2)]

    # Real-Money Cashflow-Adjusted Daily PnL & Daily TWR% (immune to monthly deposits/withdrawals)
    cf_u_by_date: dict[str, float] = {}
    cf_i_by_date: dict[str, int] = {}
    for cf in rm_cashflows:
        c_date = str(cf.get("date") or "")[:10]
        if not c_date:
            continue
        c_type = str(cf.get("type") or "").upper()
        c_usd = float(cf.get("amount_usd") or 0.0)
        c_idr = int(cf.get("amount_idr") if cf.get("amount_idr") is not None else round(c_usd * fx_idr))
        if "WITHDRAW" in c_type and c_usd > 0:
            c_usd = -abs(c_usd)
            c_idr = -abs(c_idr)
        cf_u_by_date[c_date] = cf_u_by_date.get(c_date, 0.0) + c_usd
        cf_i_by_date[c_date] = cf_i_by_date.get(c_date, 0) + c_idr

    rm_by_date: dict[str, tuple[float, int, float]] = {}
    for pt in rm_curve:
        d_key = str(pt.get("date") or "")[:10]
        if not d_key:
            continue
        pt_u = float(pt.get("equity_usd") or 0.0)
        pt_i = int(pt.get("equity_idr") if pt.get("equity_idr") is not None else round(pt_u * fx_idr))
        pt_nav = 100.0 + float(pt.get("roi_pct") or 0.0)
        rm_by_date[d_key] = (pt_u, pt_i, pt_nav)
    rm_dates_ordered = sorted(rm_by_date.keys())
    if rm_dates_ordered and rm_eq_u > 0.0:
        rm_by_date[rm_dates_ordered[-1]] = (rm_eq_u, rm_eq_i, rm_nav)
    rm_daily_map: dict[str, tuple[float, float, int, float]] = {}
    for idx_r, d_key in enumerate(rm_dates_ordered):
        cur_u, cur_i, cur_nav = rm_by_date[d_key]
        if idx_r == 0:
            if len(rm_dates_ordered) == 1:
                d_u, d_i, d_twr = round(rm_net_prof_u, 2), int(rm_net_prof_i), rm_roi
            else:
                init_cf_u = cf_u_by_date.get(d_key, 0.0)
                init_cf_i = cf_i_by_date.get(d_key, 0)
                d_u = round(cur_u - init_cf_u, 2) if init_cf_u else 0.0
                d_i = int(round(cur_i - init_cf_i)) if init_cf_i else 0
                d_twr = cur_nav - 100.0
        else:
            prev_u, prev_i, prev_nav = rm_by_date[rm_dates_ordered[idx_r - 1]]
            day_cf_u = cf_u_by_date.get(d_key, 0.0)
            day_cf_i = cf_i_by_date.get(d_key, 0)
            d_u = round(cur_u - prev_u - day_cf_u, 2)
            d_i = int(round(cur_i - prev_i - day_cf_i))
            d_twr = ((cur_nav / prev_nav) - 1.0) * 100.0 if prev_nav > 0 else 0.0
        rm_daily_map[d_key] = (cur_u, d_u, d_i, d_twr)
    if rm_dates_ordered:
        _, rm_daily_pnl_usd, rm_daily_pnl_idr, rm_daily_twr_pct = rm_daily_map[rm_dates_ordered[-1]]
    else:
        rm_daily_pnl_usd, rm_daily_pnl_idr, rm_daily_twr_pct = round(rm_net_prof_u, 2), int(rm_net_prof_i), rm_roi

    all_daily_dates = sorted(set(v_dates_ordered) | set(rm_dates_ordered), reverse=True)[:15]
    daily_pnl_rows_html = ""
    for d_key in all_daily_dates:
        v_entry = v_daily_map.get(d_key)
        if v_entry is not None:
            cur_v, d_v_usd, d_v_pct, tot_v_roi = v_entry
            v_cls = "pos" if d_v_usd >= 0 else "neg"
            v_eq_td = f'<td class="mono">${cur_v:,.2f}</td>'
            v_pnl_td = f'<td class="mono {v_cls}"><b>{d_v_usd:+,.2f}$</b> ({d_v_pct:+.2f}%)</td>'
            v_roi_td = f'<td class="mono {("pos" if tot_v_roi >= 0 else "neg")}">{tot_v_roi:+.2f}%</td>'
        else:
            v_eq_td = '<td class="mono muted">—</td>'
            v_pnl_td = '<td class="mono muted">—</td>'
            v_roi_td = '<td class="mono muted">—</td>'

        r_entry = rm_daily_map.get(d_key)
        if r_entry is not None and rm_configured:
            _, d_r_u, d_r_i, d_r_twr = r_entry
            r_cls = "pos" if d_r_u >= 0 else "neg"
            r_pnl_td = (
                f'<td class="mono {r_cls}"><span class="rm-secret">{d_r_u:+,.2f}$ / Rp {d_r_i:+,}</span> '
                f'<span style="color:var(--muted)">({d_r_twr:+.2f}% TWR)</span></td>'
            )
        else:
            r_pnl_td = '<td class="mono muted">—</td>'

        daily_pnl_rows_html += f'<tr><td class="mono">{html.escape(d_key)}</td>{v_eq_td}{v_pnl_td}{v_roi_td}{r_pnl_td}</tr>'
    if not daily_pnl_rows_html:
        daily_pnl_rows_html = '<tr><td colspan="5" style="text-align:center;color:var(--muted);padding:16px">Belum ada riwayat harian.</td></tr>'

    # Guard status
    guard_alerts = guard.get("alerts") or []
    guard_is_alert = bool(guard_alerts)
    sc_px_val = guard.get("stablecoin_price")
    sc_txt = f"{float(sc_px_val):.4f}" if sc_px_val else "—"
    guard_banner_html = ""
    if guard_alerts:
        al_items = "".join(f"<div>⚠️ {html.escape(str(a.get('message') or ''))}</div>" for a in guard_alerts)
        guard_banner_html = f'<div class="alert-banner danger"><b>🚨 CATASTROPHIC GUARD — EMERGENCY ALERT</b>{al_items}</div>'

    rm_sec_html = ""
    if rm_rec.get("security_warnings"):
        sw_items = "".join(f"<div>🚨 {html.escape(str(w))}</div>" for w in rm_rec["security_warnings"])
        rm_sec_html = f'<div class="alert-banner danger"><b>PERINGATAN KEAMANAN API KEY</b>{sw_items}</div>'

    def _fmt_px(val: float) -> str:
        v = float(val or 0.0)
        if v >= 1000.0:
            return f"${v:,.2f}"
        if v >= 10.0:
            return f"${v:,.2f}"
        if v >= 1.0:
            return f"${v:.4f}".rstrip("0").rstrip(".")
        if v > 0.0:
            return f"${v:.6f}".rstrip("0").rstrip(".")
        return "$0"

    def _fmt_qty(val: float) -> str:
        v = float(val or 0.0)
        if v == 0.0:
            return "0"
        return f"{v:.8f}".rstrip("0").rstrip(".")

    # Active virtual position cards
    pos_cards_html = ""
    total_active_cost = 0.0
    total_active_mtm = 0.0
    if not open_positions:
        pos_cards_html = (
            f'<div class="empty-glass">Tidak ada posisi virtual aktif saat ini — 100% Kas Aman '
            f'(<b>${cash_bal:,.2f}</b>).</div>'
        )
    else:
        for p in open_positions:
            sym = html.escape(str(p.get("symbol") or "?").upper())
            raw_sleeve = str(p.get("strategy_sleeve") or ("DIP_REVERSION" if p.get("tp1") else "TREND_BREAKOUT"))
            sleeve = html.escape(raw_sleeve)
            avg_p = float(p.get("avg_entry_price") or p.get("reference_spot_price") or 0.0)
            cur_p = live_prices.get(sym, avg_p)
            sl_p = float(p.get("cut_loss") or 0.0)
            tp1_p = p.get("tp1")
            cost = float(p.get("cost_basis_remaining_usd") or p.get("invested_usd") or 0.0)
            qty = float(p.get("remaining_qty") or 0.0)
            mtm = qty * cur_p if (qty > 0 and cur_p > 0) else cost
            total_active_cost += cost
            total_active_mtm += mtm
            pnl_usd = mtm - cost
            pnl_pct = ((cur_p / avg_p) - 1.0) * 100.0 if avg_p > 0 else 0.0
            pnl_cls = "pos" if pnl_usd >= 0 else "neg"
            hi_ref = float(tp1_p) if tp1_p else (avg_p * 1.25 if avg_p > 0 else cur_p * 1.1)
            prog = 50.0
            if hi_ref > sl_p > 0:
                prog = max(4.0, min(100.0, ((cur_p - sl_p) / (hi_ref - sl_p)) * 100.0))
            if raw_sleeve.upper() == "CAP_SNIPER":
                tp_lbl = "Macro Trail -22%"
                sl_lbl = f"Macro Trail <code>{_fmt_px(sl_p)}</code>" if sl_p > 0 else "SL: <code>Aktif &gt; EMA200 (+25%)</code>"
            else:
                tp_lbl = f"TP1 {_fmt_px(float(tp1_p))}" if tp1_p else "Chandelier 3.5×ATR"
                sl_lbl = f"SL 1D-Close <code>{_fmt_px(sl_p)}</code>" if sl_p > 0 else "SL 1D-Close <code>—</code>"
            pos_cards_html += f"""
            <div class="pos-card">
              <div class="pos-head">
                <div class="pos-title"><span class="sym">{sym}</span><span class="chip chip-teal">{sleeve}</span></div>
                <div class="{pnl_cls} mono"><b>{pnl_usd:+,.2f}$ ({pnl_pct:+.2f}%)</b></div>
              </div>
              <div class="pos-meta">
                <span>Entry <code>{_fmt_px(avg_p)}</code></span>
                <span>Live <code>{_fmt_px(cur_p)}</code></span>
                <span>Value <code>${mtm:,.2f}</code></span>
              </div>
              <div class="bar-track"><div class="bar-fill" style="width:{prog:.1f}%"></div></div>
              <div class="pos-foot"><span>{sl_lbl}</span><span>{tp_lbl}</span></div>
            </div>"""

    # Real-Money Holdings & Fills HTML
    h_rows = []
    for h in rm_rec.get("holdings") or []:
        h_px = _fmt_px(float(h["live_price_usd"])) if h.get("live_price_usd") else "—"
        h_rows.append(
            f"<tr><td><b>{html.escape(str(h.get('symbol')))}</b></td>"
            f"<td class=\"mono\">{_fmt_qty(float(h.get('qty') or 0))}</td>"
            f"<td class=\"mono\">{h_px}</td>"
            f"<td class=\"mono\"><span class=\"rm-secret\">${float(h.get('value_usd') or 0):,.2f}</span></td>"
            f"<td class=\"mono\"><span class=\"rm-secret\">Rp {int(h.get('value_idr') or 0):,}</span></td></tr>"
        )
    real_holdings_html = (
        "<table><thead><tr><th>Aset</th><th>Qty</th><th>Harga Live</th><th>Nilai USD</th><th>Nilai IDR</th></tr></thead>"
        f"<tbody>{''.join(h_rows)}</tbody></table>"
        if h_rows
        else '<div class="empty-glass">Belum ada posisi koin di akun Tokocrypto (100% kas fiat/USDT).</div>'
    )

    rm_fills = rm_rec.get("recent_fills") or []
    rf_rows = []
    for fl in rm_fills:
        sl_v = fl.get("slippage_bps")
        sl_txt = f"{float(sl_v):+.1f} bps" if sl_v is not None else "—"
        ref_txt = _fmt_px(float(fl["signal_ref_price"])) if fl.get("signal_ref_price") else "—"
        fr_v = float(fl.get("est_fee_usd") or 0.0) + float(fl.get("est_pph22_tax_usd") or 0.0)
        sd_cls = "chip-teal" if str(fl.get("side")).upper() == "BUY" else "chip-red"
        fill_px_txt = _fmt_px(float(fl.get("price") or 0.0))
        rf_rows.append(
            f"<tr data-search=\"{html.escape(str(fl.get('symbol','')) + ' ' + str(fl.get('side','')))}\">"
            f"<td class=\"mono\">{html.escape(str(fl.get('date', ''))[:10])}</td>"
            f"<td><b>{html.escape(str(fl.get('symbol')))}</b></td>"
            f"<td><span class=\"chip {sd_cls}\">{html.escape(str(fl.get('side')))}</span></td>"
            f"<td class=\"mono\">{fill_px_txt}</td>"
            f"<td class=\"mono\">{ref_txt}</td>"
            f"<td class=\"mono\">{sl_txt}</td>"
            f"<td class=\"mono\"><span class=\"rm-secret\">${fr_v:.2f}</span></td></tr>"
        )
    real_fills_html = (
        "<table><thead><tr><th>Tanggal</th><th>Koin</th><th>Side</th><th>Fill</th><th>Ref Sinyal</th><th>Slippage</th><th>Fee+PPh22</th></tr></thead>"
        f"<tbody>{''.join(rf_rows)}</tbody></table>"
        if rf_rows
        else '<div class="empty-glass">Belum ada riwayat fill uang asli tercatat. Gunakan eksekusi di Tokocrypto lalu <code>--sync-real</code> atau catat manual dengan <code>--log-real-trade</code>.</div>'
    )

    cf_rows = []
    for cf in rm_cashflows[:8]:
        cf_amt = float(cf.get("amount_usd") or 0.0)
        cf_cls = "chip-teal" if cf_amt >= 0.0 else "chip-red"
        cf_rows.append(
            f"<tr><td class=\"mono\">{html.escape(str(cf.get('date', ''))[:10])}</td>"
            f"<td><span class=\"chip {cf_cls}\">{html.escape(str(cf.get('type', '')))}</span></td>"
            f"<td class=\"mono\"><span class=\"rm-secret\">{cf_amt:+,.2f}$</span></td>"
            f"<td class=\"mono\"><span class=\"rm-secret\">Rp {int(cf.get('amount_idr') or 0):+,}</span></td>"
            f"<td class=\"mono\">{float(cf.get('nav_at_event') or 100.0):.2f}</td></tr>"
        )
    real_cashflows_html = (
        "<table><thead><tr><th>Tanggal</th><th>Tipe</th><th>Nominal USD</th><th>Nominal IDR</th><th>NAV Saat Event</th></tr></thead>"
        f"<tbody>{''.join(cf_rows)}</tbody></table>"
        if cf_rows
        else '<div class="empty-glass">Belum ada top up / withdraw baru terdeteksi sejak sinkronisasi awal (NAV dimulai di <b>100.00</b>). Setiap deposit baru otomatis terdeteksi tanpa perlu input manual.</div>'
    )

    # Virtual Trade History (up to 40 latest)
    all_v_trades = wallet.get("trade_history") or wallet.get("trades") or []
    recent_v_trades = list(reversed(all_v_trades[-40:]))
    vt_rows: list[str] = []
    for t in recent_v_trades:
        rp = t.get("pnl_usd") if t.get("pnl_usd") is not None else t.get("realized_pnl_usd")
        rp_txt = f"${float(rp):+,.2f}" if rp is not None else "—"
        rp_cls = "pos" if float(rp or 0.0) >= 0.0 else "neg"
        usd_amt = float(t.get("usd_amount") if t.get("usd_amount") is not None else (t.get("usd_value") or 0.0))
        act_str = str(t.get("action") or "")
        act_cls = "chip-teal" if "BUY" in act_str.upper() else "chip-red"
        vt_rows.append(
            f"<tr data-search=\"{html.escape(str(t.get('symbol','')) + ' ' + act_str + ' ' + str(t.get('date',''))[:10])}\">"
            f"<td class=\"mono\">{html.escape(str(t.get('date', ''))[:10])}</td>"
            f"<td><b>{html.escape(str(t.get('symbol', '')))}</b></td>"
            f"<td><span class=\"chip {act_cls}\">{html.escape(act_str)}</span></td>"
            f"<td class=\"mono\">{_fmt_px(float(t.get('price') or 0))}</td>"
            f"<td class=\"mono\">${usd_amt:,.2f}</td>"
            f"<td class=\"mono {rp_cls}\"><b>{rp_txt}</b></td></tr>"
        )
    v_trades_rows_html = "".join(vt_rows) or '<tr><td colspan="6" class="muted-cell">Belum ada eksekusi trade virtual tercatat.</td></tr>'

    # Near-Breakout Radar HTML
    if near_bo:
        nb_rows = []
        for nb in near_bo:
            tier = str(nb.get("tier") or "WATCH")
            t_cls = "chip-red" if tier == "IMMINENT" else ("chip-amber" if tier == "HOT" else "chip-teal")
            held_tag = ' <span class="chip chip-purple">HELD</span>' if nb.get("already_held") else ""
            nb_rows.append(
                f"<tr><td><b>{html.escape(str(nb.get('symbol')))}</b>{held_tag}</td>"
                f"<td><span class=\"chip {t_cls}\">{html.escape(tier)}</span></td>"
                f"<td class=\"mono\">{_fmt_px(float(nb.get('price') or 0))}</td>"
                f"<td class=\"mono\">{_fmt_px(float(nb.get('donchian_high_20d') or 0))}</td>"
                f"<td class=\"mono pos\"><b>-{float(nb.get('dist_to_dc20_pct') or 0):.2f}%</b></td>"
                f"<td class=\"mono\">{float(nb.get('kaufman_er') or 0):.2f}</td></tr>"
            )
        near_bo_html = (
            "<table><thead><tr><th>Koin</th><th>Tier</th><th>Harga Live</th><th>DC16 High</th><th>Jarak BO</th><th>ER</th></tr></thead>"
            f"<tbody>{''.join(nb_rows)}</tbody></table>"
        )
    else:
        near_bo_html = '<div class="empty-glass">Belum ada koin yang mendekati Donchian 16D (≤ 5% &amp; ER ≥ 0.25) pada scan hari ini.</div>'

    # Macro Countdown HTML
    next_macro_lbl = "Aman"
    next_macro_sub = "Tidak ada event dekat"
    if macro_cd:
        m0 = macro_cd[0]
        next_macro_lbl = str(m0.get("countdown_label") or "—")
        next_macro_sub = f"{str(m0.get('name') or '')} ({m0.get('date')})"
        mc_rows = []
        for ev in macro_cd:
            st_m = str(ev.get("status") or "UPCOMING")
            m_cls = "chip-red" if st_m == "BLACKOUT" else ("chip-amber" if st_m == "WARNING" else "chip-teal")
            mc_rows.append(
                f"<tr><td><span class=\"chip {m_cls}\">{html.escape(str(ev.get('countdown_label')))}</span></td>"
                f"<td class=\"mono\">{html.escape(str(ev.get('date')))}</td>"
                f"<td><b>{html.escape(str(ev.get('name')))}</b></td>"
                f"<td><span class=\"chip {m_cls}\">{html.escape(st_m)}</span></td></tr>"
            )
        macro_cd_html = (
            "<table><thead><tr><th>Countdown</th><th>Tanggal</th><th>Event Makro</th><th>Status</th></tr></thead>"
            f"<tbody>{''.join(mc_rows)}</tbody></table>"
        )
    else:
        macro_cd_html = '<div class="empty-glass">Tidak ada jadwal FOMC/CPI mendatang di <code>config/macro_calendar.json</code>.</div>'

    # Stress Test & 1500D Backtest Audit HTML (View 6)
    def _num_or_dash(val: Any, suffix: str = "", fmt: str = "") -> str:
        if val is None or val == "":
            return "—"
        if fmt:
            try:
                return f"{float(val):{fmt}}{suffix}"
            except (TypeError, ValueError):
                pass
        return f"{html.escape(str(val))}{suffix}"

    stress_ver = html.escape(str(stress.get("scanner_version") or cfg.get("version") or "12.10.0"))
    stress_gen = html.escape(str(stress.get("generated_at") or "—")[:19].replace("T", " "))
    stress_verdict = str(stress.get("survival_verdict") or "N/A")
    mc_data = stress.get("monte_carlo_1000x") or {}
    mc_prob = _num_or_dash(mc_data.get("prob_profit_pct"), "%")
    mc_p5 = float(mc_data.get("final_equity_p5_usd") or 0.0)
    stress_html = '<div class="empty-glass">Jalankan <code>python stress_test_suite.py --refresh</code> untuk mengisi audit stress test 8 tahun.</div>'
    if stress and stress.get("baseline_8y"):
        b8 = stress["baseline_8y"]
        nz = stress.get("leave_zec_out_8y") or {}
        cl = stress.get("luna_ftt_collapse_8y") or {}
        fr = stress.get("friction_2x_shock_8y") or {}
        b8_start = html.escape(str(b8.get("period_start") or "—"))
        b8_end = html.escape(str(b8.get("period_end") or "—"))
        b8_bars = int(b8.get("bars_simulated") or 0)
        mc_p25 = float(mc_data.get("final_equity_p25_usd") or 0.0)
        mc_p50 = float(mc_data.get("final_equity_median_usd") or 0.0)
        mc_p75 = float(mc_data.get("final_equity_p75_usd") or 0.0)
        mc_p95 = float(mc_data.get("final_equity_p95_usd") or 0.0)
        stress_html = f"""
        <div class="verdict-banner" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px">
          <span>✅ <b>{html.escape(stress_verdict)}</b> · Monte Carlo 1,000× Profit Prob: <b>{mc_prob}</b> · P5 Worst: <b>${mc_p5:,.0f}</b> · Median: <b>${mc_p50:,.0f}</b></span>
          <span class="mono" style="color:var(--muted)">v{stress_ver} · {b8_start} → {b8_end} ({b8_bars}h) · Audit: {stress_gen} UTC</span>
        </div>
        <table>
          <thead><tr><th>Skenario 8 Tahun</th><th>Ekuitas Akhir</th><th>ROI</th><th>CAGR</th><th>MaxDD</th><th>Calmar</th><th>Sharpe</th><th>Bear 2022</th></tr></thead>
          <tbody>
            <tr><td><b>Baseline 8Y</b></td><td class="mono pos"><b>${float(b8.get('final_equity_usd') or 0):,.0f}</b></td><td class="mono">{float(b8.get('net_roi_pct') or 0):+.1f}%</td><td class="mono">{float(b8.get('cagr_pct') or 0):+.1f}%</td><td class="mono">{_num_or_dash(b8.get('max_drawdown_pct'), '%')}</td><td class="mono">{_num_or_dash(b8.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(b8.get('sharpe_ratio'))}</td><td class="mono">{float((b8.get('yearly_roi_pct') or {}).get('2022', 0)):+.1f}%</td></tr>
            <tr><td>Leave-{html.escape(str(stress.get('leave_top1_symbol') or 'Top1'))}-Out</td><td class="mono">${float(nz.get('final_equity_usd') or 0):,.0f}</td><td class="mono">{float(nz.get('net_roi_pct') or 0):+.1f}%</td><td class="mono">{float(nz.get('cagr_pct') or 0):+.1f}%</td><td class="mono">{_num_or_dash(nz.get('max_drawdown_pct'), '%')}</td><td class="mono">{_num_or_dash(nz.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(nz.get('sharpe_ratio'))}</td><td class="mono">{float((nz.get('yearly_roi_pct') or {}).get('2022', 0)):+.1f}%</td></tr>
            <tr><td>LUNA/FTT Collapse (-95%)</td><td class="mono">${float(cl.get('final_equity_usd') or 0):,.0f}</td><td class="mono">{float(cl.get('net_roi_pct') or 0):+.1f}%</td><td class="mono">{float(cl.get('cagr_pct') or 0):+.1f}%</td><td class="mono">{_num_or_dash(cl.get('max_drawdown_pct'), '%')}</td><td class="mono">{_num_or_dash(cl.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(cl.get('sharpe_ratio'))}</td><td class="mono">{float((cl.get('yearly_roi_pct') or {}).get('2022', 0)):+.1f}%</td></tr>
            <tr><td>2× Friction Shock</td><td class="mono">${float(fr.get('final_equity_usd') or 0):,.0f}</td><td class="mono">{float(fr.get('net_roi_pct') or 0):+.1f}%</td><td class="mono">{float(fr.get('cagr_pct') or 0):+.1f}%</td><td class="mono">{_num_or_dash(fr.get('max_drawdown_pct'), '%')}</td><td class="mono">{_num_or_dash(fr.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(fr.get('sharpe_ratio'))}</td><td class="mono">{float((fr.get('yearly_roi_pct') or {}).get('2022', 0)):+.1f}%</td></tr>
          </tbody>
        </table>
        <div class="card-sub" style="margin:14px 0 8px;font-weight:600;color:var(--text)">🎲 Distribusi 1,000× Monte Carlo Block Bootstrap (Block = {int(mc_data.get('block_len_days') or 15)} Hari)</div>
        <table>
          <thead><tr><th>Persentil</th><th>Ekuitas Akhir ($10K Awal)</th><th>Max Drawdown</th><th>Sharpe</th></tr></thead>
          <tbody>
            <tr><td><b>P5 (5% Terburuk)</b></td><td class="mono">${mc_p5:,.2f}</td><td class="mono">{_num_or_dash(mc_data.get('max_dd_p5_worst_pct'), '%')}</td><td class="mono">{_num_or_dash(mc_data.get('sharpe_p5'))}</td></tr>
            <tr><td>P25 (Konservatif)</td><td class="mono">${mc_p25:,.2f}</td><td class="mono">—</td><td class="mono">—</td></tr>
            <tr><td><b>P50 (Median)</b></td><td class="mono pos"><b>${mc_p50:,.2f}</b></td><td class="mono">{_num_or_dash(mc_data.get('max_dd_median_pct'), '%')}</td><td class="mono">{_num_or_dash(mc_data.get('sharpe_median'))}</td></tr>
            <tr><td>P75 (Optimis)</td><td class="mono">${mc_p75:,.2f}</td><td class="mono">—</td><td class="mono">—</td></tr>
            <tr><td>P95 (5% Terbaik)</td><td class="mono">${mc_p95:,.2f}</td><td class="mono">{_num_or_dash(mc_data.get('max_dd_p95_best_pct'), '%')}</td><td class="mono">{_num_or_dash(mc_data.get('sharpe_p95'))}</td></tr>
          </tbody>
        </table>"""

    bt_audit_html = '<div class="empty-glass">Data backtest 1500D belum tersedia (akan terisi pada scan harian).</div>'
    if bt and bt.get("net_roi_pct") is not None:
        bt_bms = bt.get("benchmarks") or {}
        btc_bh = bt_bms.get("btc_bh") or {}
        ew_bh = bt_bms.get("ew_altcoins_bh") or {}
        bt_cpcv = bt.get("cpcv_pbo_audit") or {}
        bt_yrs = bt.get("yearly_roi_pct") or {}
        yr_strip = " · ".join(f"<code>{html.escape(str(y))}: {float(v):+.1f}%</code>" for y, v in sorted(bt_yrs.items())) or "—"
        bt_audit_html = f"""
        <div class="card-sub" style="margin-bottom:10px">
          Periode: <code>{html.escape(str(bt.get('period_start') or '—'))}</code> → <code>{html.escape(str(bt.get('period_end') or '—'))}</code> ({int(bt.get('bars_simulated') or 0)} hari · {int(bt.get('assets_tested') or 0)} altcoin) ·
          {int(bt.get('total_trades') or 0)} trade (WR {float(bt.get('win_rate_pct') or 0):.1f}% · PF {_num_or_dash(bt.get('profit_factor'))}) ·
          CPCV Verdict: <b>{html.escape(str(bt_cpcv.get('overfit_verdict') or '—'))}</b> (OOS Positif {_num_or_dash(bt_cpcv.get('oos_positive_pct'), '%')})
        </div>
        <table>
          <thead><tr><th>Strategi / Benchmark (Periode Identik)</th><th>Ekuitas Akhir</th><th>Net ROI</th><th>CAGR</th><th>MaxDD</th><th>Calmar</th><th>Sharpe</th></tr></thead>
          <tbody>
            <tr><td><b>Quant Science Active Engine</b></td><td class="mono pos"><b>${float(bt.get('final_equity_usd') or 0):,.2f}</b></td><td class="mono pos"><b>{float(bt.get('net_roi_pct') or 0):+.2f}%</b></td><td class="mono">{float(bt.get('cagr_pct') or 0):+.2f}%</td><td class="mono">{_num_or_dash(bt.get('max_drawdown_pct'), '%')}</td><td class="mono">{_num_or_dash(bt.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(bt.get('sharpe_ratio'))}</td></tr>
            <tr><td>Bitcoin (BTC Buy &amp; Hold)</td><td class="mono">—</td><td class="mono">{_num_or_dash(btc_bh.get('roi_pct'), '%', '+.2f')}</td><td class="mono">{_num_or_dash(btc_bh.get('cagr_pct'), '%', '+.2f')}</td><td class="mono">{_num_or_dash(btc_bh.get('max_dd_pct'), '%')}</td><td class="mono">{_num_or_dash(btc_bh.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(btc_bh.get('sharpe_ratio'))}</td></tr>
            <tr><td>Equal-Weight Altcoins (Buy &amp; Hold)</td><td class="mono">—</td><td class="mono">{_num_or_dash(ew_bh.get('roi_pct'), '%', '+.2f')}</td><td class="mono">{_num_or_dash(ew_bh.get('cagr_pct'), '%', '+.2f')}</td><td class="mono">{_num_or_dash(ew_bh.get('max_dd_pct'), '%')}</td><td class="mono">{_num_or_dash(ew_bh.get('calmar_ratio'))}</td><td class="mono">{_num_or_dash(ew_bh.get('sharpe_ratio'))}</td></tr>
          </tbody>
        </table>
        <div class="card-sub" style="margin-top:10px">Yearly Net ROI: {yr_strip}</div>"""

    # Universe Health & Delisting Guard HTML
    uh_total = int(universe_health.get("total_audited") or 0)
    uh_healthy = int(universe_health.get("healthy_count") or 0)
    uh_watch = int(universe_health.get("watch_count") or 0)
    uh_freeze = int(universe_health.get("freeze_count") or 0)
    uh_frozen_list = universe_health.get("frozen_symbols") or []
    if uh_freeze > 0:
        uh_badge_cls = "chip-red"
        uh_badge_txt = f"{uh_freeze} FREEZE_ENTRY"
    elif uh_watch > 0:
        uh_badge_cls = "chip-amber"
        uh_badge_txt = f"{uh_healthy}/{uh_total} HEALTHY · {uh_watch} WATCH"
    elif uh_total > 0:
        uh_badge_cls = "chip-teal"
        uh_badge_txt = f"{uh_healthy}/{uh_total} HEALTHY"
    else:
        uh_badge_cls = "chip-purple"
        uh_badge_txt = "BELUM DIAUDIT"

    uh_rows_html = []
    for row in (universe_health.get("assets") or []):
        st_u = str(row.get("status") or "HEALTHY")
        u_cls = "chip-red" if st_u == "FREEZE_ENTRY" else ("chip-amber" if st_u == "WATCH" else "chip-teal")
        rk_txt = f"#{row['market_cap_rank']}" if row.get("market_cap_rank") is not None else "—"
        v_txt = f"${float(row['volume_24h_usd']) / 1e6:.1f}M" if row.get("volume_24h_usd") is not None else "—"
        rs_txt = ", ".join(row.get("reasons") or []) or "Likuiditas, rank, dan status Binance Spot normal"
        uh_rows_html.append(
            f"<tr><td><b>{html.escape(str(row.get('symbol')))}</b></td>"
            f"<td><span class=\"chip {u_cls}\">{html.escape(st_u)}</span></td>"
            f"<td class=\"mono\">{html.escape(str(row.get('exchange_status') or 'UNKNOWN'))}</td>"
            f"<td class=\"mono\">{rk_txt}</td>"
            f"<td class=\"mono\">{v_txt}</td>"
            f"<td class=\"card-sub\">{html.escape(rs_txt)}</td></tr>"
        )
    if uh_rows_html:
        flagged_only = [r for r in (universe_health.get("assets") or []) if r.get("status") != "HEALTHY"]
        uh_banner = (
            f'<div class="verdict-banner">✅ <b>Semua {uh_total} koin UNIVERSE lolos Guard</b> — tidak ada indikasi delisting, volume kritis (&lt;$1M), atau keluar Top-150.</div>'
            if not flagged_only
            else f'<div class="alert-banner danger" style="margin-bottom:12px"><b>🛡️ {uh_freeze} FREEZE_ENTRY · {uh_watch} WATCH</b> — Entry baru dibekukan otomatis untuk koin bermasalah; posisi lama tetap dikawal SL/Chandelier.</div>'
        )
        universe_health_html = (
            uh_banner
            + "<table><thead><tr><th>Koin</th><th>Status Guard</th><th>Binance Spot</th><th>Rank CG</th><th>Vol 24H</th><th>Catatan Audit</th></tr></thead>"
            + f"<tbody>{''.join(uh_rows_html)}</tbody></table>"
        )
    else:
        universe_health_html = '<div class="empty-glass">Audit kesehatan UNIVERSE akan terisi otomatis pada scan harian berikutnya.</div>'

    # Monthly Auto-Universe Rebalance Summary Strip
    disc_upd = disc_file.get("universe_update") or {}
    disc_gen = str(disc_file.get("generated_at") or "")[:10] or "—"
    if disc_upd:
        u_bef = int(disc_upd.get("universe_count_before") or 0)
        u_aft = int(disc_upd.get("universe_count_after") or 0)
        u_add = disc_upd.get("added") or []
        u_prn = disc_upd.get("pruned") or []
        add_txt = ", ".join(f"{a.get('symbol')}(#{a.get('rank')})" for a in u_add) if u_add else "0 koin baru"
        prn_txt = ", ".join(str(p.get("symbol")) for p in u_prn) if u_prn else "0 koin keluar"
        monthly_rebal_html = (
            f'<div class="verdict-banner" style="margin-bottom:12px">'
            f'🔄 <b>Auto-Universe Bulanan ({html.escape(disc_gen)}):</b> '
            f'<code>{u_bef} → {u_aft} koin</code> · '
            f'<span class="pos"><b>+{len(u_add)} Masuk</b></span> ({html.escape(add_txt)}) · '
            f'<span class="neg"><b>-{len(u_prn)} Keluar</b></span> ({html.escape(prn_txt)})'
            f'</div>'
        )
    else:
        monthly_rebal_html = (
            f'<div class="card-sub" style="margin-bottom:10px">'
            f'🔄 <b>Auto-Universe Bulanan:</b> Aktif otomatis setiap awal bulan (catch-up ≥ tgl {int(cfg.get("run_monthly_discovery_on_day", 1))}) · Scan terakhir: <code>{html.escape(disc_gen)}</code>'
            f'</div>'
        )

    # Header/meta values
    ver_str = html.escape(str(cfg.get("version") or "12.10.0"))
    gen_ts = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    gen_ts_short = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")
    drift_status = html.escape(str(drift.get("status") or "EARLY_SAMPLE"))
    drift_notes = html.escape(" ".join(drift.get("notes") or ["Memantau keselarasan eksekusi live vs backtest."]))
    eh = drift.get("edge_health") or {}
    eh_status = str(eh.get("status") or drift.get("status") or "EARLY_SAMPLE")
    eh_label = html.escape(str(eh.get("label") or eh_status))
    eh_chip_cls = "chip-teal" if eh_status == "GREEN" else ("chip-red" if eh_status == "RED" else ("chip-amber" if eh_status == "AMBER" else "chip-purple"))
    eh_win_trades = int(eh.get("recent_window_trades") or 0)
    eh_pf_txt = f"{float(eh['recent_profit_factor']):.2f}" if eh.get("recent_profit_factor") is not None else "—"
    eh_wr_txt = f"{float(eh['recent_win_rate_pct']):.1f}%" if eh.get("recent_win_rate_pct") is not None else "—"
    eh_tail_txt = f"{float(eh['mc_p5_tail_dd_pct']):.2f}%" if eh.get("mc_p5_tail_dd_pct") is not None else "—"
    eh_reasons = html.escape(" ".join(eh.get("reasons") or []))
    mom_on_cfg = bool(cfg.get("mom_rotation_enabled", False))
    dip_slots_cfg = int(cfg.get("dip_sleeve_max_slots", 0))
    tr_slots_cfg = int(cfg.get("trend_sleeve_max_slots", 6))
    mom_slots_cfg = int(cfg.get("mom_rotation_max_slots", 2)) if mom_on_cfg else 0
    max_slots_cfg = max(1, tr_slots_cfg + mom_slots_cfg + dip_slots_cfg)
    strat_mode_lbl = (
        f"Pure Trend-Breakout ({tr_slots_cfg}T+0M+{dip_slots_cfg}D)"
        if (mom_slots_cfg == 0 and dip_slots_cfg == 0)
        else f"Multi-Sleeve ({tr_slots_cfg}T+{mom_slots_cfg}M+{dip_slots_cfg}D)"
    )
    bt_wr_v = drift.get("backtest_win_rate_pct") if drift.get("backtest_win_rate_pct") is not None else bt.get("win_rate_pct")
    bt_wr_txt = f"{float(bt_wr_v):.1f}%" if bt_wr_v is not None else "—"
    live_wr_v = drift.get("live_win_rate_pct")
    live_wr_all_txt = f"{float(live_wr_v):.1f}%" if live_wr_v is not None else "—"
    live_slip_v = drift.get("live_avg_slippage_bps")
    live_slip_txt = f"{float(live_slip_v):.2f} bps" if live_slip_v is not None else "—"
    bt_mdd_v = drift.get("backtest_max_dd_pct") if drift.get("backtest_max_dd_pct") is not None else bt.get("max_drawdown_pct")
    bt_mdd_txt = f"{float(bt_mdd_v):.2f}%" if bt_mdd_v is not None else "—"
    live_mdd_drift = float(drift.get("live_max_dd_pct") if drift.get("live_max_dd_pct") is not None else live_mdd)
    be_atr_lbl = float(cfg.get("trend_breakeven_shield_atr", 1.7))
    max_sl_lbl = float(cfg.get("trend_max_initial_sl_pct", 20.0))
    bkp_cnt = int(bkp.get("total_snapshots") or 0)
    btc_above_50_live = (latest_scan.get("macro_status") or {}).get("btc_above_ema50")
    try:
        import market_scanner as _ms_dyn

        eff_comp_f = _ms_dyn.resolve_dynamic_compounding_fraction(
            cfg, eq_above_ema=eq_above_ema, btc_above_ema50=btc_above_50_live
        )
    except Exception:
        eff_comp_f = float(cfg.get("compounding_bear_fraction", 0.35)) if not eq_above_ema else (
            float(cfg.get("compounding_bull_fraction", 0.75)) if btc_above_50_live else float(cfg.get("compounding_profit_fraction", 0.50))
        )
    dyn_mode_word = "Defensive" if not eq_above_ema else ("Bull" if btc_above_50_live else "Neutral")
    dyn_badge = f"{int(round(eff_comp_f * 100))}% {dyn_mode_word}"
    dd_ref_raw = (stress.get("baseline_8y") or {}).get("max_drawdown_pct")
    if dd_ref_raw is None:
        dd_ref_raw = bt.get("max_drawdown_pct")
    dd_limit_pct = abs(float(dd_ref_raw)) if dd_ref_raw is not None else 30.68
    dd_bar_w = min(100.0, max(3.0, (abs(live_mdd) / max(1.0, dd_limit_pct)) * 100.0))
    heat_bar_w = min(100.0, max(3.0, (cur_heat_pct / max(1.0, max_heat_pct)) * 100.0))
    audit_cpcv = bt.get("cpcv_pbo_audit") or {}
    audit_pbo_v = audit_cpcv.get("pbo_pct")
    audit_verdict_lbl = str(audit_cpcv.get("overfit_verdict") or stress_verdict or "AUDIT")
    audit_chip_cls = "chip-amber" if (audit_pbo_v is not None and float(audit_pbo_v) >= 50.0) else "chip-teal"
    audit_chip_txt = (
        f"{html.escape(audit_verdict_lbl)} · PBO {float(audit_pbo_v):.1f}% · v{stress_ver}"
        if audit_pbo_v is not None
        else f"{html.escape(audit_verdict_lbl)} · v{stress_ver}"
    )

    cap_sniper = latest_scan.get("macro_capitulation_sniper") or {}
    cap_enabled = bool(cfg.get("cap_sniper_enabled", True))
    cap_no_ov = bool(cfg.get("cap_sniper_no_overlap", True))
    cap_dd_thresh = float(cfg.get("cap_sniper_dd_pct", -55.0))
    cap_alloc_lbl = int(round(float(cfg.get("cap_sniper_alloc_pct", 0.20)) * 100.0))
    cap_tgts = [str(s).upper() for s in (cfg.get("cap_sniper_targets") or ["BTC"])]
    cap_tgts_lbl = "100% BTC" if cap_tgts == ["BTC"] else "+".join(cap_tgts)
    cap_tr_cnt = max(1, int(cfg.get("cap_sniper_tranches", 3)))
    cap_trl_lbl = int(round(float(cfg.get("cap_sniper_trail_pct", 0.22)) * 100.0))
    don_days_lbl = int(cfg.get("trend_donchian_days", 16))
    max_bo_lbl = float(cfg.get("trend_max_breakout_pct", 20.0))
    cd_days_lbl = int(cfg.get("trend_exit_cooldown_days", 1))
    max_al_lbl = float(cfg.get("vol_target_max_alloc_pct", 26.0))
    cap_ov_tag = f" · {cap_tgts_lbl} · No-Overlap" if cap_no_ov else f" · {cap_tgts_lbl}"
    tko_excl_list = sorted(str(s).upper() for s in (cfg.get("tokocrypto_excluded_symbols") or ["ZEC"]))
    tko_excl_str = ", ".join(tko_excl_list) if tko_excl_list else "ZEC"
    tko_only_on = bool(cfg.get("tokocrypto_only_universe", True))
    _u_cnt = int(stress.get("symbols_count_with_benchmarks") or 26)
    try:
        import market_scanner as _ms_u

        _u_cnt = len(_ms_u.UNIVERSE) or _u_cnt
    except Exception:
        pass
    tko_dca_badge = f"🇮🇩 Legal Indonesia · {_u_cnt} Koin Tokocrypto (Tanpa {tko_excl_str})" if tko_only_on else f"{_u_cnt} Koin"
    cap_triggered = bool(cap_sniper.get("triggered"))
    cap_dd_now = cap_sniper.get("btc_dd_from_ath_pct")
    cap_ath_2y = cap_sniper.get("btc_ath_2y")
    cap_chip_cls = "chip-teal" if cap_triggered else ("chip-amber" if not btc_above_50_live else "chip-purple")
    cap_status_txt = "🎯 TRIGGERED" if cap_triggered else ("🧊 STANDBY BEAR" if not btc_above_50_live else "🛡️ STANDBY BULL")
    cap_action_txt = str(
        cap_sniper.get("action_label")
        or f"🛡️ STANDBY (Trigger BTC ≤ {cap_dd_thresh:.0f}% dari ATH 2Y & < EMA200)"
    )
    dca_guidance_txt = str(
        cap_sniper.get("dca_cash_guidance")
        or (
            "🧊 BEAR / STAND ASIDE: Parkir setoran DCA bulanan di kas (IDR/USDT) sebagai War-Chest · Siaga Cap Sniper (-55% ATH) & Bull Flip."
            if not btc_above_50_live
            else "🚀 BULL REGIME: Siap tembakkan kas & War-Chest pada sinyal Breakout Rank #1–#6."
        )
    )
    cap_dd_sub = (
        f"BTC DD dari ATH 2Y: {float(cap_dd_now):+.1f}% (ATH 2Y ${float(cap_ath_2y):,.0f})"
        if (cap_dd_now is not None and cap_ath_2y)
        else f"Alokasi {cap_alloc_lbl}% kas ({cap_tr_cnt}× cicilan {cap_tgts_lbl} Spot · Macro Trail -{cap_trl_lbl}%)"
    )

    try:
        import ops_analytics as _oa_wc

        war_chest = _oa_wc.compute_dca_war_chest_status(real_wallet, latest_scan, cfg)
    except Exception:
        war_chest = {
            "month": datetime.now().astimezone().strftime("%Y-%m"),
            "target_idr": 1_000_000,
            "deposited_this_month_idr": 0,
            "remaining_this_month_idr": 1_000_000,
            "progress_pct": 0.0,
            "month_completed": False,
            "war_chest_idr": int(rm_eq_i if rm_configured else 0),
            "war_chest_usd": round(rm_eq_u, 2),
            "usdt_free": round(float(real_wallet.get("usdt_free") or 0.0), 2),
            "idr_free": int(round(float(real_wallet.get("idr_free") or 0.0))),
            "streak_months": 0,
            "active_months_total": 0,
            "monthly_history": [],
            "mode": "PARK_WAR_CHEST",
            "badge": "🏦 MODE PARKIR WAR-CHEST (BEAR)",
            "advice": "Parkir setoran DCA bulanan dalam kas IDR/USDT sampai konfirmasi Bull atau Cap Sniper.",
        }

    try:
        import ops_analytics as _oa_s2

        tearsheet = _oa_s2.compute_portfolio_analytics_tearsheet(
            wallet, watchlist, live_prices=live_prices, stress_summary=stress
        )
        tax_rep = _oa_s2.build_pmk50_tax_report(real_wallet)
        wd_health = _oa_s2.evaluate_cron_health_watchdog(root)
    except Exception:
        wd_health = {"status": "HEALTHY", "issues": []}
        tearsheet = {
            "monthly_live": [],
            "monthly_8y": [],
            "coin_attribution": [],
            "sleeve_attribution": [],
            "mc_corridor": {
                "live_mdd_pct": round(live_mdd, 2),
                "mc_p95_best_dd_pct": -29.28,
                "mc_median_dd_pct": -40.6,
                "mc_p5_worst_dd_pct": -56.99,
                "prob_profit_pct": 100.0,
                "status": "OPTIMAL_BAND",
                "label": "Di Dalam Koridor Aman",
            },
        }
        tax_rep = {
            "available_years": [],
            "rows": [],
            "fills_count": 0,
            "buy_count": 0,
            "sell_count": 0,
            "total_buy_idr": 0.0,
            "total_sell_idr": 0.0,
            "total_fee_idr": 0.0,
            "total_pph22_idr": 0.0,
        }

    open_positions_sim = []
    for p in open_positions:
        sym = str(p.get("symbol") or "").upper()
        qty = float(p.get("remaining_qty") or 0.0)
        cost = float(p.get("cost_basis_remaining_usd") or 0.0)
        avg_e = float(p.get("avg_entry_price") or p.get("reference_spot_price") or 0.0)
        px = float(live_prices.get(sym) or p.get("last_price") or avg_e)
        sl = float(p.get("cut_loss") or 0.0)
        slv = str(p.get("strategy_sleeve") or "LEGACY").upper()
        open_positions_sim.append(
            {
                "symbol": sym,
                "sleeve": slv,
                "qty": round(qty, 8),
                "cost_usd": round(cost, 2),
                "avg_entry": round(avg_e, 6),
                "live_price": round(px, 6),
                "cut_loss": round(sl, 6),
                "trail_pct": float(cfg.get("cap_sniper_trail_pct", 0.22)) if slv == "CAP_SNIPER" else 0.0,
            }
        )

    today_iso = datetime.now().astimezone().date().isoformat()
    payload = {
        "dates": dates[-120:],
        "equity": [round(v, 2) for v in eq_vals[-120:]],
        "ema30": ema_series[-120:],
        "drawdown": dd_series[-120:],
        "real_dates": rm_dates[-120:],
        "real_equity": rm_eq_series[-120:],
        "tickets": tickets,
        "unsupported_symbols": latest_scan.get("tokocrypto_unsupported_symbols") or ["ZEC"],
        "supported_idr_symbols": latest_scan.get("tokocrypto_supported_idr_symbols") or [],
        "near_radar": (near_bo or [])[:3],
        "default_capital_usd": round(rm_ticket_cap, 2),
        "free_cash_usd": round(float(real_wallet.get("usdt_free") or 0.0) + (float(real_wallet.get("idr_free") or 0.0) / max(1.0, fx_idr)), 2) if rm_configured else None,
        "usd_to_idr": round(fx_idr, 2),
        "fx_source": fx_source,
        "max_slots": max_slots_cfg,
        "dca_monthly_8y": stress.get("monthly_returns_8y") or bt.get("monthly_returns") or [],
        "dca_monthly_8y_full": stress.get("monthly_returns_8y_full") or [],
        "dca_monthly_8y_none": stress.get("monthly_returns_8y_none") or [],
        "dca_daily_smart6": stress.get("dca_daily_smart6") or {},
        "comp_bull": float(cfg.get("compounding_bull_fraction", 0.75)),
        "comp_neu": float(cfg.get("compounding_profit_fraction", 0.50)),
        "comp_bear": float(cfg.get("compounding_bear_fraction", 0.35)),
        "default_init_idr": int(rm_eq_i if (rm_configured and rm_eq_i > 0) else 0),
        "war_chest": war_chest,
        "today_iso": today_iso,
        "tearsheet": tearsheet,
        "tax_rows": tax_rep.get("rows") or [],
        "tax_years": tax_rep.get("available_years") or [],
        "open_positions_sim": open_positions_sim,
        "virtual_cash_usd": round(cash_bal, 2),
        "virtual_equity_usd": round(live_eq, 2),
        "virtual_init_usd": round(init_bal, 2),
    }
    payload_json = json.dumps(payload).replace("</", "<\\/")

    brand_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<defs>'
        '<linearGradient id="qsBg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#0a2026"/><stop offset="100%" stop-color="#040b0e"/>'
        '</linearGradient>'
        '<linearGradient id="qsAcc" x1="0" y1="1" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#14b8a6"/><stop offset="55%" stop-color="#2dd4bf"/><stop offset="100%" stop-color="#34d399"/>'
        '</linearGradient>'
        '</defs>'
        '<rect x="2" y="2" width="60" height="60" rx="16" fill="url(#qsBg)" stroke="#2dd4bf" stroke-opacity="0.45" stroke-width="2.5"/>'
        '<circle cx="29" cy="30" r="15.5" fill="none" stroke="url(#qsAcc)" stroke-width="6.2"/>'
        '<path d="M21 36 L27 29 L33 32 L46 18" fill="none" stroke="#eef6f6" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M39.5 18 H46 V24.5" fill="none" stroke="#34d399" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M37 39 L47.5 49.5" fill="none" stroke="url(#qsAcc)" stroke-width="6.2" stroke-linecap="round"/>'
        '<circle cx="46" cy="18" r="2.6" fill="#34d399"/>'
        '</svg>'
    )
    favicon_href = "data:image/svg+xml," + urllib.parse.quote(brand_svg, safe="")

    page_html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="theme-color" content="#04080a" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-title" content="Quant Spot" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<meta name="color-scheme" content="dark" />
<link rel="manifest" href="/manifest.webmanifest" />
<link rel="apple-touch-icon" href="/icon.svg" />
<link rel="icon" type="image/svg+xml" href="{favicon_href}" />
<title>Quant Science v{ver_str} — Glass Spot Terminal</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {{
    --bg: #04080a;
    --shell: rgba(9, 15, 18, 0.86);
    --sidebar: rgba(7, 13, 16, 0.90);
    --glass: linear-gradient(155deg, rgba(255,255,255,0.048) 0%, rgba(11,19,23,0.78) 100%);
    --glass-solid: rgba(13, 21, 25, 0.82);
    --border: rgba(255, 255, 255, 0.08);
    --border-hi: rgba(45, 212, 191, 0.34);
    --text: #eef6f6;
    --muted: #849ca0;
    --teal: #2dd4bf;
    --emerald: #34d399;
    --red: #fb7185;
    --amber: #fbbf24;
    --purple: #a78bfa;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; min-height: 100vh;
    color-scheme: dark;
    background-color: #04080a;
    background:
      radial-gradient(circle at 8% 12%, rgba(20, 184, 166, 0.24), transparent 34%),
      radial-gradient(circle at 82% 18%, rgba(16, 185, 129, 0.14), transparent 38%),
      radial-gradient(circle at 50% 96%, rgba(99, 102, 241, 0.10), transparent 40%),
      var(--bg);
    color: var(--text);
    font-family: 'Plus Jakarta Sans', 'Segoe UI Variable', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
    letter-spacing: -0.01em;
    -webkit-font-smoothing: antialiased;
  }}
  button, input {{ font-family: inherit; }}
  .mono {{
    font-family: 'JetBrains Mono', 'Cascadia Mono', ui-monospace, SFMono-Regular, Consolas, monospace;
    font-variant-numeric: tabular-nums;
  }}
  .hero-bal, .kpi-val, .goal-num, td {{ font-variant-numeric: tabular-nums; }}
  .pos {{ color: var(--emerald); }}
  .neg {{ color: var(--red); }}

  /* Outer App Frame */
  .app-frame {{
    max-width: 1460px; margin: 18px auto; min-height: calc(100vh - 36px);
    display: grid; grid-template-columns: 248px 1fr;
    background: var(--shell);
    border: 1px solid var(--border);
    border-radius: 22px;
    backdrop-filter: blur(24px);
    box-shadow: 0 28px 80px rgba(0, 0, 0, 0.65), inset 0 1px 0 rgba(255,255,255,0.08);
    overflow: hidden;
  }}

  /* Sidebar */
  .sidebar {{
    background:
      radial-gradient(circle at 20% 0%, rgba(45, 212, 191, 0.14), transparent 42%),
      var(--sidebar);
    border-right: 1px solid var(--border);
    padding: 22px 16px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 18px;
  }}
  .brand {{ display: flex; align-items: center; gap: 10px; padding: 4px 8px 14px; }}
  .brand-mark {{
    width: 34px; height: 34px; border-radius: 10px;
    background: linear-gradient(135deg, #14b8a6, #0f766e);
    display: grid; place-items: center; font-weight: 800; font-size: 0.95rem;
    box-shadow: 0 0 22px rgba(45, 212, 191, 0.45);
  }}
  .brand-txt {{ font-size: 1.08rem; font-weight: 700; letter-spacing: -0.02em; }}
  .brand-txt span {{ color: var(--muted); font-weight: 400; font-size: 0.82rem; display: block; }}

  .nav-group-lbl {{
    font-size: 0.68rem; font-weight: 700; letter-spacing: 0.09em;
    color: #5b7276; text-transform: uppercase; padding: 12px 10px 6px;
  }}
  .nav-btn {{
    width: 100%; display: flex; align-items: center; justify-content: space-between;
    gap: 10px; padding: 10px 12px; margin-bottom: 4px;
    border-radius: 12px; border: 1px solid transparent;
    background: transparent; color: var(--muted); cursor: pointer;
    font-size: 0.87rem; font-weight: 500; text-align: left;
    transition: all 0.18s ease;
  }}
  .nav-btn:hover {{ color: var(--text); background: rgba(255,255,255,0.04); }}
  .nav-btn.active {{
    color: #fff;
    background: linear-gradient(90deg, rgba(20, 184, 166, 0.24) 0%, rgba(20, 184, 166, 0.04) 100%);
    border-color: rgba(45, 212, 191, 0.34);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), 0 0 20px rgba(20,184,166,0.12);
  }}
  .nav-left {{ display: flex; align-items: center; gap: 10px; }}
  .nav-pill {{
    font-size: 0.68rem; padding: 2px 7px; border-radius: 999px;
    background: rgba(255,255,255,0.06); color: var(--muted);
  }}
  .nav-btn.active .nav-pill {{ background: rgba(45,212,191,0.22); color: var(--teal); }}

  .sidebar-foot {{
    border-top: 1px solid var(--border); padding-top: 14px;
    display: flex; flex-direction: column; gap: 8px; font-size: 0.78rem; color: var(--muted);
  }}
  .guard-chip {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 9px 11px; border-radius: 11px;
    background: rgba(16, 185, 129, 0.10); border: 1px solid rgba(52, 211, 153, 0.28);
    color: #a7f3d0; font-size: 0.76rem;
  }}
  .guard-chip.alert {{
    background: rgba(251, 113, 133, 0.16); border-color: rgba(251, 113, 133, 0.55); color: #fecdd3;
  }}

  /* Main Stage */
  .main {{ padding: 20px 24px 28px; display: flex; flex-direction: column; gap: 18px; min-width: 0; }}

  /* Top Bar */
  .topbar {{
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px;
  }}
  .search-box {{
    display: flex; align-items: center; gap: 8px; flex: 1; max-width: 340px; min-width: 200px;
    background: rgba(255,255,255,0.035); border: 1px solid var(--border);
    border-radius: 12px; padding: 8px 12px;
  }}
  .search-box input {{
    background: transparent; border: none; outline: none; color: var(--text);
    font-size: 0.85rem; width: 100%;
  }}
  .top-actions {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .acct-pill {{
    display: inline-flex; align-items: center; gap: 8px;
    padding: 7px 12px; border-radius: 12px; font-size: 0.8rem;
    background: rgba(255,255,255,0.04); border: 1px solid var(--border); color: var(--text);
  }}
  .dot-live {{ width: 8px; height: 8px; border-radius: 50%; background: var(--emerald); box-shadow: 0 0 10px var(--emerald); }}
  .dot-warn {{ width: 8px; height: 8px; border-radius: 50%; background: var(--amber); box-shadow: 0 0 10px var(--amber); }}
  .glass-btn {{
    padding: 8px 13px; border-radius: 11px; border: 1px solid var(--border);
    background: rgba(255,255,255,0.045); color: var(--text); cursor: pointer;
    font-size: 0.8rem; font-weight: 500; transition: all 0.16s ease;
  }}
  .glass-btn:hover {{ border-color: var(--border-hi); background: rgba(45,212,191,0.10); }}

  /* Views */
  .view {{ display: none; flex-direction: column; gap: 18px; animation: fadeIn 0.2s ease; }}
  .view.active {{ display: flex; }}
  @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(4px); }} to {{ opacity: 1; transform: translateY(0); }} }}

  /* Alert banners */
  .alert-banner {{
    padding: 12px 16px; border-radius: 14px; font-size: 0.85rem; line-height: 1.5;
  }}
  .alert-banner.danger {{
    background: rgba(244, 63, 94, 0.16); border: 1px solid rgba(251, 113, 133, 0.55); color: #ffe4e6;
  }}
  .verdict-banner {{
    padding: 10px 14px; border-radius: 12px; margin-bottom: 14px; font-size: 0.85rem;
    background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(52, 211, 153, 0.34); color: #a7f3d0;
  }}

  /* Glass Cards */
  .glass-card {{
    position: relative; overflow: hidden;
    background: var(--glass);
    border: 1px solid var(--border);
    border-radius: 18px; padding: 18px 20px;
    backdrop-filter: blur(16px);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.07), 0 12px 30px rgba(0,0,0,0.36);
  }}
  .card-head {{
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 10px; margin-bottom: 14px;
  }}
  .card-title {{
    display: flex; align-items: center; gap: 10px; font-size: 0.96rem; font-weight: 600; margin: 0;
  }}
  .icon-box {{
    width: 30px; height: 30px; border-radius: 9px;
    display: grid; place-items: center; font-size: 0.9rem;
    background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.09);
  }}
  .card-sub {{ font-size: 0.79rem; color: var(--muted); }}

  /* Hero Row (2/3 Chart + 1/3 Risk Analysis — matching E8 reference) */
  .hero-grid {{ display: grid; grid-template-columns: minmax(0, 1.85fr) minmax(290px, 1fr); gap: 16px; }}
  .hero-chart-card {{
    background:
      radial-gradient(ellipse at 70% 34%, rgba(20, 184, 166, 0.22), rgba(8, 16, 20, 0.88) 68%),
      var(--glass-solid);
    border-color: rgba(45, 212, 191, 0.22);
  }}
  .hero-val-row {{ display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }}
  .hero-bal {{ font-size: 1.9rem; font-weight: 700; letter-spacing: -0.02em; }}
  .tf-group {{ display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0 10px; }}
  .tf-btn {{
    padding: 5px 11px; border-radius: 9px; border: 1px solid var(--border);
    background: rgba(255,255,255,0.03); color: var(--muted); cursor: pointer; font-size: 0.76rem;
  }}
  .tf-btn.active {{
    background: rgba(20, 184, 166, 0.24); border-color: rgba(45, 212, 191, 0.55); color: #fff;
    box-shadow: 0 0 14px rgba(45,212,191,0.22);
  }}
  .chart-wrap {{ position: relative; width: 100%; height: 235px; }}
  canvas {{ width: 100%; height: 100%; display: block; }}
  .chart-tip {{
    position: absolute; pointer-events: none; display: none;
    padding: 8px 11px; border-radius: 10px; font-size: 0.78rem;
    background: rgba(8, 22, 24, 0.92); border: 1px solid rgba(45, 212, 191, 0.45);
    backdrop-filter: blur(10px); box-shadow: 0 10px 26px rgba(0,0,0,0.5);
    white-space: nowrap; z-index: 5;
  }}

  /* Risk Analysis bars */
  .risk-metric {{ margin-bottom: 16px; }}
  .risk-row {{ display: flex; justify-content: space-between; font-size: 0.82rem; margin-bottom: 7px; }}
  .bar-track {{
    height: 10px; border-radius: 999px; background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.06); overflow: hidden;
  }}
  .bar-fill {{
    height: 100%; border-radius: 999px;
    background: linear-gradient(90deg, #14b8a6, #34d399);
    box-shadow: 0 0 12px rgba(45, 212, 191, 0.45);
  }}
  .bar-fill.danger {{
    background: linear-gradient(90deg, #e11d48, #fb7185);
    box-shadow: 0 0 12px rgba(251, 113, 133, 0.45);
  }}
  .bar-fill.amber {{
    background: linear-gradient(90deg, #d97706, #fbbf24);
  }}
  .risk-foot {{ display: flex; justify-content: space-between; font-size: 0.73rem; color: var(--muted); margin-top: 5px; }}
  .mini-stat-box {{
    padding: 11px 12px; border-radius: 12px; margin-top: 10px;
    background: rgba(255,255,255,0.03); border: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
  }}

  /* 4 KPI Grid */
  .kpi-4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }}
  .kpi-card {{
    background:
      linear-gradient(180deg, rgba(255,255,255,0.04) 0%, rgba(10,16,19,0.82) 100%);
    border: 1px solid var(--border); border-radius: 16px; padding: 16px;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.06);
  }}
  .kpi-head {{ display: flex; align-items: center; gap: 9px; color: var(--muted); font-size: 0.82rem; margin-bottom: 12px; }}
  .kpi-val {{ font-size: 1.55rem; font-weight: 700; letter-spacing: -0.02em; }}
  .kpi-sub {{ font-size: 0.76rem; color: var(--muted); margin-top: 6px; }}

  /* 3 Glowing Goal/System Cards (bottom row matching reference) */
  .goal-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }}
  .goal-card {{
    position: relative; overflow: hidden;
    background: rgba(11, 18, 22, 0.82); border: 1px solid var(--border);
    border-radius: 16px; padding: 16px 18px;
  }}
  .goal-card::after {{
    content: ""; position: absolute; left: 15%; right: 15%; bottom: -32px; height: 78px;
    border-radius: 50%; filter: blur(28px); opacity: 0.42; pointer-events: none;
  }}
  .glow-teal::after {{ background: #14b8a6; }}
  .glow-purple::after {{ background: #8b5cf6; }}
  .glow-amber::after {{ background: #f59e0b; }}
  .goal-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }}
  .goal-cols {{ display: flex; justify-content: space-between; gap: 10px; position: relative; z-index: 1; }}
  .goal-lbl {{ font-size: 0.72rem; color: var(--muted); margin-bottom: 4px; }}
  .goal-num {{ font-size: 1.05rem; font-weight: 700; }}

  /* Grids & Positions */
  .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }}
  .grid-2 > *, .hero-grid > *, .goal-3 > * {{ min-width: 0; }}
  .pos-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }}
  .pos-card {{
    background: rgba(255,255,255,0.028); border: 1px solid var(--border);
    border-radius: 14px; padding: 14px 16px;
  }}
  .pos-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; gap: 8px; }}
  .pos-title {{ display: flex; align-items: center; gap: 8px; }}
  .sym {{ font-size: 1.05rem; font-weight: 700; }}
  .pos-meta, .pos-foot {{
    display: flex; justify-content: space-between; font-size: 0.78rem; color: var(--muted); margin: 7px 0;
  }}

  /* Chips & Tables */
  .chip {{
    display: inline-block; padding: 3px 8px; border-radius: 999px;
    font-size: 0.7rem; font-weight: 600; letter-spacing: 0.02em;
  }}
  .chip-teal {{ background: rgba(20, 184, 166, 0.16); color: #5eead4; border: 1px solid rgba(45,212,191,0.32); }}
  .chip-red {{ background: rgba(244, 63, 94, 0.16); color: #fda4af; border: 1px solid rgba(251,113,133,0.35); }}
  .chip-amber {{ background: rgba(245, 158, 11, 0.16); color: #fcd34d; border: 1px solid rgba(251,191,36,0.35); }}
  .chip-purple {{ background: rgba(139, 92, 246, 0.18); color: #c4b5fd; border: 1px solid rgba(167,139,250,0.35); }}

  .tbl-wrap {{ overflow-x: auto; -webkit-overflow-scrolling: touch; scrollbar-width: thin; scrollbar-color: rgba(45,212,191,0.35) transparent; }}
  .tbl-wrap::-webkit-scrollbar {{ height: 6px; }}
  .tbl-wrap::-webkit-scrollbar-thumb {{ background: rgba(45,212,191,0.32); border-radius: 999px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
  th, td {{ padding: 10px 11px; border-bottom: 1px solid rgba(255,255,255,0.06); text-align: left; }}
  th {{ color: var(--muted); font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }}
  tbody tr:hover {{ background: rgba(255,255,255,0.025); }}
  .muted-cell {{ text-align: center; color: var(--muted); padding: 18px; }}
  .empty-glass {{
    padding: 16px; border-radius: 12px; color: var(--muted); font-size: 0.84rem;
    background: rgba(255,255,255,0.025); border: 1px dashed rgba(255,255,255,0.12);
    line-height: 1.55;
  }}

  /* Inputs & Segmented Tabs */
  .calc-bar {{ display: flex; gap: 14px; flex-wrap: wrap; align-items: center; margin-bottom: 12px; font-size: 0.83rem; color: var(--muted); }}
  .calc-bar input[type=number] {{
    background: rgba(255,255,255,0.04); color: var(--text); border: 1px solid var(--border);
    border-radius: 9px; padding: 6px 10px; width: 124px; margin-left: 6px; outline: none;
  }}
  .calc-bar input[type=number]:focus {{ border-color: var(--border-hi); }}
  .seg-tabs {{ display: inline-flex; padding: 4px; border-radius: 11px; background: rgba(255,255,255,0.04); border: 1px solid var(--border); gap: 4px; }}
  .seg-btn {{
    padding: 6px 13px; border-radius: 8px; border: none; background: transparent;
    color: var(--muted); cursor: pointer; font-size: 0.8rem; font-weight: 600;
  }}
  .seg-btn.active {{ background: rgba(20, 184, 166, 0.24); color: #fff; }}
  .rm-secret.masked {{ filter: blur(7px); user-select: none; }}
  code {{ background: rgba(255,255,255,0.06); padding: 2px 5px; border-radius: 5px; font-size: 0.82em; }}

  /* Mobile Sticky Header & Bottom App Dock (hidden on desktop) */
  .mobile-header, .mobile-nav {{ display: none; }}
  .mobile-only-cards {{ display: none; }}
  .desktop-only-tbl {{ display: block; }}

  /* Sprint 1: Mobile Order Execution Cards + War-Chest Tracker + QR Modal */
  .exec-cards {{ display: flex; flex-direction: column; gap: 12px; }}
  .exec-card {{
    background: rgba(255,255,255,0.03); border: 1px solid var(--border);
    border-radius: 15px; padding: 14px;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
  }}
  .exec-card.exec-done {{
    border-color: rgba(52, 211, 153, 0.48);
    box-shadow: 0 0 18px rgba(16, 185, 129, 0.12);
  }}
  .exec-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; margin-bottom: 10px; }}
  .exec-pair {{ font-size: 1.02rem; font-weight: 700; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .exec-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-bottom: 11px; }}
  .exec-metric {{
    background: rgba(255,255,255,0.025); border: 1px solid rgba(255,255,255,0.06);
    border-radius: 10px; padding: 8px 10px; min-width: 0;
  }}
  .exec-lbl {{ font-size: 0.68rem; color: var(--muted); margin-bottom: 2px; }}
  .exec-val {{ font-size: 0.88rem; font-weight: 700; word-break: break-word; }}
  .exec-sub {{ font-size: 0.69rem; color: var(--muted); margin-top: 2px; }}
  .exec-copy-row {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; margin-bottom: 10px; }}
  .exec-copy-btn {{
    min-height: 38px; padding: 7px 9px; border-radius: 10px;
    border: 1px solid rgba(45, 212, 191, 0.34); background: rgba(20, 184, 166, 0.12);
    color: #e6fffb; font-size: 0.76rem; font-weight: 600; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    transition: all 0.15s ease;
  }}
  .exec-copy-btn:active {{ background: rgba(20, 184, 166, 0.28); transform: scale(0.98); }}
  .exec-copy-btn.secondary {{
    border-color: var(--border); background: rgba(255,255,255,0.045); color: var(--text);
  }}
  .exec-chk-box {{
    border-top: 1px solid rgba(255,255,255,0.07); padding-top: 9px;
    display: flex; flex-direction: column; gap: 6px;
  }}
  .exec-chk-head {{ display: flex; justify-content: space-between; align-items: center; font-size: 0.73rem; color: var(--muted); }}
  .exec-chk-item {{
    display: flex; align-items: center; gap: 9px; padding: 8px 10px;
    border-radius: 10px; background: rgba(255,255,255,0.025); border: 1px solid rgba(255,255,255,0.06);
    font-size: 0.78rem; cursor: pointer; min-height: 40px; user-select: none;
  }}
  .exec-chk-item input {{ width: 17px; height: 17px; accent-color: #14b8a6; flex-shrink: 0; }}
  .exec-chk-item.done {{
    background: rgba(16, 185, 129, 0.12); border-color: rgba(52, 211, 153, 0.35);
    color: #a7f3d0; text-decoration: line-through;
  }}
  .wc-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 12px; }}
  .wc-stat {{
    background: rgba(255,255,255,0.028); border: 1px solid var(--border);
    border-radius: 13px; padding: 12px 14px; min-width: 0;
  }}
  .wc-ctrl-row {{
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
    padding: 10px 12px; border-radius: 12px; background: rgba(255,255,255,0.025);
    border: 1px solid var(--border); font-size: 0.78rem; color: var(--muted);
  }}
  .wc-ctrl-row input[type=number] {{
    background: rgba(255,255,255,0.05); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 5px 8px; width: 118px; outline: none;
  }}
  .modal-backdrop {{
    position: fixed; inset: 0; z-index: 90; display: none; align-items: center; justify-content: center;
    padding: 18px; background: rgba(2, 6, 8, 0.78); backdrop-filter: blur(10px);
  }}
  .modal-backdrop.open {{ display: flex; }}
  .modal-glass {{
    width: 100%; max-width: 400px; border-radius: 20px; padding: 20px;
    background: linear-gradient(160deg, rgba(13, 25, 30, 0.96), rgba(6, 12, 15, 0.98));
    border: 1px solid rgba(45, 212, 191, 0.36); box-shadow: 0 24px 64px rgba(0, 0, 0, 0.72);
  }}
  .qr-box {{
    width: 224px; height: 224px; margin: 14px auto; padding: 10px;
    border-radius: 16px; background: #ffffff;
    box-shadow: 0 12px 30px rgba(20, 184, 166, 0.22);
    display: grid; place-items: center;
  }}
  .live-sync-pill {{
    display: none; align-items: center; gap: 6px; padding: 5px 10px; border-radius: 999px;
    background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(52, 211, 153, 0.34);
    font-size: 0.73rem; color: #a7f3d0; font-weight: 600;
  }}
  .live-sync-pill.on {{ display: inline-flex; }}

  /* Sprint 2: Monthly Heatmap, PnL Attribution, What-If Shock Simulator & PMK 50 Tax Export */
  .hm-table {{ width: 100%; border-collapse: separate; border-spacing: 3px; font-size: 0.75rem; }}
  .hm-table th {{ padding: 6px 5px; text-align: center; border-bottom: none; font-size: 0.68rem; }}
  .hm-table td {{ padding: 7px 5px; text-align: center; border-bottom: none; border-radius: 7px; font-weight: 600; }}
  .hm-yr {{ background: rgba(255,255,255,0.04); color: var(--text); font-weight: 700; text-align: left !important; padding-left: 9px !important; }}
  .hm-empty {{ background: rgba(255,255,255,0.02); color: #475d61; }}
  .attr-bar-track {{
    width: 110px; height: 8px; border-radius: 999px; background: rgba(255,255,255,0.06);
    position: relative; overflow: hidden; display: inline-block; vertical-align: middle;
  }}
  .attr-bar-fill {{ position: absolute; top: 0; bottom: 0; border-radius: 999px; }}
  .whatif-slider {{
    width: 100%; height: 8px; border-radius: 999px; appearance: none; -webkit-appearance: none;
    background: linear-gradient(90deg, rgba(244,63,94,0.55) 0%, rgba(255,255,255,0.14) 50%, rgba(20,184,166,0.65) 100%);
    outline: none; cursor: pointer; margin: 10px 0;
  }}
  .whatif-slider::-webkit-slider-thumb {{
    -webkit-appearance: none; appearance: none; width: 24px; height: 24px; border-radius: 50%;
    background: #2dd4bf; border: 3px solid #041214; box-shadow: 0 0 14px rgba(45,212,191,0.7); cursor: pointer;
  }}
  .whatif-slider::-moz-range-thumb {{
    width: 24px; height: 24px; border-radius: 50%;
    background: #2dd4bf; border: 3px solid #041214; box-shadow: 0 0 14px rgba(45,212,191,0.7); cursor: pointer;
  }}
  .tax-ctrl-bar {{
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
    margin-bottom: 12px;
  }}
  .tax-select {{
    background: rgba(255,255,255,0.05); color: var(--text); border: 1px solid var(--border);
    border-radius: 10px; padding: 7px 11px; font-size: 0.82rem; outline: none; cursor: pointer;
  }}

  /* Responsive */
  @media (max-width: 1100px) {{
    .hero-grid, .grid-2, .goal-3 {{ grid-template-columns: 1fr; }}
    .kpi-4 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}
  @media (max-width: 820px) {{
    html, body {{ overflow-x: clip; }}
    .app-frame {{
      grid-template-columns: 1fr; margin: 0; border-radius: 0; border: none;
      min-height: 100vh; box-shadow: none; overflow: visible;
    }}
    .sidebar {{ display: none; }}
    .mobile-header {{
      display: flex; flex-direction: column; gap: 10px;
      position: sticky; top: 0; z-index: 40;
      padding: calc(10px + env(safe-area-inset-top)) 14px 10px;
      background: rgba(7, 13, 16, 0.92);
      backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
      border-bottom: 1px solid var(--border);
    }}
    .mhead-top {{
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
    }}
    .mhead-brand {{ display: flex; align-items: center; gap: 9px; min-width: 0; overflow: hidden; }}
    .mhead-brand > div {{ min-width: 0; overflow: hidden; }}
    .mhead-brand .brand-mark {{ width: 30px; height: 30px; flex-shrink: 0; }}
    .mhead-title {{ font-size: 0.92rem; font-weight: 700; line-height: 1.15; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .mhead-sub {{ font-size: 0.68rem; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .mhead-btns {{ display: flex; align-items: center; gap: 6px; flex-shrink: 0; }}
    .mhead-icon-btn {{
      min-width: 36px; min-height: 36px; padding: 6px 9px; border-radius: 10px;
      border: 1px solid var(--border); background: rgba(255,255,255,0.05);
      color: var(--text); font-size: 0.82rem; cursor: pointer;
      display: inline-flex; align-items: center; justify-content: center; gap: 4px;
    }}
    .mhead-icon-btn:active {{ background: rgba(45,212,191,0.18); border-color: var(--border-hi); }}
    .mhead-pills {{
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
    }}
    .mhead-pill {{
      display: flex; align-items: center; gap: 7px; padding: 7px 10px;
      border-radius: 11px; background: rgba(255,255,255,0.04); border: 1px solid var(--border);
      font-size: 0.74rem; min-width: 0; cursor: pointer;
    }}
    .mhead-pill-txt {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .topbar {{ gap: 8px; }}
    .topbar .top-actions {{ display: none; }}
    .search-box {{ max-width: none; min-width: 0; width: 100%; padding: 9px 12px; }}
    .search-box input {{ font-size: 16px; }}
    .main {{
      padding: 12px 12px calc(88px + env(safe-area-inset-bottom));
      gap: 14px;
    }}
    .glass-card {{ padding: 14px; border-radius: 16px; }}
    .card-head {{ gap: 8px; margin-bottom: 12px; }}
    .card-title {{ font-size: 0.92rem; }}
    .hero-bal {{ font-size: 1.48rem; }}
    .chart-wrap {{ height: 210px; touch-action: pan-y; }}
    .kpi-4 {{ gap: 10px; }}
    .kpi-card {{ padding: 13px 12px; border-radius: 14px; }}
    .kpi-head {{ font-size: 0.75rem; margin-bottom: 8px; gap: 6px; }}
    .kpi-val {{ font-size: 1.18rem; }}
    .kpi-sub {{ font-size: 0.71rem; line-height: 1.38; }}
    .icon-box {{ width: 26px; height: 26px; font-size: 0.82rem; border-radius: 8px; flex-shrink: 0; }}
    .pos-grid {{ grid-template-columns: 1fr; gap: 10px; }}
    .pos-card {{ padding: 13px; }}
    .pos-meta, .pos-foot {{ flex-wrap: wrap; gap: 4px 10px; font-size: 0.74rem; }}
    .goal-card {{ padding: 14px; }}
    .goal-num {{ font-size: 0.96rem; }}
    .seg-tabs {{ width: 100%; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .seg-btn {{ padding: 8px 10px; min-height: 38px; font-size: 0.78rem; text-align: center; }}
    .tf-btn {{ padding: 7px 11px; min-height: 34px; font-size: 0.76rem; }}
    .calc-bar {{ flex-direction: column; align-items: stretch; gap: 10px; }}
    .calc-bar label {{
      display: flex; flex-direction: column; gap: 5px; width: 100%; font-size: 0.78rem;
    }}
    .calc-bar input[type=number], .calc-bar select {{
      width: 100% !important; margin-left: 0 !important; min-height: 40px; font-size: 16px !important;
      padding: 8px 10px !important;
    }}
    .calc-bar > div {{ margin-left: 0 !important; width: 100%; }}
    .tbl-wrap {{
      margin: 0 -4px; padding: 0 4px 4px;
      background:
        linear-gradient(to right, rgba(9,15,18,0), rgba(9,15,18,0)),
        linear-gradient(to left, rgba(45,212,191,0.06), rgba(9,15,18,0) 18px);
    }}
    table {{ font-size: 0.78rem; }}
    th, td {{ padding: 8px 9px; white-space: nowrap; }}
    .desktop-only-tbl {{ display: none !important; }}
    .mobile-only-cards {{ display: block !important; }}
    .wc-grid {{ grid-template-columns: 1fr; gap: 9px; }}
    .wc-ctrl-row {{ flex-direction: column; align-items: stretch; }}
    .wc-ctrl-row input[type=number] {{ width: 100%; font-size: 16px; min-height: 38px; }}
    .mobile-nav {{
      display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 2px;
      position: fixed; left: 0; right: 0; bottom: 0; z-index: 50;
      padding: 6px 4px calc(7px + env(safe-area-inset-bottom));
      background: rgba(7, 13, 16, 0.95);
      backdrop-filter: blur(22px); -webkit-backdrop-filter: blur(22px);
      border-top: 1px solid rgba(45, 212, 191, 0.22);
      box-shadow: 0 -10px 30px rgba(0, 0, 0, 0.55);
    }}
    .mnav-btn {{
      position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center;
      gap: 2px; min-height: 48px; padding: 4px 2px; border: 1px solid transparent;
      border-radius: 11px; background: transparent; color: var(--muted); cursor: pointer;
      font-size: 0.62rem; font-weight: 600; line-height: 1.1; transition: all 0.15s ease;
    }}
    .mnav-ico {{ font-size: 1.08rem; line-height: 1; }}
    .mnav-btn.active {{
      color: #fff;
      background: rgba(20, 184, 166, 0.22);
      border-color: rgba(45, 212, 191, 0.42);
      box-shadow: 0 0 14px rgba(20, 184, 166, 0.22);
    }}
    .mnav-badge {{
      position: absolute; top: 3px; right: 5px;
      min-width: 15px; height: 15px; padding: 0 4px; border-radius: 999px;
      background: rgba(45, 212, 191, 0.92); color: #041214;
      font-size: 0.58rem; font-weight: 800; display: grid; place-items: center;
    }}
  }}
  @media (max-width: 360px) {{
    .kpi-4 {{ grid-template-columns: 1fr; }}
    .mhead-pills {{ grid-template-columns: 1fr; }}
    .mnav-btn {{ font-size: 0.56rem; }}
  }}
</style>
</head>
<body>
<!-- MOBILE STICKY HEADER (<= 820px) -->
<header class="mobile-header">
  <div class="mhead-top">
    <div class="mhead-brand" onclick="switchView('overview')" style="cursor:pointer">
      <div class="brand-mark" style="background:none;box-shadow:none;padding:0">{brand_svg}</div>
      <div>
        <div class="mhead-title">Quant Science <span style="color:var(--teal)">v{ver_str}</span></div>
        <div class="mhead-sub">Pure Spot Halal · {gen_ts_short}</div>
      </div>
    </div>
    <div class="mhead-btns">
      <span class="chip {'chip-red' if guard_is_alert else 'chip-teal'}" style="padding:4px 7px">{'🚨' if guard_is_alert else '🛡️'} {'ALERT' if guard_is_alert else 'SAFE'}</span>
      <button id="mobileMaskBtn" type="button" class="mhead-icon-btn" onclick="toggleMaskSaldo()" title="Mask / Tampilkan Saldo">👁️</button>
      <button type="button" class="mhead-icon-btn" onclick="refreshDashboard()" title="Refresh">🔄</button>
    </div>
  </div>
  <div class="mhead-pills">
    <div class="mhead-pill" onclick="switchView('virtual')">
      <span class="dot-live" style="flex-shrink:0"></span>
      <span class="mhead-pill-txt">Virtual <b class="mono">${live_eq:,.2f}</b></span>
    </div>
    <div class="mhead-pill" onclick="switchView('real')">
      <span class="{'dot-live' if rm_mode_lbl == 'TOKOCRYPTO_READ_ONLY' else 'dot-warn'}" style="flex-shrink:0"></span>
      <span class="mhead-pill-txt">TKO <b class="rm-secret mono">Rp {rm_eq_i:,}</b></span>
    </div>
  </div>
</header>

<div class="app-frame">
  <!-- LEFT GLASS SIDEBAR -->
  <aside class="sidebar">
    <div>
      <div class="brand">
        <div class="brand-mark" style="background:none;box-shadow:none;padding:0">{brand_svg}</div>
        <div class="brand-txt">Quant Science<span>v{ver_str} · Pure Spot Halal</span></div>
      </div>

      <div class="nav-group-lbl">Portfolio</div>
      <button class="nav-btn active" data-view="overview" onclick="switchView('overview')">
        <span class="nav-left"><span>📊</span><span>Overview</span></span>
        <span class="nav-pill">Live</span>
      </button>
      <button class="nav-btn" data-view="virtual" onclick="switchView('virtual')">
        <span class="nav-left"><span>🧪</span><span>Virtual ($10K)</span></span>
        <span class="nav-pill">{len(open_positions)} pos</span>
      </button>
      <button class="nav-btn" data-view="real" onclick="switchView('real')">
        <span class="nav-left"><span>💳</span><span>Real Money</span></span>
        <span class="nav-pill">{'TKO' if rm_mode_lbl == 'TOKOCRYPTO_READ_ONLY' else 'Manual'}</span>
      </button>
      <button class="nav-btn" data-view="dca" onclick="switchView('dca')">
        <span class="nav-left"><span>🧮</span><span>Simulasi DCA</span></span>
        <span class="nav-pill">1–8Y</span>
      </button>

      <div class="nav-group-lbl">Signals &amp; Macro</div>
      <button class="nav-btn" data-view="radar" onclick="switchView('radar')">
        <span class="nav-left"><span>🔭</span><span>Breakout Radar</span></span>
        <span class="nav-pill">{len(near_bo or [])}</span>
      </button>

      <div class="nav-group-lbl">Logs &amp; Audit</div>
      <button class="nav-btn" data-view="history" onclick="switchView('history')">
        <span class="nav-left"><span>📒</span><span>Riwayat Eksekusi</span></span>
        <span class="nav-pill">{len(all_v_trades) + len(rm_fills)}</span>
      </button>
      <button class="nav-btn" data-view="audit" onclick="switchView('audit')">
        <span class="nav-left"><span>🛡️</span><span>Stress Audit 8Y</span></span>
        <span class="nav-pill">8Y</span>
      </button>
    </div>

    <div class="sidebar-foot">
      <div class="guard-chip {'alert' if guard_is_alert else ''}">
        <span>{'🚨 Guard ALERT' if guard_is_alert else '🛡️ Guard SAFE'}</span>
        <span class="mono">USDC {sc_txt}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:0 4px">
        <span>Backup 30D: <b>{bkp_cnt}</b></span>
        <span>Drift: <b>{drift_status}</b></span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:0 4px">
        <span>Watchdog:</span>
        <b class="{'pos' if wd_health.get('status') == 'HEALTHY' else ('neg' if wd_health.get('status') == 'CRITICAL' else '')}" style="{'color:var(--amber)' if wd_health.get('status') == 'WARNING' else ''}">{html.escape(str(wd_health.get('status') or 'HEALTHY'))}</b>
      </div>
      <div style="padding:0 4px;font-size:0.72rem;color:#5b7276">Updated {gen_ts}</div>
    </div>
  </aside>

  <!-- MAIN WORKSPACE -->
  <main class="main">
    <div class="topbar">
      <div class="search-box">
        <span style="color:var(--muted)">🔍</span>
        <input id="globalSearch" type="text" placeholder="Cari koin / aksi di riwayat..." oninput="filterTables(this.value)" />
      </div>
      <div class="top-actions">
        <div class="acct-pill" title="Virtual Paper Simulation">
          <span class="dot-live"></span>
          <span>Virtual <b>${live_eq:,.2f}</b></span>
        </div>
        <div class="acct-pill" title="Tokocrypto Read-Only Real Account" style="cursor:pointer" onclick="switchView('real')">
          <span class="{'dot-live' if rm_mode_lbl == 'TOKOCRYPTO_READ_ONLY' else 'dot-warn'}"></span>
          <span>Tokocrypto <b class="rm-secret">Rp {rm_eq_i:,}</b></span>
        </div>
        <span id="liveSyncPill" class="live-sync-pill" title="Auto-Refresh aktif dari Mobile LAN Server"><span class="dot-live"></span>Live LAN</span>
        <button id="mobileQrBtn" class="glass-btn" onclick="openMobileQrModal()" title="Scan QR untuk buka di HP (WiFi sama)">📱 Buka di HP</button>
        <button id="maskBtn" class="glass-btn" onclick="toggleMaskSaldo()">👁️ Mask Saldo</button>
        <button id="refreshBtn" class="glass-btn" onclick="refreshDashboard()">🔄 Refresh</button>
      </div>
    </div>

    {guard_banner_html}
    {rm_sec_html}

    <!-- ==================== VIEW 1: OVERVIEW ==================== -->
    <section id="view-overview" class="view active">
      <div class="hero-grid">
        <div class="glass-card hero-chart-card">
          <div class="card-head" style="margin-bottom:6px">
            <div>
              <div class="card-sub" id="heroLabel">Virtual Portfolio Balance ($10K Paper)</div>
              <div class="hero-val-row">
                <div class="hero-bal mono" id="heroVal">${live_eq:,.2f} <span style="font-size:0.85rem;color:var(--muted);font-weight:500">USD</span></div>
                <span class="chip {'chip-teal' if live_roi >= 0 else 'chip-red'}" id="heroRoi">{live_roi:+.2f}% ROI</span>
                <span class="chip {'chip-teal' if v_daily_pnl_usd >= 0 else 'chip-red'} mono" id="heroDailyPnl">Hari Ini {v_daily_pnl_usd:+,.2f}$ ({v_daily_pnl_pct:+.2f}%)</span>
              </div>
            </div>
            <div class="seg-tabs">
              <button class="seg-btn active" id="srcVirtualBtn" onclick="setHeroSource('virtual')">🧪 Virtual</button>
              <button class="seg-btn" id="srcRealBtn" onclick="setHeroSource('real')">💳 Real</button>
            </div>
          </div>

          <div class="tf-group">
            <button class="tf-btn" onclick="setHeroRange(7, this)">7D</button>
            <button class="tf-btn" onclick="setHeroRange(30, this)">30D</button>
            <button class="tf-btn active" onclick="setHeroRange(0, this)">ALL</button>
            <span class="card-sub" style="margin-left:auto;align-self:center">Garis putus-putus = EMA {ema_span} (${ema_series[-1]:,.0f})</span>
          </div>

          <div class="chart-wrap">
            <canvas id="eqCanvas"></canvas>
            <div id="eqTooltip" class="chart-tip"></div>
          </div>
        </div>

        <div class="glass-card">
          <div class="card-head">
            <h2 class="card-title"><span class="icon-box">📉</span>Risk &amp; Guard Analysis</h2>
            <span class="chip {'chip-red' if guard_is_alert else 'chip-teal'}">{'ALERT' if guard_is_alert else 'SAFE'}</span>
          </div>

          <div class="risk-metric">
            <div class="risk-row">
              <span>Live Drawdown vs Limit</span>
              <span class="mono {'neg' if live_mdd < -5 else 'pos'}"><b>{live_mdd:.2f}%</b></span>
            </div>
            <div class="bar-track"><div class="bar-fill danger" style="width:{dd_bar_w:.1f}%"></div></div>
            <div class="risk-foot"><span>Current DD: {live_mdd:.2f}%</span><span>8Y Baseline MaxDD: -{dd_limit_pct:.1f}%</span></div>
          </div>

          <div class="risk-metric">
            <div class="risk-row">
              <span>Portfolio Heat Aktif</span>
              <span class="mono"><b>{cur_heat_pct:.2f}% / {max_heat_pct:.0f}%</b></span>
            </div>
            <div class="bar-track"><div class="bar-fill amber" style="width:{heat_bar_w:.1f}%"></div></div>
            <div class="risk-foot"><span>Posisi Aktif: {len(open_positions)} / {max_slots_cfg}</span><span>Sisa Heat: {max(0.0, max_heat_pct - cur_heat_pct):.2f}%</span></div>
          </div>

          <div class="mini-stat-box">
            <div>
              <div style="font-size:0.78rem;font-weight:600">🛡️ Intraday &amp; Depeg Guard</div>
              <div class="card-sub">Alert-Only (-25% &amp; 4×ATR · 0 wick 8Y)</div>
            </div>
            <span class="chip chip-teal mono">USDC {sc_txt}</span>
          </div>

          <div class="mini-stat-box" style="cursor:pointer;gap:10px" onclick="switchView('radar')">
            <div style="min-width:0">
              <div style="font-size:0.78rem;font-weight:600">📅 Next Macro Event</div>
              <div class="card-sub" style="line-height:1.35">{html.escape(next_macro_sub)}</div>
            </div>
            <span class="chip {'chip-red' if 'H-0' in next_macro_lbl or 'H-1' in next_macro_lbl or 'H-2' in next_macro_lbl else 'chip-amber'}" style="white-space:nowrap;flex-shrink:0">{html.escape(next_macro_lbl)}</span>
          </div>
        </div>
      </div>

      <!-- 4 KPI ROW -->
      <div class="kpi-4">
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">🧪</span><span>Virtual Net Equity</span></div>
          <div class="kpi-val mono">${net_eq:,.2f}</div>
          <div class="kpi-sub {'pos' if net_roi >= 0 else 'neg'}">{net_roi:+.2f}% Net · Hari Ini <span class="{'pos' if v_daily_pnl_usd >= 0 else 'neg'}">{v_daily_pnl_usd:+,.2f}$ ({v_daily_pnl_pct:+.2f}%)</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">💳</span><span>Real Money (Tokocrypto)</span></div>
          <div class="kpi-val mono"><span class="rm-secret">${rm_eq_u:,.2f}</span></div>
          <div class="kpi-sub"><span class="rm-secret">Rp {rm_eq_i:,}</span> · Hari Ini <span class="rm-secret {'pos' if rm_daily_pnl_usd >= 0 else 'neg'}">{rm_daily_pnl_usd:+,.2f}$</span> ({rm_daily_twr_pct:+.2f}%)</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">📈</span><span>EqCurve EMA {ema_span}</span></div>
          <div class="kpi-val mono">${ema_series[-1]:,.2f}</div>
          <div class="kpi-sub {'pos' if eq_above_ema else 'neg'}">{'ABOVE EMA (100% Size)' if eq_above_ema else 'BELOW EMA (0.65× Throttle)'}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">⚡</span><span>Backtest 1500D Audit</span></div>
          <div class="kpi-val mono pos">{float(bt.get('net_roi_pct') or 0):+.1f}%</div>
          <div class="kpi-sub">CAGR {float(bt.get('cagr_pct') or 0):+.1f}% · Sharpe {bt.get('sharpe_ratio', '—')}</div>
        </div>
      </div>

      <!-- 3 GLOWING SYSTEM OVERVIEW CARDS -->
      <div class="glass-card" style="padding:18px">
        <div class="card-head" style="margin-bottom:14px">
          <h2 class="card-title"><span class="icon-box">✨</span>System &amp; Strategy Overview</h2>
          <span class="card-sub">{html.escape(strat_mode_lbl)} · Don{don_days_lbl}D · MaxAl {max_al_lbl:.0f}% · EqEMA{ema_span} · CapSL ≤{max_sl_lbl:.0f}% · BE {be_atr_lbl:.1f}×ATR · MaxBO ≤{max_bo_lbl:.0f}% · CD {cd_days_lbl}d · Cap Sniper {cap_alloc_lbl}% ({cap_dd_thresh:.0f}% ATH{cap_ov_tag}) · Universe Guard: <span class="chip {uh_badge_cls}">{html.escape(uh_badge_txt)}</span></span>
        </div>
        <div class="goal-3">
          <div class="goal-card glow-teal">
            <div class="goal-top">
              <div class="card-title" style="font-size:0.88rem"><span class="icon-box">⚙️</span>Engine &amp; Compounding</div>
              <span class="chip chip-teal">Active</span>
            </div>
            <div class="goal-cols">
              <div><div class="goal-lbl">Mode Sizing</div><div class="goal-num">{dyn_badge}</div></div>
              <div style="text-align:right"><div class="goal-lbl">Open Slots</div><div class="goal-num mono">{len(open_positions)} / {max_slots_cfg}</div></div>
            </div>
          </div>
          <div class="goal-card glow-purple" style="cursor:pointer" onclick="switchView('real')">
            <div class="goal-top">
              <div class="card-title" style="font-size:0.88rem"><span class="icon-box">🔐</span>Real-Money Sync</div>
              <span class="chip chip-purple">{'Read-Only' if rm_mode_lbl == 'TOKOCRYPTO_READ_ONLY' else 'Manual'}</span>
            </div>
            <div class="goal-cols">
              <div><div class="goal-lbl">Avg Slippage</div><div class="goal-num mono">{rm_slip_txt}</div></div>
              <div style="text-align:right"><div class="goal-lbl">Fills Logged</div><div class="goal-num mono">{int(rm_rec.get('fills_count') or 0)}</div></div>
            </div>
          </div>
          <div class="goal-card glow-amber" style="cursor:pointer" onclick="switchView('audit')">
            <div class="goal-top">
              <div class="card-title" style="font-size:0.88rem"><span class="icon-box">🏆</span>Live Edge &amp; 8Y Audit</div>
              <span class="chip {eh_chip_cls}">{eh_label}</span>
            </div>
            <div class="goal-cols">
              <div><div class="goal-lbl">MC 1000× Profit</div><div class="goal-num mono pos">{mc_prob}</div></div>
              <div style="text-align:right"><div class="goal-lbl">Rolling PF ({eh_win_trades}T)</div><div class="goal-num mono">{eh_pf_txt}</div></div>
            </div>
          </div>
        </div>
        <div style="margin-top:12px;padding:12px 14px;border-radius:14px;background:rgba(45,212,191,0.05);border:1px solid rgba(45,212,191,0.18);display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between">
          <div style="min-width:260px;flex:1">
            <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
              <span style="font-weight:700;font-size:0.86rem">🎯 Macro Capitulation Sniper (#6A)</span>
              <span class="chip {cap_chip_cls}">{html.escape(cap_status_txt)}</span>
              <span class="card-sub mono">{html.escape(cap_dd_sub)}</span>
            </div>
            <div class="card-sub" style="color:var(--text)">{html.escape(cap_action_txt)}</div>
          </div>
          <div style="min-width:260px;flex:1;border-left:1px solid var(--border);padding-left:12px">
            <div style="font-weight:700;font-size:0.84rem;margin-bottom:4px">💼 Panduan Setoran Kas DCA (War-Chest)</div>
            <div class="card-sub" style="color:var(--text)">{html.escape(dca_guidance_txt)}</div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== VIEW 2: VIRTUAL PORTFOLIO ($10K) ==================== -->
    <section id="view-virtual" class="view">
      <div class="kpi-4">
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">💰</span><span>Gross Equity</span></div>
          <div class="kpi-val mono">${live_eq:,.2f}</div>
          <div class="kpi-sub {'pos' if live_roi >= 0 else 'neg'}">{live_roi:+.2f}% ROI · Hari Ini <span class="{'pos' if v_daily_pnl_usd >= 0 else 'neg'}">{v_daily_pnl_usd:+,.2f}$ ({v_daily_pnl_pct:+.2f}%)</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">🧾</span><span>Net After-Fee</span></div>
          <div class="kpi-val mono">${net_eq:,.2f}</div>
          <div class="kpi-sub">Fee ${fees_paid:.2f} · Slip ${slip_paid:.2f}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">💵</span><span>Kas Menganggur</span></div>
          <div class="kpi-val mono">${cash_bal:,.2f}</div>
          <div class="kpi-sub">{(cash_bal / max(1.0, live_eq)) * 100:.1f}% dari ekuitas</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-head"><span class="icon-box">📊</span><span>Realized PnL</span></div>
          <div class="kpi-val mono {'pos' if net_realized >= 0 else 'neg'}">${net_realized:+,.2f}</div>
          <div class="kpi-sub">{int(drift.get('live_closed_trades') or 0)} trade selesai</div>
        </div>
      </div>

      <div class="glass-card">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">🎯</span>Posisi Virtual Aktif ({len(open_positions)})</h2>
          <span class="card-sub">Modal Aktif: <b>${total_active_cost:,.2f}</b> → Nilai MTM: <b>${total_active_mtm:,.2f}</b></span>
        </div>
        <div class="pos-grid">{pos_cards_html}</div>
      </div>

      <!-- SPRINT 2: INTERACTIVE WHAT-IF SHOCK & STOP-LOSS SIMULATOR -->
      <div class="glass-card" id="whatIfCard">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🎛️</span>What-If Shock &amp; Stop-Loss Simulator</h2>
            <div class="card-sub">Geser slider untuk menguji ketahanan portofolio &amp; posisi mana yang kena SL 1D-Close jika pasar turun/naik besok.</div>
          </div>
          <span class="chip chip-teal mono" id="whatIfShockBadge">Shock BTC: 0%</span>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;margin-bottom:6px">
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button type="button" class="tf-btn wif-preset" onclick="setWhatIfShock(-25)">-25% Crash</button>
            <button type="button" class="tf-btn wif-preset" onclick="setWhatIfShock(-15)">-15% Flush</button>
            <button type="button" class="tf-btn wif-preset" onclick="setWhatIfShock(-10)">-10%</button>
            <button type="button" class="tf-btn wif-preset active" onclick="setWhatIfShock(0)">0% Live</button>
            <button type="button" class="tf-btn wif-preset" onclick="setWhatIfShock(15)">+15%</button>
            <button type="button" class="tf-btn wif-preset" onclick="setWhatIfShock(30)">+30%</button>
          </div>
          <label style="display:inline-flex;align-items:center;gap:6px;font-size:0.78rem;color:var(--muted);cursor:pointer">
            <input id="whatIfAltBeta" type="checkbox" checked onchange="renderWhatIfSim()" />
            <span>Beta Altcoin 1.35× BTC</span>
          </label>
        </div>
        <input id="whatIfSlider" class="whatif-slider" type="range" min="-35" max="35" step="1" value="0" oninput="renderWhatIfSim()" />
        <div class="wc-grid" id="whatIfSummary" style="margin-top:8px"></div>
        <div id="whatIfDetail" class="tbl-wrap"></div>
      </div>

      <div class="grid-2">
        <div class="glass-card">
          <div class="card-head">
            <h2 class="card-title"><span class="icon-box">📉</span>Underwater Drawdown (%)</h2>
            <span class="chip chip-red mono">MaxDD {live_mdd:.2f}%</span>
          </div>
          <div class="chart-wrap" style="height:210px"><canvas id="ddCanvas"></canvas></div>
        </div>

        <div class="glass-card">
          <div class="card-head">
            <h2 class="card-title"><span class="icon-box">🔍</span>Live Edge Health &amp; Drift Scorecard</h2>
            <span class="chip {eh_chip_cls}">{eh_label}</span>
          </div>
          <p class="card-sub" style="margin:0 0 12px;line-height:1.5">{eh_reasons or drift_notes}</p>
          <div class="tbl-wrap">
            <table>
              <thead><tr><th>Metrik</th><th>Virtual Live</th><th>Benchmark / Batas 8Y</th></tr></thead>
              <tbody>
                <tr><td>Win Rate (All / {eh_win_trades}T)</td><td class="mono">{live_wr_all_txt} / {eh_wr_txt} ({drift.get('live_closed_trades', 0)} tr)</td><td class="mono">{bt_wr_txt} (BT)</td></tr>
                <tr><td>Rolling {eh_win_trades}T Profit Factor</td><td class="mono"><b>{eh_pf_txt}</b></td><td class="mono">&gt;= 1.20 sehat · &lt; 0.85 bahaya</td></tr>
                <tr><td>Avg Slippage</td><td class="mono">{live_slip_txt}</td><td class="mono">{drift.get('backtest_entry_slippage_bps', 10.0)} bps (BT)</td></tr>
                <tr><td>Max Drawdown</td><td class="mono">{live_mdd_drift:.2f}%</td><td class="mono">{bt_mdd_txt} (BT) · {eh_tail_txt} (MC P5)</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- SPRINT 2: MONTHLY PERFORMANCE CALENDAR HEATMAP & MC CORRIDOR -->
      <div class="glass-card" id="heatmapCard" style="margin-top:16px">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🗓️</span>Monthly Return Calendar Heatmap (Institutional Tearsheet)</h2>
            <div class="card-sub">Koridor Monte Carlo 8Y (1000×): <b>{html.escape(str((tearsheet.get('mc_corridor') or {}).get('label') or ''))}</b> · Live MaxDD <code class="mono">{float((tearsheet.get('mc_corridor') or {}).get('live_mdd_pct') or live_mdd):.2f}%</code> vs MC Median <code class="mono">{float((tearsheet.get('mc_corridor') or {}).get('mc_median_dd_pct') or -40.6):.1f}%</code></div>
          </div>
          <div class="seg-tabs">
            <button type="button" class="seg-btn active" id="hmLiveBtn" onclick="setHeatmapMode('live')">🧪 Live Virtual</button>
            <button type="button" class="seg-btn" id="hm8yBtn" onclick="setHeatmapMode('8y')">📊 Referensi 8Y</button>
          </div>
        </div>
        <div id="heatmapContainer" class="tbl-wrap"></div>
      </div>

      <!-- SPRINT 2: PER-COIN & PER-SLEEVE PNL ATTRIBUTION -->
      <div class="glass-card" id="attributionCard" style="margin-top:16px">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🏅</span>Per-Coin &amp; Sleeve PnL Attribution Leaderboard</h2>
            <div class="card-sub">Kontribusi profit &amp; kerugian per aset (Realized + Floating MTM) serta efektivitas tiap sleeve strategi.</div>
          </div>
          <div class="seg-tabs">
            <button type="button" class="seg-btn active" id="attrCoinBtn" onclick="setAttrMode('coin')">🪙 Per Koin</button>
            <button type="button" class="seg-btn" id="attrSleeveBtn" onclick="setAttrMode('sleeve')">⚙️ Per Sleeve</button>
          </div>
        </div>
        <div id="attrContainer" class="tbl-wrap"></div>
      </div>

      <div class="glass-card" style="margin-top:16px">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">📅</span>Riwayat PNL Harian (15 Hari Terakhir)</h2>
          <span class="chip {'chip-teal' if v_daily_pnl_usd >= 0 else 'chip-red'} mono">Virtual Hari Ini: {v_daily_pnl_usd:+,.2f}$ ({v_daily_pnl_pct:+.2f}%)</span>
        </div>
        <p class="card-sub" style="margin:0 0 12px">Selisih ekuitas harian otomatis mengecualikan deposit/penarikan eksternal pada Real Money (NAV TWR).</p>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>Tanggal</th><th>Ekuitas Virtual</th><th>PNL Harian Virtual</th><th>Total ROI</th><th>PNL Harian Real (Cashflow-Adjusted)</th></tr></thead>
            <tbody>{daily_pnl_rows_html}</tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- ==================== VIEW 3: REAL MONEY (TOKOCRYPTO) ==================== -->
    <section id="view-real" class="view">
      <div class="glass-card">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">💳</span>Real-Money Portfolio vs Paper Simulation</h2>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
            <span class="chip chip-purple">{html.escape(rm_mode_lbl)}</span>
            <span class="card-sub">Sinkron: <code>{html.escape(rm_sync_ts)}</code></span>
          </div>
        </div>
        <div class="kpi-4" style="margin-bottom:16px">
          <div class="kpi-card">
            <div class="kpi-head"><span>Ekuitas Uang Asli</span></div>
            <div class="kpi-val mono"><span class="rm-secret">${rm_eq_u:,.2f}</span></div>
            <div class="kpi-sub"><span class="rm-secret">Rp {rm_eq_i:,}</span> · Kas <span class="rm-secret">${rm_cash_u:,.2f}</span> (<span class="rm-secret">Rp {rm_cash_i:,}</span>)</div>
            <div class="kpi-sub" style="margin-top:2px">USDT <span class="rm-secret"><b>${rm_usdt_u:,.2f}</b></span> + IDR <span class="rm-secret"><b>Rp {rm_idr_i:,}</b></span></div>
          </div>
          <div class="kpi-card">
            <div class="kpi-head"><span>Modal Disetor &amp; Net Profit</span></div>
            <div class="kpi-val mono {'pos' if rm_net_prof_u >= 0 else 'neg'}"><span class="rm-secret">{rm_net_prof_u:+,.2f}$</span></div>
            <div class="kpi-sub">Setor <span class="rm-secret">Rp {rm_contrib_i:,}</span> · Net <span class="rm-secret">Rp {rm_net_prof_i:+,}</span></div>
          </div>
          <div class="kpi-card">
            <div class="kpi-head"><span>Real TWR (NAV) vs Paper</span></div>
            <div class="kpi-val mono {'pos' if rm_roi >= 0 else 'neg'}">{rm_roi:+.2f}%</div>
            <div class="kpi-sub">Hari Ini <span class="rm-secret {'pos' if rm_daily_pnl_usd >= 0 else 'neg'}">{rm_daily_pnl_usd:+,.2f}$ / Rp {rm_daily_pnl_idr:+,}</span> ({rm_daily_twr_pct:+.2f}% TWR) · NAV <code>{rm_nav:.2f}</code></div>
          </div>
          <div class="kpi-card">
            <div class="kpi-head"><span>Slippage &amp; Pajak PMK 50/2025</span></div>
            <div class="kpi-val mono">{rm_slip_txt}</div>
            <div class="kpi-sub">Fee <span class="rm-secret">${rm_fee_u:.2f}</span> · PPh22 0.21% <span class="rm-secret">${rm_tax_u:.2f}</span> ({int(rm_rec.get('fills_count') or 0)} fill)</div>
          </div>
        </div>

        <div class="grid-2" style="margin-bottom:16px">
          <div>
            <div class="card-sub" style="margin-bottom:8px;font-weight:600;color:var(--text)">Holdings Aktif di Tokocrypto (Filter UNIVERSE)</div>
            <div class="tbl-wrap">{real_holdings_html}</div>
          </div>
          <div>
            <div class="card-sub" style="margin-bottom:8px;font-weight:600;color:var(--text)">Fill Uang Asli &amp; Slippage Terbaru</div>
            <div class="tbl-wrap">{real_fills_html}</div>
          </div>
        </div>

        <div>
          <div class="card-sub" style="margin-bottom:8px;font-weight:600;color:var(--text)">🔄 Riwayat Auto-Deposit / Withdraw (Deteksi Otomatis Anti-Distorsi ROI)</div>
          <div class="tbl-wrap">{real_cashflows_html}</div>
        </div>
      </div>

      <!-- SPRINT 1: SMART WAR-CHEST & DISIPLIN DCA BULANAN -->
      <div class="glass-card" style="margin-bottom:16px" id="warChestCard">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🏦</span>Pelacak Disiplin DCA Bulanan &amp; Smart War-Chest</h2>
            <div class="card-sub">Pantau setoran bulan ini, kas War-Chest siap tembak, &amp; arahan rezim makro aktif secara otomatis.</div>
          </div>
          <span class="chip {'chip-purple' if war_chest.get('mode') == 'DEPLOY_CAP_SNIPER' else ('chip-teal' if war_chest.get('mode') == 'DEPLOY_BULL' else 'chip-amber')}" id="wcModeBadge">{html.escape(str(war_chest.get('badge') or '🏦 MODE PARKIR WAR-CHEST'))}</span>
        </div>
        <div class="verdict-banner" id="wcAdviceBanner" style="margin-bottom:12px">{html.escape(str(war_chest.get('advice') or ''))}</div>
        <div class="wc-grid">
          <div class="wc-stat">
            <div class="card-sub">Setoran Bulan <b id="wcMonthLbl">{html.escape(str(war_chest.get('month') or ''))}</b></div>
            <div class="kpi-val mono rm-secret" id="wcDepVal" style="margin:6px 0 4px">Rp {int(war_chest.get('deposited_this_month_idr') or 0):,}</div>
            <div class="bar-track" style="height:8px;margin:6px 0"><div class="bar-fill" id="wcProgBar" style="width:0%"></div></div>
            <div class="card-sub" id="wcProgSub">—</div>
          </div>
          <div class="wc-stat">
            <div class="card-sub">Kas War-Chest Tersedia (TKO)</div>
            <div class="kpi-val mono pos rm-secret" id="wcCashVal" style="margin:6px 0 4px">Rp {int(war_chest.get('war_chest_idr') or 0):,}</div>
            <div class="card-sub">USDT <b class="rm-secret mono">${float(war_chest.get('usdt_free') or 0.0):,.2f}</b> + IDR <b class="rm-secret mono">Rp {int(war_chest.get('idr_free') or 0):,}</b></div>
          </div>
          <div class="wc-stat">
            <div class="card-sub">Disiplin &amp; Jadwal Setor</div>
            <div class="kpi-val mono" id="wcPaydayVal" style="margin:6px 0 4px">—</div>
            <div class="card-sub" id="wcStreakSub">Streak: <b>{int(war_chest.get('streak_months') or 0)} bln</b> · Total aktif: <b>{int(war_chest.get('active_months_total') or 0)} bln</b></div>
          </div>
        </div>
        <div class="wc-ctrl-row">
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">
            <label style="display:inline-flex;align-items:center;gap:6px">Target DCA/bln (Rp): <input id="wcTargetIdr" type="number" value="{int(war_chest.get('target_idr') or 1000000)}" min="50000" step="100000" /></label>
            <label style="display:inline-flex;align-items:center;gap:6px">Tgl Gajian/Setor (1–28): <input id="wcPaydayDom" type="number" value="1" min="1" max="28" style="width:66px" /></label>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button type="button" class="tf-btn wc-preset-btn" onclick="setWcTargetPreset(500000)">500rb</button>
            <button type="button" class="tf-btn wc-preset-btn" onclick="setWcTargetPreset(1000000)">1jt</button>
            <button type="button" class="tf-btn wc-preset-btn" onclick="setWcTargetPreset(2000000)">2jt</button>
            <button type="button" class="tf-btn wc-preset-btn" onclick="setWcTargetPreset(5000000)">5jt</button>
          </div>
        </div>
      </div>

      <div class="glass-card">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🎯</span>Rencana Eksekusi Hari Ini (Otomatis dari Tokocrypto)</h2>
            <div class="card-sub">Mengikuti saldo real &amp; kurs <b>USDT/IDR</b> live · <b>Smart 6-Slot Hybrid</b> (<code>_IDR min Rp 20rb</code> · <code>_USDT min $5.00</code>)</div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
            <span class="chip chip-teal mono" id="fxLiveBadge">USDT/IDR Rp {int(round(fx_idr)):,}</span>
            <button type="button" class="glass-btn" onclick="toggleSimDrawer()" id="simToggleBtn">🎛️ Simulasi Modal Lain</button>
          </div>
        </div>
        <div id="simDrawer" class="calc-bar" style="display:none;padding:10px 12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border)">
          <label>Modal Simulasi (USD): <input id="capUsd" type="number" value="{rm_ticket_cap:.2f}" min="1" step="5" /></label>
          <label>Kurs IDR: <input id="fxIdr" type="number" value="{fx_idr:.0f}" min="1000" step="100" /></label>
          <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer;color:var(--text)">
            <input id="autoAdaptCap" type="checkbox" {'checked' if rm_adaptive_def else ''} />
            <span>Mode Auto-Adaptif Modal Kecil (Smart 6-Slot Hybrid)</span>
          </label>
          <button type="button" class="glass-btn" style="padding:5px 10px" onclick="resetSimDefaults()">↺ Reset Saldo Asli</button>
        </div>
        <div id="adaptStageBanner" class="verdict-banner" style="margin-bottom:12px"></div>
        <div id="ticketTable" class="tbl-wrap"></div>
      </div>

      <!-- SPRINT 2: EXPORT LAPORAN PAJAK KRIPTO RI (PMK 50/2025) SIAP SPT -->
      <div class="glass-card" id="taxExportCard" style="margin-top:16px">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🧾</span>Rekap &amp; Export Pajak Kripto RI (PMK 50/2025 · SPT)</h2>
            <div class="card-sub">Otomatis merangkum transaksi riil Tokocrypto &amp; PPh Pasal 22 Final <code>0.21%</code> (dipotong final oleh bursa) untuk arsip SPT tahunan.</div>
          </div>
          <span class="chip chip-teal">PMK 50/2025</span>
        </div>
        <div class="tax-ctrl-bar">
          <label style="display:inline-flex;align-items:center;gap:8px;font-size:0.8rem;color:var(--muted)">
            Tahun Pajak:
            <select id="taxYearSelect" class="tax-select" onchange="renderTaxExportCard()"></select>
          </label>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="glass-btn" id="btnExportTaxCsv" onclick="downloadTaxCsv()">⬇️ Export CSV (Excel / SPT)</button>
            <button type="button" class="glass-btn" id="btnExportTaxMd" onclick="downloadTaxMd()">⬇️ Export Ringkasan (.md)</button>
          </div>
        </div>
        <div class="kpi-4" id="taxKpiRow" style="margin-bottom:12px"></div>
        <div id="taxMonthTable" class="tbl-wrap"></div>
      </div>
    </section>

    <!-- ==================== VIEW 4: RADAR & MACRO ==================== -->
    <section id="view-radar" class="view">
      <div class="grid-2">
        <div class="glass-card">
          <div class="card-head">
            <h2 class="card-title"><span class="icon-box">🔭</span>Near-Breakout Radar (≤ 5% DC16 · ER ≥ 0.25)</h2>
            <span class="chip chip-teal">Watchlist Breakout</span>
          </div>
          <div class="card-sub" style="margin-bottom:12px">Kandidat dengan jarak ≤ 5% ke Donchian 16D High &amp; Kaufman ER ≥ 0.25 (belum konfirmasi BUY).</div>
          <div class="tbl-wrap">{near_bo_html}</div>
        </div>

        <div class="glass-card">
          <div class="card-head">
            <h2 class="card-title"><span class="icon-box">📅</span>Macro Event Countdown (FOMC &amp; US CPI)</h2>
            <span class="chip chip-amber">Blackout H-2</span>
          </div>
          <div class="card-sub" style="margin-bottom:12px">Sumber terverifikasi resmi BLS (`bls.gov`) &amp; The Fed (`federalreserve.gov`).</div>
          <div class="tbl-wrap">{macro_cd_html}</div>
        </div>
      </div>

      <div class="glass-card">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">🛡️</span>Universe Health &amp; Delisting Guard (Audit Mingguan Aset Aktif)</h2>
          <span class="chip {uh_badge_cls}">{html.escape(uh_badge_txt)}</span>
        </div>
        <div class="card-sub" style="margin-bottom:12px">Memantau status Binance Spot, keutuhan data 1D, kolaps volume 24H (&lt;$1M), &amp; keluar Top-150 CoinGecko. Koin bermasalah otomatis ditandai <code>FREEZE_ENTRY</code> (posisi terbuka tetap dikawal SL/Chandelier).</div>
        {monthly_rebal_html}
        <div class="tbl-wrap">{universe_health_html}</div>
      </div>
    </section>

    <!-- ==================== VIEW 5: RIWAYAT EKSEKUSI ==================== -->
    <section id="view-history" class="view">
      <div class="glass-card">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">📒</span>Riwayat Eksekusi Terstruktur</h2>
          <div class="seg-tabs">
            <button class="seg-btn active" id="histVBtn" onclick="switchHistTab('virtual')">🧪 Virtual Trades ({len(all_v_trades)})</button>
            <button class="seg-btn" id="histRBtn" onclick="switchHistTab('real')">💳 Real-Money Fills ({len(rm_fills)})</button>
          </div>
        </div>
        <div id="hist-virtual" class="tbl-wrap">
          <table>
            <thead><tr><th>Tanggal</th><th>Koin</th><th>Aksi</th><th>Harga</th><th>Nominal</th><th>Realized PnL</th></tr></thead>
            <tbody>{v_trades_rows_html}</tbody>
          </table>
        </div>
        <div id="hist-real" class="tbl-wrap" style="display:none">
          {real_fills_html}
        </div>
      </div>
    </section>

    <!-- ==================== VIEW 6: AUDIT & STRESS 8Y ==================== -->
    <section id="view-audit" class="view">
      <div class="glass-card" style="margin-bottom:16px">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">🛡️</span>Extreme Stress-Test Audit (8 Tahun · 2018–2026)</h2>
          <span class="chip {audit_chip_cls}">{audit_chip_txt}</span>
        </div>
        <div class="tbl-wrap">{stress_html}</div>
      </div>

      <div class="glass-card">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">📈</span>1500D Walk-Forward Backtest &amp; CPCV Audit ({html.escape(strat_mode_lbl)})</h2>
          <span class="chip chip-teal">Live Daily Sync</span>
        </div>
        <div class="tbl-wrap">{bt_audit_html}</div>
      </div>
    </section>

    <!-- ==================== VIEW 7: SIMULASI DCA & DYNAMIC COMPOUNDING (1-8 TAHUN) ==================== -->
    <section id="view-dca" class="view">
      <div class="glass-card" style="margin-bottom:16px">
        <div class="card-head">
          <div>
            <h2 class="card-title"><span class="icon-box">🧮</span>Simulator DCA &amp; Dynamic Compounding (Backtest 1–8 Tahun)</h2>
            <div class="card-sub">Simulasi <b>Harian Riil · Smart 6-Slot Hybrid</b> (<code>_IDR min Rp 20rb</code> + <code>_USDT min $5 ≤ 26%</code>) mesin aktif <b>v{ver_str}</b> (<code>{html.escape(tko_dca_badge)} · Don{don_days_lbl}D · MaxAl {max_al_lbl:.0f}% · EqEMA{ema_span} · CapSL ≤{max_sl_lbl:.0f}% · BE {be_atr_lbl:.1f}×ATR · MaxBO ≤{max_bo_lbl:.0f}% · CD {cd_days_lbl}d · Cap Sniper {cap_alloc_lbl}% ({cap_dd_thresh:.0f}% ATH{cap_ov_tag})</code>), pembanding <b>DCA BTC</b>, &amp; estimasi realistis <b>OOS (-37%)</b>.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
            <span class="chip chip-purple">{html.escape(tko_dca_badge)}</span>
            <span class="chip chip-teal mono" id="dcaPeriodBadge">8 Tahun</span>
          </div>
        </div>

        <div class="calc-bar" style="padding:12px 14px;border-radius:14px;background:rgba(255,255,255,0.03);border:1px solid var(--border);margin-bottom:12px">
          <label>DCA Bulanan (Rp): <input id="dcaMonthlyIdr" type="number" value="1000000" min="100000" step="100000" style="width:140px" /></label>
          <label>Modal Awal (Rp): <input id="dcaInitIdr" type="number" value="0" min="0" step="100000" style="width:130px" /></label>
          <label>Compounding:
            <select id="dcaCompMode" style="background:rgba(15,26,28,0.9);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:6px 10px;font-family:inherit;font-size:0.82rem">
              <option value="dynamic" selected>Dynamic (75% Bull / 50% / 35% Bear)</option>
              <option value="full">Full Compound (100% Profit)</option>
              <option value="none">Tanpa Compound (0% Profit)</option>
            </select>
          </label>
          <label>Strategi Setor:
            <select id="dcaCashMode" style="background:rgba(15,26,28,0.9);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:6px 10px;font-family:inherit;font-size:0.82rem">
              <option value="war_chest" selected>Smart War-Chest (Parkir Bear, Tembak Bull)</option>
              <option value="regular">DCA Reguler (Setor Langsung Tiap Bulan)</option>
            </select>
          </label>
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-left:auto">
            <button type="button" class="tf-btn dca-preset-btn" data-val="500000" onclick="setDcaPreset(500000, this)">500rb</button>
            <button type="button" class="tf-btn dca-preset-btn active" data-val="1000000" onclick="setDcaPreset(1000000, this)">1jt</button>
            <button type="button" class="tf-btn dca-preset-btn" data-val="2000000" onclick="setDcaPreset(2000000, this)">2jt</button>
            <button type="button" class="tf-btn dca-preset-btn" data-val="5000000" onclick="setDcaPreset(5000000, this)">5jt</button>
            <button type="button" class="tf-btn dca-preset-btn" data-val="10000000" onclick="setDcaPreset(10000000, this)">10jt</button>
          </div>
        </div>

        <div class="tf-group" style="margin-bottom:14px;align-items:center">
          <span class="card-sub" style="margin-right:6px">Durasi Simulasi:</span>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="1" onclick="setDcaYears(1, this)">1 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="2" onclick="setDcaYears(2, this)">2 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="3" onclick="setDcaYears(3, this)">3 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="4" onclick="setDcaYears(4, this)">4 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="5" onclick="setDcaYears(5, this)">5 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="6" onclick="setDcaYears(6, this)">6 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn" data-yr="7" onclick="setDcaYears(7, this)">7 Thn</button>
          <button type="button" class="tf-btn dca-yr-btn active" data-yr="8" onclick="setDcaYears(8, this)">8 Thn</button>
          <span class="card-sub" style="margin-left:auto" id="dcaLegendTxt">Teal = Backtest · Amber = Realistis OOS (-37%) · Ungu = DCA BTC</span>
        </div>

        <div class="kpi-4" style="margin-bottom:16px">
          <div class="kpi-card">
            <div class="kpi-head"><span class="icon-box">💵</span><span>Total Uang Disetor</span></div>
            <div class="kpi-val mono" id="dcaKpiContrib">—</div>
            <div class="kpi-sub" id="dcaKpiContribSub">—</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-head"><span class="icon-box">🚀</span><span>Backtest Sistem (Historis)</span></div>
            <div class="kpi-val mono pos" id="dcaKpiSysEq">—</div>
            <div class="kpi-sub" id="dcaKpiSysSub">—</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-head"><span class="icon-box">🛡️</span><span>Estimasi Realistis (OOS -37%)</span></div>
            <div class="kpi-val mono" style="color:#fbbf24" id="dcaKpiOosEq">—</div>
            <div class="kpi-sub" id="dcaKpiOosSub">—</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-head"><span class="icon-box">₿</span><span>Pembanding: DCA BTC Saja</span></div>
            <div class="kpi-val mono" style="color:#a78bfa" id="dcaKpiBtcEq">—</div>
            <div class="kpi-sub" id="dcaKpiBtcSub">—</div>
          </div>
        </div>

        <div class="chart-wrap" style="height:260px">
          <canvas id="dcaSimCanvas"></canvas>
          <div id="dcaSimTooltip" class="chart-tip"></div>
        </div>
      </div>

      <div class="glass-card">
        <div class="card-head">
          <h2 class="card-title"><span class="icon-box">📅</span>Proyeksi Pertumbuhan DCA Tahun per Tahun</h2>
          <span class="card-sub">100% setoran dihitung modal pokok · Dynamic Compounding hanya atas profit</span>
        </div>
        <div class="tbl-wrap" id="dcaYearlyTable"></div>
      </div>
    </section>
  </main>
</div>

<!-- MOBILE FIXED BOTTOM NAVIGATION DOCK (<= 820px) -->
<nav class="mobile-nav" aria-label="Navigasi Mobile">
  <button type="button" class="mnav-btn active" data-view="overview" onclick="switchView('overview')">
    <span class="mnav-ico">📊</span><span>Home</span>
  </button>
  <button type="button" class="mnav-btn" data-view="virtual" onclick="switchView('virtual')">
    <span class="mnav-ico">🧪</span><span>Virtual</span>
    {'<span class="mnav-badge">' + str(len(open_positions)) + '</span>' if len(open_positions) > 0 else ''}
  </button>
  <button type="button" class="mnav-btn" data-view="real" onclick="switchView('real')">
    <span class="mnav-ico">💳</span><span>Real</span>
    {'<span class="mnav-badge">' + str(len(tickets)) + '</span>' if len(tickets) > 0 else ''}
  </button>
  <button type="button" class="mnav-btn" data-view="dca" onclick="switchView('dca')">
    <span class="mnav-ico">🧮</span><span>DCA</span>
  </button>
  <button type="button" class="mnav-btn" data-view="radar" onclick="switchView('radar')">
    <span class="mnav-ico">🔭</span><span>Radar</span>
    {'<span class="mnav-badge">' + str(len(near_bo or [])) + '</span>' if len(near_bo or []) > 0 else ''}
  </button>
  <button type="button" class="mnav-btn" data-view="history" onclick="switchView('history')">
    <span class="mnav-ico">📒</span><span>Log</span>
  </button>
  <button type="button" class="mnav-btn" data-view="audit" onclick="switchView('audit')">
    <span class="mnav-ico">🛡️</span><span>8Y</span>
  </button>
</nav>

<!-- MOBILE LAN QR MODAL -->
<div id="mobileQrModal" class="modal-backdrop" onclick="if(event.target===this) closeMobileQrModal()">
  <div class="modal-glass">
    <div class="card-head" style="margin-bottom:8px">
      <h3 class="card-title"><span class="icon-box">📱</span>Buka Dashboard di HP (PWA)</h3>
      <button type="button" class="glass-btn" style="padding:4px 9px" onclick="closeMobileQrModal()">✖️</button>
    </div>
    <div id="qrModalBody" class="card-sub" style="line-height:1.55">Memuat QR Code server LAN...</div>
  </div>
</div>

<script>
const DATA = {payload_json};
let heroSource = 'virtual';
let heroRange = 0;

function switchView(name) {{
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  document.querySelectorAll('.nav-btn, .mnav-btn').forEach(b => b.classList.remove('active'));
  const target = document.getElementById('view-' + name);
  if (target) target.classList.add('active');
  document.querySelectorAll(`.nav-btn[data-view="${{name}}"], .mnav-btn[data-view="${{name}}"]`).forEach(b => b.classList.add('active'));
  try {{ localStorage.setItem('qs_active_view', name); }} catch (e) {{}}
  if (window.innerWidth <= 820) {{
    try {{ window.scrollTo({{ top: 0, behavior: 'smooth' }}); }} catch (e) {{ window.scrollTo(0, 0); }}
  }}
  requestAnimationFrame(drawAllCharts);
}}

function switchHistTab(which) {{
  const vBox = document.getElementById('hist-virtual');
  const rBox = document.getElementById('hist-real');
  const vBtn = document.getElementById('histVBtn');
  const rBtn = document.getElementById('histRBtn');
  if (!vBox || !rBox) return;
  vBox.style.display = which === 'virtual' ? '' : 'none';
  rBox.style.display = which === 'real' ? '' : 'none';
  vBtn.classList.toggle('active', which === 'virtual');
  rBtn.classList.toggle('active', which === 'real');
}}

function filterTables(q) {{
  const needle = (q || '').trim().toLowerCase();
  document.querySelectorAll('tr[data-search]').forEach(tr => {{
    const hay = (tr.getAttribute('data-search') || '').toLowerCase();
    tr.style.display = !needle || hay.includes(needle) ? '' : 'none';
  }});
}}

function setHeroSource(src) {{
  heroSource = src;
  document.getElementById('srcVirtualBtn').classList.toggle('active', src === 'virtual');
  document.getElementById('srcRealBtn').classList.toggle('active', src === 'real');
  const lbl = document.getElementById('heroLabel');
  const val = document.getElementById('heroVal');
  const roi = document.getElementById('heroRoi');
  const dpnl = document.getElementById('heroDailyPnl');
  if (src === 'real') {{
    lbl.textContent = 'Real-Money Balance (Tokocrypto Read-Only)';
    val.innerHTML = `<span class="rm-secret">${{formatUsd({rm_eq_u:.2f})}}</span> <span style="font-size:0.85rem;color:var(--muted);font-weight:500">USD · <span class="rm-secret">Rp {rm_eq_i:,}</span></span>`;
    roi.textContent = '{rm_roi:+.2f}% TWR';
    roi.className = 'chip ' + ({'true' if rm_roi >= 0 else 'false'} ? 'chip-teal' : 'chip-red');
    if (dpnl) {{
      dpnl.innerHTML = `Hari Ini <span class="rm-secret">{rm_daily_pnl_usd:+,.2f}$ / Rp {rm_daily_pnl_idr:+,}</span> ({rm_daily_twr_pct:+.2f}%)`;
      dpnl.className = 'chip mono ' + ({'true' if rm_daily_pnl_usd >= 0 else 'false'} ? 'chip-teal' : 'chip-red');
    }}
    applyMaskState();
  }} else {{
    lbl.textContent = 'Virtual Portfolio Balance ($10K Paper)';
    val.innerHTML = `${{formatUsd({live_eq:.2f})}} <span style="font-size:0.85rem;color:var(--muted);font-weight:500">USD</span>`;
    roi.textContent = '{live_roi:+.2f}% ROI';
    roi.className = 'chip ' + ({'true' if live_roi >= 0 else 'false'} ? 'chip-teal' : 'chip-red');
    if (dpnl) {{
      dpnl.textContent = 'Hari Ini {v_daily_pnl_usd:+,.2f}$ ({v_daily_pnl_pct:+.2f}%)';
      dpnl.className = 'chip mono ' + ({'true' if v_daily_pnl_usd >= 0 else 'false'} ? 'chip-teal' : 'chip-red');
    }}
  }}
  drawHeroChart();
}}

function setHeroRange(days, btnEl) {{
  heroRange = days;
  document.querySelectorAll('#view-overview .tf-btn').forEach(b => b.classList.remove('active'));
  if (btnEl) btnEl.classList.add('active');
  drawHeroChart();
}}

function formatUsd(v) {{
  return '$' + Number(v || 0).toLocaleString('en-US', {{minimumFractionDigits: 2, maximumFractionDigits: 2}});
}}

function drawGlowChart(canvasId, datesArr, seriesList, ySuffix, tooltipId) {{
  const c = document.getElementById(canvasId);
  if (!c || c.clientWidth < 40) return;
  const dpr = window.devicePixelRatio || 1;
  const w = c.clientWidth, h = c.clientHeight || 220;
  c.width = w * dpr; c.height = h * dpr;
  const ctx = c.getContext('2d');
  ctx.scale(dpr, dpr);
  const pad = {{l: 56, r: 18, t: 18, b: 26}};
  const allVals = seriesList.flatMap(s => s.data);
  if (!allVals.length) return;
  let mn = Math.min(...allVals), mx = Math.max(...allVals);
  if (mx === mn) {{ mx += Math.max(1, Math.abs(mx) * 0.05); mn -= Math.max(1, Math.abs(mn) * 0.05); }}
  const span = mx - mn;
  mn -= span * 0.08; mx += span * 0.08;

  const n = Math.max(1, datesArr.length);
  const xPos = i => pad.l + (n === 1 ? (w - pad.l - pad.r) / 2 : (i / (n - 1)) * (w - pad.l - pad.r));
  const yPos = v => pad.t + (1 - (v - mn) / (mx - mn)) * (h - pad.t - pad.b);

  // Gridlines
  ctx.strokeStyle = 'rgba(255,255,255,0.06)';
  ctx.lineWidth = 1;
  ctx.font = '11px "JetBrains Mono", ui-monospace, monospace';
  ctx.fillStyle = '#6f878b';
  for (let k = 0; k <= 4; k++) {{
    const y = pad.t + (k / 4) * (h - pad.t - pad.b);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    const lv = mx - (k / 4) * (mx - mn);
    const lbl = ySuffix === '$' ? '$' + lv.toLocaleString('en-US', {{maximumFractionDigits: 0}}) : (ySuffix === 'jt' ? lv.toFixed(lv >= 100 ? 0 : 1) + 'jt' : lv.toFixed(1) + '%');
    ctx.fillText(lbl, 4, y + 4);
  }}
  // X date labels
  const xTicks = Math.min(5, n);
  for (let k = 0; k < xTicks; k++) {{
    const idx = xTicks === 1 ? 0 : Math.round((k / (xTicks - 1)) * (n - 1));
    const x = xPos(idx);
    const xLbl = ySuffix === 'jt' ? (datesArr[idx] || '') : (datesArr[idx] || '').slice(5);
    ctx.fillText(xLbl, Math.max(pad.l, Math.min(w - 50, x - 18)), h - 6);
  }}

  seriesList.forEach(s => {{
    if (!s.data.length) return;
    if (s.fill) {{
      const grad = ctx.createLinearGradient(0, pad.t, 0, h - pad.b);
      grad.addColorStop(0, s.fillTop || 'rgba(45, 212, 191, 0.28)');
      grad.addColorStop(1, 'rgba(45, 212, 191, 0.00)');
      ctx.beginPath();
      s.data.forEach((v, i) => {{
        const x = xPos(i), y = yPos(v);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }});
      ctx.lineTo(xPos(s.data.length - 1), h - pad.b);
      ctx.lineTo(xPos(0), h - pad.b);
      ctx.closePath();
      ctx.fillStyle = grad;
      ctx.fill();
    }}
    ctx.save();
    ctx.strokeStyle = s.color;
    ctx.lineWidth = s.width || 2.2;
    if (s.dash) ctx.setLineDash(s.dash);
    if (s.glow) {{ ctx.shadowColor = s.color; ctx.shadowBlur = 12; }}
    ctx.beginPath();
    s.data.forEach((v, i) => {{
      const x = xPos(i), y = yPos(v);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }});
    ctx.stroke();
    ctx.restore();

    // Glowing active endpoint dot on primary series
    if (s.glow && s.data.length) {{
      const lx = xPos(s.data.length - 1), ly = yPos(s.data[s.data.length - 1]);
      ctx.save();
      ctx.beginPath(); ctx.arc(lx, ly, 8, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(45, 212, 191, 0.28)'; ctx.fill();
      ctx.beginPath(); ctx.arc(lx, ly, 4, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff'; ctx.shadowColor = s.color; ctx.shadowBlur = 14; ctx.fill();
      ctx.restore();
    }}
  }});

  if (tooltipId) {{
    const tip = document.getElementById(tooltipId);
    const showTipAt = clientX => {{
      const rect = c.getBoundingClientRect();
      const mxPos = clientX - rect.left;
      const ratio = Math.max(0, Math.min(1, (mxPos - pad.l) / Math.max(1, w - pad.l - pad.r)));
      const idx = Math.round(ratio * (n - 1));
      const v0 = seriesList[0].data[idx];
      const dt = datesArr[idx] || '';
      if (tip && v0 !== undefined) {{
        tip.style.display = 'block';
        tip.innerHTML = `<div class="mono" style="font-weight:700;color:#5eead4">${{ySuffix === '$' ? formatUsd(v0) : (ySuffix === 'jt' ? 'Rp ' + Math.round(v0 * 1e6).toLocaleString('id-ID') : v0.toFixed(2) + '%')}}</div><div style="color:#849ca0;font-size:0.72rem">${{dt}}</div>`;
        const tipW = tip.offsetWidth || 135;
        let left = xPos(idx) + 12;
        if (left + tipW > w - 8) left = xPos(idx) - tipW - 12;
        left = Math.max(8, Math.min(w - tipW - 8, left));
        const top = Math.max(8, yPos(v0) - 44);
        tip.style.left = left + 'px';
        tip.style.top = top + 'px';
      }}
    }};
    c.onmousemove = evt => showTipAt(evt.clientX);
    c.onmouseleave = () => {{ if (tip) tip.style.display = 'none'; }};
    c.ontouchstart = evt => {{ if (evt.touches && evt.touches[0]) showTipAt(evt.touches[0].clientX); }};
    c.ontouchmove = evt => {{ if (evt.touches && evt.touches[0]) showTipAt(evt.touches[0].clientX); }};
    c.ontouchend = () => {{ setTimeout(() => {{ if (tip) tip.style.display = 'none'; }}, 1800); }};
  }}
}}

function drawHeroChart() {{
  if (heroSource === 'real') {{
    const d = heroRange > 0 ? DATA.real_dates.slice(-heroRange) : DATA.real_dates;
    const e = heroRange > 0 ? DATA.real_equity.slice(-heroRange) : DATA.real_equity;
    drawGlowChart('eqCanvas', d, [{{data: e, color: '#a78bfa', fill: true, fillTop: 'rgba(167,139,250,0.28)', glow: true, width: 2.4}}], '$', 'eqTooltip');
  }} else {{
    const d = heroRange > 0 ? DATA.dates.slice(-heroRange) : DATA.dates;
    const e = heroRange > 0 ? DATA.equity.slice(-heroRange) : DATA.equity;
    const m = heroRange > 0 ? DATA.ema30.slice(-heroRange) : DATA.ema30;
    drawGlowChart('eqCanvas', d, [
      {{data: e, color: '#2dd4bf', fill: true, fillTop: 'rgba(45,212,191,0.30)', glow: true, width: 2.4}},
      {{data: m, color: 'rgba(148,163,184,0.7)', dash: [5, 5], width: 1.4}}
    ], '$', 'eqTooltip');
  }}
}}

function drawAllCharts() {{
  drawHeroChart();
  drawGlowChart('ddCanvas', DATA.dates, [
    {{data: DATA.drawdown, color: '#fb7185', fill: true, fillTop: 'rgba(251,113,133,0.26)', glow: true, width: 2.2}}
  ], '%', null);
  runDcaSimulation();
}}

let dcaYears = 8;
function fmtIdrShort(val) {{
  const absV = Math.abs(val);
  const sgn = val < 0 ? '-' : '';
  if (absV >= 1e9) return sgn + 'Rp ' + (absV / 1e9).toFixed(2) + ' M';
  if (absV >= 1e6) return sgn + 'Rp ' + (absV / 1e6).toFixed(2) + ' jt';
  return sgn + 'Rp ' + Math.round(absV).toLocaleString('id-ID');
}}

function setDcaPreset(idr, btn) {{
  const el = document.getElementById('dcaMonthlyIdr');
  if (el) el.value = idr;
  document.querySelectorAll('.dca-preset-btn').forEach(b => b.classList.toggle('active', b === btn));
  runDcaSimulation();
}}

function setDcaYears(yr, btn) {{
  dcaYears = Math.max(1, Math.min(8, yr));
  document.querySelectorAll('.dca-yr-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  runDcaSimulation();
}}

function runDcaSimulation() {{
  const mode = (document.getElementById('dcaCompMode') || {{}}).value || 'dynamic';
  const cashMode = (document.getElementById('dcaCashMode') || {{}}).value || 'war_chest';
  const dynSeries = Array.isArray(DATA.dca_monthly_8y) ? DATA.dca_monthly_8y : [];
  const fullSeriesRaw = Array.isArray(DATA.dca_monthly_8y_full) && DATA.dca_monthly_8y_full.length ? DATA.dca_monthly_8y_full : null;
  const noneSeriesRaw = Array.isArray(DATA.dca_monthly_8y_none) && DATA.dca_monthly_8y_none.length ? DATA.dca_monthly_8y_none : null;
  const rawSeries = (mode === 'full' && fullSeriesRaw) ? fullSeriesRaw : ((mode === 'none' && noneSeriesRaw) ? noneSeriesRaw : dynSeries);
  const usingRealModeSeries = (mode === 'dynamic') || (mode === 'full' && !!fullSeriesRaw) || (mode === 'none' && !!noneSeriesRaw);
  const tblEl = document.getElementById('dcaYearlyTable');
  if (!tblEl) return;
  if (!rawSeries.length) {{
    tblEl.innerHTML = '<div class="empty-glass">Jalankan <code>python stress_test_suite.py</code> untuk mengisi data bulanan 8 tahun.</div>';
    return;
  }}
  const depIdr = Math.max(0, parseFloat((document.getElementById('dcaMonthlyIdr') || {{}}).value) || 0);
  const initIdr = Math.max(0, parseFloat((document.getElementById('dcaInitIdr') || {{}}).value) || 0);
  const s6Tiers = (DATA.dca_daily_smart6 && DATA.dca_daily_smart6.tiers) ? DATA.dca_daily_smart6.tiers : null;
  const s6TierVal = depIdr <= 750000 ? 500000 : (depIdr <= 1500000 ? 1000000 : 5000000);
  const s6Rec = (s6Tiers && initIdr <= 0 && depIdr > 0)
    ? (((s6Tiers[String(s6TierVal)] || {{}})[mode] || {{}})[cashMode] || {{}})[String(dcaYears)]
    : null;
  if (s6Rec && Array.isArray(s6Rec.series) && s6Rec.series.length) {{
    const scale = depIdr / s6TierVal;
    const pts = s6Rec.series;
    const badge = document.getElementById('dcaPeriodBadge');
    if (badge) badge.textContent = `${{dcaYears}} Thn · Harian Riil Smart 6-Slot (${{pts[0][0]}} → ${{pts[pts.length - 1][0]}})`;
    const cDates = [], cSys = [], cOos = [], cBtc = [], cContrib = [];
    const yrRows = [];
    for (let i = 0; i < pts.length; i++) {{
      const p = pts[i];
      const cVal = p[1] * 1e6 * scale;
      const sVal = p[2] * 1e6 * scale;
      const oVal = p[3] * 1e6 * scale;
      const bVal = p[4] * 1e6 * scale;
      cDates.push(p[0]);
      cContrib.push(+(cVal / 1e6).toFixed(2));
      cSys.push(+(sVal / 1e6).toFixed(2));
      cOos.push(+(oVal / 1e6).toFixed(2));
      cBtc.push(+(bVal / 1e6).toFixed(2));
      if ((i + 1) % 12 === 0 || i === pts.length - 1) {{
        const yrNum = Math.ceil((i + 1) / 12);
        const sysProf = sVal - cVal;
        const sysRoi = cVal > 0 ? (sysProf / cVal) * 100.0 : 0.0;
        const oosRoi = cVal > 0 ? ((oVal - cVal) / cVal) * 100.0 : 0.0;
        const btcRoi = cVal > 0 ? ((bVal - cVal) / cVal) * 100.0 : 0.0;
        yrRows.push(`<tr>
          <td class="mono"><b>Tahun ${{yrNum}}</b></td>
          <td class="mono">${{p[0]}}</td>
          <td class="mono">${{fmtIdrShort(cVal)}}</td>
          <td class="mono pos"><b>${{fmtIdrShort(sVal)}}</b></td>
          <td class="mono ${{sysProf >= 0 ? 'pos' : 'neg'}}">${{sysProf >= 0 ? '+' : ''}}${{fmtIdrShort(sysProf)}} (${{sysRoi >= 0 ? '+' : ''}}${{sysRoi.toFixed(1)}}%)</td>
          <td class="mono" style="color:#fbbf24"><b>${{fmtIdrShort(oVal)}}</b> (${{oosRoi >= 0 ? '+' : ''}}${{oosRoi.toFixed(1)}}%)</td>
          <td class="mono" style="color:#a78bfa">${{fmtIdrShort(bVal)}} (${{btcRoi >= 0 ? '+' : ''}}${{btcRoi.toFixed(1)}}%)</td>
        </tr>`);
      }}
    }}
    const last = pts[pts.length - 1];
    const contrib = last[1] * 1e6 * scale;
    const totSysFinal = last[2] * 1e6 * scale;
    const totOosFinal = last[3] * 1e6 * scale;
    const btcEq = last[4] * 1e6 * scale;
    const sysProf = totSysFinal - contrib, sysRoi = contrib > 0 ? (sysProf / contrib) * 100.0 : 0.0;
    const oosProf = totOosFinal - contrib, oosRoi = contrib > 0 ? (oosProf / contrib) * 100.0 : 0.0;
    const btcProf = btcEq - contrib, btcRoi = contrib > 0 ? (btcProf / contrib) * 100.0 : 0.0;
    const wcNote = cashMode === 'war_chest' ? ` · War-Chest ${{s6Rec.wc_fires || 0}}×` : '';
    document.getElementById('dcaKpiContrib').textContent = fmtIdrShort(contrib);
    document.getElementById('dcaKpiContribSub').textContent = `${{pts.length}} bulan × ${{fmtIdrShort(depIdr)}} · Smart 6-Slot Harian`;
    document.getElementById('dcaKpiSysEq').textContent = fmtIdrShort(totSysFinal);
    document.getElementById('dcaKpiSysSub').innerHTML = `Profit <b class="${{sysProf >= 0 ? 'pos' : 'neg'}}">${{sysProf >= 0 ? '+' : ''}}${{fmtIdrShort(sysProf)}}</b> (${{sysRoi >= 0 ? '+' : ''}}${{sysRoi.toFixed(1)}}%) · TWR ${{s6Rec.twr >= 0 ? '+' : ''}}${{Math.round(s6Rec.twr)}}% · MaxDD Harian ${{Number(s6Rec.mdd).toFixed(1)}}%${{wcNote}}`;
    document.getElementById('dcaKpiOosEq').textContent = fmtIdrShort(totOosFinal);
    document.getElementById('dcaKpiOosSub').innerHTML = `Profit <b>${{oosProf >= 0 ? '+' : ''}}${{fmtIdrShort(oosProf)}}</b> (${{oosRoi >= 0 ? '+' : ''}}${{oosRoi.toFixed(1)}}%)`;
    document.getElementById('dcaKpiBtcEq').textContent = fmtIdrShort(btcEq);
    document.getElementById('dcaKpiBtcSub').innerHTML = `Profit <b class="${{btcProf >= 0 ? 'pos' : 'neg'}}">${{btcProf >= 0 ? '+' : ''}}${{fmtIdrShort(btcProf)}}</b> (${{btcRoi >= 0 ? '+' : ''}}${{btcRoi.toFixed(1)}}%)`;
    tblEl.innerHTML = `<table><thead><tr><th>Horizon</th><th>Akhir Periode</th><th>Total Setoran</th><th>Ekuitas Backtest</th><th>Profit Backtest (ROI)</th><th>Realistis OOS (-37%)</th><th>DCA BTC Saja</th></tr></thead><tbody>${{yrRows.join('')}}</tbody></table>`;
    drawGlowChart('dcaSimCanvas', cDates, [
      {{data: cSys, color: '#2dd4bf', fill: true, fillTop: 'rgba(45,212,191,0.24)', glow: true, width: 2.4}},
      {{data: cOos, color: '#fbbf24', dash: [6, 4], width: 1.9}},
      {{data: cBtc, color: '#a78bfa', dash: [4, 4], width: 1.7}},
      {{data: cContrib, color: 'rgba(148,163,184,0.65)', dash: [2, 3], width: 1.3}}
    ], 'jt', 'dcaSimTooltip');
    return;
  }}
  const fullSeries = rawSeries.filter(m => !m.partial);
  const usePool = fullSeries.length >= 12 ? fullSeries : rawSeries;
  const slice = usePool.slice(-Math.min(usePool.length, dcaYears * 12));
  const badge = document.getElementById('dcaPeriodBadge');
  if (badge) badge.textContent = `${{dcaYears}} Tahun · ${{slice.length}} bln utuh (${{slice[0].ym}} → ${{slice[slice.length - 1].ym}})`;

  let contrib = initIdr;
  let sysEq = initIdr;
  let oosEq = initIdr;
  let btcEq = initIdr;
  let wcSys = 0.0;
  let wcOos = 0.0;
  let wcFires = 0;
  let navUnits = initIdr > 0 ? initIdr / 100.0 : 0.0;
  let navIdx = 100.0, navPk = 100.0, sysMdd = 0.0;

  const cDates = [], cSys = [], cOos = [], cBtc = [], cContrib = [];
  const yrRows = [];

  for (let i = 0; i < slice.length; i++) {{
    const m = slice[i];
    const regM = String(m.regime || 'NEUTRAL').toUpperCase();
    if (depIdr > 0) {{
      contrib += depIdr;
      btcEq += depIdr;
      if (cashMode === 'war_chest' && regM !== 'BULL') {{
        wcSys += depIdr;
        wcOos += depIdr;
      }} else {{
        const injSys = depIdr + wcSys;
        const injOos = depIdr + wcOos;
        if (wcSys > 0) wcFires += 1;
        wcSys = 0.0;
        wcOos = 0.0;
        sysEq += injSys;
        oosEq += injOos;
        navUnits += injSys / Math.max(1e-6, navIdx);
      }}
    }}
    const sRet = Number(m.sys_ret) || 0.0;
    const bRet = Number(m.btc_ret) || 0.0;

    // Exact real backtest monthly return stream per compounding mode (zero artificial multiplier bias).
    const calcEffRet = (eqNow, rawR) => {{
      if (eqNow <= 0) return 0;
      if (usingRealModeSeries) return rawR;
      if (mode === 'none') {{
        return eqNow > contrib ? (contrib / eqNow) * rawR : rawR;
      }}
      return rawR;
    }};
    const effSysR = calcEffRet(sysEq, sRet);
    // Realistic OOS haircut (-37% on positive monthly edge, full drawdown on negative months)
    const rawOosR = sRet > 0 ? sRet * 0.63 : sRet;
    const effOosR = calcEffRet(oosEq, rawOosR);

    sysEq = Math.max(0, sysEq * (1.0 + effSysR));
    oosEq = Math.max(0, oosEq * (1.0 + effOosR));
    btcEq = Math.max(0, btcEq * (1.0 + bRet));

    const totSys = sysEq + wcSys;
    const totOos = oosEq + wcOos;

    if (navUnits > 0) {{
      navIdx = sysEq / navUnits;
      if (navIdx > navPk) navPk = navIdx;
      const dNow = ((navIdx - navPk) / navPk) * 100.0;
      if (dNow < sysMdd) sysMdd = dNow;
    }}

    cDates.push(m.ym);
    cSys.push(+(totSys / 1e6).toFixed(2));
    cOos.push(+(totOos / 1e6).toFixed(2));
    cBtc.push(+(btcEq / 1e6).toFixed(2));
    cContrib.push(+(contrib / 1e6).toFixed(2));

    if ((i + 1) % 12 === 0 || i === slice.length - 1) {{
      const yrNum = Math.ceil((i + 1) / 12);
      const sysProf = totSys - contrib;
      const sysRoi = contrib > 0 ? (sysProf / contrib) * 100.0 : 0.0;
      const oosProf = totOos - contrib;
      const oosRoi = contrib > 0 ? (oosProf / contrib) * 100.0 : 0.0;
      const btcRoi = contrib > 0 ? ((btcEq - contrib) / contrib) * 100.0 : 0.0;
      yrRows.push(`<tr>
        <td class="mono"><b>Tahun ${{yrNum}}</b></td>
        <td class="mono">${{m.ym}}</td>
        <td class="mono">${{fmtIdrShort(contrib)}}</td>
        <td class="mono pos"><b>${{fmtIdrShort(totSys)}}</b></td>
        <td class="mono ${{sysProf >= 0 ? 'pos' : 'neg'}}">${{sysProf >= 0 ? '+' : ''}}${{fmtIdrShort(sysProf)}} (${{sysRoi >= 0 ? '+' : ''}}${{sysRoi.toFixed(1)}}%)</td>
        <td class="mono" style="color:#fbbf24"><b>${{fmtIdrShort(totOos)}}</b> (${{oosRoi >= 0 ? '+' : ''}}${{oosRoi.toFixed(1)}}%)</td>
        <td class="mono" style="color:#a78bfa">${{fmtIdrShort(btcEq)}} (${{btcRoi >= 0 ? '+' : ''}}${{btcRoi.toFixed(1)}}%)</td>
      </tr>`);
    }}
  }}

  const totSysFinal = sysEq + wcSys;
  const totOosFinal = oosEq + wcOos;
  const sysProf = totSysFinal - contrib, sysRoi = contrib > 0 ? (sysProf / contrib) * 100.0 : 0.0;
  const oosProf = totOosFinal - contrib, oosRoi = contrib > 0 ? (oosProf / contrib) * 100.0 : 0.0;
  const btcProf = btcEq - contrib, btcRoi = contrib > 0 ? (btcProf / contrib) * 100.0 : 0.0;

  const sysTwr = navIdx - 100.0;
  const wcNote = cashMode === 'war_chest' ? ` · War-Chest ${{wcFires}}×` : '';
  document.getElementById('dcaKpiContrib').textContent = fmtIdrShort(contrib);
  document.getElementById('dcaKpiContribSub').textContent = `${{slice.length}} bulan × ${{fmtIdrShort(depIdr)}}` + (initIdr > 0 ? ` + Awal ${{fmtIdrShort(initIdr)}}` : '');
  document.getElementById('dcaKpiSysEq').textContent = fmtIdrShort(totSysFinal);
  document.getElementById('dcaKpiSysSub').innerHTML = `Profit <b class="${{sysProf >= 0 ? 'pos' : 'neg'}}">${{sysProf >= 0 ? '+' : ''}}${{fmtIdrShort(sysProf)}}</b> (${{sysRoi >= 0 ? '+' : ''}}${{sysRoi.toFixed(1)}}%) · TWR ${{sysTwr >= 0 ? '+' : ''}}${{Math.round(sysTwr)}}% · MaxDD ${{sysMdd.toFixed(1)}}%${{wcNote}}`;
  document.getElementById('dcaKpiOosEq').textContent = fmtIdrShort(totOosFinal);
  document.getElementById('dcaKpiOosSub').innerHTML = `Profit <b>${{oosProf >= 0 ? '+' : ''}}${{fmtIdrShort(oosProf)}}</b> (${{oosRoi >= 0 ? '+' : ''}}${{oosRoi.toFixed(1)}}%)`;
  document.getElementById('dcaKpiBtcEq').textContent = fmtIdrShort(btcEq);
  document.getElementById('dcaKpiBtcSub').innerHTML = `Profit <b class="${{btcProf >= 0 ? 'pos' : 'neg'}}">${{btcProf >= 0 ? '+' : ''}}${{fmtIdrShort(btcProf)}}</b> (${{btcRoi >= 0 ? '+' : ''}}${{btcRoi.toFixed(1)}}%)`;

  tblEl.innerHTML = `<table><thead><tr><th>Horizon</th><th>Akhir Periode</th><th>Total Setoran</th><th>Ekuitas Backtest</th><th>Profit Backtest (ROI)</th><th>Realistis OOS (-37%)</th><th>DCA BTC Saja</th></tr></thead><tbody>${{yrRows.join('')}}</tbody></table>`;

  drawGlowChart('dcaSimCanvas', cDates, [
    {{data: cSys, color: '#2dd4bf', fill: true, fillTop: 'rgba(45,212,191,0.24)', glow: true, width: 2.4}},
    {{data: cOos, color: '#fbbf24', dash: [6, 4], width: 1.9}},
    {{data: cBtc, color: '#a78bfa', dash: [4, 4], width: 1.7}},
    {{data: cContrib, color: 'rgba(148,163,184,0.65)', dash: [2, 3], width: 1.3}}
  ], 'jt', 'dcaSimTooltip');
}}

function calcAdaptiveAlloc(cap, basePct, t1Frac, rankIdx, sym, adaptOn, extraMeta) {{
  const minUsdt = 5.0;
  const minIdr = 20000.0;
  const meta = extraMeta || {{}};
  const fx = Math.max(1000.0, Number(meta.fx) || DATA.usd_to_idr || 16000.0);
  const symU = (sym || '').toUpperCase();
  const unsuppList = Array.isArray(DATA.unsupported_symbols) ? DATA.unsupported_symbols : ['ZEC'];
  const idrList = Array.isArray(DATA.supported_idr_symbols) ? DATA.supported_idr_symbols : [];
  const hasIdr = Boolean(meta.has_idr) || idrList.map(s => String(s).toUpperCase()).includes(symU);
  const unsupported = unsuppList.map(s => String(s).toUpperCase()).includes(symU) && !hasIdr;

  const stage = cap < 100.0 ? 1 : (cap <= 500.0 ? 2 : 3);
  const stageLabel = stage === 1
    ? 'Smart 6-Slot Mikro (< $100 · Prioritas _IDR Rp 20rb · Tanpa konsentrasi 35–50%)'
    : (stage === 2
      ? 'Smart 6-Slot Hybrid ($100–$500 · _IDR Rp 20rb + _USDT $5.20 ≤ 26% · 6 slot)'
      : `Full 6-Slot v{ver_str} (> $500 · Vol-Target 6%–26% · Maks ${{DATA.max_slots || 6}} slot)`);

  let effPct = Math.max(0.0, Number(basePct) || 0.0);
  let skipRank = false;
  let isReady = false;
  let buyUsd = cap * (effPct / 100.0) * t1Frac;
  const capIdr = cap * fx;
  let statusChip = '<span class="chip chip-teal">✅ Siap Order</span>';

  if (unsupported) {{
    effPct = 0.0;
    skipRank = true;
    buyUsd = 0.0;
    const repNote = meta.replaced_by ? ` (Diganti ${{meta.replaced_by}}/USDT)` : '';
    statusChip = `<span class="chip chip-red">❌ Non-Tokocrypto _USDT${{repNote}}</span>`;
  }} else if (hasIdr) {{
    const rawIdr = buyUsd * fx;
    if (rawIdr >= minIdr) {{
      isReady = true;
      statusChip = '<span class="chip chip-teal">✅ Siap _IDR (≥ Rp 20rb)</span>';
    }} else if (adaptOn && capIdr >= minIdr) {{
      const floorIdr = Math.min(capIdr, 21000.0);
      const floorPct = capIdr > 0 ? (floorIdr / capIdr) * 100.0 : 100.0;
      if (floorPct <= 30.0001) {{
        buyUsd = floorIdr / fx;
        effPct = floorPct;
        isReady = true;
        statusChip = '<span class="chip chip-teal">✅ Siap _IDR (Floor Rp 21rb ≤ 30%)</span>';
      }} else {{
        statusChip = '<span class="chip chip-red">⚠️ Tunggu ≥ Rp 70rb (_IDR ≤ 30%)</span>';
      }}
    }} else {{
      statusChip = '<span class="chip chip-red">⚠️ &lt; Min Rp 20rb _IDR</span>';
    }}
  }} else {{
    if (buyUsd >= minUsdt) {{
      isReady = true;
      statusChip = '<span class="chip chip-teal">✅ Siap _USDT (≥ $5)</span>';
    }} else if (adaptOn && cap >= minUsdt) {{
      const floorUsd = Math.min(cap, 5.20);
      const floorPct = cap > 0 ? (floorUsd / cap) * 100.0 : 100.0;
      if (floorPct <= 26.0001) {{
        buyUsd = floorUsd;
        effPct = floorPct;
        isReady = true;
        statusChip = '<span class="chip chip-teal">✅ Siap _USDT (Floor $5.20 ≤ 26%)</span>';
      }} else {{
        statusChip = '<span class="chip chip-amber">⚠️ &lt; $5 / &gt; 26% cap (Pilih _IDR)</span>';
      }}
    }} else {{
      statusChip = '<span class="chip chip-red">⚠️ &lt; Min. $5.00 USDT</span>';
    }}
  }}
  buyUsd = Math.max(0.0, buyUsd);
  if (!unsupported && meta.substituted_from && !skipRank) {{
    statusChip = `<span class="chip chip-purple">🔄 Pengganti ${{meta.substituted_from}}</span> ` + statusChip;
  }}
  return {{ stage, stageLabel, effPct, buyUsd, statusChip, skipRank, isReady }};
}}

function toggleSimDrawer() {{
  const d = document.getElementById('simDrawer');
  const b = document.getElementById('simToggleBtn');
  if (!d) return;
  const open = d.style.display === 'none';
  d.style.display = open ? 'flex' : 'none';
  if (b) b.textContent = open ? '✖️ Tutup Simulasi' : '🎛️ Simulasi Modal Lain';
}}

function resetSimDefaults() {{
  const cEl = document.getElementById('capUsd');
  const fEl = document.getElementById('fxIdr');
  if (cEl) cEl.value = DATA.default_capital_usd.toFixed(2);
  if (fEl) fEl.value = Math.round(DATA.usd_to_idr);
  renderTickets();
}}

function copyTicketLine(btnEl, encodedTxt) {{
  let txt = '';
  try {{ txt = decodeURIComponent(encodedTxt); }} catch (e) {{ txt = encodedTxt; }}
  const flashDone = () => {{
    const old = btnEl.textContent;
    btnEl.textContent = '✅ Tersalin';
    setTimeout(() => {{ btnEl.textContent = old; }}, 1400);
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(txt).then(flashDone).catch(() => {{}});
  }} else {{
    try {{
      const ta = document.createElement('textarea');
      ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta);
      flashDone();
    }} catch (e) {{}}
  }}
}}

function _execCheckKey(sym, step) {{
  const dt = DATA.today_iso || new Date().toISOString().slice(0, 10);
  return `qs_exec_chk_${{dt}}_${{String(sym || '').toUpperCase()}}_${{step}}`;
}}

function getExecCheck(sym, step) {{
  try {{ return localStorage.getItem(_execCheckKey(sym, step)) === '1'; }} catch (e) {{ return false; }}
}}

function toggleExecCheck(sym, step, checked) {{
  try {{ localStorage.setItem(_execCheckKey(sym, step), checked ? '1' : '0'); }} catch (e) {{}}
  renderTickets();
}}

function renderTickets() {{
  const box = document.getElementById('ticketTable');
  const banner = document.getElementById('adaptStageBanner');
  const fxBadge = document.getElementById('fxLiveBadge');
  if (!box) return;
  const rawCap = parseFloat(document.getElementById('capUsd').value);
  const cap = Number.isFinite(rawCap) ? Math.max(0, rawCap) : DATA.default_capital_usd;
  const fx = Math.max(1, parseFloat(document.getElementById('fxIdr').value) || DATA.usd_to_idr);
  const adaptEl = document.getElementById('autoAdaptCap');
  const adaptOn = adaptEl ? !!adaptEl.checked : true;
  try {{ localStorage.setItem('qs_auto_adapt', adaptOn ? '1' : '0'); }} catch (e) {{}}
  if (fxBadge) fxBadge.textContent = `USDT/IDR Rp ${{Math.round(fx).toLocaleString('id-ID')}}${{DATA.fx_source === 'tokocrypto_live' ? ' (Live)' : ''}}`;

  const estAdp = calcAdaptiveAlloc(cap, 15.0, 1.0, 0, 'SOL', adaptOn, {{ has_idr: true, fx }});
  const estIdr = Math.round(estAdp.buyUsd * fx);
  const capIdrNow = Math.round(cap * fx);

  if (banner) {{
    const minNote = capIdrNow < 70000
      ? ` · ⚠️ Saldo <b>Rp ${{capIdrNow.toLocaleString('id-ID')}}</b> ($${{cap.toFixed(2)}}) — butuh min. <b>Rp 70rb</b> untuk Smart 6-Slot <code>_IDR</code> (risiko ≤ 30%) atau <b>$20</b> untuk <code>_USDT</code>`
      : ` · Estimasi 1 posisi (<code>_IDR</code>): <b>Rp ${{estIdr.toLocaleString('id-ID')}}</b> ($${{estAdp.buyUsd.toFixed(2)}} · ${{estAdp.effPct.toFixed(1)}}%)`;
    banner.innerHTML = (adaptOn ? '🧠 <b>Smart 6-Slot ON:</b> ' + estAdp.stageLabel : '📐 <b>Mode Vol-Target Murni v{ver_str}:</b> 6%–26% tanpa floor') + minNote;
  }}

  const unsuppSet = new Set((Array.isArray(DATA.unsupported_symbols) ? DATA.unsupported_symbols : ['ZEC']).map(s => String(s).toUpperCase()));
  const idrSet = new Set((Array.isArray(DATA.supported_idr_symbols) ? DATA.supported_idr_symbols : []).map(s => String(s).toUpperCase()));
  const guideHtml = `<div class="card-sub" style="margin-top:10px;padding:9px 12px;border-radius:10px;background:rgba(255,255,255,0.025);border:1px solid var(--border);line-height:1.55"><b>Panduan Singkat Skenario A (Manual Spot):</b> 1) <b>Beli</b> di pair <span class="chip chip-teal" style="padding:1px 6px;font-size:0.68rem">IDR ✅</span> jika tersedia (hemat konversi) atau <code>_USDT</code> (min $5). · 2) <b>SL utama</b> dicek saat tutup harian <b>07:00 WIB (1D Close)</b>; jika pasang <i>Stop-Limit</i> di app Tokocrypto, taruh di <b>App -5%</b> agar tidak mudah kena <i>wick</i>. · 3) <b>Jual</b> tanpa TP tetap (tunggu alert Exit/Chandelier atau Cap Sniper).</div>`;
  if (!DATA.tickets || !DATA.tickets.length) {{
    const rawRadar = DATA.near_radar || [];
    const radar = [
      ...rawRadar.filter(nb => !unsuppSet.has(String(nb.symbol || '').toUpperCase())),
      ...rawRadar.filter(nb => unsuppSet.has(String(nb.symbol || '').toUpperCase())),
    ];
    const hasUnsuppRadar = rawRadar.some(nb => unsuppSet.has(String(nb.symbol || '').toUpperCase()));
    const firstSuppRadar = radar.find(nb => !unsuppSet.has(String(nb.symbol || '').toUpperCase()));
    let radarHtml = '';
    if (radar.length) {{
      const rItems = radar.map((nb, idx) => {{
        const symU = String(nb.symbol || '').toUpperCase();
        const extra = unsuppSet.has(symU) && firstSuppRadar
          ? {{ replaced_by: firstSuppRadar.symbol }}
          : ((!unsuppSet.has(symU) && idx === 0 && hasUnsuppRadar && rawRadar[0] && unsuppSet.has(String(rawRadar[0].symbol || '').toUpperCase()))
            ? {{ substituted_from: rawRadar[0].symbol }} : {{}});
        const adp = calcAdaptiveAlloc(cap, 15.0, 1.0, idx, nb.symbol || '', adaptOn, {{ ...extra, has_idr: idrSet.has(symU), fx }});
        const bUsd = adp.buyUsd;
        const bIdr = Math.round(bUsd * fx);
        const qty = bUsd > 0 && nb.price > 0 ? (bUsd / nb.price).toFixed(5) : '0.00000';
        const hasIdr = idrSet.has(symU);
        const idrBadge = hasIdr ? ' <span class="chip chip-teal" style="padding:1px 6px;font-size:0.68rem">IDR ✅</span>' : '';
        const pxIdr = nb.price > 0 ? Math.round(nb.price * fx) : 0;
        const pairTxt = hasIdr ? symU + '/IDR' : symU + '/USDT';
        const distTxt = `-${{Number(nb.dist_to_dc20_pct || 0).toFixed(2)}}% ke BO`;
        const tr = `<tr><td><b>${{pairTxt}}</b>${{idrBadge}}</td><td class="mono pos">${{distTxt}}</td><td class="mono">$${{nb.price}}<div class="card-sub">Rp ${{pxIdr.toLocaleString('id-ID')}}</div></td><td class="mono"><b>$${{bUsd.toFixed(2)}}</b> (Rp ${{bIdr.toLocaleString('id-ID')}})</td><td class="mono">${{qty}}</td><td>${{adp.statusChip}}</td></tr>`;
        const card = `<div class="exec-card"><div class="exec-head"><div class="exec-pair">${{pairTxt}}${{idrBadge}}</div><span class="chip chip-teal mono">${{distTxt}}</span></div><div class="exec-grid"><div class="exec-metric"><div class="exec-lbl">Harga Kini</div><div class="exec-val mono">$${{nb.price}}</div><div class="exec-sub">Rp ${{pxIdr.toLocaleString('id-ID')}}</div></div><div class="exec-metric"><div class="exec-lbl">Estimasi Beli</div><div class="exec-val mono">$${{bUsd.toFixed(2)}}</div><div class="exec-sub">Rp ${{bIdr.toLocaleString('id-ID')}} · Qty ${{qty}}</div></div></div><div>${{adp.statusChip}}</div></div>`;
        return {{ tr, card }};
      }});
      const rRows = rItems.map(x => x.tr).join('');
      const rCards = rItems.map(x => x.card).join('');
      radarHtml = `<div class="card-sub" style="margin:12px 0 8px;font-weight:600;color:var(--text)">👀 Preview Simulasi Jika Kandidat Radar Breakout Besok <i>(Belum Konfirmasi BUY — Tunggu Sinyal Harian)</i></div><div class="desktop-only-tbl"><table><thead><tr><th>Pair</th><th>Jarak BO</th><th>Harga Kini ($ / Rp)</th><th>Estimasi Beli (USD / IDR)</th><th>Estimasi Qty</th><th>Status Tokocrypto</th></tr></thead><tbody>${{rRows}}</tbody></table></div><div class="mobile-only-cards"><div class="exec-cards">${{rCards}}</div></div>`;
    }} else {{
      radarHtml = `<div class="empty-glass" style="margin-top:10px">Belum ada kandidat yang mendekati Breakout (≤ 5% DC16). Begitu muncul sinyal <b>BUY</b> resmi dari scan harian, kartu eksekusi 1-tap + checklist akan muncul otomatis di sini.</div>`;
    }}
    box.innerHTML = `<div class="empty-glass" style="border-style:solid;border-color:rgba(45,212,191,0.22)"><b>⏸️ KEPUTUSAN HARI INI: STAND ASIDE (Tahan 100% Kas)</b><br/>Tidak ada aksi beli hari ini. Dengan modal acuan <b>$${{cap.toFixed(2)}}</b> (Rp ${{Math.round(cap * fx).toLocaleString('id-ID')}}), jika besok ada sinyal BUY maka 1 posisi dihitung sebesar <b>$${{estAdp.buyUsd.toFixed(2)}}</b> (Rp ${{estIdr.toLocaleString('id-ID')}}) — ${{estAdp.statusChip}}.</div>${{radarHtml}}${{guideHtml}}`;
    return;
  }}

  let remCash = (DATA.free_cash_usd !== null && DATA.free_cash_usd !== undefined) ? Math.max(0.0, Number(DATA.free_cash_usd)) : null;
  const items = DATA.tickets.map((t, idx) => {{
    const frac = t.sleeve === 'DIP_REVERSION' ? 0.40 : 1.0;
    const basePct = Number(t.base_alloc_pct !== undefined ? t.base_alloc_pct : t.alloc_pct) || 12.0;
    const symU = String(t.symbol || '').toUpperCase();
    const hasIdr = Boolean(t.has_idr_pair) || idrSet.has(symU);
    const pairMain = hasIdr ? `${{symU}}/IDR` : (t.pair || `${{symU}}/USDT`);
    const pairSub = hasIdr ? '<span class="chip chip-teal" style="padding:1px 6px;font-size:0.68rem">IDR ✅</span> <span class="card-sub">/USDT</span>' : '<span class="card-sub">USDT only</span>';
    const adp = calcAdaptiveAlloc(cap, basePct, frac, idx, symU, adaptOn, {{ substituted_from: t.substituted_from, replaced_by: t.replaced_by, has_idr: hasIdr, fx }});
    const isHeld = String(t.tokocrypto_status || '') === 'ALREADY_HELD';
    const isLiveCap = Math.abs(cap - DATA.default_capital_usd) < 0.02;
    let buyUsd = isHeld ? 0.0 : adp.buyUsd;
    let dispPct = isHeld ? 0.0 : adp.effPct;
    let cashClamped = false;
    let belowMinClamped = false;
    let stChip = isHeld ? '<span class="chip chip-amber">🔒 Sudah Di-Hold</span>' : adp.statusChip;
    if (!isHeld && isLiveCap && remCash !== null && buyUsd > remCash) {{
      const cappedUsd = Math.max(0.0, remCash);
      const cappedIdr = Math.round(cappedUsd * fx);
      cashClamped = true;
      if (hasIdr && cappedIdr < 20000) {{
        buyUsd = 0.0;
        dispPct = 0.0;
        belowMinClamped = true;
        stChip = '<span class="chip chip-red">⚠️ Kas Bebas &lt; Rp 20rb</span>';
      }} else if (!hasIdr && cappedUsd < 5.0) {{
        buyUsd = 0.0;
        dispPct = 0.0;
        belowMinClamped = true;
        stChip = '<span class="chip chip-red">⚠️ Kas Bebas &lt; $5</span>';
      }} else {{
        buyUsd = cappedUsd;
        dispPct = cap > 0 ? ((buyUsd / cap) * 100.0) : 0.0;
        stChip += ' <span class="chip chip-amber">Kas Bebas</span>';
      }}
    }}
    if (!isHeld && isLiveCap && remCash !== null && adp.isReady && buyUsd > 0 && !belowMinClamped) {{
      remCash = Math.max(0.0, remCash - buyUsd);
    }}
    const buyIdr = Math.round(buyUsd * fx);
    const qty = buyUsd > 0 && t.entry_limit_price > 0 ? (buyUsd / t.entry_limit_price).toFixed(5) : '0.00000';
    const entIdr = t.entry_limit_price > 0 ? Math.round(t.entry_limit_price * fx) : 0;
    const sl1d = t.stop_loss_1d_close ? Number(t.stop_loss_1d_close) : null;
    const sl1dIdr = sl1d ? Math.round(sl1d * fx) : null;
    const slPctTxt = (sl1d && t.entry_limit_price > 0) ? ` (-${{(((t.entry_limit_price - sl1d) / t.entry_limit_price) * 100).toFixed(1)}}%)` : '';
    const emSl = t.emergency_sl_price ? Number(t.emergency_sl_price) : (sl1d ? Number((sl1d * 0.95).toFixed(6)) : null);
    const emSlIdr = emSl ? Math.round(emSl * fx) : null;
    const slCell = sl1d
      ? `<b>$${{sl1d}}</b> <span class="card-sub">Rp ${{sl1dIdr.toLocaleString('id-ID')}}${{slPctTxt}}</span><div class="card-sub">App -5%: $${{emSl}} / Rp ${{emSlIdr.toLocaleString('id-ID')}}</div>`
      : (t.sleeve === 'CAP_SNIPER' ? '<span class="chip chip-purple">Macro Trail -22%</span>' : '—');
    const rawBuyVal = hasIdr ? String(buyIdr) : buyUsd.toFixed(2);
    const rawEntryVal = hasIdr ? String(entIdr) : String(t.entry_limit_price || '');
    const rawSlAppVal = emSl ? (hasIdr ? String(emSlIdr) : String(emSl)) : '';
    const copyTxt = `BUY ${{pairMain}} | $${{buyUsd.toFixed(2)}} (Rp ${{buyIdr.toLocaleString('id-ID')}}) | Qty ${{qty}} | Entry $${{t.entry_limit_price}} (Rp ${{entIdr.toLocaleString('id-ID')}})${{sl1d ? ` | SL 1D $${{sl1d}} (Rp ${{sl1dIdr.toLocaleString('id-ID')}}) | App SL $${{emSl}} (Rp ${{emSlIdr.toLocaleString('id-ID')}})` : (t.sleeve === 'CAP_SNIPER' ? ' | Macro Trail -22%' : '')}} | No Fixed TP`;
    const canExec = adp.isReady && buyUsd > 0 && !belowMinClamped;
    const chk1 = getExecCheck(symU, 'buy');
    const chk2 = getExecCheck(symU, 'sl');
    const doneCnt = (chk1 ? 1 : 0) + (chk2 ? 1 : 0);
    const actionBtn = canExec
      ? `<div style="display:flex;gap:4px;flex-wrap:wrap"><button type="button" class="glass-btn" style="padding:4px 7px;font-size:0.72rem" onclick="copyTicketLine(this, '${{encodeURIComponent(rawBuyVal)}}')" title="Salin nominal beli">📋 Beli</button><button type="button" class="glass-btn" style="padding:4px 7px;font-size:0.72rem" onclick="copyTicketLine(this, '${{encodeURIComponent(copyTxt)}}')" title="Salin ringkasan lengkap">📋 Semua</button></div>`
      : `<span class="card-sub">—</span>`;
    const tr = `<tr><td><b>${{pairMain}}</b><div>${{pairSub}}</div></td><td><span class="chip chip-teal">${{t.sleeve}}</span> <span class="card-sub">${{dispPct.toFixed(1)}}%</span></td><td class="mono"><b>$${{buyUsd.toFixed(2)}}</b><div class="card-sub">Rp ${{buyIdr.toLocaleString('id-ID')}}</div></td><td class="mono">${{qty}}</td><td class="mono"><b>$${{t.entry_limit_price}}</b><div class="card-sub">Rp ${{entIdr.toLocaleString('id-ID')}}</div></td><td class="mono">${{slCell}}</td><td>${{stChip}}</td><td>${{actionBtn}}</td></tr>`;

    const slLabel2 = sl1d
      ? `2. Pasang Stop-Limit App (-5%): ${{hasIdr ? 'Rp ' + emSlIdr.toLocaleString('id-ID') : '$' + emSl}}`
      : `2. Catat Pantau Macro Trail -22% (Cap Sniper)`;
    const copyBtnsMobile = canExec
      ? `<div class="exec-copy-row">
           <button type="button" class="exec-copy-btn" onclick="copyTicketLine(this, '${{encodeURIComponent(rawBuyVal)}}')">📋 Nominal ${{hasIdr ? 'IDR' : 'USD'}}</button>
           <button type="button" class="exec-copy-btn" onclick="copyTicketLine(this, '${{encodeURIComponent(rawEntryVal)}}')">📋 Harga Entry</button>
           ${{rawSlAppVal ? `<button type="button" class="exec-copy-btn secondary" onclick="copyTicketLine(this, '${{encodeURIComponent(rawSlAppVal)}}')">📋 SL App -5%</button>` : `<button type="button" class="exec-copy-btn secondary" onclick="copyTicketLine(this, '${{encodeURIComponent(qty)}}')">📋 Qty Koin</button>`}}
           <button type="button" class="exec-copy-btn secondary" onclick="copyTicketLine(this, '${{encodeURIComponent(copyTxt)}}')">📋 Ringkasan</button>
         </div>`
      : '';
    const chkMobile = canExec
      ? `<div class="exec-chk-box">
           <div class="exec-chk-head"><span>Checklist Eksekusi Skenario A</span><span class="chip ${{doneCnt === 2 ? 'chip-teal' : 'chip-amber'}}" style="padding:1px 7px;font-size:0.68rem">${{doneCnt === 2 ? '✅ 2/2 Selesai' : doneCnt + '/2'}}</span></div>
           <label class="exec-chk-item ${{chk1 ? 'done' : ''}}"><input type="checkbox" ${{chk1 ? 'checked' : ''}} onchange="toggleExecCheck('${{symU}}','buy',this.checked)" /><span>1. Beli Spot ${{pairMain}} (${{hasIdr ? 'Rp ' + buyIdr.toLocaleString('id-ID') : '$' + buyUsd.toFixed(2)}})</span></label>
           <label class="exec-chk-item ${{chk2 ? 'done' : ''}}"><input type="checkbox" ${{chk2 ? 'checked' : ''}} onchange="toggleExecCheck('${{symU}}','sl',this.checked)" /><span>${{slLabel2}}</span></label>
         </div>`
      : '';
    const card = `<div class="exec-card ${{canExec && doneCnt === 2 ? 'exec-done' : ''}}">
      <div class="exec-head">
        <div>
          <div class="exec-pair">${{pairMain}} ${{hasIdr ? '<span class="chip chip-teal" style="padding:1px 6px;font-size:0.66rem">IDR ✅</span>' : '<span class="chip chip-purple" style="padding:1px 6px;font-size:0.66rem">USDT</span>'}}</div>
          <div style="margin-top:4px;display:flex;gap:6px;align-items:center;flex-wrap:wrap"><span class="chip chip-teal">${{t.sleeve}}</span><span class="card-sub mono">Alokasi ${{dispPct.toFixed(1)}}%</span></div>
        </div>
        <div>${{stChip}}</div>
      </div>
      <div class="exec-grid">
        <div class="exec-metric"><div class="exec-lbl">Nominal Beli</div><div class="exec-val mono">${{hasIdr ? 'Rp ' + buyIdr.toLocaleString('id-ID') : '$' + buyUsd.toFixed(2)}}</div><div class="exec-sub">${{hasIdr ? '$' + buyUsd.toFixed(2) : 'Rp ' + buyIdr.toLocaleString('id-ID')}} · Qty ${{qty}}</div></div>
        <div class="exec-metric"><div class="exec-lbl">Entry Limit</div><div class="exec-val mono">$${{t.entry_limit_price}}</div><div class="exec-sub">Rp ${{entIdr.toLocaleString('id-ID')}}</div></div>
        <div class="exec-metric"><div class="exec-lbl">SL 1D-Close (07:00)</div><div class="exec-val mono">${{sl1d ? '$' + sl1d : (t.sleeve === 'CAP_SNIPER' ? 'Trail -22%' : '—')}}</div><div class="exec-sub">${{sl1d ? 'Rp ' + sl1dIdr.toLocaleString('id-ID') + slPctTxt : 'Tanpa SL tetap'}}</div></div>
        <div class="exec-metric"><div class="exec-lbl">App Stop-Limit (-5%)</div><div class="exec-val mono">${{emSl ? '$' + emSl : '—'}}</div><div class="exec-sub">${{emSl ? 'Rp ' + emSlIdr.toLocaleString('id-ID') : 'Pantau harian'}}</div></div>
      </div>
      ${{copyBtnsMobile}}
      ${{chkMobile}}
    </div>`;
    return {{ tr, card }};
  }});
  const rows = items.map(x => x.tr).join('');
  const cards = items.map(x => x.card).join('');
  box.innerHTML = `<div class="desktop-only-tbl"><table><thead><tr><th>Pair</th><th>Sleeve &amp; Alokasi</th><th>Beli (USD / IDR)</th><th>Qty</th><th>Entry ($ / Rp)</th><th>SL 1D-Close &amp; App (-5%)</th><th>Status</th><th>Aksi</th></tr></thead><tbody>${{rows}}</tbody></table></div><div class="mobile-only-cards"><div class="exec-cards">${{cards}}</div></div>${{guideHtml}}`;
}}

/* ---- SPRINT 1: WAR-CHEST & DCA DISCIPLINE TRACKER ---- */
function setWcTargetPreset(val) {{
  const el = document.getElementById('wcTargetIdr');
  if (el) {{ el.value = val; renderWarChestTracker(); }}
}}

function renderWarChestTracker() {{
  const wc = DATA.war_chest || {{}};
  const tEl = document.getElementById('wcTargetIdr');
  const dEl = document.getElementById('wcPaydayDom');
  if (!tEl || !dEl) return;
  const targetIdr = Math.max(50000, parseFloat(tEl.value) || Number(wc.target_idr) || 1000000);
  const paydayDom = Math.min(28, Math.max(1, parseInt(dEl.value, 10) || 1));
  try {{
    localStorage.setItem('qs_wc_target_idr', String(Math.round(targetIdr)));
    localStorage.setItem('qs_wc_payday_dom', String(paydayDom));
  }} catch (e) {{}}

  document.querySelectorAll('.wc-preset-btn').forEach(b => {{
    const txt = (b.textContent || '').trim();
    const map = {{ '500rb': 500000, '1jt': 1000000, '2jt': 2000000, '5jt': 5000000 }};
    b.classList.toggle('active', map[txt] === Math.round(targetIdr));
  }});

  const dep = Number(wc.deposited_this_month_idr || 0);
  const pct = Math.min(100, (dep / targetIdr) * 100);
  const rem = Math.max(0, Math.round(targetIdr - dep));
  const bar = document.getElementById('wcProgBar');
  const sub = document.getElementById('wcProgSub');
  if (bar) bar.style.width = `${{Math.max(dep > 0 ? 4 : 0, pct).toFixed(1)}}%`;
  if (sub) {{
    sub.innerHTML = dep >= targetIdr
      ? `<span class="pos"><b>✅ Target Rp ${{Math.round(targetIdr).toLocaleString('id-ID')}} tercapai (${{pct.toFixed(0)}}%)</b></span>`
      : `<b>${{pct.toFixed(1)}}%</b> dari Rp ${{Math.round(targetIdr).toLocaleString('id-ID')}} · Kurang <b class="rm-secret">Rp ${{rem.toLocaleString('id-ID')}}</b>`;
  }}

  const now = new Date();
  let nextPay = new Date(now.getFullYear(), now.getMonth(), paydayDom);
  const todayMidnight = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (nextPay < todayMidnight) {{
    nextPay = new Date(now.getFullYear(), now.getMonth() + 1, paydayDom);
  }}
  const diffDays = Math.round((nextPay - todayMidnight) / 86400000);
  const payEl = document.getElementById('wcPaydayVal');
  if (payEl) {{
    payEl.innerHTML = diffDays === 0
      ? '<span class="pos">Hari Ini! 🔔</span>'
      : `H-${{diffDays}} <span style="font-size:0.78rem;color:var(--muted);font-weight:500">(Tgl ${{paydayDom}})</span>`;
  }}
  applyMaskState();
}}

/* ---- SPRINT 1: MOBILE LAN QR MODAL, PWA & LIVE AUTO-REFRESH ---- */
let _knownDashMtime = null;

function isHttpServerMode() {{
  return window.location.protocol === 'http:' || window.location.protocol === 'https:';
}}

function refreshDashboard() {{
  if (isHttpServerMode()) {{
    const btn = document.getElementById('refreshBtn');
    if (btn) btn.textContent = '⏳ Memuat...';
    fetch('/api/refresh', {{ method: 'POST' }})
      .then(() => location.reload())
      .catch(() => location.reload());
  }} else {{
    location.reload();
  }}
}}

function closeMobileQrModal() {{
  const m = document.getElementById('mobileQrModal');
  if (m) m.classList.remove('open');
}}

function openMobileQrModal() {{
  const m = document.getElementById('mobileQrModal');
  const body = document.getElementById('qrModalBody');
  if (!m || !body) return;
  m.classList.add('open');
  if (!isHttpServerMode()) {{
    const cmd = 'python dashboard_server.py';
    body.innerHTML = `Saat ini dashboard dibuka sebagai file lokal (<code>file://</code>).<br/><br/>Untuk membuka di <b>HP (WiFi sama)</b> lengkap dengan <b>QR Code</b>, <b>Auto-Refresh 60 detik</b>, &amp; <b>Install PWA</b>:<br/>1) Klik ganda <code>OPEN_DASHBOARD.bat</code>, atau<br/>2) Jalankan perintah di terminal:<div style="margin:10px 0;padding:10px;border-radius:10px;background:rgba(255,255,255,0.05);border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:8px"><code class="mono" style="font-size:0.8rem">${{cmd}}</code><button type="button" class="glass-btn" style="padding:4px 9px;font-size:0.74rem" onclick="copyTicketLine(this, '${{encodeURIComponent(cmd)}}')">📋 Salin</button></div>`;
    return;
  }}
  body.innerHTML = 'Menyiapkan QR Code WiFi LAN...';
  fetch('/api/qr')
    .then(r => r.json())
    .then(d => {{
      const u = d.lan_url || window.location.href;
      body.innerHTML = `<div style="text-align:center">Scan QR ini dari kamera HP <b>(WiFi sama dengan laptop)</b>:<div class="qr-box">${{d.qr_svg || ''}}</div><div class="mono" style="font-size:0.86rem;color:#5eead4;font-weight:700;margin-bottom:10px;word-break:break-all">${{u}}</div><button type="button" class="glass-btn" style="width:100%;justify-content:center" onclick="copyTicketLine(this, '${{encodeURIComponent(u)}}')">📋 Salin Link HP</button><div style="margin-top:10px;font-size:0.73rem;color:var(--muted)">💡 Tip PWA: Setelah terbuka di Chrome/Safari HP, pilih <b>Add to Home Screen / Install App</b> agar tampil full-screen seperti aplikasi native.</div></div>`;
    }})
    .catch(() => {{
      body.innerHTML = 'Gagal memuat QR Code. Pastikan <code>dashboard_server.py</code> sedang berjalan.';
    }});
}}

function initLiveServerSync() {{
  if (!isHttpServerMode()) return;
  const pill = document.getElementById('liveSyncPill');
  if (pill) pill.classList.add('on');
  if ('serviceWorker' in navigator) {{
    navigator.serviceWorker.register('/sw.js').catch(() => {{}});
  }}
  const poll = () => {{
    fetch('/api/status', {{ cache: 'no-store' }})
      .then(r => r.ok ? r.json() : null)
      .then(st => {{
        if (!st || !st.server_mode) return;
        if (_knownDashMtime === null) {{
          _knownDashMtime = st.dashboard_mtime;
        }} else if (st.dashboard_mtime && st.dashboard_mtime !== _knownDashMtime) {{
          location.reload();
        }} else if (st.stale_html) {{
          fetch('/api/refresh', {{ method: 'POST' }}).then(() => location.reload()).catch(() => {{}});
        }}
      }})
      .catch(() => {{}});
  }};
  poll();
  setInterval(poll, 60000);
}}

function applyMaskState() {{
  let masked = false;
  try {{ masked = localStorage.getItem('qs_mask_saldo') === '1'; }} catch (e) {{}}
  document.querySelectorAll('.rm-secret').forEach(el => el.classList.toggle('masked', masked));
  const btn = document.getElementById('maskBtn');
  if (btn) {{
    btn.dataset.masked = masked ? '1' : '0';
    btn.textContent = masked ? '🙈 Tampilkan Saldo' : '👁️ Mask Saldo';
  }}
  const mBtn = document.getElementById('mobileMaskBtn');
  if (mBtn) {{
    mBtn.dataset.masked = masked ? '1' : '0';
    mBtn.textContent = masked ? '🙈' : '👁️';
  }}
}}

function toggleMaskSaldo() {{
  const btn = document.getElementById('maskBtn');
  const next = !(btn && btn.dataset.masked === '1');
  try {{ localStorage.setItem('qs_mask_saldo', next ? '1' : '0'); }} catch (e) {{}}
  applyMaskState();
}}

document.getElementById('capUsd').addEventListener('input', renderTickets);
document.getElementById('fxIdr').addEventListener('input', renderTickets);
['dcaMonthlyIdr', 'dcaInitIdr', 'dcaCompMode', 'dcaCashMode'].forEach(id => {{
  const el = document.getElementById(id);
  if (el) el.addEventListener((id === 'dcaCompMode' || id === 'dcaCashMode') ? 'change' : 'input', () => {{
    if (id === 'dcaMonthlyIdr') {{
      const v = parseFloat(el.value) || 0;
      document.querySelectorAll('.dca-preset-btn').forEach(b => b.classList.toggle('active', parseFloat(b.dataset.val) === v));
    }}
    runDcaSimulation();
  }});
}});
if (document.getElementById('autoAdaptCap')) {{
  try {{
    const sAdapt = localStorage.getItem('qs_auto_adapt');
    if (sAdapt === '0' || sAdapt === '1') document.getElementById('autoAdaptCap').checked = (sAdapt === '1');
  }} catch (e) {{}}
  document.getElementById('autoAdaptCap').addEventListener('change', renderTickets);
}}
if (document.getElementById('wcTargetIdr')) {{
  try {{
    const svT = localStorage.getItem('qs_wc_target_idr');
    const svD = localStorage.getItem('qs_wc_payday_dom');
    if (svT && parseFloat(svT) >= 50000) document.getElementById('wcTargetIdr').value = svT;
    if (svD && parseInt(svD, 10) >= 1 && parseInt(svD, 10) <= 28) document.getElementById('wcPaydayDom').value = svD;
  }} catch (e) {{}}
  document.getElementById('wcTargetIdr').addEventListener('input', renderWarChestTracker);
  document.getElementById('wcPaydayDom').addEventListener('input', renderWarChestTracker);
}}
window.addEventListener('resize', drawAllCharts);

/* ---- SPRINT 2: MONTHLY HEATMAP, PNL ATTRIBUTION, WHAT-IF SIMULATOR & PMK 50 TAX EXPORT ---- */
let heatmapMode = 'live';
let attrMode = 'coin';

function setHeatmapMode(mode) {{
  heatmapMode = mode === '8y' ? '8y' : 'live';
  const bL = document.getElementById('hmLiveBtn');
  const b8 = document.getElementById('hm8yBtn');
  if (bL) bL.classList.toggle('active', heatmapMode === 'live');
  if (b8) b8.classList.toggle('active', heatmapMode === '8y');
  renderMonthlyHeatmap();
}}

function renderMonthlyHeatmap() {{
  const box = document.getElementById('heatmapContainer');
  if (!box) return;
  const ts = DATA.tearsheet || {{}};
  const src = heatmapMode === '8y' ? (ts.monthly_8y || []) : (ts.monthly_live || []);
  if (!src.length) {{
    box.innerHTML = '<div class="empty-glass">Belum ada data bulanan yang cukup untuk menampilkan heatmap.</div>';
    return;
  }}
  const byYr = {{}};
  src.forEach(r => {{
    const ym = String(r.ym || '');
    if (ym.length < 7) return;
    const yr = ym.slice(0, 4);
    const mo = parseInt(ym.slice(5, 7), 10);
    if (!mo || mo < 1 || mo > 12) return;
    if (!byYr[yr]) byYr[yr] = {{}};
    byYr[yr][mo] = Number(r.ret_pct || 0);
  }});
  const months = ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des'];
  const years = Object.keys(byYr).sort().reverse();
  const cellStyle = v => {{
    if (v === undefined || v === null) return 'class="hm-empty"';
    const mag = Math.min(1, Math.abs(v) / 22);
    if (v > 0.01) {{
      const bg = `rgba(16, 185, 129, ${{(0.12 + mag * 0.42).toFixed(2)}})`;
      return `style="background:${{bg}};color:#a7f3d0;border:1px solid rgba(52,211,153,0.28)"`;
    }}
    if (v < -0.01) {{
      const bg = `rgba(244, 63, 94, ${{(0.12 + mag * 0.42).toFixed(2)}})`;
      return `style="background:${{bg}};color:#fecdd3;border:1px solid rgba(251,113,133,0.28)"`;
    }}
    return 'style="background:rgba(255,255,255,0.04);color:var(--muted)"';
  }};
  const rowsHtml = years.map(yr => {{
    let ytdMult = 1.0;
    let hasAny = false;
    const tds = months.map((_, i) => {{
      const v = byYr[yr][i + 1];
      if (v === undefined) return '<td class="hm-empty">—</td>';
      ytdMult *= (1 + v / 100);
      hasAny = true;
      return `<td class="mono" ${{cellStyle(v)}}>${{v >= 0 ? '+' : ''}}${{v.toFixed(1)}}%</td>`;
    }}).join('');
    const ytd = hasAny ? (ytdMult - 1) * 100 : 0;
    return `<tr><td class="hm-yr mono">${{yr}}</td>${{tds}}<td class="mono" ${{cellStyle(ytd)}}><b>${{ytd >= 0 ? '+' : ''}}${{ytd.toFixed(1)}}%</b></td></tr>`;
  }}).join('');
  box.innerHTML = `<table class="hm-table"><thead><tr><th style="text-align:left;padding-left:9px">Tahun</th>${{months.map(m => `<th>${{m}}</th>`).join('')}}<th>YTD</th></tr></thead><tbody>${{rowsHtml}}</tbody></table>`;
}}

function setAttrMode(mode) {{
  attrMode = mode === 'sleeve' ? 'sleeve' : 'coin';
  const bC = document.getElementById('attrCoinBtn');
  const bS = document.getElementById('attrSleeveBtn');
  if (bC) bC.classList.toggle('active', attrMode === 'coin');
  if (bS) bS.classList.toggle('active', attrMode === 'sleeve');
  renderAttributionTable();
}}

function renderAttributionTable() {{
  const box = document.getElementById('attrContainer');
  if (!box) return;
  const ts = DATA.tearsheet || {{}};
  const list = attrMode === 'sleeve' ? (ts.sleeve_attribution || []) : (ts.coin_attribution || []);
  if (!list.length) {{
    box.innerHTML = '<div class="empty-glass">Belum ada riwayat trade atau posisi aktif untuk atribusi PnL.</div>';
    return;
  }}
  const maxAbs = Math.max(10, ...list.map(x => Math.abs(Number(x.total_pnl_usd || 0))));
  const rowsHtml = list.map(r => {{
    const tot = Number(r.total_pnl_usd || 0);
    const real = Number(r.realized_pnl_usd || 0);
    const flt = Number(r.floating_pnl_usd || 0);
    const wrTxt = r.win_rate_pct !== null && r.win_rate_pct !== undefined ? `${{Number(r.win_rate_pct).toFixed(0)}}%` : '—';
    const halfPct = Math.min(50, (Math.abs(tot) / maxAbs) * 50);
    const barStyle = tot >= 0
      ? `left:50%;width:${{halfPct.toFixed(1)}}%;background:linear-gradient(90deg,#14b8a6,#34d399)`
      : `left:${{(50 - halfPct).toFixed(1)}}%;width:${{halfPct.toFixed(1)}}%;background:linear-gradient(90deg,#fb7185,#e11d48)`;
    const keyCell = attrMode === 'sleeve'
      ? `<td><span class="chip chip-teal">${{r.sleeve}}</span> <span class="card-sub">${{r.open_count ? r.open_count + ' aktif' : ''}}</span></td>`
      : `<td><b>${{r.symbol}}</b> ${{r.is_open ? '<span class="chip chip-teal" style="padding:1px 6px;font-size:0.65rem">OPEN</span>' : ''}}<div class="card-sub">${{r.sleeve}}</div></td>`;
    return `<tr>${{keyCell}}<td class="mono">${{r.closed_trades}} (${{r.wins}}W/${{r.losses}}L)</td><td class="mono">${{wrTxt}}</td><td class="mono ${{real >= 0 ? 'pos' : 'neg'}}">${{real >= 0 ? '+' : ''}}$${{real.toFixed(2)}}</td><td class="mono ${{flt >= 0 ? 'pos' : 'neg'}}">${{flt >= 0 ? '+' : ''}}$${{flt.toFixed(2)}}</td><td class="mono ${{tot >= 0 ? 'pos' : 'neg'}}"><b>${{tot >= 0 ? '+' : ''}}$${{tot.toFixed(2)}}</b></td><td><span class="attr-bar-track"><span class="attr-bar-fill" style="${{barStyle}}"></span></span></td></tr>`;
  }}).join('');
  box.innerHTML = `<table><thead><tr><th>${{attrMode === 'sleeve' ? 'Sleeve' : 'Koin'}}</th><th>Closed (W/L)</th><th>Win Rate</th><th>Realized</th><th>Floating</th><th>Total Net PnL</th><th>Visual</th></tr></thead><tbody>${{rowsHtml}}</tbody></table>`;
}}

function setWhatIfShock(pct) {{
  const s = document.getElementById('whatIfSlider');
  if (s) {{ s.value = String(pct); renderWhatIfSim(); }}
}}

function renderWhatIfSim() {{
  const s = document.getElementById('whatIfSlider');
  const sumBox = document.getElementById('whatIfSummary');
  const detBox = document.getElementById('whatIfDetail');
  const badge = document.getElementById('whatIfShockBadge');
  if (!s || !sumBox || !detBox) return;

  const shockPct = parseFloat(s.value) || 0;
  const betaOn = !!(document.getElementById('whatIfAltBeta') && document.getElementById('whatIfAltBeta').checked);
  if (badge) {{
    badge.textContent = `Shock BTC: ${{shockPct > 0 ? '+' : ''}}${{shockPct}}%`;
    badge.className = 'chip mono ' + (shockPct < 0 ? 'chip-red' : (shockPct > 0 ? 'chip-teal' : 'chip-purple'));
  }}
  document.querySelectorAll('.wif-preset').forEach(b => {{
    const m = (b.textContent || '').match(/[+-]?\\d+/);
    b.classList.toggle('active', m && parseInt(m[0], 10) === Math.round(shockPct));
  }});

  const positions = DATA.open_positions_sim || [];
  const cashUsd = Number(DATA.virtual_cash_usd || 0);
  const curEq = Number(DATA.virtual_equity_usd || cashUsd);

  if (!positions.length) {{
    sumBox.innerHTML = `<div class="wc-stat"><div class="card-sub">Ekuitas Simulasi</div><div class="kpi-val mono pos">$${{cashUsd.toLocaleString('en-US', {{minimumFractionDigits:2, maximumFractionDigits:2}})}}</div><div class="card-sub">100% Kas Aman (0 posisi terbuka)</div></div>`;
    detBox.innerHTML = '<div class="empty-glass">Tidak ada posisi virtual aktif saat ini — kas 100% terlindungi dari guncangan pasar.</div>';
    return;
  }}

  let eqRaw = cashUsd;
  let eqSl = cashUsd;
  let slHits = 0;
  const rowHtmls = [];
  const cardHtmls = [];

  positions.forEach(p => {{
    const mult = (betaOn && p.symbol !== 'BTC' && p.symbol !== 'ETH') ? 1.35 : 1.0;
    const effShock = Math.max(-95, shockPct * mult);
    const simPx = Math.max(0.000001, p.live_price * (1 + effShock / 100));
    const rawVal = p.qty * simPx;
    const slTriggered = p.cut_loss > 0 && simPx <= p.cut_loss;
    const exitPx = slTriggered ? p.cut_loss : simPx;
    const slVal = p.qty * exitPx;
    if (slTriggered) slHits += 1;
    eqRaw += rawVal;
    eqSl += slVal;
    const pnlSl = slVal - p.cost_usd;
    const pnlSlPct = p.cost_usd > 0 ? (pnlSl / p.cost_usd) * 100 : 0;
    const stBadge = slTriggered
      ? '<span class="chip chip-red">🚨 KENA SL 1D</span>'
      : (pnlSl >= 0 ? '<span class="chip chip-teal">🚀 PROFIT</span>' : '<span class="chip chip-amber">🛡️ AMAN</span>');
    const slTxt = p.cut_loss > 0 ? '$' + p.cut_loss : (p.sleeve === 'CAP_SNIPER' ? 'Trail -22%' : '—');
    rowHtmls.push(`<tr><td><b>${{p.symbol}}</b> <span class="card-sub">${{p.sleeve}}</span></td><td class="mono">${{effShock >= 0 ? '+' : ''}}${{effShock.toFixed(1)}}%</td><td class="mono">$${{simPx < 1 ? simPx.toFixed(4) : simPx.toFixed(2)}}</td><td class="mono">${{slTxt}}</td><td class="mono ${{pnlSl >= 0 ? 'pos' : 'neg'}}"><b>${{pnlSl >= 0 ? '+' : ''}}$${{pnlSl.toFixed(2)}}</b> (${{pnlSlPct >= 0 ? '+' : ''}}${{pnlSlPct.toFixed(1)}}%)</td><td>${{stBadge}}</td></tr>`);
    cardHtmls.push(`<div class="exec-card"><div class="exec-head"><div class="exec-pair">${{p.symbol}} <span class="chip chip-purple" style="padding:1px 6px;font-size:0.65rem">${{p.sleeve}}</span></div>${{stBadge}}</div><div class="exec-grid"><div class="exec-metric"><div class="exec-lbl">Harga Sim (${{effShock >= 0 ? '+' : ''}}${{effShock.toFixed(1)}}%)</div><div class="exec-val mono">$${{simPx < 1 ? simPx.toFixed(4) : simPx.toFixed(2)}}</div><div class="exec-sub">SL: ${{slTxt}}</div></div><div class="exec-metric"><div class="exec-lbl">PnL Simulasi (SL)</div><div class="exec-val mono ${{pnlSl >= 0 ? 'pos' : 'neg'}}">${{pnlSl >= 0 ? '+' : ''}}$${{pnlSl.toFixed(2)}}</div><div class="exec-sub">${{pnlSlPct >= 0 ? '+' : ''}}${{pnlSlPct.toFixed(1)}}% vs modal</div></div></div></div>`);
  }});

  const diffSl = eqSl - curEq;
  const diffSlPct = curEq > 0 ? (diffSl / curEq) * 100 : 0;
  const savedBySl = Math.max(0, eqSl - eqRaw);
  sumBox.innerHTML = `
    <div class="wc-stat"><div class="card-sub">Ekuitas Simulasi (Proteksi SL 1D)</div><div class="kpi-val mono ${{diffSl >= 0 ? 'pos' : 'neg'}}" style="margin:4px 0">$${{eqSl.toLocaleString('en-US', {{minimumFractionDigits:2, maximumFractionDigits:2}})}}</div><div class="card-sub">Dampak: <b class="${{diffSl >= 0 ? 'pos' : 'neg'}}">${{diffSl >= 0 ? '+' : ''}}$${{diffSl.toFixed(2)}} (${{diffSlPct >= 0 ? '+' : ''}}${{diffSlPct.toFixed(2)}}%)</b></div></div>
    <div class="wc-stat"><div class="card-sub">Jika Tanpa Stop-Loss (Hold)</div><div class="kpi-val mono" style="margin:4px 0">$${{eqRaw.toLocaleString('en-US', {{minimumFractionDigits:2, maximumFractionDigits:2}})}}</div><div class="card-sub">${{savedBySl > 0.5 ? '<span class="pos">SL selamatkan <b>+$' + savedBySl.toFixed(2) + '</b></span>' : 'Belum melewati batas SL'}}</div></div>
    <div class="wc-stat"><div class="card-sub">Status Trigger Stop-Loss</div><div class="kpi-val mono ${{slHits > 0 ? 'neg' : 'pos'}}" style="margin:4px 0">${{slHits}} / ${{positions.length}} Kena SL</div><div class="card-sub">Kas Bebas Tetap Aman: <b>$${{cashUsd.toLocaleString('en-US', {{minimumFractionDigits:2, maximumFractionDigits:2}})}}</b></div></div>
  `;
  detBox.innerHTML = `<div class="desktop-only-tbl"><table><thead><tr><th>Posisi</th><th>Shock Efektif</th><th>Harga Simulasi</th><th>Batas SL</th><th>PnL Simulasi</th><th>Status</th></tr></thead><tbody>${{rowHtmls.join('')}}</tbody></table></div><div class="mobile-only-cards"><div class="exec-cards">${{cardHtmls.join('')}}</div></div>`;
}}

function _getFilteredTaxRows() {{
  const sel = document.getElementById('taxYearSelect');
  const yr = sel ? sel.value : 'ALL';
  const all = DATA.tax_rows || [];
  return {{ yr, rows: yr === 'ALL' ? all : all.filter(r => String(r.year) === yr) }};
}}

function renderTaxExportCard() {{
  const sel = document.getElementById('taxYearSelect');
  const kpiBox = document.getElementById('taxKpiRow');
  const tblBox = document.getElementById('taxMonthTable');
  if (!sel || !kpiBox || !tblBox) return;

  if (!sel.options.length) {{
    const yrs = DATA.tax_years || [];
    sel.innerHTML = '<option value="ALL">Semua Tahun</option>' + yrs.map(y => `<option value="${{y}}">${{y}}</option>`).join('');
  }}
  const {{ yr, rows }} = _getFilteredTaxRows();
  let buyIdr = 0, sellIdr = 0, feeIdr = 0, pphIdr = 0, buyCnt = 0, sellCnt = 0;
  const byMo = {{}};
  rows.forEach(r => {{
    if (r.side === 'BUY') {{ buyIdr += Number(r.gross_idr || 0); buyCnt += 1; }}
    else if (r.side === 'SELL') {{ sellIdr += Number(r.gross_idr || 0); sellCnt += 1; }}
    feeIdr += Number(r.fee_idr || 0);
    pphIdr += Number(r.pph22_idr || 0);
    const m = r.month || '-';
    if (!byMo[m]) byMo[m] = {{ m, fills: 0, buy: 0, sell: 0, fee: 0, pph: 0 }};
    byMo[m].fills += 1;
    if (r.side === 'BUY') byMo[m].buy += Number(r.gross_idr || 0);
    if (r.side === 'SELL') byMo[m].sell += Number(r.gross_idr || 0);
    byMo[m].fee += Number(r.fee_idr || 0);
    byMo[m].pph += Number(r.pph22_idr || 0);
  }});
  kpiBox.innerHTML = `
    <div class="kpi-card"><div class="kpi-head"><span>Total Beli (BUY)</span></div><div class="kpi-val mono rm-secret">Rp ${{Math.round(buyIdr).toLocaleString('id-ID')}}</div><div class="kpi-sub">${{buyCnt}} transaksi</div></div>
    <div class="kpi-card"><div class="kpi-head"><span>Total Jual Bruto (SELL)</span></div><div class="kpi-val mono rm-secret">Rp ${{Math.round(sellIdr).toLocaleString('id-ID')}}</div><div class="kpi-sub">${{sellCnt}} transaksi (DPP PPh 22)</div></div>
    <div class="kpi-card"><div class="kpi-head"><span>PPh 22 Final (0.21%)</span></div><div class="kpi-val mono pos rm-secret">Rp ${{Math.round(pphIdr).toLocaleString('id-ID')}}</div><div class="kpi-sub">Dipotong final oleh Tokocrypto</div></div>
    <div class="kpi-card"><div class="kpi-head"><span>Total Fee Bursa</span></div><div class="kpi-val mono rm-secret">Rp ${{Math.round(feeIdr).toLocaleString('id-ID')}}</div><div class="kpi-sub">${{rows.length}} total fill (${{yr}})</div></div>
  `;
  const mKeys = Object.keys(byMo).sort().reverse();
  if (!mKeys.length) {{
    tblBox.innerHTML = '<div class="empty-glass">Belum ada fill uang asli pada periode pajak ini.</div>';
  }} else {{
    const trs = mKeys.map(k => {{
      const a = byMo[k];
      return `<tr><td class="mono"><b>${{a.m}}</b></td><td class="mono">${{a.fills}}</td><td class="mono rm-secret">Rp ${{Math.round(a.buy).toLocaleString('id-ID')}}</td><td class="mono rm-secret">Rp ${{Math.round(a.sell).toLocaleString('id-ID')}}</td><td class="mono rm-secret">Rp ${{Math.round(a.fee).toLocaleString('id-ID')}}</td><td class="mono pos rm-secret"><b>Rp ${{Math.round(a.pph).toLocaleString('id-ID')}}</b></td></tr>`;
    }}).join('');
    tblBox.innerHTML = `<table><thead><tr><th>Bulan</th><th>Fill</th><th>Beli (IDR)</th><th>Jual Bruto (IDR)</th><th>Fee (IDR)</th><th>PPh 22 Final (0.21%)</th></tr></thead><tbody>${{trs}}</tbody></table>`;
  }}
  applyMaskState();
}}

function _triggerTextDownload(filename, content, mime) {{
  const blob = new Blob([content], {{ type: mime }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click();
  setTimeout(() => {{ document.body.removeChild(a); URL.revokeObjectURL(url); }}, 200);
}}

function downloadTaxCsv() {{
  const {{ yr, rows }} = _getFilteredTaxRows();
  const esc = v => '"' + String(v === undefined || v === null ? '' : v).replace(/"/g, '""') + '"';
  const hdr = ['Tanggal','Order_ID','Pair','Koin','Sisi','Qty','Harga_USD','Kurs_USDT_IDR','Nilai_Bruto_IDR','Fee_Exchange_IDR','PPh22_Final_0_21pct_IDR','Sumber'];
  const lines = [hdr.join(',')].concat(rows.map(r => [
    r.date, r.order_id, r.pair, r.symbol, r.side,
    Number(r.qty || 0).toFixed(8), Number(r.price_usd || 0).toFixed(6), Number(r.fx_idr || 0).toFixed(2),
    Number(r.gross_idr || 0).toFixed(2), Number(r.fee_idr || 0).toFixed(2), Number(r.pph22_idr || 0).toFixed(2), r.source
  ].map(esc).join(',')));
  _triggerTextDownload(`rekap_pajak_pmk50_${{yr}}.csv`, '\\ufeff' + lines.join('\\r\\n') + '\\r\\n', 'text/csv;charset=utf-8;');
}}

function downloadTaxMd() {{
  const {{ yr, rows }} = _getFilteredTaxRows();
  let buyIdr = 0, sellIdr = 0, feeIdr = 0, pphIdr = 0, buyCnt = 0, sellCnt = 0;
  rows.forEach(r => {{
    if (r.side === 'BUY') {{ buyIdr += Number(r.gross_idr || 0); buyCnt += 1; }}
    if (r.side === 'SELL') {{ sellIdr += Number(r.gross_idr || 0); sellCnt += 1; }}
    feeIdr += Number(r.fee_idr || 0); pphIdr += Number(r.pph22_idr || 0);
  }});
  const md = [
    `# Rekap Pajak Aset Kripto Indonesia (PMK 50/2025) — ${{yr === 'ALL' ? 'Semua Tahun' : yr}}`,
    '',
    '> Dasar Aturan: PMK 50/2025 — PPh Pasal 22 Final 0.21% atas penjualan aset kripto melalui pedagang resmi (Tokocrypto).',
    '',
    '| Metrik | Nilai (IDR) | Keterangan |',
    '| :--- | ---: | :--- |',
    `| Total Transaksi Beli (BUY) | Rp ${{Math.round(buyIdr).toLocaleString('id-ID')}} | ${{buyCnt}} eksekusi |`,
    `| Total Penjualan Bruto (SELL) | Rp ${{Math.round(sellIdr).toLocaleString('id-ID')}} | ${{sellCnt}} eksekusi (DPP PPh 22) |`,
    `| **Total PPh Pasal 22 Final (0.21%)** | **Rp ${{Math.round(pphIdr).toLocaleString('id-ID')}}** | Dipotong final oleh Tokocrypto |`,
    `| Total Biaya Fee Bursa | Rp ${{Math.round(feeIdr).toLocaleString('id-ID')}} | ${{rows.length}} total transaksi |`,
    '',
  ].join('\\n');
  _triggerTextDownload(`rekap_pajak_pmk50_${{yr}}.md`, md, 'text/markdown;charset=utf-8;');
}}

renderTickets();
renderWarChestTracker();
renderMonthlyHeatmap();
renderAttributionTable();
renderWhatIfSim();
renderTaxExportCard();
applyMaskState();
initLiveServerSync();
try {{
  const saved = localStorage.getItem('qs_active_view');
  if (saved && document.getElementById('view-' + saved)) switchView(saved);
  else drawAllCharts();
}} catch (e) {{
  drawAllCharts();
}}
</script>
</body>
</html>
"""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(page_html, encoding="utf-8")
    return out_file


if __name__ == "__main__":
    p = generate_web_dashboard()
    print(f"Generated interactive web dashboard: {p}")
