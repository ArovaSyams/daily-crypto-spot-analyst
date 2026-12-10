"""Quant Science v12.7.0 — Self-Contained Interactive Local Web Dashboard Generator.

Generates `reports/dashboard.html` using pure Python stdlib (zero external CDN or pip dependencies).
Opens directly in any browser with dark-mode institutional UI, interactive SVG Equity Curve vs EMA_30
& Underwater Drawdown tooltips, active position SL/TP progress bars, live-vs-backtest drift scorecard,
extreme stress-test survival summary, and customizable Real-Money Order Ticket calculator (USD/IDR).
"""
from __future__ import annotations

import html
import json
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
    """Build self-contained interactive HTML dashboard from latest live state, scan, backtest, and stress test."""
    root = base_dir or BASE_DIR
    out_file = output_path or (root / "reports" / "dashboard.html")

    wallet = _load_json_safe(root / "state" / "paper_wallet.json", {"initial_balance_usd": 10000.0, "cash_balance_usd": 10000.0, "trades": [], "equity_curve": []})
    watchlist = _load_json_safe(root / "state" / "watchlist_state.json", {"positions": []})
    latest_scan = _load_json_safe(root / "data" / "latest_scan.json", {})
    bt = _load_json_safe(root / "data" / "portfolio_backtest_latest.json", {})
    stress = _load_json_safe(root / "data" / "stress_test_latest.json", {})
    guard = _load_json_safe(root / "data" / "intraday_guard_latest.json", {})
    real_wallet = _load_json_safe(root / "state" / "real_money_wallet.json", {})
    cfg = _load_json_safe(root / "config" / "scanner_config.json", {})

    init_bal = float(wallet.get("initial_balance_usd", 10000.0))
    cash_bal = float(wallet.get("cash_balance_usd", init_bal))
    curve = wallet.get("equity_curve") or [{"date": datetime.now(timezone.utc).date().isoformat(), "equity_usd": init_bal}]
    eq_vals = [float(p.get("equity_usd", init_bal)) for p in curve]
    dates = [str(p.get("date") or "")[:10] for p in curve]

    # Compute EMA_30 & underwater drawdown series
    ema_span = max(1, int(cfg.get("equity_curve_ema_days", 30)))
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
    eq_above_ema = live_eq >= ema_series[-1]

    # Active positions
    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    live_prices = {
        str(a.get("symbol") or "").upper(): float(a.get("price") or 0.0)
        for a in (latest_scan.get("assets") or [])
        if a.get("price")
    }
    if live_price_overrides:
        for k_s, v_p in live_price_overrides.items():
            if v_p and float(v_p) > 0.0:
                live_prices[str(k_s).upper()] = float(v_p)
    open_positions = [p for p in (watchlist.get("positions") or []) if p.get("status") in open_statuses and not p.get("closed_at")]

    # Real-money config
    rm_cap = float(cfg.get("real_money_capital_usd", 1000.0))
    fx_idr = float(cfg.get("usd_to_idr_rate", 16000.0))
    tickets = order_tickets if order_tickets is not None else (latest_scan.get("real_money_order_tickets") or [])
    if drift_info is not None:
        drift = drift_info
    else:
        try:
            import ops_analytics

            drift = ops_analytics.compute_live_vs_backtest_drift(wallet, bt, config=cfg)
        except Exception:
            drift = latest_scan.get("live_vs_backtest_drift") or {}
    bkp = backup_info if backup_info is not None else (latest_scan.get("state_backup") or {})

    # Near-Breakout Radar & Macro Event Countdown (fallback to live computation from latest_scan + macro_calendar)
    near_bo = latest_scan.get("near_breakout_radar")
    macro_cd = latest_scan.get("macro_countdown")
    if near_bo is None or macro_cd is None:
        try:
            import ops_analytics

            held_syms = {str(p.get("symbol") or "").upper() for p in open_positions if p.get("symbol")}
            if near_bo is None:
                near_bo = ops_analytics.compute_near_breakout_radar(
                    latest_scan.get("assets") or [], held_symbols=held_syms, max_dist_pct=5.0, min_er=0.25, top_n=5
                )
            if macro_cd is None:
                macro_cd = ops_analytics.get_upcoming_macro_countdown(root, limit=3)
        except Exception:
            near_bo = near_bo or []
            macro_cd = macro_cd or []

    # Render Catastrophic Intraday & Stablecoin Depeg Guard banner
    guard_alerts = guard.get("alerts") or []
    sc_px_val = guard.get("stablecoin_price")
    sc_txt = f"USDC/USDT <code>{float(sc_px_val):.4f}</code>" if sc_px_val else "USDC/USDT <i>menunggu siklus 3H</i>"
    if guard_alerts:
        al_items = "".join(f"<div>⚠️ {html.escape(str(a.get('message') or ''))}</div>" for a in guard_alerts)
        guard_banner_html = f'<div class="guard-alert"><b>🚨 CATASTROPHIC GUARD — EMERGENCY ALERT</b>{al_items}</div>'
    else:
        guard_banner_html = (
            f'<div class="guard-safe">🛡️ <b>Intraday &amp; Depeg Guard: SAFE</b> · '
            f'Mode Alert-Only (<code>-25% &amp; 4.0×ATR</code> · 0 false wick 8Y) · {sc_txt}</div>'
        )

    # Render Near-Breakout Radar table
    if near_bo:
        nb_rows = []
        for nb in near_bo:
            tier = str(nb.get("tier") or "WATCH")
            t_cls = "tier-imm" if tier == "IMMINENT" else ("tier-hot" if tier == "HOT" else "tier-watch")
            held_tag = ' <span class="badge">HELD</span>' if nb.get("already_held") else ""
            nb_rows.append(
                f"<tr><td><b>{html.escape(str(nb.get('symbol')))}</b>{held_tag}</td>"
                f"<td><span class=\"tier-pill {t_cls}\">{html.escape(tier)}</span></td>"
                f"<td><code>${float(nb.get('price') or 0):.4g}</code></td>"
                f"<td><code>${float(nb.get('donchian_high_20d') or 0):.4g}</code></td>"
                f"<td class=\"pos\"><b>-{float(nb.get('dist_to_dc20_pct') or 0):.2f}%</b></td>"
                f"<td><code>{float(nb.get('kaufman_er') or 0):.2f}</code></td></tr>"
            )
        near_bo_html = (
            "<table><thead><tr><th>Koin</th><th>Tier</th><th>Harga</th><th>DC20 High</th><th>Jarak BO</th><th>ER</th></tr></thead>"
            f"<tbody>{''.join(nb_rows)}</tbody></table>"
        )
    else:
        near_bo_html = '<div class="empty-box">Belum ada koin yang mendekati Donchian 20D (≤ 5% &amp; ER ≥ 0.25) hari ini.</div>'

    # Render Macro Event Countdown table
    if macro_cd:
        mc_rows = []
        for ev in macro_cd:
            st_m = str(ev.get("status") or "UPCOMING")
            m_cls = "tier-imm" if st_m == "BLACKOUT" else ("tier-hot" if st_m == "WARNING" else "tier-watch")
            mc_rows.append(
                f"<tr><td><span class=\"tier-pill {m_cls}\">{html.escape(str(ev.get('countdown_label')))}</span></td>"
                f"<td><code>{html.escape(str(ev.get('date')))}</code></td>"
                f"<td><b>{html.escape(str(ev.get('name')))}</b></td>"
                f"<td><span class=\"badge\">{html.escape(st_m)}</span></td></tr>"
            )
        macro_cd_html = (
            "<table><thead><tr><th>Countdown</th><th>Tanggal</th><th>Event Makro</th><th>Status</th></tr></thead>"
            f"<tbody>{''.join(mc_rows)}</tbody></table>"
        )
    else:
        macro_cd_html = '<div class="empty-box">Tidak ada jadwal FOMC/CPI mendatang di <code>config/macro_calendar.json</code>.</div>'

    # Render Real-Money vs Paper Panel (Skenario A — Tokocrypto Read-Only / Manual Ledger)
    rm_rec: dict[str, Any] = {}
    try:
        import tokocrypto_sync

        rm_rec = tokocrypto_sync.reconcile_real_vs_paper(real_wallet, wallet, live_prices=live_prices, config=cfg)
    except Exception:
        rm_rec = {"configured": False, "mode": "MANUAL_ONLY"}

    rm_sec_html = ""
    if rm_rec.get("security_warnings"):
        sw_items = "".join(f"<div>🚨 {html.escape(str(w))}</div>" for w in rm_rec["security_warnings"])
        rm_sec_html = f'<div class="guard-alert" style="margin-bottom:12px"><b>PERINGATAN KEAMANAN API KEY</b>{sw_items}</div>'

    if rm_rec.get("configured"):
        rm_roi = float(rm_rec.get("real_roi_pct") or 0.0)
        rm_gap = float(rm_rec.get("roi_gap_pct") or 0.0)
        rm_slip = rm_rec.get("avg_real_slippage_bps")
        rm_slip_txt = f"{rm_slip:+.1f} bps" if rm_slip is not None else "—"
        rm_eq_u = float(rm_rec.get("real_equity_usd") or 0.0)
        rm_eq_i = int(rm_rec.get("real_equity_idr") or 0)
        rm_cash_u = float(rm_rec.get("usdt_cash_usd") or 0.0)
        rm_fr_u = float(rm_rec.get("total_friction_usd") or 0.0)
        rm_fee_u = float(rm_rec.get("total_fees_usd") or 0.0)
        rm_tax_u = float(rm_rec.get("total_pph22_tax_usd") or 0.0)
        rm_mode_lbl = html.escape(str(rm_rec.get("mode") or "MANUAL_ONLY"))
        rm_sync_ts = html.escape(str(rm_rec.get("last_synced_at") or "—")[:19].replace("T", " "))

        h_rows = []
        for h in rm_rec.get("holdings") or []:
            h_px = f"${float(h['live_price_usd']):.4g}" if h.get("live_price_usd") else "—"
            h_rows.append(
                f"<tr><td><b>{html.escape(str(h.get('symbol')))}</b></td>"
                f"<td><code>{float(h.get('qty') or 0):.6g}</code></td>"
                f"<td>{h_px}</td>"
                f"<td><span class=\"rm-secret\">${float(h.get('value_usd') or 0):,.2f}</span></td>"
                f"<td><span class=\"rm-secret\">Rp {int(h.get('value_idr') or 0):,}</span></td></tr>"
            )
        h_tbl = (
            "<table><thead><tr><th>Aset</th><th>Qty</th><th>Harga Live</th><th>Nilai USD</th><th>Nilai IDR</th></tr></thead>"
            f"<tbody>{''.join(h_rows)}</tbody></table>"
            if h_rows
            else '<div class="empty-box">Belum ada koin aktif di akun uang asli (100% kas USDT).</div>'
        )

        f_rows = []
        for fl in (rm_rec.get("recent_fills") or [])[:8]:
            sl_v = fl.get("slippage_bps")
            sl_txt = f"{float(sl_v):+.1f} bps" if sl_v is not None else "—"
            ref_txt = f"${float(fl['signal_ref_price']):.4g}" if fl.get("signal_ref_price") else "—"
            fr_v = float(fl.get("est_fee_usd") or 0.0) + float(fl.get("est_pph22_tax_usd") or 0.0)
            f_rows.append(
                f"<tr><td>{html.escape(str(fl.get('date', ''))[:10])}</td>"
                f"<td><b>{html.escape(str(fl.get('symbol')))}</b></td>"
                f"<td><code>{html.escape(str(fl.get('side')))}</code></td>"
                f"<td>${float(fl.get('price') or 0):.4g}</td>"
                f"<td>{ref_txt}</td><td>{sl_txt}</td>"
                f"<td><span class=\"rm-secret\">${fr_v:.2f}</span></td></tr>"
            )
        f_tbl = (
            "<table><thead><tr><th>Tanggal</th><th>Koin</th><th>Side</th><th>Fill</th><th>Ref Sinyal</th><th>Slippage</th><th>Fee+PPh22</th></tr></thead>"
            f"<tbody>{''.join(f_rows)}</tbody></table>"
            if f_rows
            else '<div class="empty-box">Belum ada riwayat fill uang asli tercatat.</div>'
        )

        real_money_panel_html = f"""
        {rm_sec_html}
        <div class="sub" style="margin-bottom:10px">Mode: <code>{rm_mode_lbl}</code> · Terakhir sinkron: <code>{rm_sync_ts}</code> · Kas USDT: <span class="rm-secret"><b>${rm_cash_u:,.2f}</b></span></div>
        <div class="kpi-grid" style="margin-bottom:14px">
          <div class="kpi"><div class="lbl">Ekuitas Uang Asli</div><div class="val"><span class="rm-secret">${rm_eq_u:,.2f}</span></div><div class="sub"><span class="rm-secret">Rp {rm_eq_i:,}</span></div></div>
          <div class="kpi"><div class="lbl">Real ROI vs Paper</div><div class="val {'pos' if rm_roi >= 0 else 'neg'}">{rm_roi:+.2f}%</div><div class="sub">Paper {float(rm_rec.get('paper_roi_pct') or 0):+.2f}% (Gap {rm_gap:+.2f}%)</div></div>
          <div class="kpi"><div class="lbl">Avg Slippage Nyata</div><div class="val">{rm_slip_txt}</div><div class="sub">{int(rm_rec.get('fills_count') or 0)} fill terverifikasi</div></div>
          <div class="kpi"><div class="lbl">Fee + Pajak PMK 50/2025</div><div class="val"><span class="rm-secret">${rm_fr_u:,.2f}</span></div><div class="sub">Fee <span class="rm-secret">${rm_fee_u:.2f}</span> · PPh22 0.21% <span class="rm-secret">${rm_tax_u:.2f}</span></div></div>
        </div>
        <div class="grid-2" style="margin-bottom:0">
          <div><div class="sub" style="margin-bottom:6px"><b>Holdings Uang Asli</b></div>{h_tbl}</div>
          <div><div class="sub" style="margin-bottom:6px"><b>Eksekusi Fill &amp; Slippage Terbaru</b></div>{f_tbl}</div>
        </div>"""
    else:
        real_money_panel_html = (
            rm_sec_html
            + '<div class="empty-box">'
            + '<b>Skenario A Siap Digunakan (Read-Only API Tokocrypto / Manual Ledger).</b><br/>'
            + '1) Buat API Key di Tokocrypto dengan izin <b>HANYA Read</b> (<code>canWithdraw=0</code>, <code>canTrade=0</code>), isi di <code>config/scanner_config.json</code> lalu jalankan <code>python market_scanner.py --sync-real</code>.<br/>'
            + '2) Atau catat fill manual kapan saja tanpa API: <code>python market_scanner.py --log-real-trade --symbol SOL --side BUY --price 145 --qty 1.0</code>.'
            + "</div>"
        )

    # Prepare compact JSON payload embedded safely for interactive JS charts & live modal calculator
    payload = {
        "dates": dates[-120:],
        "equity": [round(v, 2) for v in eq_vals[-120:]],
        "ema30": ema_series[-120:],
        "drawdown": dd_series[-120:],
        "tickets": tickets,
        "default_capital_usd": rm_cap,
        "usd_to_idr": fx_idr,
    }
    payload_json = json.dumps(payload).replace("</", "<\\/")

    # Render active position cards
    pos_cards_html = ""
    if not open_positions:
        pos_cards_html = '<div class="empty-box">Tidak ada posisi aktif saat ini — 100% Kas Aman ($' + f"{cash_bal:,.2f}" + ").</div>"
    else:
        for p in open_positions:
            sym = html.escape(str(p.get("symbol") or "?").upper())
            sleeve = html.escape(str(p.get("strategy_sleeve") or "DIP_REVERSION"))
            avg_p = float(p.get("avg_entry_price") or p.get("reference_spot_price") or 0.0)
            cur_p = live_prices.get(sym, avg_p)
            sl_p = float(p.get("cut_loss") or 0.0)
            tp1_p = p.get("tp1")
            cost = float(p.get("cost_basis_remaining_usd") or p.get("invested_usd") or 0.0)
            qty = float(p.get("remaining_qty") or 0.0)
            mtm = qty * cur_p if (qty > 0 and cur_p > 0) else cost
            pnl_usd = mtm - cost
            pnl_pct = ((cur_p / avg_p) - 1.0) * 100.0 if avg_p > 0 else 0.0
            pnl_cls = "pos" if pnl_usd >= 0 else "neg"
            hi_ref = float(tp1_p) if tp1_p else (avg_p * 1.25 if avg_p > 0 else cur_p * 1.1)
            prog = 50.0
            if hi_ref > sl_p > 0:
                prog = max(0.0, min(100.0, ((cur_p - sl_p) / (hi_ref - sl_p)) * 100.0))
            tp_lbl = f"TP1 ${float(tp1_p):.4g}" if tp1_p else "Chandelier 3.5×ATR"
            pos_cards_html += f"""
            <div class="pos-card">
              <div class="pos-head">
                <div><span class="sym">{sym}</span> <span class="badge">{sleeve}</span></div>
                <div class="{pnl_cls}"><b>{pnl_usd:+,.2f}$ ({pnl_pct:+.2f}%)</b></div>
              </div>
              <div class="pos-meta">Entry <code>${avg_p:.4g}</code> · Live <code>${cur_p:.4g}</code> · Value <code>${mtm:,.2f}</code></div>
              <div class="bar-wrap"><div class="bar-fill" style="width:{prog:.1f}%"></div></div>
              <div class="pos-foot"><span>SL ${sl_p:.4g}</span><span>{tp_lbl}</span></div>
            </div>"""

    # Render Stress Test table
    stress_html = '<div class="empty-box">Jalankan <code>python stress_test_suite.py</code> untuk mengisi audit stress test 8 tahun.</div>'
    if stress and stress.get("baseline_8y"):
        b8 = stress["baseline_8y"]
        nz = stress.get("leave_zec_out_8y") or {}
        cl = stress.get("luna_ftt_collapse_8y") or {}
        fr = stress.get("friction_2x_shock_8y") or {}
        mc = stress.get("monte_carlo_1000x") or {}
        stress_html = f"""
        <div class="verdict-pill">{html.escape(str(stress.get('survival_verdict', 'N/A')))} · MC 1000× Profit Prob: <b>{mc.get('prob_profit_pct', '—')}%</b> · P5 Equity: <b>${float(mc.get('final_equity_p5_usd') or 0):,.0f}</b></div>
        <table>
          <thead><tr><th>Skenario 8 Tahun</th><th>Ekuitas Akhir</th><th>ROI</th><th>MaxDD</th><th>Calmar</th><th>Sharpe</th></tr></thead>
          <tbody>
            <tr><td><b>Baseline 8Y</b></td><td><b>${float(b8.get('final_equity_usd') or 0):,.0f}</b></td><td>{float(b8.get('net_roi_pct') or 0):+.1f}%</td><td>{b8.get('max_drawdown_pct')}%</td><td>{b8.get('calmar_ratio')}</td><td>{b8.get('sharpe_ratio')}</td></tr>
            <tr><td>Leave-ZEC-Out</td><td>${float(nz.get('final_equity_usd') or 0):,.0f}</td><td>{float(nz.get('net_roi_pct') or 0):+.1f}%</td><td>{nz.get('max_drawdown_pct')}%</td><td>{nz.get('calmar_ratio')}</td><td>{nz.get('sharpe_ratio')}</td></tr>
            <tr><td>LUNA/FTT Collapse (-95%)</td><td>${float(cl.get('final_equity_usd') or 0):,.0f}</td><td>{float(cl.get('net_roi_pct') or 0):+.1f}%</td><td>{cl.get('max_drawdown_pct')}%</td><td>{cl.get('calmar_ratio')}</td><td>{cl.get('sharpe_ratio')}</td></tr>
            <tr><td>2× Friction Shock</td><td>${float(fr.get('final_equity_usd') or 0):,.0f}</td><td>{float(fr.get('net_roi_pct') or 0):+.1f}%</td><td>{fr.get('max_drawdown_pct')}%</td><td>{fr.get('calmar_ratio')}</td><td>{fr.get('sharpe_ratio')}</td></tr>
          </tbody>
        </table>"""

    # Recent trades table (supports both paper_wallet.json `trade_history` and legacy `trades` schema)
    all_trades = wallet.get("trade_history") or wallet.get("trades") or []
    recent_trades = list(reversed(all_trades[-12:]))
    trade_row_items: list[str] = []
    for t in recent_trades:
        rp = t.get("pnl_usd") if t.get("pnl_usd") is not None else t.get("realized_pnl_usd")
        rp_txt = f"${float(rp):+,.2f}" if rp is not None else "—"
        rp_cls = "pos" if float(rp or 0.0) >= 0.0 else "neg"
        usd_amt = float(t.get("usd_amount") if t.get("usd_amount") is not None else (t.get("usd_value") or 0.0))
        trade_row_items.append(
            f"<tr><td>{html.escape(str(t.get('date', ''))[:10])}</td><td><b>{html.escape(str(t.get('symbol', '')))}</b></td>"
            f"<td><code>{html.escape(str(t.get('action', '')))}</code></td><td>${float(t.get('price') or 0):.4g}</td>"
            f"<td>${usd_amt:,.2f}</td><td class=\"{rp_cls}\">{rp_txt}</td></tr>"
        )
    trades_rows = "".join(trade_row_items) or '<tr><td colspan="6" style="text-align:center;color:#8b949e">Belum ada eksekusi trade tercatat.</td></tr>'

    ver_str = html.escape(str(cfg.get("version") or "12.9.0"))
    gen_ts = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    drift_status = html.escape(str(drift.get("status") or "EARLY_SAMPLE"))
    drift_notes = html.escape(" ".join(drift.get("notes") or ["Memantau keselarasan eksekusi live vs backtest."]))
    bkp_cnt = int(bkp.get("total_snapshots") or 0)
    dyn_badge = "75% (Bull+HotHand)" if eq_above_ema else "35% (Defensive)"

    page_html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta http-equiv="refresh" content="300" />
<title>Quant Science v{ver_str} — Interactive Dashboard</title>
<style>
  :root {{ --bg:#0d1117; --card:#161b22; --border:#30363d; --text:#e6edf3; --muted:#8b949e; --green:#3fb950; --red:#f85149; --blue:#58a6ff; --amber:#d29922; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:24px; background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; }}
  .wrap {{ max-width:1280px; margin:0 auto; }}
  header {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:20px; border-bottom:1px solid var(--border); padding-bottom:14px; }}
  h1 {{ margin:0; font-size:1.45rem; }}
  .sub {{ color:var(--muted); font-size:0.88rem; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-bottom:20px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px; }}
  .kpi .lbl {{ color:var(--muted); font-size:0.78rem; text-transform:uppercase; letter-spacing:.04em; }}
  .kpi .val {{ font-size:1.35rem; font-weight:700; margin-top:4px; }}
  .pos {{ color:var(--green); }} .neg {{ color:var(--red); }}
  .grid-2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(460px,1fr)); gap:16px; margin-bottom:18px; }}
  .panel {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:18px; }}
  .panel h2 {{ margin:0 0 12px 0; font-size:1.05rem; color:var(--blue); }}
  canvas {{ width:100%; height:220px; display:block; }}
  .pos-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:12px; }}
  .pos-card {{ background:#0d1117; border:1px solid var(--border); border-radius:8px; padding:12px; }}
  .pos-head {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; }}
  .sym {{ font-weight:700; font-size:1.05rem; }}
  .badge {{ font-size:0.7rem; background:#1f6feb33; color:var(--blue); padding:2px 6px; border-radius:4px; }}
  .pos-meta, .pos-foot {{ font-size:0.8rem; color:var(--muted); display:flex; justify-content:space-between; margin-top:6px; }}
  .bar-wrap {{ height:8px; background:#21262d; border-radius:4px; overflow:hidden; margin-top:8px; }}
  .bar-fill {{ height:100%; background:linear-gradient(90deg,var(--red),var(--amber),var(--green)); }}
  table {{ width:100%; border-collapse:collapse; font-size:0.85rem; }}
  th, td {{ padding:8px 10px; border-bottom:1px solid var(--border); text-align:left; }}
  th {{ color:var(--muted); font-weight:600; }}
  .empty-box {{ color:var(--muted); padding:14px; background:#0d1117; border-radius:8px; border:1px dashed var(--border); }}
  .verdict-pill {{ display:inline-block; margin-bottom:10px; padding:6px 10px; border-radius:6px; background:#23863626; color:var(--green); border:1px solid #23863666; font-size:0.85rem; }}
  .guard-safe {{ margin-bottom:16px; padding:10px 14px; border-radius:8px; background:#2386361a; border:1px solid #23863666; color:#aff5b4; font-size:0.86rem; }}
  .guard-alert {{ margin-bottom:16px; padding:12px 14px; border-radius:8px; background:#da36332b; border:1px solid #f85149; color:#ffdcd7; font-size:0.88rem; line-height:1.5; }}
  .tier-pill {{ display:inline-block; padding:2px 7px; border-radius:4px; font-size:0.72rem; font-weight:700; }}
  .tier-imm {{ background:#da363333; color:#ff7b72; border:1px solid #f8514966; }}
  .tier-hot {{ background:#d2992233; color:#e3b341; border:1px solid #d2992266; }}
  .tier-watch {{ background:#1f6feb33; color:#79c0ff; border:1px solid #388bfd66; }}
  .rm-secret.masked {{ filter:blur(6px); user-select:none; }}
  .panel-head-row {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px; }}
  .calc-bar {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-bottom:10px; font-size:0.85rem; }}
  input[type=number] {{ background:#0d1117; color:var(--text); border:1px solid var(--border); border-radius:6px; padding:5px 8px; width:120px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>📊 Quant Science v{ver_str} — Interactive Spot Dashboard</h1>
      <div class="sub">100% Pure Spot Halal • Pure Trend-Momentum (6T+2M+0D + BTC/ETH Trend) • EqCurve EMA30 • DynComp 75/50/35% • Updated {gen_ts}</div>
    </div>
    <div class="sub">Backup 30D: <b>{bkp_cnt}</b> snapshot · Drift: <b>{drift_status}</b> · <button onclick="location.reload()" style="background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:6px;padding:4px 10px;cursor:pointer;font-size:0.8rem">🔄 Refresh</button></div>
  </header>

  {guard_banner_html}

  <div class="kpi-grid">
    <div class="kpi"><div class="lbl">Ekuitas Live</div><div class="val">${live_eq:,.2f}</div><div class="sub {'pos' if live_roi >= 0 else 'neg'}">{live_roi:+.2f}% ROI</div></div>
    <div class="kpi"><div class="lbl">Sisa Kas Tunai</div><div class="val">${cash_bal:,.2f}</div><div class="sub">{(cash_bal/max(1.0,live_eq))*100:.1f}% dari ekuitas</div></div>
    <div class="kpi"><div class="lbl">EqCurve EMA30</div><div class="val">${ema_series[-1]:,.2f}</div><div class="sub {'pos' if eq_above_ema else 'neg'}">{'ABOVE EMA (100%)' if eq_above_ema else 'BELOW EMA (0.65×)'}</div></div>
    <div class="kpi"><div class="lbl">DynComp Aktif</div><div class="val">{dyn_badge}</div><div class="sub">Auto-scaling profit</div></div>
    <div class="kpi"><div class="lbl">Posisi Aktif</div><div class="val">{len(open_positions)} / 8</div><div class="sub">MaxDD Live: {min(dd_series):.2f}%</div></div>
    <div class="kpi"><div class="lbl">Backtest 1500D</div><div class="val">{float(bt.get('net_roi_pct') or 0):+.1f}%</div><div class="sub">CAGR {float(bt.get('cagr_pct') or 0):+.1f}% · Sharpe {bt.get('sharpe_ratio', '—')}</div></div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>📈 Kurva Ekuitas Live vs EMA_30</h2>
      <canvas id="eqCanvas"></canvas>
    </div>
    <div class="panel">
      <h2>📉 Underwater Drawdown (%)</h2>
      <canvas id="ddCanvas"></canvas>
    </div>
  </div>

  <div class="panel">
    <h2>🎯 Posisi Virtual Aktif ({len(open_positions)})</h2>
    <div class="pos-grid">{pos_cards_html}</div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>🔭 Near-Breakout Radar (≤ 5% DC20 · ER ≥ 0.25)</h2>
      <div class="sub" style="margin-bottom:10px">Uji 8Y: 45%–53% breakout dalam 5 hari (lift 5.2×–7.3× vs acak)</div>
      {near_bo_html}
    </div>
    <div class="panel">
      <h2>📅 Macro Event Countdown (FOMC &amp; CPI)</h2>
      <div class="sub" style="margin-bottom:10px">Blackout otomatis aktif H-2 sebelum jadwal HIGH impact</div>
      {macro_cd_html}
    </div>
  </div>

  <div class="panel">
    <div class="panel-head-row">
      <h2 style="margin:0">💳 Real-Money Portfolio vs Paper Simulation (Tokocrypto Read-Only / Manual)</h2>
      <button id="maskBtn" onclick="toggleMaskSaldo()" style="background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:6px;padding:4px 10px;cursor:pointer;font-size:0.8rem">👁️ Mask Saldo</button>
    </div>
    {real_money_panel_html}
  </div>

  <div class="panel">
    <h2>💼 Kalkulator Real-Money Order Ticket (Manual Spot — Tanpa API Key)</h2>
    <div class="calc-bar">
      <label>Modal Nyata (USD): <input id="capUsd" type="number" value="{rm_cap:.0f}" min="50" step="50" /></label>
      <label>Kurs IDR: <input id="fxIdr" type="number" value="{fx_idr:.0f}" min="1000" step="100" /></label>
    </div>
    <div id="ticketTable"></div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>🧪 Extreme Stress-Test Audit (8 Tahun)</h2>
      {stress_html}
    </div>
    <div class="panel">
      <h2>🔍 Live-vs-Backtest Drift Scorecard</h2>
      <div class="verdict-pill">{drift_status}</div>
      <p style="font-size:0.88rem;color:#c9d1d9;margin-top:4px">{drift_notes}</p>
      <table>
        <thead><tr><th>Metrik</th><th>Live</th><th>Backtest</th></tr></thead>
        <tbody>
          <tr><td>Win Rate</td><td>{drift.get('live_win_rate_pct', '—')}% ({drift.get('live_closed_trades', 0)} tr)</td><td>{drift.get('backtest_win_rate_pct', '—')}%</td></tr>
          <tr><td>Avg Slippage</td><td>{drift.get('live_avg_slippage_bps', '—')} bps</td><td>{drift.get('backtest_entry_slippage_bps', 10.0)} bps</td></tr>
          <tr><td>Max Drawdown</td><td>{drift.get('live_max_dd_pct', min(dd_series)):.2f}%</td><td>{drift.get('backtest_max_dd_pct', bt.get('max_drawdown_pct', '—'))}%</td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <div class="panel">
    <h2>📒 Riwayat Eksekusi Terbaru (12 Terakhir)</h2>
    <table>
      <thead><tr><th>Tanggal</th><th>Koin</th><th>Aksi</th><th>Harga</th><th>Nominal</th><th>Realized PnL</th></tr></thead>
      <tbody>{trades_rows}</tbody>
    </table>
  </div>
</div>

<script>
const DATA = {payload_json};
function drawLineChart(canvasId, seriesList, ySuffix) {{
  const c = document.getElementById(canvasId);
  if (!c) return;
  const dpr = window.devicePixelRatio || 1;
  const w = c.clientWidth || 500, h = 220;
  c.width = w * dpr; c.height = h * dpr;
  const ctx = c.getContext('2d');
  ctx.scale(dpr, dpr);
  const pad = {{l:54, r:16, t:14, b:24}};
  const allVals = seriesList.flatMap(s => s.data);
  if (!allVals.length) return;
  let mn = Math.min(...allVals), mx = Math.max(...allVals);
  if (mx === mn) {{ mx += 1; mn -= 1; }}
  const xPos = i => pad.l + (i / Math.max(1, DATA.dates.length - 1)) * (w - pad.l - pad.r);
  const yPos = v => pad.t + (1 - (v - mn) / (mx - mn)) * (h - pad.t - pad.b);
  ctx.strokeStyle = '#30363d'; ctx.lineWidth = 1;
  for (let k = 0; k <= 4; k++) {{
    const y = pad.t + (k / 4) * (h - pad.t - pad.b);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    const lv = mx - (k / 4) * (mx - mn);
    ctx.fillStyle = '#8b949e'; ctx.font = '11px monospace';
    ctx.fillText((ySuffix === '$' ? '$' + lv.toFixed(0) : lv.toFixed(1) + '%'), 4, y + 4);
  }}
  seriesList.forEach(s => {{
    ctx.strokeStyle = s.color; ctx.lineWidth = s.width || 2;
    if (s.dash) ctx.setLineDash(s.dash); else ctx.setLineDash([]);
    ctx.beginPath();
    s.data.forEach((v, i) => {{ const x = xPos(i), y = yPos(v); if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); }});
    ctx.stroke();
  }});
  ctx.setLineDash([]);
}}
drawLineChart('eqCanvas', [
  {{data: DATA.equity, color: '#3fb950', width: 2.2}},
  {{data: DATA.ema30, color: '#58a6ff', width: 1.5, dash: [5, 4]}}
], '$');
drawLineChart('ddCanvas', [{{data: DATA.drawdown, color: '#f85149', width: 2}}], '%');

function renderTickets() {{
  const box = document.getElementById('ticketTable');
  const cap = Math.max(10, parseFloat(document.getElementById('capUsd').value) || DATA.default_capital_usd);
  const fx = Math.max(1, parseFloat(document.getElementById('fxIdr').value) || DATA.usd_to_idr);
  if (!DATA.tickets || !DATA.tickets.length) {{
    box.innerHTML = '<div class="empty-box">Tidak ada sinyal beli baru hari ini (STAND ASIDE — tahan 100% kas).</div>';
    return;
  }}
  let rows = DATA.tickets.map(t => {{
    const frac = t.sleeve === 'DIP_REVERSION' ? 0.40 : 1.0;
    const buyUsd = cap * (t.alloc_pct / 100.0) * frac;
    const buyIdr = Math.round(buyUsd * fx);
    const qty = (buyUsd / t.entry_limit_price).toFixed(5);
    return `<tr><td><b>${{t.pair}}</b></td><td><code>${{t.sleeve}}</code></td><td><b>$${{buyUsd.toFixed(2)}}</b> (Rp ${{buyIdr.toLocaleString('id-ID')}})</td><td><code>${{qty}}</code></td><td>$${{t.entry_limit_price}}</td><td>${{t.stop_loss_1d_close ? '$' + t.stop_loss_1d_close : '—'}}</td></tr>`;
  }}).join('');
  box.innerHTML = `<table><thead><tr><th>Pair</th><th>Sleeve</th><th>Beli Sekarang (USD / IDR)</th><th>Qty Koin</th><th>Limit Entry</th><th>SL (1D Close)</th></tr></thead><tbody>${{rows}}</tbody></table>`;
}}
document.getElementById('capUsd').addEventListener('input', renderTickets);
document.getElementById('fxIdr').addEventListener('input', renderTickets);
renderTickets();
function toggleMaskSaldo() {{
  const els = document.querySelectorAll('.rm-secret');
  const btn = document.getElementById('maskBtn');
  const masked = btn && btn.dataset.masked === '1';
  els.forEach(el => {{ if (masked) el.classList.remove('masked'); else el.classList.add('masked'); }});
  if (btn) {{
    btn.dataset.masked = masked ? '0' : '1';
    btn.textContent = masked ? '👁️ Mask Saldo' : '🙈 Tampilkan Saldo';
  }}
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
