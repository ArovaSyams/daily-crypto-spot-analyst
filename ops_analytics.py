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
import urllib.parse
import urllib.request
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
    stress_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare live paper trading execution against 1500D backtest + 8Y Monte Carlo Edge Health bands."""
    cfg = config or {}
    bt = backtest_summary or {}
    stress = stress_summary or {}
    mc_data = stress.get("monte_carlo_1000x") or {}
    init_bal = float(paper_wallet.get("initial_balance_usd", 10000.0))
    curve = paper_wallet.get("equity_curve") or []
    trades = paper_wallet.get("trade_history") or paper_wallet.get("trades") or []

    # Live equity & Equity-Curve EMA_30 check
    eq_vals = [float(pt.get("equity_usd", init_bal)) for pt in curve] if curve else [init_bal]
    live_eq = eq_vals[-1]
    ema_span = max(1, int(cfg.get("equity_curve_ema_days", 20)))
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

    # Closed trades win rate, rolling 30-trade PF & realized slippage
    closed_pnls: list[float] = []
    for t in trades:
        act = str(t.get("action") or "").upper()
        pnl_v = t.get("pnl_usd") if t.get("pnl_usd") is not None else t.get("realized_pnl_usd")
        if pnl_v is not None and act.startswith(("SELL", "SL", "TP", "TRAIL", "EXIT", "ROTATION")):
            closed_pnls.append(float(pnl_v))
    n_closed = len(closed_pnls)
    live_wr = round(sum(1 for x in closed_pnls if x > 0.0) / float(n_closed) * 100.0, 1) if n_closed > 0 else None

    recent_pnls = closed_pnls[-30:]
    n_recent = len(recent_pnls)
    recent_wr = round(sum(1 for x in recent_pnls if x > 0.0) / float(n_recent) * 100.0, 1) if n_recent > 0 else None
    recent_wins = sum(x for x in recent_pnls if x > 0.0)
    recent_losses = abs(sum(x for x in recent_pnls if x < 0.0))
    if n_recent == 0:
        recent_pf = None
    elif recent_losses > 0.0:
        recent_pf = round(recent_wins / recent_losses, 2)
    else:
        recent_pf = 9.99 if recent_wins > 0.0 else 0.0
    recent_net_pnl = round(sum(recent_pnls), 2)

    slip_vals = [float(t["slippage_bps"]) for t in trades if t.get("slippage_bps") is not None]
    live_avg_slip_bps = round(statistics.mean(slip_vals), 2) if slip_vals else None
    bt_wr = bt.get("win_rate_pct")
    bt_mdd = bt.get("max_drawdown_pct")
    bt_entry_slip = float(cfg.get("backtest_entry_slippage_bps", 10.0))
    mc_p5_dd = mc_data.get("max_dd_p5_worst_pct")
    tail_dd_limit = float(mc_p5_dd) if mc_p5_dd is not None else (round(float(bt_mdd) * 1.25, 2) if bt_mdd is not None else None)

    notes: list[str] = []
    alerts = 0
    if n_closed < 10:
        status = "EARLY_SAMPLE"
        notes.append(f"Sampel live masih awal ({n_closed}/10 trade selesai; butuh >=10 trade untuk uji drift statistik).")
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

    # Live Edge Health (GREEN / AMBER / RED / EARLY_SAMPLE)
    edge_reasons: list[str] = []
    if n_closed < 10:
        if (live_avg_slip_bps is not None and live_avg_slip_bps > bt_entry_slip * 3.0) or (
            tail_dd_limit is not None and live_mdd <= tail_dd_limit
        ):
            edge_status = "AMBER"
            edge_label = "🟡 EARLY WATCH"
            edge_reasons.append("Slippage atau drawdown awal mendekati batas toleransi — pantau eksekusi.")
        else:
            edge_status = "EARLY_SAMPLE"
            edge_label = f"🔵 EARLY SAMPLE ({n_closed}/10)"
            edge_reasons.append(f"Mengumpulkan minimal 10 trade tertutup ({n_closed}/10) untuk kalibrasi statistik Live Edge.")
    else:
        red_conds: list[str] = []
        amber_conds: list[str] = []
        if n_recent >= 20 and recent_pf is not None and recent_pf < 0.85:
            red_conds.append(f"Rolling {n_recent}T PF turun di bawah 0.85 ({recent_pf:.2f})")
        elif recent_pf is not None and recent_pf < 1.20:
            amber_conds.append(f"Rolling {n_recent}T PF melemah ({recent_pf:.2f} < 1.20)")
        if live_avg_slip_bps is not None and live_avg_slip_bps > bt_entry_slip * 3.0:
            red_conds.append(f"Slippage rata-rata tinggi ({live_avg_slip_bps:.1f} bps > 3x asumsi)")
        elif live_avg_slip_bps is not None and live_avg_slip_bps > bt_entry_slip * 2.0:
            amber_conds.append(f"Slippage mulai melebar ({live_avg_slip_bps:.1f} bps)")
        if tail_dd_limit is not None and live_mdd <= tail_dd_limit:
            red_conds.append(f"MaxDD ({live_mdd:.2f}%) tembus ekor P5 Monte Carlo ({tail_dd_limit:.2f}%)")
        elif bt_mdd is not None and live_mdd <= float(bt_mdd):
            amber_conds.append(f"MaxDD ({live_mdd:.2f}%) melewati MaxDD backtest ({float(bt_mdd):.2f}%)")
        if alerts >= 2:
            red_conds.append(f"{alerts} indikator drift terpicu sekaligus")
        elif alerts == 1 or not eq_above_ema:
            amber_conds.append(f"Ekuitas di bawah EMA{ema_span} (throttle 0.65x aktif)" if not eq_above_ema else "1 peringatan drift aktif")

        if red_conds:
            edge_status = "RED"
            edge_label = "🔴 RED · ALPHA DECAY"
            edge_reasons = red_conds + amber_conds
        elif amber_conds:
            edge_status = "AMBER"
            edge_label = "🟡 AMBER · WATCH"
            edge_reasons = amber_conds
        else:
            edge_status = "GREEN"
            edge_label = "🟢 GREEN · HEALTHY EDGE"
            edge_reasons = [f"Rolling {n_recent}T PF {recent_pf:.2f} & MaxDD {live_mdd:.2f}% berada di dalam pita sehat 8Y."]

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
        "edge_health": {
            "status": edge_status,
            "label": edge_label,
            "recent_window_trades": n_recent,
            "recent_win_rate_pct": recent_wr,
            "recent_profit_factor": recent_pf,
            "recent_net_pnl_usd": recent_net_pnl,
            "mc_p5_tail_dd_pct": tail_dd_limit,
            "sample_progress_pct": min(100, int(round((n_closed / 10.0) * 100.0))),
            "reasons": edge_reasons,
        },
    }


TOKOCRYPTO_MIN_ORDER_USDT = 5.0
TOKOCRYPTO_MIN_ORDER_IDR = 20000.0
TOKOCRYPTO_USDT_FLOOR_SAFE = 5.20
TOKOCRYPTO_IDR_FLOOR_SAFE = 21000.0
SMART6_MAX_USDT_FLOOR_PCT = 26.0
SMART6_MAX_IDR_FLOOR_PCT = 30.0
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
    has_idr_pair: bool = False,
    usd_to_idr: float = 16000.0,
    min_order_idr: float = TOKOCRYPTO_MIN_ORDER_IDR,
) -> dict[str, Any]:
    """Compute Smart 6-Slot Hybrid allocation (Opsi 1: Vol-Target 6%-26%, _IDR min Rp 20rb + _USDT min $5 <= 26%)."""
    cap = max(0.0, float(capital_usd))
    fx = max(1.0, float(usd_to_idr))
    cap_idr = cap * fx
    sym = str(symbol or "").upper().strip()
    unsupp_set = {str(x).upper() for x in unsupported_symbols} if unsupported_symbols is not None else TOKOCRYPTO_UNSUPPORTED_USDT
    unsupported = (sym in unsupp_set) and (not has_idr_pair)

    stage = 1 if cap < 100.0 else (2 if cap <= 500.0 else 3)
    if stage == 1:
        stage_label = "Smart 6-Slot Mikro (< $100 · Prioritas _IDR Rp 20rb)"
    elif stage == 2:
        stage_label = "Smart 6-Slot Hybrid ($100–$500 · _IDR + _USDT ≤ 26%)"
    else:
        stage_label = "Full 6-Slot v12.13.1 (> $500 · Vol-Target 6%–26%)"

    raw_eff = max(0.0, float(base_alloc_pct))
    raw_buy_usd = cap * (raw_eff / 100.0) * float(t1_frac)
    raw_buy_idr = raw_buy_usd * fx
    eff_alloc = raw_eff
    buy_usd = raw_buy_usd
    skip_rank = False

    if unsupported:
        eff_alloc = 0.0
        buy_usd = 0.0
        skip_rank = True
        tko_status = "UNSUPPORTED_USDT"
        tko_note = f"Tidak listing di Tokocrypto _USDT ({sym})"
    elif has_idr_pair:
        if raw_buy_idr >= min_order_idr:
            tko_status = "READY_IDR"
            tko_note = f"Siap Order _IDR (>= Rp {int(min_order_idr):,} · Vol-Target)"
        elif adaptive_enabled and cap_idr >= min_order_idr:
            floor_idr = min(cap_idr, max(min_order_idr, TOKOCRYPTO_IDR_FLOOR_SAFE))
            floor_pct = (floor_idr / cap_idr) * 100.0 if cap_idr > 0.0 else 100.0
            if floor_pct <= SMART6_MAX_IDR_FLOOR_PCT + 1e-6:
                buy_usd = floor_idr / fx
                eff_alloc = floor_pct
                tko_status = "READY_IDR"
                tko_note = f"Siap Order _IDR (Smart Floor Rp {int(round(floor_idr)):,} ≤ 30%)"
            else:
                tko_status = "BELOW_MIN_IDR"
                tko_note = f"< Min Rp {int(min_order_idr):,} _IDR (tunggu saldo ≥ Rp 70rb agar risiko ≤ 30%)"
        else:
            tko_status = "BELOW_MIN_IDR"
            tko_note = f"< Min Rp {int(min_order_idr):,} _IDR Tokocrypto — tunggu top up"
    else:
        if raw_buy_usd >= min_order_usdt:
            tko_status = "READY"
            tko_note = f"Siap Order _USDT (>= ${min_order_usdt:.2f} · Vol-Target)"
        elif adaptive_enabled and cap >= min_order_usdt:
            floor_usd = min(cap, max(min_order_usdt, TOKOCRYPTO_USDT_FLOOR_SAFE))
            floor_pct = (floor_usd / cap) * 100.0 if cap > 0.0 else 100.0
            if floor_pct <= SMART6_MAX_USDT_FLOOR_PCT + 1e-6:
                buy_usd = floor_usd
                eff_alloc = floor_pct
                tko_status = "READY"
                tko_note = f"Siap Order _USDT (Smart Floor ${floor_usd:.2f} ≤ 26%)"
            else:
                tko_status = "BELOW_MIN_5"
                tko_note = f"< Min ${min_order_usdt:.2f} _USDT / > 26% cap — pilih pair _IDR atau tunggu top up"
        else:
            tko_status = "BELOW_MIN_5"
            tko_note = f"Di bawah min. ${min_order_usdt:.2f} USDT Tokocrypto — tunggu top up"

    buy_usd = round(max(0.0, buy_usd), 2)
    eff_alloc = round(max(0.0, eff_alloc), 1)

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
    supported_idr_symbols: set[str] | None = None,
    cap_sniper: dict[str, Any] | None = None,
    available_cash_usd: float | None = None,
    held_symbols: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Generate ready-to-execute manual spot order tickets with Tokocrypto non-listing auto-substitution."""
    cfg = config or {}
    cap = max(0.0, float(capital_usd))
    fx = max(1.0, float(usd_to_idr))
    unsupp_set = {str(x).upper() for x in unsupported_symbols} if unsupported_symbols is not None else set(TOKOCRYPTO_UNSUPPORTED_USDT)
    idr_set = {str(x).upper() for x in supported_idr_symbols} if supported_idr_symbols is not None else set()
    held_set = {str(x).upper() for x in held_symbols} if held_symbols is not None else set()
    avail_cash = max(0.0, float(available_cash_usd)) if available_cash_usd is not None else None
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
        max_sl_pct = float(cfg.get("trend_max_initial_sl_pct", 20.0))
        if px > 0.0 and sl and max_sl_pct > 0.0:
            sl_cap = round(px * (1.0 - max_sl_pct / 100.0), 6)
            if float(sl) < sl_cap:
                sl = sl_cap
        max_vt = float(cfg.get("vol_target_max_alloc_pct", 26.0))
        min_vt = float(cfg.get("vol_target_min_alloc_pct", 6.0))
        alloc = float(c.get("vol_target_alloc_pct") or cfg.get("trend_sleeve_alloc_pct", 12.0))
        if px > 0 and sl and float(sl) < px:
            dist = max(3.0, ((px - float(sl)) / px) * 100.0)
            target_r = float(cfg.get("vol_target_risk_pct", 2.5))
            alloc = min(max_vt, max(min_vt, (target_r / dist) * 100.0))
        if c.get("gk_stress_haircut_applied"):
            alloc *= float(cfg.get("gk_isr_alloc_multiplier", 0.80))
        if c.get("circuit_breaker_applied"):
            cb_mult = (
                float(cfg.get("equity_curve_below_ema_mult", 0.65))
                if int(cfg.get("equity_curve_ema_days", 20)) > 0
                else float(cfg.get("drawdown_alloc_multiplier", 0.50))
            )
            alloc *= cb_mult
        alloc = round(min(max_vt, max(2.0, alloc)), 1)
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

    # #6A Macro Capitulation Sniper ticket when triggered (BTC Spot cicilan 1/3 dari 20% kas)
    if isinstance(cap_sniper, dict) and cap_sniper.get("triggered"):
        cs_px = float(cap_sniper.get("btc_price") or 0.0)
        cs_targets = [str(s).upper().strip() for s in (cap_sniper.get("targets") or ["BTC"]) if str(s).strip()]
        cs_alloc_tot = float(cap_sniper.get("alloc_pct") or 20.0)
        cs_tranches = max(1, int(cap_sniper.get("tranches") or 3))
        cs_per_sym_pct = round(cs_alloc_tot / float(cs_tranches) / float(max(1, len(cs_targets))), 1)
        for cs_sym in cs_targets:
            if cs_sym in seen or cs_px <= 0.0:
                continue
            seen.add(cs_sym)
            supported_specs.append(
                ({"symbol": cs_sym, "price": cs_px}, "CAP_SNIPER", cs_per_sym_pct, None, None, None, 1.0, None)
            )

    tickets: list[dict[str, Any]] = []
    rem_cash = avail_cash
    for idx, (cand, sleeve, alloc_pct, sl_px, tp1_px, tp2_px, t1_frac, sub_meta) in enumerate(
        supported_specs + unsupported_specs
    ):
        sym = str(cand.get("symbol") or "").upper().strip()
        px = float(cand.get("price") or 0.0)
        is_unsupp = sym in unsupp_set
        has_idr = sym in idr_set
        adp = compute_adaptive_small_cap_allocation(
            capital_usd=cap,
            base_alloc_pct=alloc_pct,
            t1_frac=t1_frac,
            rank_idx=idx,
            symbol=sym,
            adaptive_enabled=adaptive_small_cap,
            unsupported_symbols=unsupp_set,
            has_idr_pair=has_idr,
            usd_to_idr=fx,
        )
        eff_alloc = float(adp["effective_alloc_pct"])
        buy_now_usd = float(adp["buy_now_usd"])
        tko_status = str(adp["tokocrypto_status"])
        tko_note = str(adp["tokocrypto_note"])

        # Already-held guard (skip duplicate buys for Trend/Dip; Cap Sniper allows cicilan tranches)
        if (not is_unsupp) and sleeve != "CAP_SNIPER" and sym in held_set:
            buy_now_usd = 0.0
            eff_alloc = 0.0
            tko_status = "ALREADY_HELD"
            tko_note = f"Sudah di-hold di Tokocrypto ({sym}) — hindari dobel posisi"
        # Free-cash guard: never recommend spending more than remaining Tokocrypto free cash across tickets
        elif rem_cash is not None and buy_now_usd > rem_cash:
            capped_usd = round(max(0.0, rem_cash), 2)
            if has_idr and (capped_usd * fx) < TOKOCRYPTO_MIN_ORDER_IDR:
                buy_now_usd = 0.0
                eff_alloc = 0.0
                tko_status = "BELOW_MIN_IDR"
                tko_note = f"Sisa kas bebas Rp {int(round(capped_usd * fx)):,} < min Rp {int(TOKOCRYPTO_MIN_ORDER_IDR):,} _IDR"
            elif (not has_idr) and capped_usd < TOKOCRYPTO_MIN_ORDER_USDT:
                buy_now_usd = 0.0
                eff_alloc = 0.0
                tko_status = "BELOW_MIN_5"
                tko_note = f"Sisa kas bebas ${capped_usd:.2f} < min ${TOKOCRYPTO_MIN_ORDER_USDT:.2f} _USDT"
            else:
                buy_now_usd = capped_usd
                eff_alloc = round((buy_now_usd / cap) * 100.0, 1) if cap > 0.0 else 0.0
                tko_note = f"{tko_note} · Dibatasi kas bebas"

        if rem_cash is not None and buy_now_usd > 0.0 and tko_status in {"READY", "READY_IDR"}:
            rem_cash = max(0.0, round(rem_cash - buy_now_usd, 2))

        budget_usd = round(buy_now_usd / max(0.01, float(t1_frac)), 2) if buy_now_usd > 0 else 0.0
        qty = round(buy_now_usd / px, 6) if (px > 0 and buy_now_usd > 0) else 0.0
        risk_pct = round(((px - float(sl_px)) / px) * 100.0, 2) if (sl_px and float(sl_px) > 0 and float(sl_px) < px) else None

        substituted_from = None if is_unsupp else sub_meta
        replaced_by = sub_meta if is_unsupp else None
        rec_pair = f"{sym}/IDR" if has_idr else f"{sym}/USDT"
        entry_idr = int(round(px * fx))
        sl_f = round(float(sl_px), 6) if sl_px else None
        sl_idr = int(round(sl_f * fx)) if sl_f else None
        em_sl = round(sl_f * 0.95, 6) if sl_f else None
        em_sl_idr = int(round(em_sl * fx)) if em_sl else None
        em_risk_pct = round(((px - em_sl) / px) * 100.0, 2) if (em_sl and em_sl < px) else None
        if substituted_from:
            tko_note = f"Pengganti {substituted_from} (non-Tokocrypto) · {tko_note}"
        elif replaced_by:
            tko_note = f"Tidak listing di Tokocrypto _USDT ({sym}) — diganti {replaced_by}/USDT"
        if sleeve == "CAP_SNIPER":
            tranche_note = "Cap Sniper Cicilan (Macro Trail -22% · No Fixed TP)"
        elif t1_frac >= 0.99:
            tranche_note = "100% Entry (Chandelier Trail)"
        else:
            tranche_note = "40% T1 Sekarang (DCA T2 35% / T3 25%)"

        tickets.append(
            {
                "symbol": sym,
                "pair": f"{sym}/USDT",
                "idr_pair": f"{sym}/IDR" if has_idr else None,
                "has_idr_pair": has_idr,
                "recommended_pair": rec_pair,
                "sleeve": sleeve,
                "base_alloc_pct": round(alloc_pct, 1),
                "alloc_pct": eff_alloc,
                "total_budget_usd": budget_usd,
                "buy_now_usd": buy_now_usd,
                "buy_now_idr": int(round(buy_now_usd * fx)),
                "entry_limit_price": round(px, 6),
                "entry_limit_price_idr": entry_idr,
                "quantity": qty,
                "stop_loss_1d_close": sl_f,
                "stop_loss_1d_close_idr": sl_idr,
                "stop_distance_pct": risk_pct,
                "emergency_sl_price": em_sl,
                "emergency_sl_price_idr": em_sl_idr,
                "emergency_sl_distance_pct": em_risk_pct,
                "tp1_price": round(float(tp1_px), 6) if tp1_px else None,
                "tp2_price": round(float(tp2_px), 6) if tp2_px else None,
                "tranche_note": tranche_note,
                "adaptive_stage": adp["stage"],
                "adaptive_stage_label": adp["stage_label"],
                "tokocrypto_status": tko_status,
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
        "> *100% Manual di Tokocrypto Spot (Read-Only API). Pilih `_IDR` jika tersedia untuk hemat konversi, atau `_USDT` (min `$5`).*",
        "",
        "| Pair | Beli Sekarang (USD / IDR) | Qty | Limit Entry (`$` / `Rp`) | SL 1D-Close / Darurat App (-5%) | Status |",
        "| :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for t in tickets:
        pair_lbl = str(t.get("recommended_pair") or t["pair"])
        if t.get("has_idr_pair"):
            pair_lbl += " (IDR✅/USDT)"
        ent_idr = int(t.get("entry_limit_price_idr") or round(float(t["entry_limit_price"]) * usd_to_idr))
        if t.get("stop_loss_1d_close"):
            sl_idr = int(t.get("stop_loss_1d_close_idr") or round(float(t["stop_loss_1d_close"]) * usd_to_idr))
            em_sl = t.get("emergency_sl_price")
            em_idr = int(t.get("emergency_sl_price_idr") or round(float(em_sl) * usd_to_idr)) if em_sl else None
            sl_txt = f"`${t['stop_loss_1d_close']}` / `Rp {sl_idr:,}` (-{t['stop_distance_pct']}%)"
            if em_sl and em_idr:
                sl_txt += f"<br>App: `${em_sl}` / `Rp {em_idr:,}`"
        else:
            sl_txt = "—"
        tko_txt = str(t.get("tokocrypto_note") or "Siap Order")
        lines.append(
            f"| **{pair_lbl}** (`{t.get('alloc_pct')}%`) | **${t['buy_now_usd']:,.2f}** (`Rp {t['buy_now_idr']:,}`) | `{t['quantity']}` | `${t['entry_limit_price']}` / `Rp {ent_idr:,}` | {sl_txt} | {tko_txt} |"
        )
    return "\n".join(lines) + "\n"


def format_weekly_telegram_summary(
    today: date,
    drift: dict[str, Any],
    backup_info: dict[str, Any],
    stress_summary: dict[str, Any] | None = None,
    active_count: int = 0,
    version: str = "12.10.0",
    universe_health: dict[str, Any] | None = None,
) -> str:
    """Format rich HTML weekly executive summary for Telegram."""
    eq_icon = "🟢" if drift.get("equity_above_ema") else "🟡"
    regime_txt = "HOT-HAND (100% / DynComp 75%)" if drift.get("equity_above_ema") else "DEFENSIVE (0.65× / DynComp 35%)"
    eh = drift.get("edge_health") or {}
    eh_label = str(eh.get("label") or drift.get("status") or "UNKNOWN")
    uh_line = ""
    if universe_health and int(universe_health.get("total_audited") or 0) > 0:
        fr_cnt = int(universe_health.get("freeze_count") or 0)
        tot_u = int(universe_health.get("total_audited") or 0)
        hl_cnt = int(universe_health.get("healthy_count") or 0)
        fr_syms = ", ".join(universe_health.get("frozen_symbols") or [])
        uh_tag = f"🔴 {fr_cnt} FREEZE_ENTRY ({html.escape(fr_syms)})" if fr_cnt > 0 else f"🟢 {hl_cnt}/{tot_u} HEALTHY"
        uh_line = f"\n🛡️ <b>Universe Health:</b> {uh_tag}"
    stress_line = ""
    if stress_summary and stress_summary.get("survival_verdict"):
        mc = stress_summary.get("monte_carlo_1000x") or {}
        col = stress_summary.get("luna_ftt_collapse_8y") or {}
        stress_line = (
            f"\n🧪 <b>Stress Audit:</b> <code>{html.escape(str(stress_summary['survival_verdict']))}</code>\n"
            f"   • LUNA/FTT Shock 8Y: <b>${float(col.get('final_equity_usd') or 0):,.0f}</b> (DD {col.get('max_drawdown_pct')}%)\n"
            f"   • MC 1000× Profit Prob: <b>{mc.get('prob_profit_pct')}%</b>"
        )
    note_txt = html.escape("; ".join(eh.get("reasons") or drift.get("notes") or []))
    return (
        f"📅 <b>WEEKLY EXECUTIVE REPORT — Quant Science v{html.escape(version)}</b>\n"
        f"<i>Periode s/d {today.isoformat()}</i>\n\n"
        f"<blockquote>"
        f"💰 <b>Ekuitas Live:</b> <b>${drift['live_equity_usd']:,.2f}</b> (<code>{drift['live_roi_pct']:+.2f}%</code>)\n"
        f"{eq_icon} <b>EqCurve EMA20:</b> <code>${drift['live_ema30_usd']:,.2f}</code> → <b>{regime_txt}</b>\n"
        f"📉 <b>MaxDD Live:</b> <code>{drift['live_max_dd_pct']:.2f}%</code> | Posisi Aktif: <b>{active_count}</b>\n"
        f"📊 <b>Edge Health:</b> {html.escape(eh_label)} ({drift['live_closed_trades']} trade)\n"
        f"   <i>{note_txt}</i>"
        f"{uh_line}"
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


def fetch_binance_spot_status(
    binance_symbols: list[str] | set[str],
    timeout: int = 6,
) -> dict[str, str]:
    """Fetch official Binance Spot exchangeInfo trading status (TRADING vs BREAK/HALT) for UNIVERSE."""
    pairs = sorted({str(s).upper().strip() for s in binance_symbols if str(s).strip()})
    if not pairs:
        return {}
    try:
        q_val = urllib.parse.quote(json.dumps(pairs, separators=(",", ":")))
        url = f"https://api.binance.com/api/v3/exchangeInfo?symbols={q_val}"
        req = urllib.request.Request(url, headers={"User-Agent": "DailyCryptoSpotAnalyst/12.10"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        out: dict[str, str] = {}
        for item in payload.get("symbols") or []:
            if not isinstance(item, dict):
                continue
            bs = str(item.get("symbol") or "").upper()
            st = str(item.get("status") or "UNKNOWN").upper()
            if bs:
                out[bs] = st
        return out
    except Exception:
        return {}


def audit_universe_health(
    assets: list[dict[str, Any]],
    spot_statuses: dict[str, str] | None = None,
    config: dict[str, Any] | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Audit existing UNIVERSE coins for delisting/halt, volume collapse, or Top-150 drift.

    Coins failing critical checks are marked `FREEZE_ENTRY` (`universe_freeze_entry=True`) so new buys
    are blocked automatically while any existing open position remains managed normally until SL/Chandelier exit.
    """
    cfg = config or {}
    min_vol_freeze = float(cfg.get("universe_min_vol24h_freeze_usd", 1_000_000.0))
    min_vol_watch = float(cfg.get("universe_min_vol24h_watch_usd", 3_000_000.0))
    max_rank_watch = int(cfg.get("universe_max_rank_watch", 100))
    max_rank_freeze = int(cfg.get("universe_max_rank_freeze", 150))
    statuses = {str(k).upper(): str(v).upper() for k, v in (spot_statuses or {}).items()}
    has_exchange_map = len(statuses) >= 5

    audited_rows: list[dict[str, Any]] = []
    frozen_syms: list[str] = []
    watch_syms: list[str] = []
    healthy_syms: list[str] = []

    for a in assets or []:
        if a.get("benchmark"):
            continue
        sym = str(a.get("symbol") or "").upper().strip()
        bsym = str(a.get("binance_symbol") or f"{sym}USDT").upper().strip()
        if not sym:
            continue

        freeze_reasons: list[str] = []
        watch_reasons: list[str] = []

        ex_status = statuses.get(bsym) if has_exchange_map else None
        if has_exchange_map:
            if ex_status is None:
                freeze_reasons.append(f"Pair {bsym} tidak ditemukan / delisted dari Binance Spot")
            elif ex_status != "TRADING":
                freeze_reasons.append(f"Status Binance Spot = {ex_status} (bukan TRADING)")

        if a.get("data_degraded"):
            freeze_reasons.append("Data historis 1D terdegradasi (<200 candle)")
        if a.get("data_stale"):
            freeze_reasons.append("Data harga cache usang (>24 jam)")

        vol24 = a.get("volume_24h")
        if vol24 is not None:
            v_f = float(vol24)
            if v_f < min_vol_freeze:
                freeze_reasons.append(f"Volume 24H kritis (${v_f / 1e6:.2f}M < ${min_vol_freeze / 1e6:.1f}M)")
            elif v_f < min_vol_watch:
                watch_reasons.append(f"Volume 24H menipis (${v_f / 1e6:.2f}M < ${min_vol_watch / 1e6:.1f}M)")

        rank = a.get("market_cap_rank")
        if rank is not None:
            rk = int(rank)
            if rk > max_rank_freeze:
                freeze_reasons.append(f"Market-cap jatuh keluar Top-{max_rank_freeze} (#{rk})")
            elif rk > max_rank_watch:
                watch_reasons.append(f"Drift di luar Top-{max_rank_watch} (#{rk})")

        if a.get("ar_spread_illiquid_alert"):
            watch_reasons.append(f"Spread 21D CHL lebar ({a.get('ar_spread_21d_bps')} bps)")

        if freeze_reasons:
            uh_status = "FREEZE_ENTRY"
            frozen_syms.append(sym)
            a["universe_freeze_entry"] = True
            a["universe_freeze_reason"] = "; ".join(freeze_reasons)
        elif watch_reasons:
            uh_status = "WATCH"
            watch_syms.append(sym)
            a["universe_freeze_entry"] = False
            a["universe_freeze_reason"] = ""
        else:
            uh_status = "HEALTHY"
            healthy_syms.append(sym)
            a["universe_freeze_entry"] = False
            a["universe_freeze_reason"] = ""

        a["universe_health_status"] = uh_status
        audited_rows.append(
            {
                "symbol": sym,
                "binance_symbol": bsym,
                "status": uh_status,
                "exchange_status": ex_status or "UNKNOWN",
                "market_cap_rank": rank,
                "volume_24h_usd": round(float(vol24), 2) if vol24 is not None else None,
                "reasons": freeze_reasons or watch_reasons,
            }
        )

    audited_rows.sort(key=lambda r: ({"FREEZE_ENTRY": 0, "WATCH": 1, "HEALTHY": 2}.get(r["status"], 3), r["symbol"]))
    return {
        "checked_at": (today or date.today()).isoformat(),
        "total_audited": len(audited_rows),
        "healthy_count": len(healthy_syms),
        "watch_count": len(watch_syms),
        "freeze_count": len(frozen_syms),
        "healthy_symbols": healthy_syms,
        "watch_symbols": watch_syms,
        "frozen_symbols": frozen_syms,
        "assets": audited_rows,
    }


def compute_dca_war_chest_status(
    real_wallet: dict[str, Any] | None,
    latest_scan: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    today: date | None = None,
    default_target_idr: float = 1_000_000.0,
) -> dict[str, Any]:
    """Compute monthly DCA discipline progress and Smart War-Chest deployment state.

    Pure operational analytics helper (zero effect on strategy rules):
      - Tracks current-month (YYYY-MM) deposits detected in real_money_wallet cashflows.
      - Computes consecutive monthly DCA discipline streak & total active deposit months.
      - Classifies live War-Chest directive based on BTC > EMA50 & Cap Sniper trigger:
          * DEPLOY_CAP_SNIPER: Bear capitulation <= -55% ATH triggered (deploy 20% BTC sniper).
          * DEPLOY_BULL: BTC > EMA50 (full Smart 6-Slot Trend-Breakout deployment).
          * PARK_WAR_CHEST: Bear / Risk-Off (park monthly DCA as IDR/USDT War-Chest).
    """
    rw = real_wallet or {}
    scan = latest_scan or {}
    cfg = config or {}
    ref_day = today or date.today()
    cur_ym = ref_day.strftime("%Y-%m")

    fx = float(rw.get("usd_to_idr") or cfg.get("usd_to_idr") or 16500.0)
    if fx <= 0:
        fx = 16500.0

    target_idr = float(cfg.get("dca_monthly_target_idr") or default_target_idr)
    if target_idr <= 0:
        target_idr = default_target_idr

    # Free War-Chest cash currently sitting ready in Tokocrypto (USDT + IDR)
    usdt_free = max(0.0, float(rw.get("usdt_free") or 0.0))
    idr_free = max(0.0, float(rw.get("idr_free") or 0.0))
    war_chest_idr = round(idr_free + usdt_free * fx)
    war_chest_usd = round(war_chest_idr / fx, 2) if fx > 0 else 0.0

    # Aggregate monthly DEPOSIT cashflows (plus initial capital month fallback if cashflows empty)
    monthly_dep_idr: dict[str, float] = {}
    for cf in rw.get("cashflows") or []:
        c_type = str(cf.get("type") or cf.get("kind") or "").upper()
        if c_type not in ("DEPOSIT", "TOPUP", "AUTO_DEPOSIT", "INFLOW"):
            continue
        dt_str = str(cf.get("date") or "")[:7]
        if len(dt_str) != 7 or dt_str[4] != "-":
            continue
        amt_idr = cf.get("amount_idr")
        if amt_idr is None:
            amt_usd = float(cf.get("amount_usd") or cf.get("delta_usd") or 0.0)
            amt_idr = amt_usd * fx
        val = max(0.0, float(amt_idr or 0.0))
        if val > 0:
            monthly_dep_idr[dt_str] = monthly_dep_idr.get(dt_str, 0.0) + val

    # If no explicit cashflow rows yet, attribute initial_capital_idr to first equity_curve month
    if not monthly_dep_idr:
        init_idr = float(rw.get("initial_capital_idr") or 0.0)
        eq_curve = rw.get("equity_curve") or []
        first_ym = str(eq_curve[0].get("date") or "")[:7] if eq_curve else ""
        if init_idr > 0 and len(first_ym) == 7:
            monthly_dep_idr[first_ym] = init_idr

    deposited_this_month_idr = round(monthly_dep_idr.get(cur_ym, 0.0))
    progress_pct = round(min(100.0, (deposited_this_month_idr / target_idr) * 100.0), 1) if target_idr > 0 else 0.0
    remaining_this_month_idr = max(0, int(round(target_idr - deposited_this_month_idr)))

    # Consecutive monthly deposit streak ending at current month (or previous month if current not deposited yet)
    def _prev_ym(ym: str) -> str:
        y, m = int(ym[:4]), int(ym[5:7])
        return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"

    streak_months = 0
    probe_ym = cur_ym if monthly_dep_idr.get(cur_ym, 0.0) > 0 else _prev_ym(cur_ym)
    while monthly_dep_idr.get(probe_ym, 0.0) > 0:
        streak_months += 1
        probe_ym = _prev_ym(probe_ym)

    # Regime-aware War-Chest directive
    macro = scan.get("macro_status") or {}
    btc_above_ema50 = macro.get("btc_above_ema50")
    macro_regime = str(macro.get("regime") or "UNKNOWN").upper()
    cap_sniper = scan.get("macro_capitulation_sniper") or {}
    cap_triggered = bool(cap_sniper.get("triggered"))
    stand_aside = bool((scan.get("stand_aside") or {}).get("active"))

    if cap_triggered:
        wc_mode = "DEPLOY_CAP_SNIPER"
        wc_badge = "🎯 DEPLOY CAP SNIPER (20% BTC)"
        wc_advice = (
            "Sinyal Capitulation Sniper aktif (BTC ≤ -55% ATH): deploy 20% kas War-Chest ke BTC Spot "
            "(tanpa overlap dengan posisi Trend), sisa 80% tetap diparkir."
        )
    elif btc_above_ema50 is True:
        wc_mode = "DEPLOY_BULL"
        wc_badge = "🚀 MODE DEPLOY PENUH (BULL)"
        wc_advice = (
            "BTC di atas EMA50 (Bull Regime): setoran bulanan + kas War-Chest siap dialokasikan otomatis "
            "ke sinyal Trend-Breakout valid (Smart 6-Slot Hybrid)."
        )
    else:
        wc_mode = "PARK_WAR_CHEST"
        wc_badge = "🏦 MODE PARKIR WAR-CHEST (BEAR)"
        wc_advice = (
            "BTC di bawah EMA50 (Bear / Risk-Off): parkirkan setoran DCA bulanan dalam kas IDR/USDT. "
            "Jangan kejar koin jatuh — tunggu Bull Breakout atau sinyal Cap Sniper (-55% ATH)."
        )

    return {
        "month": cur_ym,
        "target_idr": int(round(target_idr)),
        "deposited_this_month_idr": int(deposited_this_month_idr),
        "remaining_this_month_idr": int(remaining_this_month_idr),
        "progress_pct": progress_pct,
        "month_completed": bool(deposited_this_month_idr >= target_idr),
        "war_chest_idr": int(war_chest_idr),
        "war_chest_usd": war_chest_usd,
        "usdt_free": round(usdt_free, 2),
        "idr_free": int(round(idr_free)),
        "streak_months": streak_months,
        "active_months_total": len(monthly_dep_idr),
        "monthly_history": sorted(
            [{"month": k, "deposited_idr": int(round(v))} for k, v in monthly_dep_idr.items()],
            key=lambda x: x["month"],
            reverse=True,
        )[:6],
        "mode": wc_mode,
        "badge": wc_badge,
        "advice": wc_advice,
        "btc_above_ema50": btc_above_ema50,
        "macro_regime": macro_regime,
        "stand_aside": stand_aside,
        "cap_sniper_triggered": cap_triggered,
    }


def compute_portfolio_analytics_tearsheet(
    paper_wallet: dict[str, Any] | None,
    watchlist: dict[str, Any] | None = None,
    live_prices: dict[str, float] | None = None,
    stress_summary: dict[str, Any] | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Build Institutional Tearsheet data: Monthly Return Calendar Heatmap (Live & 8Y),
    Per-Coin & Per-Sleeve PnL Attribution, and Live vs 8Y Monte Carlo Corridor check.
    """
    pw = paper_wallet or {}
    wl = watchlist or {}
    prices = live_prices or {}
    stress = stress_summary or {}
    ref_day = today or date.today()

    init_bal = float(pw.get("initial_balance_usd", 10000.0))
    curve = pw.get("equity_curve") or []
    trades = pw.get("trade_history") or pw.get("trades") or []

    # 1. Live Monthly Returns from equity_curve (month-end vs prior month-end / initial balance)
    by_month_pts: dict[str, list[tuple[str, float]]] = {}
    for pt in curve:
        dt = str(pt.get("date") or "")[:10]
        if len(dt) < 7:
            continue
        ym = dt[:7]
        eq = float(pt.get("equity_usd", init_bal))
        by_month_pts.setdefault(ym, []).append((dt, eq))

    monthly_live: list[dict[str, Any]] = []
    prev_end_eq: float | None = None
    for ym in sorted(by_month_pts.keys()):
        pts = sorted(by_month_pts[ym], key=lambda x: x[0])
        start_eq = prev_end_eq if (prev_end_eq is not None and prev_end_eq > 0) else pts[0][1]
        end_eq = pts[-1][1]
        ret_pct = round(((end_eq / start_eq) - 1.0) * 100.0, 2) if start_eq > 0 else 0.0
        monthly_live.append(
            {
                "ym": ym,
                "ret_pct": ret_pct,
                "start_eq": round(start_eq, 2),
                "end_eq": round(end_eq, 2),
                "days": len(pts),
            }
        )
        prev_end_eq = end_eq

    # 2. 8Y Reference Monthly Returns from stress_test_latest.json
    monthly_8y: list[dict[str, Any]] = []
    for row in stress.get("monthly_returns_8y") or []:
        ym = str(row.get("ym") or "")[:7]
        if len(ym) != 7:
            continue
        sys_r = float(row.get("sys_ret") or 0.0) * 100.0
        btc_r = float(row.get("btc_ret") or 0.0) * 100.0
        monthly_8y.append(
            {
                "ym": ym,
                "ret_pct": round(sys_r, 2),
                "btc_ret_pct": round(btc_r, 2),
                "regime": str(row.get("regime") or ""),
            }
        )

    # 3. Map position_id / symbol -> sleeve from watchlist for clean attribution
    pos_sleeve_by_id: dict[str, str] = {}
    pos_sleeve_by_sym: dict[str, str] = {}
    open_pos_by_sym: dict[str, list[dict[str, Any]]] = {}
    for p in wl.get("positions") or []:
        sym = str(p.get("symbol") or "").upper().strip()
        pid = str(p.get("id") or "")
        slv = str(p.get("strategy_sleeve") or "LEGACY").upper().strip() or "LEGACY"
        if pid:
            pos_sleeve_by_id[pid] = slv
        if sym:
            pos_sleeve_by_sym[sym] = slv
            if str(p.get("status") or "") not in ("CLOSED", "STOPPED_OUT", "TP2_HIT", "TIME_STOPPED"):
                open_pos_by_sym.setdefault(sym, []).append(p)

    coin_map: dict[str, dict[str, Any]] = {}
    sleeve_map: dict[str, dict[str, Any]] = {}

    def _ensure_coin(sym: str) -> dict[str, Any]:
        if sym not in coin_map:
            coin_map[sym] = {
                "symbol": sym,
                "sleeve": pos_sleeve_by_sym.get(sym, "TREND_BREAKOUT"),
                "closed_trades": 0,
                "wins": 0,
                "losses": 0,
                "realized_pnl_usd": 0.0,
                "floating_pnl_usd": 0.0,
                "fees_usd": 0.0,
                "open_qty": 0.0,
                "open_cost_usd": 0.0,
                "best_trade_usd": None,
                "worst_trade_usd": None,
                "is_open": False,
            }
        return coin_map[sym]

    def _ensure_sleeve(slv: str) -> dict[str, Any]:
        if slv not in sleeve_map:
            sleeve_map[slv] = {
                "sleeve": slv,
                "closed_trades": 0,
                "wins": 0,
                "losses": 0,
                "realized_pnl_usd": 0.0,
                "floating_pnl_usd": 0.0,
                "open_count": 0,
            }
        return sleeve_map[slv]

    def _infer_sleeve_from_trade(tr: dict[str, Any], sym: str) -> str:
        tid = str(tr.get("trade_id") or "")
        pos_id = tid.split(":")[0] if ":" in tid else ""
        if pos_id and pos_id in pos_sleeve_by_id:
            return pos_sleeve_by_id[pos_id]
        act = str(tr.get("action") or "").upper()
        note = str(tr.get("note") or "").upper()
        if "CAP_SNIPER" in act or "CAP_SNIPER" in note:
            return "CAP_SNIPER"
        if "TREND" in act or "CHANDELIER" in act or "TREND_BREAKOUT" in note:
            return "TREND_BREAKOUT"
        if "DIP" in act or "DCA" in act or "DIP_REVERSION" in note:
            return "DIP_REVERSION"
        return pos_sleeve_by_sym.get(sym, "LEGACY")

    for t in trades:
        sym = str(t.get("symbol") or "").upper().strip()
        if not sym:
            continue
        c_row = _ensure_coin(sym)
        slv = _infer_sleeve_from_trade(t, sym)
        s_row = _ensure_sleeve(slv)
        c_row["sleeve"] = slv
        c_row["fees_usd"] += float(t.get("fee_usd") or 0.0)

        act = str(t.get("action") or "").upper()
        pnl_raw = t.get("pnl_usd") if t.get("pnl_usd") is not None else t.get("realized_pnl_usd")
        if pnl_raw is not None and act.startswith(("SELL", "SL", "TP", "TRAIL", "EXIT", "ROTATION")):
            pnl = float(pnl_raw)
            c_row["closed_trades"] += 1
            c_row["realized_pnl_usd"] += pnl
            s_row["closed_trades"] += 1
            s_row["realized_pnl_usd"] += pnl
            if pnl > 0:
                c_row["wins"] += 1
                s_row["wins"] += 1
            elif pnl < 0:
                c_row["losses"] += 1
                s_row["losses"] += 1
            if c_row["best_trade_usd"] is None or pnl > c_row["best_trade_usd"]:
                c_row["best_trade_usd"] = round(pnl, 2)
            if c_row["worst_trade_usd"] is None or pnl < c_row["worst_trade_usd"]:
                c_row["worst_trade_usd"] = round(pnl, 2)

    for sym, pos_list in open_pos_by_sym.items():
        c_row = _ensure_coin(sym)
        for p in pos_list:
            slv = str(p.get("strategy_sleeve") or "LEGACY").upper().strip() or "LEGACY"
            s_row = _ensure_sleeve(slv)
            c_row["sleeve"] = slv
            c_row["is_open"] = True
            qty = float(p.get("remaining_qty") or 0.0)
            cost = float(p.get("cost_basis_remaining_usd") or 0.0)
            avg_e = float(p.get("avg_entry_price") or p.get("reference_spot_price") or 0.0)
            px = float(prices.get(sym) or p.get("last_price") or avg_e)
            flt = (qty * px - cost) if (qty > 0 and px > 0) else 0.0
            c_row["open_qty"] += qty
            c_row["open_cost_usd"] += cost
            c_row["floating_pnl_usd"] += flt
            s_row["floating_pnl_usd"] += flt
            s_row["open_count"] += 1

    coin_list: list[dict[str, Any]] = []
    for c in coin_map.values():
        tot = c["realized_pnl_usd"] + c["floating_pnl_usd"]
        wr = round((c["wins"] / c["closed_trades"]) * 100.0, 1) if c["closed_trades"] > 0 else None
        coin_list.append(
            {
                "symbol": c["symbol"],
                "sleeve": c["sleeve"],
                "closed_trades": c["closed_trades"],
                "wins": c["wins"],
                "losses": c["losses"],
                "win_rate_pct": wr,
                "realized_pnl_usd": round(c["realized_pnl_usd"], 2),
                "floating_pnl_usd": round(c["floating_pnl_usd"], 2),
                "total_pnl_usd": round(tot, 2),
                "fees_usd": round(c["fees_usd"], 2),
                "is_open": c["is_open"],
                "best_trade_usd": c["best_trade_usd"],
                "worst_trade_usd": c["worst_trade_usd"],
            }
        )
    coin_list.sort(key=lambda x: (-x["total_pnl_usd"], x["symbol"]))

    sleeve_list: list[dict[str, Any]] = []
    for s in sleeve_map.values():
        tot = s["realized_pnl_usd"] + s["floating_pnl_usd"]
        wr = round((s["wins"] / s["closed_trades"]) * 100.0, 1) if s["closed_trades"] > 0 else None
        sleeve_list.append(
            {
                "sleeve": s["sleeve"],
                "closed_trades": s["closed_trades"],
                "wins": s["wins"],
                "losses": s["losses"],
                "win_rate_pct": wr,
                "realized_pnl_usd": round(s["realized_pnl_usd"], 2),
                "floating_pnl_usd": round(s["floating_pnl_usd"], 2),
                "total_pnl_usd": round(tot, 2),
                "open_count": s["open_count"],
            }
        )
    sleeve_list.sort(key=lambda x: (-x["total_pnl_usd"], x["sleeve"]))

    # 4. Live MaxDD vs 8Y Monte Carlo 1000x Corridor
    eq_vals = [float(pt.get("equity_usd", init_bal)) for pt in curve] if curve else [init_bal]
    pk = init_bal
    live_mdd = 0.0
    for v in eq_vals:
        if v > pk:
            pk = v
        dd = ((v - pk) / pk) * 100.0 if pk > 0 else 0.0
        if dd < live_mdd:
            live_mdd = dd

    mc = stress.get("monte_carlo_1000x") or {}
    mc_best_dd = float(mc.get("max_dd_p95_best_pct") or -29.28)
    mc_med_dd = float(mc.get("max_dd_median_pct") or -40.60)
    mc_worst_dd = float(mc.get("max_dd_p5_worst_pct") or -56.99)
    if live_mdd >= mc_best_dd:
        corr_status = "OPTIMAL_BAND"
        corr_label = "Di Dalam Koridor Aman (Lebih Baik dari P95 8Y)"
    elif live_mdd >= mc_med_dd:
        corr_status = "NORMAL_VARIANCE"
        corr_label = "Normal Variance (Di Atas Median Drawdown 8Y)"
    elif live_mdd >= mc_worst_dd:
        corr_status = "ELEVATED_DD"
        corr_label = "Drawdown Meningkat (Masih Dalam Batas MC P5)"
    else:
        corr_status = "TAIL_STRESS"
        corr_label = "Di Luar Batas Monte Carlo P5 — Evaluasi Risk"

    return {
        "as_of": ref_day.isoformat(),
        "monthly_live": monthly_live,
        "monthly_8y": monthly_8y,
        "coin_attribution": coin_list,
        "sleeve_attribution": sleeve_list,
        "mc_corridor": {
            "live_mdd_pct": round(live_mdd, 2),
            "mc_p95_best_dd_pct": round(mc_best_dd, 2),
            "mc_median_dd_pct": round(mc_med_dd, 2),
            "mc_p5_worst_dd_pct": round(mc_worst_dd, 2),
            "prob_profit_pct": float(mc.get("prob_profit_pct") or 100.0),
            "status": corr_status,
            "label": corr_label,
        },
    }


def build_pmk50_tax_report(
    real_wallet: dict[str, Any] | None,
    year: str | int | None = None,
) -> dict[str, Any]:
    """Generate Indonesian Crypto Tax Report (PMK 50/2025 — PPh Pasal 22 Final 0.21% on SELL)
    from Tokocrypto synced_fills + manual_fills, returning structured summary, RFC-4180 CSV (UTF-8 BOM),
    and Markdown SPT summary.
    """
    import csv
    import io

    rw = real_wallet or {}
    default_fx = float(rw.get("usd_to_idr") or 16500.0)
    if default_fx <= 0:
        default_fx = 16500.0
    year_filter = str(year).strip() if year not in (None, "", "ALL") else None

    raw_fills = list(rw.get("synced_fills") or []) + list(rw.get("manual_fills") or [])
    seen_keys: set[str] = set()
    rows: list[dict[str, Any]] = []
    years_found: set[str] = set()

    for f in raw_fills:
        dt = str(f.get("date") or "")[:10]
        if len(dt) < 4:
            continue
        yr = dt[:4]
        years_found.add(yr)
        oid = str(f.get("order_id") or "").strip()
        sym = str(f.get("symbol") or "").upper().strip()
        side = str(f.get("side") or "").upper().strip()
        qty = float(f.get("qty") or 0.0)
        dedup_k = f"oid:{oid}" if oid else f"{dt}|{sym}|{side}|{qty:.8f}|{f.get('price')}"
        if dedup_k in seen_keys:
            continue
        seen_keys.add(dedup_k)

        if year_filter and yr != year_filter:
            continue

        fx = float(f.get("fx_idr_at_fill") or f.get("usdt_idr_price") or default_fx)
        if fx <= 0:
            fx = default_fx
        quote_asset = str(f.get("quote_asset") or ("IDR" if "_IDR" in str(f.get("pair") or "").upper() else "USDT")).upper()
        usd_amt = float(f.get("usd_amount") or 0.0)
        if quote_asset == "IDR" and f.get("quote_amount") is not None:
            gross_idr = float(f.get("quote_amount") or 0.0)
        else:
            gross_idr = usd_amt * fx

        fee_idr = f.get("actual_total_fee_idr")
        if fee_idr is None:
            fee_idr = float(f.get("est_fee_usd") or 0.0) * fx
        fee_idr = max(0.0, float(fee_idr or 0.0))

        # PMK 50/2025: PPh Pasal 22 Final 0.21% dikenakan pada transaksi PENJUALAN (SELL) aset kripto di exchange terdaftar (Bappebti/OJK)
        pph22_idr = 0.0
        if side == "SELL":
            actual_tax = f.get("actual_tax_amount")
            if actual_tax is not None and float(actual_tax) > 0:
                pph22_idr = float(actual_tax)
            elif f.get("est_pph22_tax_usd") is not None and float(f.get("est_pph22_tax_usd") or 0.0) > 0:
                pph22_idr = float(f.get("est_pph22_tax_usd") or 0.0) * fx
            else:
                pph22_idr = gross_idr * 0.0021

        rows.append(
            {
                "date": dt,
                "month": dt[:7],
                "year": yr,
                "order_id": oid or "-",
                "pair": str(f.get("pair") or f"{sym}_{quote_asset}"),
                "symbol": sym,
                "side": side,
                "qty": qty,
                "price_usd": float(f.get("price") or 0.0),
                "fx_idr": round(fx, 2),
                "gross_usd": round(usd_amt, 4),
                "gross_idr": round(gross_idr, 2),
                "fee_idr": round(fee_idr, 2),
                "pph22_idr": round(pph22_idr, 2),
                "source": str(f.get("source") or "manual"),
            }
        )

    rows.sort(key=lambda r: (r["date"], r["order_id"]))

    total_buy_idr = sum(r["gross_idr"] for r in rows if r["side"] == "BUY")
    total_sell_idr = sum(r["gross_idr"] for r in rows if r["side"] == "SELL")
    total_fee_idr = sum(r["fee_idr"] for r in rows)
    total_pph22_idr = sum(r["pph22_idr"] for r in rows)
    buy_count = sum(1 for r in rows if r["side"] == "BUY")
    sell_count = sum(1 for r in rows if r["side"] == "SELL")

    # Monthly aggregation
    monthly_agg: dict[str, dict[str, Any]] = {}
    for r in rows:
        m = r["month"]
        agg = monthly_agg.setdefault(
            m, {"month": m, "buy_idr": 0.0, "sell_idr": 0.0, "fee_idr": 0.0, "pph22_idr": 0.0, "fills": 0}
        )
        if r["side"] == "BUY":
            agg["buy_idr"] += r["gross_idr"]
        elif r["side"] == "SELL":
            agg["sell_idr"] += r["gross_idr"]
        agg["fee_idr"] += r["fee_idr"]
        agg["pph22_idr"] += r["pph22_idr"]
        agg["fills"] += 1

    # RFC-4180 CSV (UTF-8 BOM for Excel Indonesia)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Tanggal",
            "Order_ID",
            "Pair",
            "Koin",
            "Sisi",
            "Qty",
            "Harga_USD",
            "Kurs_USDT_IDR",
            "Nilai_Bruto_IDR",
            "Fee_Exchange_IDR",
            "PPh22_Final_0_21pct_IDR",
            "Sumber",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["date"],
                r["order_id"],
                r["pair"],
                r["symbol"],
                r["side"],
                f"{r['qty']:.8f}",
                f"{r['price_usd']:.6f}",
                f"{r['fx_idr']:.2f}",
                f"{r['gross_idr']:.2f}",
                f"{r['fee_idr']:.2f}",
                f"{r['pph22_idr']:.2f}",
                r["source"],
            ]
        )
    csv_text = "\ufeff" + buf.getvalue()

    yr_lbl = year_filter or "Semua Tahun"
    md_lines = [
        f"# Rekap Pajak Aset Kripto Indonesia (PMK 50/2025) — {yr_lbl}",
        "",
        "> **Dasar Aturan:** PMK 50/2025 — PPh Pasal 22 Final `0.21%` atas transaksi penjualan (`SELL`) aset kripto melalui pedagang aset kripto terdaftar (Tokocrypto). Dipotong langsung oleh bursa (*final withholding tax*).",
        "",
        "## Ringkasan SPT Tahunan",
        "| Metrik | Nilai (IDR) | Keterangan |",
        "| :--- | ---: | :--- |",
        f"| **Total Transaksi Beli (BUY)** | Rp {round(total_buy_idr):,} | {buy_count} eksekusi |",
        f"| **Total Penjualan Bruto (SELL)** | Rp {round(total_sell_idr):,} | {sell_count} eksekusi (Dasar Pengenaan PPh 22) |",
        f"| **Total PPh Pasal 22 Final (0.21%)** | **Rp {round(total_pph22_idr):,}** | Sudah dipotong otomatis oleh Tokocrypto |",
        f"| **Total Biaya Fee Bursa** | Rp {round(total_fee_idr):,} | Total seluruh transaksi |",
        "",
        "## Rincian Per Bulan",
        "| Bulan | Transaksi | Beli (IDR) | Jual Bruto (IDR) | Fee (IDR) | PPh 22 Final (IDR) |",
        "| :--- | :---: | ---: | ---: | ---: | ---: |",
    ]
    if monthly_agg:
        for m in sorted(monthly_agg.keys()):
            a = monthly_agg[m]
            md_lines.append(
                f"| `{m}` | {a['fills']} | Rp {round(a['buy_idr']):,} | Rp {round(a['sell_idr']):,} | Rp {round(a['fee_idr']):,} | Rp {round(a['pph22_idr']):,} |"
            )
    else:
        md_lines.append("| - | 0 | Rp 0 | Rp 0 | Rp 0 | Rp 0 |")

    return {
        "year_filter": year_filter or "ALL",
        "available_years": sorted(years_found, reverse=True),
        "fills_count": len(rows),
        "buy_count": buy_count,
        "sell_count": sell_count,
        "total_buy_idr": round(total_buy_idr, 2),
        "total_sell_idr": round(total_sell_idr, 2),
        "total_fee_idr": round(total_fee_idr, 2),
        "total_pph22_idr": round(total_pph22_idr, 2),
        "monthly_summary": [monthly_agg[k] for k in sorted(monthly_agg.keys())],
        "rows": rows,
        "csv_text": csv_text,
        "markdown_text": "\n".join(md_lines) + "\n",
    }


def _parse_iso_utc(ts_str: str | None) -> datetime | None:
    """Parse an ISO-8601 timestamp string into timezone-aware UTC datetime."""
    if not ts_str:
        return None
    s = str(ts_str).strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            from datetime import timezone as _tz

            dt = dt.replace(tzinfo=_tz.utc)
        else:
            from datetime import timezone as _tz

            dt = dt.astimezone(_tz.utc)
        return dt
    except Exception:
        return None


def _file_mtime_utc(path: Path) -> datetime | None:
    if not path.exists():
        return None
    try:
        from datetime import timezone as _tz

        return datetime.fromtimestamp(path.stat().st_mtime, tz=_tz.utc)
    except OSError:
        return None


def record_system_heartbeat(
    base_dir: Path,
    job: str,
    ok: bool = True,
    error_msg: str = "",
    tokocrypto_ok: bool | None = None,
    tokocrypto_error: str = "",
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Record cron/API execution heartbeat into state/watchdog_state.json for Cron Health Watchdog."""
    from datetime import timezone as _tz

    now_dt = now_utc or datetime.now(_tz.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=_tz.utc)
    iso_now = now_dt.isoformat()

    wd_path = base_dir / "state" / "watchdog_state.json"
    state: dict[str, Any] = {}
    if wd_path.exists():
        try:
            state = json.loads(wd_path.read_text(encoding="utf-8"))
        except Exception:
            state = {}

    job_k = str(job or "").lower().strip()
    if job_k == "daily_scan":
        if ok:
            state["last_daily_scan_at"] = iso_now
            state["last_daily_scan_status"] = "OK"
            state["daily_consecutive_errors"] = 0
            state["daily_last_error"] = ""
        else:
            state["last_daily_scan_status"] = "ERROR"
            state["daily_consecutive_errors"] = int(state.get("daily_consecutive_errors") or 0) + 1
            state["daily_last_error"] = str(error_msg or "Unknown error")[:300]
    elif job_k == "monitor_3h":
        if ok:
            state["last_monitor_3h_at"] = iso_now
            state["last_monitor_3h_status"] = "OK"
            state["monitor_consecutive_errors"] = 0
            state["monitor_last_error"] = ""
        else:
            state["last_monitor_3h_status"] = "ERROR"
            state["monitor_consecutive_errors"] = int(state.get("monitor_consecutive_errors") or 0) + 1
            state["monitor_last_error"] = str(error_msg or "Unknown error")[:300]

    if tokocrypto_ok is True:
        state["last_tokocrypto_sync_at"] = iso_now
        state["tokocrypto_consecutive_errors"] = 0
        state["tokocrypto_last_error"] = ""
    elif tokocrypto_ok is False:
        state["tokocrypto_consecutive_errors"] = int(state.get("tokocrypto_consecutive_errors") or 0) + 1
        state["tokocrypto_last_error"] = str(tokocrypto_error or "Tokocrypto API sync error")[:300]

    state["updated_at"] = iso_now
    wd_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_p = wd_path.with_suffix(".json.tmp")
    tmp_p.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_p.replace(wd_path)
    return state


def evaluate_cron_health_watchdog(
    base_dir: Path,
    now_utc: datetime | None = None,
    daily_max_age_hours: float = 26.5,
    monitor_max_age_hours: float = 6.5,
    max_api_errors: int = 2,
    alert_cooldown_hours: float = 6.0,
) -> dict[str, Any]:
    """Audit cron freshness (daily scan + 3H monitor), Tokocrypto/Binance API anomalies, and backup freshness."""
    from datetime import timezone as _tz

    now_dt = now_utc or datetime.now(_tz.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=_tz.utc)

    def _load_j(p: Path) -> dict[str, Any]:
        if not p.exists():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}

    wd_state = _load_j(base_dir / "state" / "watchdog_state.json")
    scan = _load_j(base_dir / "data" / "latest_scan.json")
    guard = _load_j(base_dir / "data" / "intraday_guard_latest.json")
    rw = _load_j(base_dir / "state" / "real_money_wallet.json")

    def _newest_dt(*cands: datetime | None) -> datetime | None:
        valid = [c for c in cands if c is not None]
        return max(valid) if valid else None

    def _age_hours(dt: datetime | None) -> float | None:
        if dt is None:
            return None
        return round(max(0.0, (now_dt - dt).total_seconds() / 3600.0), 2)

    # 1. Daily Scan Freshness
    daily_dt = _newest_dt(
        _parse_iso_utc(wd_state.get("last_daily_scan_at")),
        _parse_iso_utc(scan.get("generated_at") or scan.get("timestamp")),
        _file_mtime_utc(base_dir / "data" / "latest_scan.json"),
    )
    daily_age_h = _age_hours(daily_dt)
    daily_err_cnt = int(wd_state.get("daily_consecutive_errors") or 0)

    # 2. 3H Monitor Freshness
    mon_dt = _newest_dt(
        _parse_iso_utc(wd_state.get("last_monitor_3h_at")),
        _parse_iso_utc(guard.get("checked_at")),
        _file_mtime_utc(base_dir / "data" / "intraday_guard_latest.json"),
        daily_dt,
    )
    mon_age_h = _age_hours(mon_dt)
    mon_err_cnt = int(wd_state.get("monitor_consecutive_errors") or 0)

    # 3. Tokocrypto Read-Only Sync Health
    tko_err_cnt = int(wd_state.get("tokocrypto_consecutive_errors") or 0)
    tko_last_err = str(wd_state.get("tokocrypto_last_error") or rw.get("last_error") or "").strip()
    tko_configured = str(rw.get("mode") or "") == "TOKOCRYPTO_READ_ONLY"
    tko_dt = _newest_dt(
        _parse_iso_utc(wd_state.get("last_tokocrypto_sync_at")),
        _parse_iso_utc(rw.get("last_synced_at")),
    )
    tko_age_h = _age_hours(tko_dt)

    # 4. Data feed degradation in latest_scan
    assets = scan.get("assets") or []
    degraded_cnt = sum(1 for a in assets if a.get("data_degraded") or a.get("data_stale"))

    # 5. Backup 30D Freshness
    bkp_root = base_dir / "state" / "backups"
    latest_bkp_days: int | None = None
    latest_bkp_name = ""
    if bkp_root.exists():
        b_dirs = sorted(c.name for c in bkp_root.iterdir() if c.is_dir() and len(c.name) >= 10)
        if b_dirs:
            latest_bkp_name = b_dirs[-1]
            try:
                latest_bkp_days = max(0, (now_dt.date() - date.fromisoformat(latest_bkp_name[:10])).days)
            except ValueError:
                latest_bkp_days = None

    issues: list[dict[str, str]] = []
    if daily_age_h is None:
        issues.append({"code": "DAILY_SCAN_MISSING", "severity": "CRITICAL", "msg": "Belum pernah ada hasil Daily Scan (`data/latest_scan.json` tidak ditemukan)."})
    elif daily_age_h > daily_max_age_hours:
        issues.append(
            {
                "code": "DAILY_SCAN_STALE",
                "severity": "CRITICAL",
                "msg": f"Cron Harian (08:00) terlambat! Scan terakhir {daily_age_h:.1f} jam lalu (batas {daily_max_age_hours:.1f}j).",
            }
        )
    if daily_err_cnt >= max_api_errors:
        issues.append(
            {
                "code": "DAILY_SCAN_ERRORS",
                "severity": "CRITICAL",
                "msg": f"Daily Scan gagal {daily_err_cnt}× berturut-turut: {wd_state.get('daily_last_error') or 'Unknown'}",
            }
        )

    if mon_age_h is not None and mon_age_h > monitor_max_age_hours:
        issues.append(
            {
                "code": "MONITOR_3H_STALE",
                "severity": "WARNING",
                "msg": f"Monitor 3-Jam terlambat ({mon_age_h:.1f} jam lalu > batas {monitor_max_age_hours:.1f}j).",
            }
        )
    if mon_err_cnt >= max_api_errors:
        issues.append(
            {
                "code": "MONITOR_3H_ERRORS",
                "severity": "CRITICAL",
                "msg": f"Monitor 3-Jam gagal {mon_err_cnt}× berturut-turut: {wd_state.get('monitor_last_error') or 'Unknown'}",
            }
        )

    if tko_configured and (tko_err_cnt >= max_api_errors or (tko_last_err and tko_err_cnt >= 1)):
        issues.append(
            {
                "code": "TOKOCRYPTO_API_ERROR",
                "severity": "CRITICAL" if tko_err_cnt >= max_api_errors else "WARNING",
                "msg": f"API Tokocrypto Read-Only error ({max(1, tko_err_cnt)}×): {tko_last_err}",
            }
        )

    if degraded_cnt >= 5:
        issues.append(
            {
                "code": "DATA_FEED_DEGRADED",
                "severity": "WARNING",
                "msg": f"Feed data Binance/CoinGecko terdegradasi pada {degraded_cnt} aset.",
            }
        )

    if latest_bkp_days is not None and latest_bkp_days > 3:
        issues.append(
            {
                "code": "BACKUP_STALE",
                "severity": "WARNING",
                "msg": f"Backup otomatis terakhir sudah {latest_bkp_days} hari lalu ({latest_bkp_name}).",
            }
        )

    has_crit = any(i["severity"] == "CRITICAL" for i in issues)
    status = "CRITICAL" if has_crit else ("WARNING" if issues else "HEALTHY")

    # Anti-spam cooldown check
    last_alert_dt = _parse_iso_utc(wd_state.get("last_watchdog_alert_at"))
    last_alert_age_h = _age_hours(last_alert_dt)
    in_cooldown = bool(last_alert_age_h is not None and last_alert_age_h < alert_cooldown_hours)
    should_alert = bool(issues and not in_cooldown)

    return {
        "checked_at": now_dt.isoformat(),
        "status": status,
        "issues": issues,
        "should_alert": should_alert,
        "in_cooldown": in_cooldown,
        "metrics": {
            "daily_scan_age_hours": daily_age_h,
            "daily_consecutive_errors": daily_err_cnt,
            "monitor_3h_age_hours": mon_age_h,
            "monitor_consecutive_errors": mon_err_cnt,
            "tokocrypto_configured": tko_configured,
            "tokocrypto_age_hours": tko_age_h,
            "tokocrypto_consecutive_errors": tko_err_cnt,
            "tokocrypto_last_error": tko_last_err,
            "degraded_assets_count": degraded_cnt,
            "latest_backup_date": latest_bkp_name or "NONE",
            "latest_backup_age_days": latest_bkp_days,
        },
    }


def mark_watchdog_alert_sent(base_dir: Path, now_utc: datetime | None = None) -> None:
    """Persist last_watchdog_alert_at timestamp to prevent duplicate Telegram alert spam."""
    from datetime import timezone as _tz

    now_dt = now_utc or datetime.now(_tz.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=_tz.utc)
    wd_path = base_dir / "state" / "watchdog_state.json"
    state: dict[str, Any] = {}
    if wd_path.exists():
        try:
            state = json.loads(wd_path.read_text(encoding="utf-8"))
        except Exception:
            state = {}
    state["last_watchdog_alert_at"] = now_dt.isoformat()
    wd_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_p = wd_path.with_suffix(".json.tmp")
    tmp_p.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_p.replace(wd_path)


def format_watchdog_telegram_alert(report: dict[str, Any], version: str = "12.13.1") -> str:
    """Format a concise HTML Telegram alert for Cron Health Watchdog issues."""
    status = str(report.get("status") or "UNKNOWN")
    m = report.get("metrics") or {}
    issues = report.get("issues") or []
    ico = "🚨" if status == "CRITICAL" else ("⚠️" if status == "WARNING" else "✅")
    lines = [
        f"{ico} <b>SYSTEM WATCHDOG — {html.escape(status)}</b> (<code>v{html.escape(version)}</code>)",
        "",
    ]
    if issues:
        lines.append("<b>Temuan Anomali:</b>")
        for it in issues:
            b = "🔴" if it.get("severity") == "CRITICAL" else "🟡"
            lines.append(f"• {b} <code>{html.escape(str(it.get('code') or ''))}</code>: {html.escape(str(it.get('msg') or ''))}")
        lines.append("")
    d_age = f"{m['daily_scan_age_hours']:.1f}j lalu" if m.get("daily_scan_age_hours") is not None else "Belum ada"
    m_age = f"{m['monitor_3h_age_hours']:.1f}j lalu" if m.get("monitor_3h_age_hours") is not None else "Belum ada"
    t_age = f"{m['tokocrypto_age_hours']:.1f}j lalu" if m.get("tokocrypto_age_hours") is not None else "N/A"
    lines.extend(
        [
            "<b>Status Telemetri:</b>",
            f"• Daily Scan (08:00): <code>{d_age}</code> (err: {m.get('daily_consecutive_errors', 0)})",
            f"• Monitor 3-Jam: <code>{m_age}</code> (err: {m.get('monitor_consecutive_errors', 0)})",
            f"• Tokocrypto Sync: <code>{t_age}</code> (err: {m.get('tokocrypto_consecutive_errors', 0)})",
            f"• Backup 30D: <code>{html.escape(str(m.get('latest_backup_date') or 'NONE'))}</code>",
        ]
    )
    if issues:
        lines.append("\n💡 <i>Catch-up manual:</i> <code>python market_scanner.py</code>")
    return "\n".join(lines)
