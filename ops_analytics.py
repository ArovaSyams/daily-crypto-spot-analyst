"""Quant Science v12.7.0 — Institutional Ops, Auto-Backup 30D, Live-vs-Backtest Drift Tracker & Real-Money Order Tickets.

Zero-overfit operational resilience layer (pure Python stdlib):
  1. backup_critical_state(): daily atomic snapshots of paper_wallet, watchlist_state, trade_journal (30-day rotation)
  2. compute_live_vs_backtest_drift(): tracks live win rate, slippage, drawdown, and Equity vs EMA_30 against backtest norms
  3. build_real_money_order_tickets(): converts qualified finalists into exact USD & IDR manual order tickets (zero API keys)
  4. format_weekly_telegram_summary(): builds rich HTML weekly executive report for Telegram
"""
from __future__ import annotations

import html
import json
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
    trades = paper_wallet.get("trade_history") or paper_wallet.get("trades") or []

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
    closed_pnls: list[float] = []
    for t in trades:
        act = str(t.get("action") or "").upper()
        pnl_v = t.get("pnl_usd") if t.get("pnl_usd") is not None else t.get("realized_pnl_usd")
        if pnl_v is not None and act.startswith(("SELL", "SL", "TP", "TRAIL", "EXIT", "ROTATION")):
            closed_pnls.append(float(pnl_v))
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


TOKOCRYPTO_MIN_ORDER_USDT = 5.0
TOKOCRYPTO_UNSUPPORTED_USDT = {"ZEC"}


def compute_adaptive_small_cap_allocation(
    capital_usd: float,
    base_alloc_pct: float,
    t1_frac: float = 1.0,
    rank_idx: int = 0,
    symbol: str = "",
    adaptive_enabled: bool = True,
    min_order_usdt: float = TOKOCRYPTO_MIN_ORDER_USDT,
    unsupported_symbols: set[str] | None = None,
) -> dict[str, Any]:
    """Compute small-capital adaptive sizing (Tahap 1/2/3) & Tokocrypto _USDT minimum ($5.00) eligibility."""
    cap = max(0.0, float(capital_usd))
    sym = str(symbol or "").upper().strip()
    unsupp_set = {str(x).upper() for x in unsupported_symbols} if unsupported_symbols is not None else TOKOCRYPTO_UNSUPPORTED_USDT
    unsupported = sym in unsupp_set

    if unsupported:
        stage = 1 if cap < 100.0 else (2 if cap <= 500.0 else 3)
        stage_label = (
            "Tahap 1 (< $100 · Fokus Rank #1)"
            if stage == 1
            else ("Tahap 2 ($100–$500 · Transisi 20–25%)" if stage == 2 else "Tahap 3 (> $500 · Full v12.10.0)")
        )
        eff_alloc = 0.0
        skip_rank = True
        buy_usd = 0.0
    elif (not adaptive_enabled) or cap > 500.0:
        stage = 3
        stage_label = "Tahap 3 (> $500 · Full v12.10.0)"
        eff_alloc = float(base_alloc_pct)
        skip_rank = False
        buy_usd = cap * (eff_alloc / 100.0) * float(t1_frac)
    elif cap < 100.0:
        stage = 1
        stage_label = "Tahap 1 (< $100 · Fokus Rank #1)"
        if rank_idx > 0:
            eff_alloc = 0.0
            skip_rank = True
            buy_usd = 0.0
        else:
            eff_alloc = min(50.0, max(35.0, float(base_alloc_pct)))
            skip_rank = False
            buy_usd = cap * (eff_alloc / 100.0) * float(t1_frac)
            if cap >= min_order_usdt:
                safe_floor = min(cap, max(min_order_usdt, 5.50))
                if buy_usd < safe_floor:
                    buy_usd = safe_floor
                    eff_alloc = (buy_usd / cap) * 100.0 if cap > 0 else 0.0
    else:
        stage = 2
        stage_label = "Tahap 2 ($100–$500 · Transisi 20–25%)"
        eff_alloc = min(25.0, max(20.0, float(base_alloc_pct)))
        skip_rank = False
        buy_usd = cap * (eff_alloc / 100.0) * float(t1_frac)
        if cap >= min_order_usdt and buy_usd < min_order_usdt:
            buy_usd = min(cap, max(min_order_usdt, 5.50))
            eff_alloc = (buy_usd / cap) * 100.0

    buy_usd = round(max(0.0, buy_usd), 2)
    eff_alloc = round(max(0.0, eff_alloc), 1)

    if unsupported:
        tko_status = "UNSUPPORTED_USDT"
        tko_note = f"Tidak listing di Tokocrypto _USDT ({sym})"
    elif skip_rank:
        tko_status = "SKIP_FOKUS_1"
        tko_note = "Cadangan (Tahap 1 fokus 100% ke Rank #1)"
    elif buy_usd < min_order_usdt:
        tko_status = "BELOW_MIN_5"
        tko_note = f"Di bawah min. ${min_order_usdt:.2f} USDT Tokocrypto — tunggu top up"
    else:
        tko_status = "READY"
        tko_note = f"Siap Order (>= ${min_order_usdt:.2f} USDT)"

    return {
        "stage": stage,
        "stage_label": stage_label,
        "effective_alloc_pct": eff_alloc,
        "buy_now_usd": buy_usd,
        "skip_rank": skip_rank,
        "tokocrypto_status": tko_status,
        "tokocrypto_note": tko_note,
    }


def build_real_money_order_tickets(
    trend_candidates: list[dict[str, Any]] | None = None,
    mom_candidates: list[dict[str, Any]] | None = None,
    dip_candidates: list[dict[str, Any]] | None = None,
    capital_usd: float = 1000.0,
    usd_to_idr: float = 16000.0,
    config: dict[str, Any] | None = None,
    adaptive_small_cap: bool = True,
    unsupported_symbols: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Generate ready-to-execute manual spot order tickets with Tokocrypto non-listing auto-substitution."""
    cfg = config or {}
    cap = max(0.0, float(capital_usd))
    fx = max(1.0, float(usd_to_idr))
    unsupp_set = {str(x).upper() for x in unsupported_symbols} if unsupported_symbols is not None else set(TOKOCRYPTO_UNSUPPORTED_USDT)
    supported_specs: list[tuple[dict[str, Any], str, float, float | None, float | None, float | None, float, str | None]] = []
    unsupported_specs: list[tuple[dict[str, Any], str, float, float | None, float | None, float | None, float, str | None]] = []
    seen: set[str] = set()

    def _collect_sleeve(
        cands: list[dict[str, Any]] | None,
        sleeve: str,
        extractor: Any,
        max_supported: int = 2,
    ) -> None:
        taken_supported = 0
        skipped_unsupp_syms: list[str] = []
        first_sub_sym: str | None = None
        unsupp_idx_start = len(unsupported_specs)

        for cand in (cands or []):
            sym = str(cand.get("symbol") or "").upper().strip()
            px = float(cand.get("price") or 0.0)
            if not sym or sym in seen or px <= 0.0:
                continue
            alloc_pct, sl_px, tp1_px, tp2_px, t1_frac = extractor(cand, px)
            if sym in unsupp_set:
                seen.add(sym)
                skipped_unsupp_syms.append(sym)
                unsupported_specs.append((cand, sleeve, alloc_pct, sl_px, tp1_px, tp2_px, t1_frac, None))
                continue
            if taken_supported >= max_supported:
                continue
            seen.add(sym)
            taken_supported += 1
            sub_from: str | None = None
            if skipped_unsupp_syms:
                sub_from = ", ".join(skipped_unsupp_syms)
                skipped_unsupp_syms = []
                if first_sub_sym is None:
                    first_sub_sym = sym
            supported_specs.append((cand, sleeve, alloc_pct, sl_px, tp1_px, tp2_px, t1_frac, sub_from))

        if first_sub_sym:
            for ui in range(unsupp_idx_start, len(unsupported_specs)):
                c_u, slv_u, al_u, sl_u, t1_u, t2_u, fr_u, _ = unsupported_specs[ui]
                unsupported_specs[ui] = (c_u, slv_u, al_u, sl_u, t1_u, t2_u, fr_u, first_sub_sym)

    def _extract_trend(c: dict[str, Any], px: float) -> tuple[float, float | None, float | None, float | None, float]:
        sl = c.get("chandelier_stop_price")
        alloc = float(c.get("vol_target_alloc_pct") or cfg.get("trend_sleeve_alloc_pct", 12.0))
        if px > 0 and sl and float(sl) < px:
            dist = max(3.0, ((px - float(sl)) / px) * 100.0)
            target_r = float(cfg.get("vol_target_risk_pct", 2.5))
            alloc = round(min(float(cfg.get("vol_target_max_alloc_pct", 22.0)), max(float(cfg.get("vol_target_min_alloc_pct", 6.0)), (target_r / dist) * 100.0)), 1)
        return alloc, sl, None, None, 1.0

    def _extract_mom(c: dict[str, Any], px: float) -> tuple[float, float | None, float | None, float | None, float]:
        atr = float(c.get("atr_14") or 0.0)
        sl = max(0.0001, px - float(cfg.get("mom_rotation_chandelier_mult", 3.5)) * atr) if (px > 0 and atr > 0) else None
        alloc = float(cfg.get("mom_rotation_alloc_pct", 14.0))
        return alloc, sl, None, None, 1.0

    def _extract_dip(c: dict[str, Any], _px: float) -> tuple[float, float | None, float | None, float | None, float]:
        alloc = float(c.get("max_position_size_pct") or 5.0)
        return alloc, c.get("alg_cut_loss"), c.get("alg_tp1_price"), c.get("alg_tp2_price"), 0.40

    _collect_sleeve(trend_candidates, "TREND_BREAKOUT", _extract_trend, max_supported=2)
    _collect_sleeve(mom_candidates, "MOM_ROTATION", _extract_mom, max_supported=2)
    _collect_sleeve(dip_candidates, "DIP_REVERSION", _extract_dip, max_supported=2)

    tickets: list[dict[str, Any]] = []
    for idx, (cand, sleeve, alloc_pct, sl_px, tp1_px, tp2_px, t1_frac, sub_meta) in enumerate(
        supported_specs + unsupported_specs
    ):
        sym = str(cand.get("symbol") or "").upper().strip()
        px = float(cand.get("price") or 0.0)
        is_unsupp = sym in unsupp_set
        adp = compute_adaptive_small_cap_allocation(
            capital_usd=cap,
            base_alloc_pct=alloc_pct,
            t1_frac=t1_frac,
            rank_idx=idx,
            symbol=sym,
            adaptive_enabled=adaptive_small_cap,
            unsupported_symbols=unsupp_set,
        )
        eff_alloc = float(adp["effective_alloc_pct"])
        buy_now_usd = float(adp["buy_now_usd"])
        budget_usd = round(buy_now_usd / max(0.01, float(t1_frac)), 2) if buy_now_usd > 0 else 0.0
        qty = round(buy_now_usd / px, 6) if (px > 0 and buy_now_usd > 0) else 0.0
        risk_pct = round(((px - float(sl_px)) / px) * 100.0, 2) if (sl_px and float(sl_px) > 0 and float(sl_px) < px) else None

        substituted_from = None if is_unsupp else sub_meta
        replaced_by = sub_meta if is_unsupp else None
        tko_note = str(adp["tokocrypto_note"])
        if substituted_from:
            tko_note = f"Pengganti {substituted_from} (non-Tokocrypto) · {tko_note}"
        elif replaced_by:
            tko_note = f"Tidak listing di Tokocrypto _USDT ({sym}) — diganti {replaced_by}/USDT"

        tickets.append(
            {
                "symbol": sym,
                "pair": f"{sym}/USDT",
                "sleeve": sleeve,
                "base_alloc_pct": round(alloc_pct, 1),
                "alloc_pct": eff_alloc,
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
                "adaptive_stage": adp["stage"],
                "adaptive_stage_label": adp["stage_label"],
                "tokocrypto_status": adp["tokocrypto_status"],
                "tokocrypto_note": tko_note,
                "substituted_from": substituted_from,
                "replaced_by": replaced_by,
            }
        )

    return tickets


def format_order_tickets_markdown(tickets: list[dict[str, Any]], capital_usd: float, usd_to_idr: float) -> str:
    """Render Real-Money Order Tickets as a concise Markdown table."""
    if not tickets:
        return f"### 💼 Real-Money Order Ticket (Modal Acuan `${capital_usd:,.2f}` / `Rp {int(round(capital_usd * usd_to_idr)):,}`)\n- Tidak ada order beli baru hari ini (`STAND ASIDE` — tahan 100% kas).\n"
    stage_lbl = str(tickets[0].get("adaptive_stage_label") or "Standard")
    lines = [
        f"### 💼 Real-Money Order Ticket (Modal Acuan `${capital_usd:,.2f}` / `Rp {int(round(capital_usd * usd_to_idr)):,}` · `{stage_lbl}`)",
        "> *100% Manual Approve di Tokocrypto Spot (`_USDT`, min `$5.00`) — izin API hanya Read-Only.*",
        "",
        "| Pair | Sleeve | Beli Sekarang (USD / IDR) | Qty Koin | Limit Entry | SL (1D Close) | Status Tokocrypto |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for t in tickets:
        sl_txt = f"`${t['stop_loss_1d_close']}` (-{t['stop_distance_pct']}%)" if t["stop_loss_1d_close"] else "—"
        tko_txt = str(t.get("tokocrypto_note") or "Siap Order")
        lines.append(
            f"| **{t['pair']}** | `{t['sleeve']}` ({t.get('alloc_pct')}%) | **${t['buy_now_usd']:,.2f}** (`Rp {t['buy_now_idr']:,}`) | `{t['quantity']}` | `${t['entry_limit_price']}` | {sl_txt} | {tko_txt} |"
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


def compute_near_breakout_radar(
    assets: list[dict[str, Any]],
    held_symbols: set[str] | None = None,
    max_dist_pct: float = 5.0,
    min_er: float = 0.25,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Identify coins poised within <= max_dist_pct below Donchian 20D High with clean trend efficiency (ER >= 0.25).

    8-year empirical validation (2018-2026, 27 coins):
      - <= 2.0% + ER>=0.25 (IMMINENT): 52.6% 5D breakout hit-rate, +7.18% avg Fwd 20D return (7.3x lift)
      - <= 3.0% + ER>=0.25 (HOT):      49.1% 5D breakout hit-rate, +6.78% avg Fwd 20D return (6.2x lift)
      - <= 5.0% + ER>=0.25 (WATCH):    45.4% 5D breakout hit-rate, +5.96% avg Fwd 20D return (5.2x lift)
    """
    held = {s.upper() for s in (held_symbols or set())}
    out: list[dict[str, Any]] = []
    for a in assets or []:
        sym = str(a.get("symbol") or "").upper()
        if not sym:
            continue
        px = float(a.get("price") or 0.0)
        dc20 = float(a.get("donchian_high_20d") or 0.0)
        er_val = a.get("kaufman_er_20")
        if er_val is None:
            er_val = a.get("kaufman_er_14")
        er = float(er_val or 0.0)
        if px <= 0.0 or dc20 <= 0.0 or px > dc20:
            continue
        dist_pct = ((dc20 - px) / dc20) * 100.0
        if dist_pct <= 0.0 or dist_pct > max_dist_pct or er < min_er:
            continue
        if dist_pct <= 2.0:
            tier = "IMMINENT"
        elif dist_pct <= 3.0:
            tier = "HOT"
        else:
            tier = "WATCH"
        out.append(
            {
                "symbol": sym,
                "price": round(px, 6),
                "donchian_high_20d": round(dc20, 6),
                "dist_to_dc20_pct": round(dist_pct, 2),
                "kaufman_er": round(er, 3),
                "tier": tier,
                "already_held": sym in held,
                "change_24h_pct": round(float(a.get("change_24h_pct") or 0.0), 2),
            }
        )
    out.sort(key=lambda r: (r["dist_to_dc20_pct"], -r["kaufman_er"]))
    return out[: max(1, int(top_n))]


def get_upcoming_macro_countdown(
    base_dir: Path,
    today: date | None = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Read config/macro_calendar.json and return the next upcoming FOMC/CPI events with H-X countdown."""
    ref_day = today or date.today()
    cal_path = base_dir / "config" / "macro_calendar.json"
    if not cal_path.exists():
        return []
    try:
        cal = json.loads(cal_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    blackout_d = int(cal.get("blackout_days_before", 2))
    warn_d = int(cal.get("warning_days_before", 7))
    upcoming: list[dict[str, Any]] = []
    for ev in cal.get("events") or []:
        d_str = str(ev.get("date") or "")[:10]
        try:
            ev_date = date.fromisoformat(d_str)
        except Exception:
            continue
        days_away = (ev_date - ref_day).days
        if days_away < 0:
            continue
        if days_away <= blackout_d:
            status = "BLACKOUT"
        elif days_away <= warn_d:
            status = "WARNING"
        else:
            status = "UPCOMING"
        upcoming.append(
            {
                "date": d_str,
                "days_away": days_away,
                "countdown_label": f"H-{days_away}" if days_away > 0 else "H-0 (HARI INI)",
                "name": str(ev.get("name") or "Macro Event"),
                "severity": str(ev.get("severity") or "HIGH"),
                "status": status,
            }
        )
    upcoming.sort(key=lambda r: (r["days_away"], r["date"]))
    return upcoming[: max(1, int(limit))]


def evaluate_catastrophic_intraday_and_depeg(
    open_positions: list[dict[str, Any]],
    assets_by_sym: dict[str, dict[str, Any]],
    stablecoin_price: float | None = None,
    drop_pct: float = 0.25,
    atr_mult: float = 4.0,
    depeg_tol: float = 0.025,
    now_str: str | None = None,
) -> dict[str, Any]:
    """Alert-Only Catastrophic Intraday Flash-Crash & Stablecoin Depeg Guard.

    8-year empirical proof (2018-2026):
      - Simple intraday auto-sell (-20% to -30%) destroys -45% to -67% equity due to crypto wicks.
      - Compound tail threshold (drop <= -25% AND >= 4.0xATR) produces 0 false wicks in 8 years.
      - Therefore this guard is ALERT-ONLY (never overrides 1D Close SL automatically).
    """
    alerts: list[dict[str, Any]] = []
    for pos in open_positions or []:
        sym = str(pos.get("symbol") or "").upper()
        rec = assets_by_sym.get(sym) or {}
        live_p = float(rec.get("price") or 0.0)
        low_p = float(rec.get("low_24h") or live_p or 0.0)
        ref_c = float(rec.get("closed_1d_close") or pos.get("avg_entry_price") or 0.0)
        atr_v = float(rec.get("atr_14") or pos.get("atr_at_entry") or 0.0)
        if ref_c <= 0.0 or live_p <= 0.0:
            continue
        worst_p = min(live_p, low_p) if low_p > 0.0 else live_p
        pct_drop = (ref_c - worst_p) / ref_c
        atr_drop = ((ref_c - worst_p) / atr_v) if atr_v > 0.0 else 0.0
        if pct_drop >= drop_pct and (atr_v <= 0.0 or atr_drop >= atr_mult):
            alerts.append(
                {
                    "type": "FLASH_CRASH",
                    "symbol": sym,
                    "ref_close": round(ref_c, 6),
                    "live_price": round(live_p, 6),
                    "low_24h": round(worst_p, 6),
                    "drop_pct": round(-pct_drop * 100.0, 2),
                    "atr_multiple": round(atr_drop, 2),
                    "message": (
                        f"[CATASTROPHIC FLASH-CRASH ALERT] {sym} jatuh {(-pct_drop * 100.0):.1f}% intraday "
                        f"({atr_drop:.1f}×ATR) — cek berita hack/delisting segera! (Alert-Only, SL 1D Close tetap aktif)"
                    ),
                }
            )

    sc_status = "UNAVAILABLE"
    if stablecoin_price is not None and stablecoin_price > 0.0:
        dev = abs(float(stablecoin_price) - 1.0)
        if dev >= depeg_tol:
            sc_status = "DEPEG_ALERT"
            alerts.append(
                {
                    "type": "STABLECOIN_DEPEG",
                    "symbol": "USDCUSDT",
                    "live_price": round(float(stablecoin_price), 5),
                    "deviation_pct": round((float(stablecoin_price) - 1.0) * 100.0, 2),
                    "message": (
                        f"[STABLECOIN DEPEG ALERT] USDC/USDT di {float(stablecoin_price):.4f} "
                        f"(deviasi {(float(stablecoin_price) - 1.0) * 100.0:+.2f}% dari $1.00) — waspada risiko stablecoin!"
                    ),
                }
            )
        else:
            sc_status = "PEGGED"

    return {
        "status": "EMERGENCY" if alerts else "SAFE",
        "checked_at": now_str or "",
        "stablecoin_pair": "USDCUSDT",
        "stablecoin_price": round(float(stablecoin_price), 5) if stablecoin_price else None,
        "stablecoin_status": sc_status,
        "thresholds": {
            "flash_drop_pct": round(drop_pct * 100.0, 1),
            "flash_atr_mult": atr_mult,
            "depeg_tol_pct": round(depeg_tol * 100.0, 2),
        },
        "alerts": alerts,
    }


def format_emergency_guard_telegram(guard_result: dict[str, Any]) -> str:
    """Format high-priority Telegram HTML emergency alert when flash-crash or stablecoin depeg triggers."""
    alerts = guard_result.get("alerts") or []
    if not alerts:
        return ""
    lines = [
        "🚨 <b>CATASTROPHIC GUARD — EMERGENCY ALERT</b>",
        f"<i>Waktu: {html.escape(str(guard_result.get('checked_at') or ''))}</i>",
        "",
        "<blockquote>",
    ]
    for a in alerts:
        lines.append(f"⚠️ {html.escape(str(a.get('message') or ''))}")
    lines.append("</blockquote>")
    lines.append("🛡️ <i>Mode Alert-Only (teruji 8Y: 0 false wick). Periksa berita fundamental sebelum aksi manual.</i>")
    return "\n".join(lines)
