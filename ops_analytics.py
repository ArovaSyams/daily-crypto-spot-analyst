"""Quant Science v12.7.0 — Institutional Ops, Auto-Backup 30D, Live-vs-Backtest Drift Tracker & Real-Money Order Tickets.

Zero-overfit operational resilience layer (pure Python stdlib):
  1. backup_critical_state(): daily atomic snapshots of paper_wallet, watchlist_state, trade_journal (30-day rotation)
  2. compute_live_vs_backtest_drift(): tracks live win rate, slippage, drawdown, and Equity vs EMA_30 against backtest norms
  3. build_real_money_order_tickets(): converts qualified finalists into exact USD & IDR manual order tickets (zero API keys)
  4. format_weekly_telegram_summary(): builds rich HTML weekly executive report for Telegram
"""
from __future__ import annotations

import html
import shutil
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any


def backup_critical_state(
    base_dir: Path,
    today: date | None = None,
    keep_days: int = 30,
) -> dict[str, Any]:
    """Snapshot critical state/history JSON files into state/backups/YYYY-MM-DD/ with automatic N-day pruning."""
    ref_day = today or date.today()
    day_str = ref_day.isoformat()
    backup_root = base_dir / "state" / "backups"
    target_dir = backup_root / day_str
    target_dir.mkdir(parents=True, exist_ok=True)

    sources = [
        base_dir / "state" / "paper_wallet.json",
        base_dir / "state" / "watchlist_state.json",
        base_dir / "history" / "trade_journal.jsonl",
    ]
    copied: list[str] = []
    for src in sources:
        if src.exists() and src.is_file():
            shutil.copy2(src, target_dir / src.name)
            copied.append(src.name)

    pruned: list[str] = []
    cutoff = ref_day - timedelta(days=max(1, int(keep_days)))
    if backup_root.exists():
        for child in sorted(backup_root.iterdir()):
            if not child.is_dir():
                continue
            try:
                d_val = date.fromisoformat(child.name[:10])
            except ValueError:
                continue
            if d_val < cutoff:
                shutil.rmtree(child, ignore_errors=True)
                pruned.append(child.name)

    remaining = sorted(c.name for c in backup_root.iterdir() if c.is_dir()) if backup_root.exists() else []
    return {
        "backup_date": day_str,
        "backup_dir": str(target_dir),
        "files_backed_up": copied,
        "pruned_dirs": pruned,
        "total_snapshots": len(remaining),
        "retention_days": int(keep_days),
    }


def compute_live_vs_backtest_drift(
    paper_wallet: dict[str, Any],
    backtest_summary: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare live paper-trading execution telemetry against 1500D backtest expectations."""
    cfg = config or {}
    bt = backtest_summary or {}
    init_bal = float(paper_wallet.get("initial_balance_usd", 10000.0))
    curve = paper_wallet.get("equity_curve") or []
    trades = paper_wallet.get("trades") or []

    # Live equity & Equity-Curve EMA_30 check
    eq_vals = [float(pt.get("equity_usd", init_bal)) for pt in curve] if curve else [init_bal]
    live_eq = eq_vals[-1]
    ema_span = max(1, int(cfg.get("equity_curve_ema_days", 30)))
    alpha = 2.0 / (float(ema_span) + 1.0)
    ema_val = eq_vals[0]
    for v in eq_vals[1:]:
        ema_val = alpha * v + (1.0 - alpha) * ema_val
    eq_above_ema = bool(live_eq >= ema_val)

    # Live MaxDD from curve
    pk = init_bal
    live_mdd = 0.0
    for v in eq_vals:
        if v > pk:
            pk = v
        dd = ((v - pk) / pk) * 100.0 if pk > 0.0 else 0.0
        if dd < live_mdd:
            live_mdd = dd

    # Closed trades win rate & realized slippage
    closed_pnls = [
        float(t["realized_pnl_usd"])
        for t in trades
        if t.get("realized_pnl_usd") is not None and str(t.get("action") or "").startswith(("SELL", "SL", "TP", "TRAIL", "EXIT", "ROTATION"))
    ]
    n_closed = len(closed_pnls)
    live_wr = round(sum(1 for x in closed_pnls if x > 0.0) / float(n_closed) * 100.0, 1) if n_closed > 0 else None

    slip_vals = [float(t["slippage_bps"]) for t in trades if t.get("slippage_bps") is not None]
    live_avg_slip_bps = round(statistics.mean(slip_vals), 2) if slip_vals else None
    bt_wr = bt.get("win_rate_pct")
    bt_mdd = bt.get("max_drawdown_pct")
    bt_entry_slip = float(cfg.get("backtest_entry_slippage_bps", 10.0))

    notes: list[str] = []
    alerts = 0
    if n_closed < 10:
        status = "EARLY_SAMPLE"
        notes.append(f"Sampel live masih awal ({n_closed} trade selesai; butuh >=10 trade untuk uji drift statistik).")
    else:
        status = "ON_TRACK"
        if live_wr is not None and bt_wr is not None and (live_wr < float(bt_wr) - 12.0):
            alerts += 1
            notes.append(f"Win rate live ({live_wr:.1f}%) tertinggal >12% di bawah backtest ({float(bt_wr):.1f}%).")
    if live_avg_slip_bps is not None and live_avg_slip_bps > bt_entry_slip * 2.5:
        alerts += 1
        notes.append(f"Rata-rata slippage orderbook live ({live_avg_slip_bps:.1f} bps) > 2.5x asumsi backtest ({bt_entry_slip:.0f} bps).")
    if bt_mdd is not None and live_mdd < float(bt_mdd) * 1.10:
        alerts += 1
        notes.append(f"MaxDD live ({live_mdd:.2f}%) melebihi batas historis backtest ({float(bt_mdd):.2f}%).")

    if alerts > 0:
        status = "DRIFT_ALERT"
    elif not notes:
        notes.append("Eksekusi live (win rate, slippage, drawdown) selaras dengan jalur ekspektasi backtest.")

    return {
        "status": status,
        "live_equity_usd": round(live_eq, 2),
        "live_roi_pct": round(((live_eq / init_bal) - 1.0) * 100.0, 2) if init_bal > 0 else 0.0,
        "live_ema30_usd": round(ema_val, 2),
        "equity_above_ema": eq_above_ema,
        "live_max_dd_pct": round(live_mdd, 2),
        "backtest_max_dd_pct": bt_mdd,
        "live_closed_trades": n_closed,
        "live_win_rate_pct": live_wr,
        "backtest_win_rate_pct": bt_wr,
        "live_avg_slippage_bps": live_avg_slip_bps,
        "backtest_entry_slippage_bps": bt_entry_slip,
        "notes": notes,
    }


def build_real_money_order_tickets(
    trend_candidates: list[dict[str, Any]] | None = None,
    mom_candidates: list[dict[str, Any]] | None = None,
    dip_candidates: list[dict[str, Any]] | None = None,
    capital_usd: float = 1000.0,
    usd_to_idr: float = 16000.0,
    config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate ready-to-execute manual spot order tickets scaled to custom real-money USD & IDR capital."""
    cfg = config or {}
    cap = max(10.0, float(capital_usd))
    fx = max(1.0, float(usd_to_idr))
    tickets: list[dict[str, Any]] = []
    seen: set[str] = set()

    def _add_ticket(cand: dict[str, Any], sleeve: str, alloc_pct: float, sl_px: float | None, tp1_px: float | None, tp2_px: float | None, t1_frac: float) -> None:
        sym = str(cand.get("symbol") or "").upper()
        px = float(cand.get("price") or 0.0)
        if not sym or sym in seen or px <= 0.0:
            return
        seen.add(sym)
        budget_usd = round(cap * (alloc_pct / 100.0), 2)
        buy_now_usd = round(budget_usd * t1_frac, 2)
        qty = round(buy_now_usd / px, 6)
        risk_pct = round(((px - float(sl_px)) / px) * 100.0, 2) if (sl_px and float(sl_px) > 0 and float(sl_px) < px) else None
        tickets.append(
            {
                "symbol": sym,
                "pair": f"{sym}/USDT",
                "sleeve": sleeve,
                "alloc_pct": round(alloc_pct, 1),
                "total_budget_usd": budget_usd,
                "buy_now_usd": buy_now_usd,
                "buy_now_idr": int(round(buy_now_usd * fx)),
                "entry_limit_price": round(px, 6),
                "quantity": qty,
                "stop_loss_1d_close": round(float(sl_px), 6) if sl_px else None,
                "stop_distance_pct": risk_pct,
                "tp1_price": round(float(tp1_px), 6) if tp1_px else None,
                "tp2_price": round(float(tp2_px), 6) if tp2_px else None,
                "tranche_note": "100% Entry (Chandelier Trail)" if t1_frac >= 0.99 else "40% T1 Sekarang (DCA T2 35% / T3 25%)",
            }
        )

    for c in (trend_candidates or [])[:2]:
        px = float(c.get("price") or 0.0)
        sl = c.get("chandelier_stop_price")
        alloc = float(c.get("vol_target_alloc_pct") or cfg.get("trend_sleeve_alloc_pct", 12.0))
        if px > 0 and sl and float(sl) < px:
            dist = max(3.0, ((px - float(sl)) / px) * 100.0)
            target_r = float(cfg.get("vol_target_risk_pct", 2.5))
            alloc = round(min(float(cfg.get("vol_target_max_alloc_pct", 22.0)), max(float(cfg.get("vol_target_min_alloc_pct", 6.0)), (target_r / dist) * 100.0)), 1)
        _add_ticket(c, "TREND_BREAKOUT", alloc, sl, None, None, 1.0)

    for c in (mom_candidates or [])[:2]:
        px = float(c.get("price") or 0.0)
        atr = float(c.get("atr_14") or 0.0)
        sl = max(0.0001, px - float(cfg.get("mom_rotation_chandelier_mult", 2.8)) * atr) if (px > 0 and atr > 0) else None
        alloc = float(cfg.get("mom_rotation_alloc_pct", 14.0))
        _add_ticket(c, "MOM_ROTATION", alloc, sl, None, None, 1.0)

    for c in (dip_candidates or [])[:2]:
        alloc = float(c.get("max_position_size_pct") or 5.0)
        _add_ticket(c, "DIP_REVERSION", alloc, c.get("alg_cut_loss"), c.get("alg_tp1_price"), c.get("alg_tp2_price"), 0.40)

    return tickets


def format_order_tickets_markdown(tickets: list[dict[str, Any]], capital_usd: float, usd_to_idr: float) -> str:
    """Render Real-Money Order Tickets as a concise Markdown table."""
    if not tickets:
        return f"### 💼 Real-Money Order Ticket (Modal Acuan `\${capital_usd:,.0f}` / `Rp {int(round(capital_usd * usd_to_idr)):,}`)\n- Tidak ada order beli baru hari ini (`STAND ASIDE` — tahan 100% kas).\n"
    lines = [
        f"### 💼 Real-Money Order Ticket (Modal Acuan `\${capital_usd:,.0f}` / `Rp {int(round(capital_usd * usd_to_idr)):,}`)",
        "> *100% Manual Approve di Binance Spot — tidak membutuhkan API key trading.*",
        "",
        "| Pair | Sleeve | Beli Sekarang (USD / IDR) | Qty Koin | Limit Entry | SL (1D Close) | TP1 / Exit |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for t in tickets:
        sl_txt = f"`${t['stop_loss_1d_close']}` (-{t['stop_distance_pct']}%)" if t["stop_loss_1d_close"] else "—"
        tp_txt = f"`${t['tp1_price']}` / `${t['tp2_price']}`" if t["tp1_price"] else "Chandelier 3.5×ATR"
        lines.append(
            f"| **{t['pair']}** | `{t['sleeve']}` | **${t['buy_now_usd']:,.2f}** (`Rp {t['buy_now_idr']:,}`) | `{t['quantity']}` | `${t['entry_limit_price']}` | {sl_txt} | {tp_txt} |"
        )
    return "\n".join(lines) + "\n"


def format_weekly_telegram_summary(
    today: date,
    drift: dict[str, Any],
    backup_info: dict[str, Any],
    stress_summary: dict[str, Any] | None = None,
    active_count: int = 0,
    version: str = "12.7.0",
) -> str:
    """Format rich HTML weekly executive summary for Telegram."""
    eq_icon = "🟢" if drift.get("equity_above_ema") else "🟡"
    regime_txt = "HOT-HAND (100% / DynComp 75%)" if drift.get("equity_above_ema") else "DEFENSIVE (0.65× / DynComp 35%)"
    drift_badge = {"ON_TRACK": "🟢 ON TRACK", "EARLY_SAMPLE": "🔵 EARLY SAMPLE", "DRIFT_ALERT": "🔴 DRIFT ALERT"}.get(
        str(drift.get("status")), "⚪ UNKNOWN"
    )
    stress_line = ""
    if stress_summary and stress_summary.get("survival_verdict"):
        mc = stress_summary.get("monte_carlo_1000x") or {}
        col = stress_summary.get("luna_ftt_collapse_8y") or {}
        stress_line = (
            f"\n🧪 <b>Stress Audit:</b> <code>{html.escape(str(stress_summary['survival_verdict']))}</code>\n"
            f"   • LUNA/FTT Shock 8Y: <b>${float(col.get('final_equity_usd') or 0):,.0f}</b> (DD {col.get('max_drawdown_pct')}%)\n"
            f"   • MC 1000× Profit Prob: <b>{mc.get('prob_profit_pct')}%</b>"
        )
    note_txt = html.escape("; ".join(drift.get("notes") or []))
    return (
        f"📅 <b>WEEKLY EXECUTIVE REPORT — Quant Science v{html.escape(version)}</b>\n"
        f"<i>Periode s/d {today.isoformat()}</i>\n\n"
        f"<blockquote>"
        f"💰 <b>Ekuitas Live:</b> <b>${drift['live_equity_usd']:,.2f}</b> (<code>{drift['live_roi_pct']:+.2f}%</code>)\n"
        f"{eq_icon} <b>EqCurve EMA30:</b> <code>${drift['live_ema30_usd']:,.2f}</code> → <b>{regime_txt}</b>\n"
        f"📉 <b>MaxDD Live:</b> <code>{drift['live_max_dd_pct']:.2f}%</code> | Posisi Aktif: <b>{active_count}</b>\n"
        f"📊 <b>Drift Status:</b> {drift_badge} ({drift['live_closed_trades']} trade selesai)\n"
        f"   <i>{note_txt}</i>"
        f"{stress_line}\n"
        f"💾 <b>Auto-Backup 30D:</b> <code>{backup_info.get('total_snapshots', 0)}</code> snapshot aman ({backup_info.get('backup_date')})"
        f"</blockquote>"
    )
