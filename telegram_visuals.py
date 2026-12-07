#!/usr/bin/env python3
"""Dark-Mode Quant Dashboard PNG Renderer for Telegram sendPhoto notifications.

Uses Pillow (PIL) when available; gracefully returns None if PIL is not installed.
"""

from __future__ import annotations

import io
import os
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False


# Palette (Bloomberg / TradingView inspired dark theme)
BG = (11, 15, 25)
CARD_BG = (18, 25, 40)
CARD_BORDER = (34, 46, 70)
TEXT_PRI = (241, 245, 249)
TEXT_SEC = (148, 163, 184)
TEXT_MUT = (100, 116, 139)
GREEN = (16, 185, 129)
GREEN_SOFT = (16, 185, 129, 48)
RED = (239, 68, 68)
RED_SOFT = (239, 68, 68, 48)
AMBER = (245, 158, 11)
BLUE = (56, 189, 248)
GRID = (30, 41, 59)


def _load_font(size: int, bold: bool = False) -> Any:
    """Load crisp TrueType font on Windows/Linux with clean fallback."""
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _s_usd(val: float) -> str:
    v = round(float(val), 2)
    if abs(v) < 0.005:
        return "+$0.00"
    return f"+${v:,.2f}" if v > 0.0 else f"-${abs(v):,.2f}"


def _s_pct(val: float) -> str:
    v = round(float(val), 2)
    if abs(v) < 0.005:
        return "+0.00%"
    return f"+{v:.2f}%" if v > 0.0 else f"-{abs(v):.2f}%"


def _trunc(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    return s if len(s) <= max_chars else (s[: max_chars - 1].rstrip() + "…")


def render_dashboard_png(
    now_str: str,
    version: str,
    macro_status: dict[str, Any],
    stand_aside_info: dict[str, Any],
    paper_summary: dict[str, Any],
    audited_positions: list[dict[str, Any]] | None = None,
    portfolio_heat: dict[str, Any] | None = None,
    fng: dict[str, Any] | None = None,
    btc: dict[str, Any] | None = None,
    equity_curve: list[dict[str, Any]] | None = None,
    top3: list[dict[str, Any]] | None = None,
    trend_top3: list[dict[str, Any]] | None = None,
) -> bytes | None:
    """Render a 1080x720 dark-mode Quant Dashboard PNG and return raw PNG bytes."""
    if not PIL_AVAILABLE:
        return None

    W, H = 1080, 720
    img = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(img, "RGBA")

    f_title = _load_font(24, bold=True)
    f_sub = _load_font(14, bold=False)
    f_lbl = _load_font(13, bold=True)
    f_big = _load_font(26, bold=True)
    f_med = _load_font(16, bold=True)
    f_sm = _load_font(13, bold=False)
    f_xs = _load_font(11, bold=False)

    regime = str((macro_status or {}).get("regime") or "NORMAL_SPOT_SCAN")
    is_monitor = regime == "INTRADAY_POSITION_MONITOR"
    short_ts = now_str[:16].replace("T", " ")

    # ── 1. HEADER BAR ──
    draw.rounded_rectangle((24, 18, W - 24, 82), radius=12, fill=CARD_BG, outline=CARD_BORDER, width=1)
    title_txt = f"QUANT SCIENCE v{version}  |  {'MONITOR POSISI 3H' if is_monitor else 'DAILY SPOT BRIEF'}"
    draw.text((42, 30), title_txt, font=f_title, fill=TEXT_PRI)
    draw.text((42, 58), f"Updated: {short_ts}  •  100% Pure Spot Halal Tri-Engine (6T+2M+2D)", font=f_xs, fill=TEXT_SEC)

    reg_color = GREEN if regime == "NORMAL_SPOT_SCAN" else (BLUE if is_monitor else (AMBER if "CAUTIOUS" in regime or "OVERHEATED" in regime else RED))
    reg_pill = "3H LIVE MONITOR" if is_monitor else regime.replace("_", " ")
    pill_w = min(280, max(160, len(reg_pill) * 9 + 34))
    draw.rounded_rectangle((W - 42 - pill_w, 34, W - 42, 66), radius=16, fill=reg_color + (35,), outline=reg_color, width=1)
    draw.ellipse((W - 30 - pill_w, 45, W - 20 - pill_w, 55), fill=reg_color)
    draw.text((W - 12 - pill_w, 42), _trunc(reg_pill, 24), font=f_lbl, fill=reg_color)

    # ── 2. FOUR KPI METRIC CARDS ──
    init_bal = float(paper_summary.get("initial_balance_usd", 10000.0))
    cash_bal = float(paper_summary.get("cash_balance_usd", init_bal))
    cash_pct = (cash_bal / init_bal * 100.0) if init_bal > 0.0 else 0.0
    cost_basis = float(paper_summary.get("invested_cost_basis_usd", 0.0))
    unr_val = float(paper_summary.get("unrealized_value_usd", cost_basis))
    unr_pnl = float(paper_summary.get("unrealized_pnl_usd", unr_val - cost_basis))
    float_pct = (unr_pnl / cost_basis * 100.0) if cost_basis > 0.0 else 0.0
    eq_net = float(paper_summary.get("net_after_fees_equity_usd", paper_summary.get("total_equity_usd", init_bal)))
    roi_net = float(paper_summary.get("net_after_fees_roi_pct", paper_summary.get("total_roi_pct", 0.0)))
    cum_pnl = eq_net - init_bal
    day_d_usd = float(paper_summary.get("daily_pnl_delta_usd", 0.0))
    day_d_pct = float(paper_summary.get("daily_pnl_delta_pct", 0.0))
    cyc_d_usd = float(paper_summary.get("cycle_pnl_delta_usd", 0.0))
    cyc_d_pct = float(paper_summary.get("cycle_pnl_delta_pct", 0.0))
    heat = portfolio_heat or {}
    h_cur = float(heat.get("current_heat_pct") or 0.0)
    h_max = float(heat.get("max_heat_pct") or 10.0)

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    active_pos = [
        p for p in (audited_positions or []) if p.get("status") in open_statuses and not p.get("closed_at")
    ]

    kpis = [
        (
            "EKUITAS NET LIVE",
            f"${eq_net:,.2f}",
            f"{_s_pct(roi_net)}  ({_s_usd(cum_pnl)})",
            GREEN if cum_pnl >= 0 else RED,
        ),
        (
            "GERAK P/L HARI INI",
            f"{_s_usd(day_d_usd)}",
            f"Hari Ini {_s_pct(day_d_pct)}  •  Δ Cek {_s_usd(cyc_d_usd)}",
            GREEN if day_d_usd >= 0 else RED,
        ),
        (
            "NILAI ASET LIVE (MTM)",
            f"${unr_val:,.2f}",
            f"Modal ${cost_basis:,.2f}  •  {_s_usd(unr_pnl)} ({_s_pct(float_pct)})",
            GREEN if unr_pnl >= 0 else RED,
        ),
        (
            "CASH & RISIKO AKTIF",
            f"${cash_bal:,.2f}",
            f"Cash {cash_pct:.1f}%  •  Heat {h_cur:.2f}%/{h_max:.0f}%  •  Slot {len(active_pos)}/8",
            BLUE,
        ),
    ]
    card_w = (W - 48 - 36) // 4
    for i, (lbl, big_v, sub_v, col) in enumerate(kpis):
        x0 = 24 + i * (card_w + 12)
        y0, x1, y1 = 98, x0 + card_w, 206
        draw.rounded_rectangle((x0, y0, x1, y1), radius=12, fill=CARD_BG, outline=CARD_BORDER, width=1)
        draw.rectangle((x0 + 1, y0 + 12, x0 + 5, y1 - 12), fill=col)
        draw.text((x0 + 16, y0 + 14), lbl, font=f_xs, fill=TEXT_SEC)
        draw.text((x0 + 16, y0 + 38), big_v, font=f_big, fill=TEXT_PRI)
        draw.text((x0 + 16, y0 + 76), _trunc(sub_v, 34), font=f_xs, fill=col)

    # ── 3. MIDDLE LEFT: EQUITY CURVE CHART ──
    lx0, ly0, lx1, ly1 = 24, 222, 590, 566
    draw.rounded_rectangle((lx0, ly0, lx1, ly1), radius=12, fill=CARD_BG, outline=CARD_BORDER, width=1)
    draw.text((lx0 + 18, ly0 + 14), "KURVA EKUITAS VIRTUAL ($10,000)", font=f_lbl, fill=TEXT_PRI)

    pts = list(equity_curve or [])[-30:]
    if not pts:
        pts = [{"date": short_ts[:10], "equity_usd": init_bal}, {"date": short_ts[:10], "equity_usd": eq_net}]
    elif len(pts) == 1:
        pts = [pts[0], {"date": short_ts[:10], "equity_usd": eq_net}]
    else:
        pts = pts[:-1] + [{"date": pts[-1].get("date", short_ts[:10]), "equity_usd": eq_net}]

    vals = [float(p.get("equity_usd", init_bal)) for p in pts]
    v_min = min(min(vals), init_bal) * 0.995
    v_max = max(max(vals), init_bal) * 1.005
    if v_max - v_min < 20.0:
        v_min -= 25.0
        v_max += 25.0

    gx0, gy0, gx1, gy1 = lx0 + 68, ly0 + 48, lx1 - 22, ly1 - 38
    # Horizontal gridlines
    for g_i in range(4):
        gy = gy0 + int((gy1 - gy0) * g_i / 3.0)
        gv = v_max - (v_max - v_min) * g_i / 3.0
        draw.line((gx0, gy, gx1, gy), fill=GRID, width=1)
        draw.text((lx0 + 12, gy - 7), f"${gv:,.0f}", font=f_xs, fill=TEXT_MUT)

    # $10,000 baseline
    base_y = gy0 + int(((v_max - init_bal) / (v_max - v_min)) * (gy1 - gy0))
    for dx in range(gx0, gx1, 10):
        draw.line((dx, base_y, min(dx + 5, gx1), base_y), fill=TEXT_MUT, width=1)

    # Curve polygon & line
    line_col = GREEN if vals[-1] >= init_bal else RED
    fill_col = GREEN_SOFT if vals[-1] >= init_bal else RED_SOFT
    coords: list[tuple[int, int]] = []
    n_p = len(vals)
    for idx, v in enumerate(vals):
        px = gx0 + int((gx1 - gx0) * idx / max(1, n_p - 1))
        py = gy0 + int(((v_max - v) / (v_max - v_min)) * (gy1 - gy0))
        coords.append((px, py))

    poly = coords + [(gx1, gy1), (gx0, gy1)]
    draw.polygon(poly, fill=fill_col)
    if len(coords) >= 2:
        draw.line(coords, fill=line_col, width=3)
    # Highlight latest point
    ex, ey = coords[-1]
    draw.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=line_col, outline=TEXT_PRI, width=1)

    d_start = str(pts[0].get("date") or "")[:10]
    d_end = str(pts[-1].get("date") or "")[:10]
    draw.text((gx0, gy1 + 10), d_start, font=f_xs, fill=TEXT_MUT)
    draw.text((gx1 - 68, gy1 + 10), d_end, font=f_xs, fill=TEXT_MUT)

    # ── 4. MIDDLE RIGHT: ACTIVE POSITIONS P/L BAR & SL->TP1 GAUGE ──
    rx0, ry0, rx1, ry1 = 604, 222, W - 24, 566
    draw.rounded_rectangle((rx0, ry0, rx1, ry1), radius=12, fill=CARD_BG, outline=CARD_BORDER, width=1)
    draw.text((rx0 + 18, ry0 + 14), f"ASET AKTIF LIVE ({len(active_pos)}) — P/L & POSISI TARGET", font=f_lbl, fill=TEXT_PRI)

    if not active_pos:
        draw.rounded_rectangle((rx0 + 24, ry0 + 120, rx1 - 24, ry0 + 220), radius=10, fill=(24, 34, 54), outline=CARD_BORDER, width=1)
        draw.text((rx0 + 110, ry0 + 148), "100% TUNAI DI CASH", font=f_med, fill=BLUE)
        draw.text((rx0 + 78, ry0 + 178), "Menunggu setup probabilitas tinggi berikutnya.", font=f_sm, fill=TEXT_SEC)
    else:
        row_y = ry0 + 50
        row_h = min(68, (ry1 - ry0 - 60) // max(1, min(4, len(active_pos))))
        for pos in active_pos[:4]:
            sym = str(pos.get("symbol") or "?")
            slv_u = str(pos.get("strategy_sleeve") or "").upper()
            slv = "TREND" if slv_u == "TREND_BREAKOUT" else ("MOM" if slv_u == "MOM_ROTATION" else "DIP")
            p_cost = float(pos.get("cost_basis_remaining_usd") or pos.get("invested_usd") or 0.0)
            p_pnl = float(pos.get("unrealized_pnl_usd") or 0.0)
            p_val = float(pos.get("unrealized_value_usd") if pos.get("unrealized_value_usd") is not None else (p_cost + p_pnl))
            p_pct = float(pos["floating_pnl_pct"]) if pos.get("floating_pnl_pct") is not None else ((p_pnl / p_cost * 100.0) if p_cost > 0 else 0.0)
            p_col = GREEN if p_pct >= 0 else RED

            draw.text((rx0 + 18, row_y), f"{sym}  [{slv}]", font=f_med, fill=TEXT_PRI)
            pnl_txt = f"${p_cost:,.0f} -> ${p_val:,.2f}  ({_s_usd(p_pnl)} / {_s_pct(p_pct)})"
            draw.text((rx0 + 148, row_y + 2), _trunc(pnl_txt, 36), font=f_sm, fill=p_col)

            # SL -> Live -> TP1 progress bar
            bx0, by0, bx1, by1 = rx0 + 18, row_y + 28, rx1 - 18, row_y + 40
            draw.rounded_rectangle((bx0, by0, bx1, by1), radius=5, fill=GRID)
            live_p = pos.get("live_price")
            sl_p = pos.get("cut_loss")
            tp_p = pos.get("tp1") or pos.get("tp2")
            ratio = 0.5
            if live_p and sl_p and tp_p and float(tp_p) > float(sl_p):
                ratio = max(0.03, min(0.97, (float(live_p) - float(sl_p)) / (float(tp_p) - float(sl_p))))
            elif live_p and sl_p and float(live_p) > float(sl_p):
                ratio = max(0.20, min(0.92, 0.5 + (p_pct / 40.0)))
            fill_x = bx0 + int((bx1 - bx0) * ratio)
            draw.rounded_rectangle((bx0, by0, fill_x, by1), radius=5, fill=p_col)
            draw.ellipse((fill_x - 6, by0 - 2, fill_x + 6, by1 + 2), fill=TEXT_PRI, outline=p_col, width=2)
            draw.text((bx0, by1 + 3), "SL", font=f_xs, fill=RED)
            draw.text((bx1 - 36, by1 + 3), "RUNNER" if slv == "TREND" else "TP1", font=f_xs, fill=GREEN)
            row_y += row_h

    # ── 5. BOTTOM BANNER: MARKET COMPASS & DAILY DECISION ──
    draw.rounded_rectangle((24, 582, W - 24, H - 18), radius=12, fill=CARD_BG, outline=CARD_BORDER, width=1)
    btc_px = float(btc["price"]) if isinstance(btc, dict) and btc.get("price") else None
    btc_chg = (btc.get("change_24h_pct") if isinstance(btc, dict) else None)
    fng_v = fng.get("value") if isinstance(fng, dict) else None
    fng_c = fng.get("classification") if isinstance(fng, dict) else ""
    btc_line = f"BTC ${btc_px:,.0f}" + (f" ({_s_pct(float(btc_chg))} 24h)" if btc_chg is not None else "") if btc_px else "BTC N/A"
    if fng_v is not None:
        btc_line += f"  •  F&G {fng_v} ({fng_c})"
    br_p = (macro_status or {}).get("breadth_above_ema50_pct")
    if br_p is not None:
        btc_line += f"  •  Breadth >EMA50: {float(br_p):.0f}%"

    tr_picks = list(trend_top3 or [])
    dp_picks = list(top3 or [])
    sa_active = bool((stand_aside_info or {}).get("active", not (tr_picks or dp_picks)))
    if is_monitor:
        dec_lbl = "STATUS MONITOR 3H"
        dec_txt = f"Memantau {len(active_pos)} posisi aktif secara real-time (SL 1D-Close / TP1 / TP2 / Chandelier Trail)."
        dec_col = BLUE
    elif not sa_active and (tr_picks or dp_picks):
        syms = ", ".join([f"{c.get('symbol')}[T]" for c in tr_picks[:2]] + [f"{c.get('symbol')}[D]" for c in dp_picks[:2]])
        dec_lbl = "KEPUTUSAN HARIAN: SINYAL ENTRY LOLOS GATE"
        dec_txt = f"Kandidat siap-beli: {syms}"
        dec_col = GREEN
    else:
        dec_lbl = "KEPUTUSAN HARIAN: TAHAN KAS (STAND ASIDE)"
        dec_txt = str((stand_aside_info or {}).get("reason") or "Belum ada kandidat lolos seluruh hard gate hari ini.")
        dec_col = AMBER

    draw.text((42, 596), f"KOMPAS PASAR:  {btc_line}", font=f_sm, fill=TEXT_SEC)
    draw.text((42, 624), dec_lbl, font=f_med, fill=dec_col)
    draw.text((42, 650), _trunc(dec_txt, 118), font=f_sm, fill=TEXT_PRI)

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()
