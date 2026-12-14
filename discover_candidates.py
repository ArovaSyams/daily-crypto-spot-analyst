#!/usr/bin/env python3
"""Monthly Discovery Radar — External Universe Screener (Top-100 CoinGecko + Binance Spot).

Scans candidates OUTSIDE `market_scanner.UNIVERSE`, filters out stablecoins, wrapped/LSD tokens,
memes, ribawi lending/yield protocols, derivatives/perp DEXs, gambling tokens, and centralized
exchange tokens, then runs 1500D 3-tranche purged backtests & tokenomics checks without
modifying daily watchlist_state.json, paper_wallet.json, or api_cache.json.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import market_scanner as ms  # noqa: E402

DISCOVERY_MD_PATH = BASE_DIR / "reports" / "DISCOVERY_RADAR.md"
DISCOVERY_JSON_PATH = BASE_DIR / "data" / "discovery_latest.json"

STABLECOIN_SYMBOLS: set[str] = {
    "USDT", "USDC", "USDS", "DAI", "FDUSD", "USDE", "SUSDE", "SUSDS", "TUSD", "USDD",
    "PYUSD", "FRAX", "LUSD", "CRVUSD", "GHO", "EURC", "EURT", "USD1", "USDY", "USUAL",
    "BUSD", "USDP", "GUSD", "PAXG", "XAUT", "RLUSD", "USD0",
}

WRAPPED_OR_STAKED_SYMBOLS: set[str] = {
    "WBTC", "WETH", "WBNB", "STETH", "WSTETH", "CBETH", "RETH", "BETH", "WEETH",
    "EZETH", "METH", "RSETH", "JITOSOL", "MSOL", "BNSOL", "CBBTC", "LBTC", "SOLVBTC",
}

SHARIAH_EXCLUSION_MAP: dict[str, str] = {
    # Meme / Gambling / Speculative
    "DOGE": "Meme / speculative coin (non-fundamental utility)",
    "SHIB": "Meme token (Maysir speculation)",
    "PEPE": "Meme token (Maysir speculation)",
    "BONK": "Meme token (Maysir speculation)",
    "WIF": "Meme token (Maysir speculation)",
    "FLOKI": "Meme token (Maysir speculation)",
    "TRUMP": "Political meme coin (Maysir speculation)",
    "MELANIA": "Political meme coin (Maysir speculation)",
    "PENGU": "Meme/NFT speculation token",
    "SPX": "Meme token (Maysir speculation)",
    "FARTCOIN": "Meme token (Maysir speculation)",
    "BRETT": "Meme token (Maysir speculation)",
    "POPCAT": "Meme token (Maysir speculation)",
    "MOG": "Meme token (Maysir speculation)",
    "TURBO": "Meme token (Maysir speculation)",
    "NOT": "Tap-to-earn gaming/meme token",
    "MEME": "Meme coin ecosystem",
    "PNUT": "Meme token (Maysir speculation)",
    "RLB": "Gambling / casino token (Maysir/Qimar)",
    "FUN": "Gambling token (Maysir/Qimar)",
    "PUMP": "Meme launchpad token (Maysir dominance)",
    "IP": "Review manually",
    # Ribawi Lending / Fixed Interest / Algorithmic Credit / Yield Tokenization
    "AAVE": "Interest-based lending/borrowing protocol (Riba)",
    "COMP": "Interest-based lending protocol (Riba)",
    "MKR": "Interest-bearing CDP lending & Treasury yield (Riba)",
    "SKY": "Interest-bearing CDP / stablecoin yield protocol (Riba)",
    "ENA": "Synthetic dollar funding-rate / delta-neutral yield (Gharar/Riba)",
    "PENDLE": "Fixed/variable interest yield-trading protocol (Riba)",
    "ONDO": "Tokenized US Treasury debt / fixed-interest yield (Riba)",
    "OM": "RWA bond/debt yield dominance caveat (Riba exposure)",
    "CRV": "DeFi stable/lending liquidity & crvUSD interest debt",
    "MORPHO": "Interest-based lending protocol (Riba)",
    "SYRUP": "Institutional crypto lending/credit (Riba)",
    "NEXO": "Interest-bearing crypto lending & margin platform (Riba)",
    "KAVA": "Lending/CDP stablecoin debt heavy chain (Riba)",
    "XVS": "Interest-based lending protocol (Riba)",
    "JST": "JustLend / USDJ interest-bearing lending protocol (Riba)",
    # Perpetual Futures / Leverage / Derivatives DEXs (Gharar Fahish)
    "HYPE": "Perpetual futures DEX dominant revenue (Gharar Fahish)",
    "INJ": "Orderbook & perpetual derivatives DEX infrastructure (Gharar Fahish)",
    "DYDX": "Perpetual derivatives exchange (Gharar Fahish)",
    "GMX": "Perpetual leverage trading DEX (Gharar Fahish)",
    "SNX": "Synthetic derivatives & perps protocol (Gharar Fahish)",
    "JUP": "Spot aggregator + heavy perpetuals/meme trading exposure (Stage-2 caveat)",
    "AERO": "DEX liquidity incentive gauge — verify fee composition",
    "UNI": "Spot AMM DEX — check v4 leverage/meme hooks & fee switch",
    "CAKE": "DEX + lottery/predictions/perpetuals (Maysir & Gharar)",
    "ASTER": "Perpetual futures DEX up to 1001x leverage & yield margin (Gharar Fahish)",
    "WLFI": "Interest-bearing lending/borrowing (WLFI Markets) & USD1 yield (Riba)",
    "WLD": "Biometric identity & WLD Vault yield caveats (Stage-2 exclusion)",
    # Centralized Exchange Tokens (futures/margin revenue dominance)
    "BNB": "Major exchange coin heavily backed by margin/futures revenue",
    "OKB": "Exchange token backed by derivatives/margin exchange revenue",
    "CRO": "Exchange token backed by margin/derivatives ecosystem",
    "BGB": "Exchange token backed by copy-trading/futures revenue",
    "KCS": "Exchange token backed by futures/margin revenue",
    "GT": "Exchange token backed by derivatives revenue",
    "LEO": "Exchange token (Bitfinex margin/derivatives)",
    "HTX": "Exchange token (futures/margin)",
    "MX": "Exchange token (futures/margin)",
}
# Remove placeholder "IP" manual entry so Story Protocol gets evaluated objectively if in Top-100
SHARIAH_EXCLUSION_MAP.pop("IP", None)
# Allow UNI/AERO through to Stage-2 evaluation? Safer to exclude CEX/Perps/Lending/Memes strictly; let UNI & JUP evaluate with explicit caveat flag if desired, or exclude JUP/AERO/UNI? Let's keep DEXs excluded only if explicitly perp/gambling, or exclude UNI too? Actually many strict Shariah boards pass pure spot AMMs with <33% haram pairs, while rejecting leverage perps. Let's mark DEX/high-caveat ones with explicit warnings rather than over-blacklisting, while keeping memes/lending/perps/CEX strictly excluded!
for _dx in ("AERO", "UNI"):
    SHARIAH_EXCLUSION_MAP.pop(_dx, None)

SUBSTRING_KEYWORD_BLACKLIST: tuple[str, ...] = (
    "inu", "pepe", "doge", "shib", "meme", "floki", "bonk",
    "trump", "casino", "futures", "leveraged",
)
WORD_BOUNDARY_KEYWORD_BLACKLIST: tuple[str, ...] = (
    "cat", "wif", "bet", "perp", "usd",
)
KEYWORD_BLACKLIST: tuple[str, ...] = SUBSTRING_KEYWORD_BLACKLIST + WORD_BOUNDARY_KEYWORD_BLACKLIST
_WORD_BOUNDARY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (kw, re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])"))
    for kw in WORD_BOUNDARY_KEYWORD_BLACKLIST
)
_KEYWORD_ALLOWLIST_SYMS: set[str] = {
    "UNI", "XRP", "TRX", "LTC", "BCH", "KAS", "ETC", "VET", "ICP", "GRT",
    "IMX", "STX", "INJ", "TON", "ADA", "S", "SEI", "APT", "FTM", "STRK", "ZK",
}


def classify_external_pre_screen(coin: dict[str, Any]) -> tuple[bool, str]:
    """Screen a Top-100 coin for non-stablecoin, non-wrapped, and Shariah exclusion rules."""
    sym = (coin.get("symbol") or "").upper()
    name = (coin.get("name") or "").lower()
    cid = (coin.get("id") or "").lower()
    price = float(coin.get("current_price") or 0.0)
    chg_24 = abs(float(coin.get("price_change_percentage_24h_in_currency") or coin.get("price_change_percentage_24h") or 0.0))
    chg_7 = abs(float(coin.get("price_change_percentage_7d_in_currency") or 0.0))

    if sym in STABLECOIN_SYMBOLS or (0.97 <= price <= 1.03 and chg_24 < 0.8 and chg_7 < 1.2):
        return False, "Stablecoin / Fiat-pegged excluded"
    if sym in WRAPPED_OR_STAKED_SYMBOLS or name.startswith("wrapped ") or name.startswith("staked ") or name.startswith("liquid staked"):
        return False, "Wrapped / Liquid Staked derivative excluded"
    if sym in SHARIAH_EXCLUSION_MAP:
        return False, SHARIAH_EXCLUSION_MAP[sym]

    combined = f"{sym.lower()} {cid} {name}"
    if sym not in _KEYWORD_ALLOWLIST_SYMS:
        for kw in SUBSTRING_KEYWORD_BLACKLIST:
            if kw in combined:
                return False, f"Keyword risk filter matched ('{kw}')"
        for kw, pat in _WORD_BOUNDARY_PATTERNS:
            if pat.search(combined):
                return False, f"Keyword risk filter matched ('{kw}')"

    return True, "Passes initial non-ribawi / non-meme pre-filter (requires Stage-2 Shariah audit)"


def fetch_binance_spot_symbols() -> set[str]:
    """Fetch active SPOT trading symbols on Binance."""
    urls = [
        "https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT",
        "https://api.binance.com/api/v3/exchangeInfo?permissions=SPOT",
    ]
    for url in urls:
        data = ms.http_get_json_resilient(url, timeout=12, max_retries=2)
        if isinstance(data, dict) and isinstance(data.get("symbols"), list):
            return {
                s["symbol"]
                for s in data["symbols"]
                if isinstance(s, dict) and s.get("status") == "TRADING" and s.get("quoteAsset") == "USDT"
            }
    return set()


def run_trend_breakout_asset_backtest(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    *,
    opens: list[float] | None = None,
    entry_slip_bps: float = 10.0,
    sl_slip_bps: float = 25.0,
    fee_bps: float = 12.5,
    donchian_days: int = 16,
    chandelier_days: int = 22,
    chandelier_atr_mult: float = 3.5,
    min_er20: float = 0.25,
    be_shield_atr: float = 1.7,
    max_initial_sl_pct: float = 20.0,
    max_breakout_pct: float = 20.0,
    cooldown_days: int = 1,
) -> dict[str, Any]:
    """Run causal single-asset TREND_BREAKOUT (Donchian + Chandelier + ER20 + BE + MaxSL/Anti-Climax) walk-forward backtest."""
    bt_engine_lbl = f"TREND_BREAKOUT_DONCHIAN{int(donchian_days)}_CH{float(chandelier_atr_mult):g}"
    n = len(closes)
    if n < 60 or len(highs) != n or len(lows) != n:
        return {
            "bt_engine": bt_engine_lbl,
            "bt_signals": 0,
            "bt_win_rate_pct": None,
            "bt_expectancy_pct": None,
            "bt_profit_factor": None,
            "bt_pvalue": None,
            "bt_regime_stable": False,
        }
    op_arr = opens if (opens is not None and len(opens) == n) else closes
    fee_side = max(0.0, float(fee_bps)) / 10000.0
    e_slip = max(0.0, float(entry_slip_bps)) / 10000.0
    s_slip = max(0.0, float(sl_slip_bps)) / 10000.0

    # Precompute ATR-14 (Wilder-like SMA/EMA causal) and Kaufman ER_20
    tr_list: list[float] = [highs[0] - lows[0]]
    for i in range(1, n):
        tr_list.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))
    atr_arr: list[float | None] = [None] * n
    if n >= 15:
        cur_atr = sum(tr_list[1:15]) / 14.0
        atr_arr[14] = cur_atr
        for i in range(15, n):
            cur_atr = (cur_atr * 13.0 + tr_list[i]) / 14.0
            atr_arr[i] = cur_atr

    rets: list[float] = []
    half_idx = n // 2
    first_half_rets: list[float] = []
    second_half_rets: list[float] = []

    in_pos = False
    entry_px = 0.0
    active_sl = 0.0
    atr_entry = 0.0
    high_since = 0.0
    entry_bar = 0
    cooldown_until = 0
    pending_entry = False

    start_i = max(donchian_days + 2, chandelier_days + 2, 25)
    for t in range(start_i, n):
        if pending_entry and not in_pos:
            raw_o = float(op_arr[t] or closes[t])
            atr_prev = atr_arr[t - 1]
            if raw_o > 0.0 and atr_prev and atr_prev > 0.0:
                entry_px = raw_o * (1.0 + e_slip)
                atr_entry = float(atr_prev)
                active_sl = max(0.0001, entry_px - chandelier_atr_mult * atr_entry)
                if max_initial_sl_pct > 0.0:
                    sl_floor = entry_px * (1.0 - float(max_initial_sl_pct) / 100.0)
                    if active_sl < sl_floor:
                        active_sl = sl_floor
                high_since = entry_px
                entry_bar = t
                in_pos = True
            pending_entry = False

        if in_pos:
            atr_v = float(atr_arr[t] or atr_entry)
            high_since = max(high_since, highs[t])
            hi_22 = max(highs[max(0, t - chandelier_days + 1) : t + 1])
            ref_hi = max(high_since, hi_22)
            ch_sl = ref_hi - chandelier_atr_mult * atr_v
            if ch_sl > active_sl:
                active_sl = ch_sl
            if be_shield_atr > 0.0 and high_since >= entry_px + be_shield_atr * atr_entry:
                active_sl = max(active_sl, entry_px * 1.002)
            if closes[t] <= active_sl:
                ex_px = closes[t] * (1.0 - s_slip)
                gross_r = (ex_px / entry_px) - 1.0
                net_r = ((1.0 + gross_r) * (1.0 - fee_side) / (1.0 + fee_side)) - 1.0
                ret_pct = net_r * 100.0
                rets.append(ret_pct)
                if entry_bar < half_idx:
                    first_half_rets.append(ret_pct)
                else:
                    second_half_rets.append(ret_pct)
                in_pos = False
                cooldown_until = t + max(0, int(cooldown_days))
            continue

        if t >= n - 1 or t < cooldown_until:
            continue
        atr_t = atr_arr[t]
        if not atr_t or atr_t <= 0.0:
            continue
        h20_prev = max(highs[t - donchian_days : t])
        if closes[t] <= h20_prev:
            continue
        if max_breakout_pct > 0.0 and h20_prev > 0.0:
            bo_ext_pct = ((closes[t] - h20_prev) / h20_prev) * 100.0
            if bo_ext_pct > float(max_breakout_pct):
                continue
        if min_er20 > 0.0:
            net20 = abs(closes[t] - closes[t - 20])
            path20 = sum(abs(closes[k] - closes[k - 1]) for k in range(t - 19, t + 1))
            er20 = (net20 / path20) if path20 > 1e-12 else 0.0
            if er20 < min_er20:
                continue
        pending_entry = True

    sigs = len(rets)
    if sigs == 0:
        return {
            "bt_engine": bt_engine_lbl,
            "bt_signals": 0,
            "bt_win_rate_pct": None,
            "bt_expectancy_pct": None,
            "bt_profit_factor": None,
            "bt_pvalue": None,
            "bt_regime_stable": False,
        }
    wr = round(sum(1 for r in rets if r > 0.0) / float(sigs) * 100.0, 1)
    ev = round(statistics.mean(rets), 2)
    wins_s = sum(r for r in rets if r > 0.0)
    loss_s = abs(sum(r for r in rets if r < 0.0))
    pf = round(wins_s / loss_s, 2) if loss_s > 0.0 else (9.99 if wins_s > 0.0 else 0.0)
    pval = None
    if sigs >= 4:
        sd = statistics.stdev(rets)
        if sd > 1e-9:
            t_stat = (statistics.mean(rets) / (sd / math.sqrt(sigs)))
            pval = round(0.5 * math.erfc(t_stat / math.sqrt(2.0)), 4)
    stable = bool(
        first_half_rets and second_half_rets
        and statistics.mean(first_half_rets) > 0.0
        and statistics.mean(second_half_rets) > 0.0
    )
    return {
        "bt_engine": bt_engine_lbl,
        "bt_signals": sigs,
        "bt_win_rate_pct": wr,
        "bt_expectancy_pct": ev,
        "bt_profit_factor": pf,
        "bt_pvalue": pval,
        "bt_regime_stable": stable,
    }


def evaluate_external_candidate(
    coin: dict[str, Any],
    binance_symbols: set[str],
    config: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Fetch >=365D history on Binance Spot and compute 1500D backtest + discovery score aligned to active engine."""
    sym = (coin.get("symbol") or "").upper()
    bsym = f"{sym}USDT"
    if binance_symbols and bsym not in binance_symbols:
        return None

    mcap = float(coin.get("market_cap") or 0.0)
    vol_24h = float(coin.get("total_volume") or 0.0)
    fdv = float(coin.get("fully_diluted_valuation") or 0.0)
    circ = float(coin.get("circulating_supply") or 0.0)
    max_sup = coin.get("max_supply")
    tot_sup = coin.get("total_supply")
    denom = float(max_sup or tot_sup or 0.0)
    circ_ratio = (circ / denom * 100.0) if denom > 0 and circ > 0 else None

    if mcap < 250_000_000 or vol_24h < 15_000_000:
        return None

    dummy_cache: dict[str, Any] = {}
    warnings: list[str] = []
    candles, ksrc = ms.fetch_binance_klines(bsym, "1d", 1500, dummy_cache, warnings)
    if len(candles) < 365:
        return None

    closed = candles[:-1] if len(candles) > 35 else candles
    opens = [float(c.get("open") or c["close"]) for c in closed]
    highs = [c["high"] for c in closed]
    lows = [c["low"] for c in closed]
    closes = [c["close"] for c in closed]

    rsi_series = ms.calc_rsi_series(closes, 14)
    rsi_1d = rsi_series[-1] if rsi_series else None
    zh = ms.calc_zscore_and_hurst(closes)
    adx_bbw = ms.calc_adx_and_bbw(highs, lows, closes)
    ttm_er = ms.calc_ttm_squeeze_and_kaufman_er(highs, lows, closes)
    cfg = config if config is not None else ms.DEFAULT_CONFIG
    use_trend_bt = bool(cfg.get("dual_engine_enabled", True)) and int(cfg.get("dip_sleeve_max_slots", 0)) == 0

    if use_trend_bt:
        bt = run_trend_breakout_asset_backtest(
            highs,
            lows,
            closes,
            opens=opens,
            entry_slip_bps=float(cfg.get("backtest_entry_slippage_bps", 10.0)),
            sl_slip_bps=float(cfg.get("backtest_sl_slippage_bps", 25.0)),
            fee_bps=float(cfg.get("paper_fee_bps", 12.5)),
            donchian_days=int(cfg.get("trend_donchian_days", 16)),
            chandelier_days=int(cfg.get("trend_chandelier_days", 22)),
            chandelier_atr_mult=float(cfg.get("trend_chandelier_atr_mult", 3.5)),
            min_er20=float(cfg.get("trend_min_kaufman_er20", 0.25)),
            be_shield_atr=float(cfg.get("trend_breakeven_shield_atr", 1.7)),
            max_initial_sl_pct=float(cfg.get("trend_max_initial_sl_pct", 20.0)),
            max_breakout_pct=float(cfg.get("trend_max_breakout_pct", 20.0)),
            cooldown_days=int(cfg.get("trend_exit_cooldown_days", 1)),
        )
    else:
        bt = ms.run_walk_forward_backtest(
            highs,
            lows,
            closes,
            opens=opens,
            entry_slip_bps=float(cfg.get("backtest_entry_slippage_bps", 10.0)),
            sl_slip_bps=float(cfg.get("backtest_sl_slippage_bps", 25.0)),
            fee_bps=float(cfg.get("paper_fee_bps", 12.5)),
        )

    # Compute Discovery Fitness Score (0..100) aligned to active engine (Trend-Breakout vs legacy Dip)
    emp_pts = 0.0
    ev = bt.get("bt_expectancy_pct")
    wr = bt.get("bt_win_rate_pct")
    pf = bt.get("bt_profit_factor")
    sigs = bt.get("bt_signals") or 0
    pv = bt.get("bt_pvalue")
    if use_trend_bt:
        if sigs >= 8:
            emp_pts += 8.0
        elif sigs >= 4:
            emp_pts += 4.0
        if ev is not None:
            emp_pts += 12.0 if ev >= 6.0 else (8.0 if ev >= 2.0 else (4.0 if ev > 0.0 else 0.0))
        if pf is not None:
            emp_pts += 7.0 if pf >= 2.0 else (4.0 if pf >= 1.35 else 0.0)
        if bt.get("bt_regime_stable"):
            emp_pts += 4.0
        if pv is not None and pv <= 0.25:
            emp_pts += 4.0
    else:
        if sigs >= 12:
            emp_pts += 8.0
        elif sigs >= 6:
            emp_pts += 4.0
        if ev is not None:
            emp_pts += 12.0 if ev >= 3.0 else (7.0 if ev > 0.0 else 0.0)
        if wr is not None:
            emp_pts += 7.0 if wr >= 55.0 else (4.0 if wr >= 50.0 else 0.0)
        if bt.get("bt_regime_stable"):
            emp_pts += 4.0
        if pv is not None and pv <= 0.25:
            emp_pts += 4.0

    tok_pts = 0.0
    if circ_ratio is not None:
        tok_pts += 12.0 if circ_ratio >= 75.0 else (8.5 if circ_ratio >= 55.0 else (4.5 if circ_ratio >= 40.0 else 1.5))
    else:
        tok_pts += 4.0
    tok_pts += 6.0 if max_sup else 2.5
    mcap_fdv = (mcap / fdv) if fdv > 0 else 0.0
    tok_pts += 7.0 if mcap_fdv >= 0.75 else (4.5 if mcap_fdv >= 0.50 else 1.5)

    vol_mcap_pct = (vol_24h / mcap * 100.0) if mcap > 0 else 0.0
    liq_pts = 10.0 if vol_mcap_pct >= 2.5 else (7.0 if vol_mcap_pct >= 1.2 else 3.5)
    liq_pts += 10.0 if len(candles) >= 1000 else (7.0 if len(candles) >= 730 else 4.0)

    tech_pts = 10.0
    if adx_bbw.get("falling_knife_risk"):
        tech_pts -= 5.0
    if use_trend_bt:
        er20_val = ttm_er.get("kaufman_er_20")
        if er20_val is not None and float(er20_val) >= 0.25:
            tech_pts += 5.0
        if zh.get("hurst_100d") is not None and zh["hurst_100d"] >= 0.50:
            tech_pts += 5.0
        elif zh.get("hurst_100d") is not None and zh["hurst_100d"] < 0.42:
            tech_pts -= 2.0
    else:
        if rsi_1d is not None and 28.0 <= rsi_1d <= 48.0:
            tech_pts += 6.0
        elif rsi_1d is not None and rsi_1d >= 65.0:
            tech_pts -= 4.0
        if zh.get("hurst_100d") is not None and zh["hurst_100d"] < 0.48:
            tech_pts += 4.0

    total_score = round(min(100.0, max(0.0, emp_pts + tok_pts + liq_pts + tech_pts)), 1)

    return {
        "symbol": sym,
        "name": coin.get("name"),
        "coingecko_id": coin.get("id"),
        "binance_symbol": bsym,
        "market_cap_rank": coin.get("market_cap_rank"),
        "price": candles[-1]["close"],
        "market_cap": mcap,
        "fdv": fdv,
        "volume_24h": vol_24h,
        "vol_mcap_pct": round(vol_mcap_pct, 2),
        "circ_ratio_pct": round(circ_ratio, 1) if circ_ratio is not None else None,
        "max_supply": max_sup,
        "history_bars_1d": len(candles),
        "rsi_1d_closed": round(rsi_1d, 2) if rsi_1d is not None else None,
        "zscore_50d": zh.get("zscore_50d"),
        "hurst_100d": zh.get("hurst_100d"),
        "kaufman_er_20": ttm_er.get("kaufman_er_20"),
        "adx_14": adx_bbw.get("adx_14"),
        "falling_knife_risk": adx_bbw.get("falling_knife_risk"),
        "bt_engine": bt.get("bt_engine", "DIP_REVERSION_3TRANCHE"),
        "bt_signals": sigs,
        "bt_win_rate_pct": wr,
        "bt_expectancy_pct": ev,
        "bt_profit_factor": pf,
        "bt_pvalue": pv,
        "bt_regime_stable": bt.get("bt_regime_stable"),
        "discovery_score": total_score,
        "shariah_pre_note": "Verify Stage-2 Shariah compliance before adding to UNIVERSE",
    }


def apply_auto_universe_update(
    current_universe: list[dict[str, Any]],
    evaluated_candidates: list[dict[str, Any]],
    top125_coins: list[dict[str, Any]],
    watchlist: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    tokocrypto_supported: set[str] | None = None,
    registry_path: Path | None = None,
    now_str: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Automatically prune dropped (>Top-125) non-open coins and add qualified Top-100 coins to UNIVERSE."""
    cfg = config or ms.DEFAULT_CONFIG
    enabled = bool(cfg.get("auto_update_universe_enabled", True))
    min_score = float(cfg.get("auto_universe_min_score", 65.0))
    max_size = max(10, int(cfg.get("auto_universe_max_size", 35)))
    prune_rank = max(100, int(cfg.get("auto_universe_prune_rank", 125)))
    ts_str = now_str or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    open_syms = {
        str(p.get("symbol") or "").upper().strip()
        for p in ((watchlist or {}).get("positions") or [])
        if p.get("status") in open_statuses and not p.get("closed_at")
    }

    rank_by_sym: dict[str, int] = {}
    rank_by_id: dict[str, int] = {}
    for c in top125_coins or []:
        if not isinstance(c, dict):
            continue
        rk = c.get("market_cap_rank")
        if rk is None:
            continue
        rk_i = int(rk)
        s = str(c.get("symbol") or "").upper().strip()
        cid = str(c.get("id") or "").lower().strip()
        if s and s not in rank_by_sym:
            rank_by_sym[s] = rk_i
        if cid and cid not in rank_by_id:
            rank_by_id[cid] = rk_i

    has_rank_snapshot = len(rank_by_sym) >= 50
    before_count = len(current_universe)
    updated_list: list[dict[str, Any]] = []
    pruned: list[dict[str, Any]] = []
    kept_protected_open: list[str] = []

    for u in current_universe:
        sym = str(u.get("symbol") or "").upper().strip()
        cid = str(u.get("coingecko_id") or "").lower().strip()
        if u.get("benchmark") or sym in {"BTC", "ETH"}:
            updated_list.append(dict(u))
            continue
        rk_now = rank_by_id.get(cid) if cid in rank_by_id else rank_by_sym.get(sym)
        dropped_below_buffer = has_rank_snapshot and (rk_now is None or rk_now > prune_rank)
        if enabled and dropped_below_buffer:
            if sym in open_syms:
                kept_protected_open.append(sym)
                updated_list.append(dict(u))
            else:
                pruned.append(
                    {
                        "symbol": sym,
                        "name": u.get("name") or sym,
                        "rank": rk_now,
                        "reason": (
                            f"Jatuh keluar Top-{prune_rank} CoinGecko (#{rk_now})"
                            if rk_now is not None
                            else f"Keluar dari Top-{prune_rank} CoinGecko"
                        ),
                    }
                )
        else:
            updated_list.append(dict(u))

    existing_syms = {str(u.get("symbol") or "").upper() for u in updated_list}
    existing_ids = {str(u.get("coingecko_id") or "").lower() for u in updated_list}
    added: list[dict[str, Any]] = []
    skipped_low_score: list[dict[str, Any]] = []

    if enabled:
        for cand in evaluated_candidates or []:
            sym = str(cand.get("symbol") or "").upper().strip()
            cid = str(cand.get("coingecko_id") or "").lower().strip()
            if not sym or not cid or sym in existing_syms or cid in existing_ids:
                continue
            sc = float(cand.get("discovery_score") or 0.0)
            ev = cand.get("bt_expectancy_pct")
            bars = int(cand.get("history_bars_1d") or 0)
            rk = int(cand.get("market_cap_rank") or 999)
            if rk > 100 or bars < 365:
                continue
            if sc < min_score or (ev is not None and float(ev) < 0.0):
                skipped_low_score.append({"symbol": sym, "rank": rk, "score": sc, "ev": ev})
                continue
            if len(updated_list) >= max_size:
                skipped_low_score.append({"symbol": sym, "rank": rk, "score": sc, "ev": ev, "reason": "max_universe_size"})
                continue

            excluded_tko = {str(s).upper() for s in (cfg.get("tokocrypto_excluded_symbols") or ["ZEC"])}
            tko_ok = (sym not in excluded_tko) and (bool(sym in tokocrypto_supported) if tokocrypto_supported is not None else True)
            if not tko_ok and bool(cfg.get("tokocrypto_only_universe", True)):
                skipped_low_score.append({"symbol": sym, "rank": rk, "score": sc, "ev": ev, "reason": "not_listed_tokocrypto_indonesia"})
                continue
            new_entry = {
                "symbol": sym,
                "name": str(cand.get("name") or sym),
                "coingecko_id": cid,
                "binance_symbol": str(cand.get("binance_symbol") or f"{sym}USDT").upper(),
                "category": "Auto-Discovered Top-100 Utility",
                "shariah_tier": "TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT",
                "llama_chain_names": [],
                "llama_fee_slugs": [],
                "github_repo": "",
                "benchmark": False,
                "shariah_note": (
                    f"CoinGecko #{rk}. Auto-added via Monthly Top-100 Discovery ({ts_str[:10]}, "
                    f"Score {sc}/100, non-ribawi/non-meme pre-screened; review Stage-2 opsional)."
                ),
                "auto_added_at": ts_str[:10],
                "discovery_score": sc,
            }
            updated_list.append(new_entry)
            existing_syms.add(sym)
            existing_ids.add(cid)
            added.append(
                {
                    "symbol": sym,
                    "name": new_entry["name"],
                    "rank": rk,
                    "discovery_score": sc,
                    "bt_expectancy_pct": ev,
                    "bt_win_rate_pct": cand.get("bt_win_rate_pct"),
                    "history_bars_1d": bars,
                    "tokocrypto_supported": tko_ok,
                    "reason": f"Top-100 (#{rk}) · Score {sc}/100 >= {min_score:.0f} · Binance Spot >=365D",
                }
            )

    summary = {
        "enabled": enabled,
        "dry_run": dry_run,
        "updated_at": ts_str,
        "month_tag": ts_str[:7],
        "min_score_threshold": min_score,
        "max_universe_size": max_size,
        "prune_rank_buffer": prune_rank,
        "universe_count_before": before_count,
        "universe_count_after": len(updated_list),
        "added_count": len(added),
        "pruned_count": len(pruned),
        "added": added,
        "pruned": pruned,
        "kept_protected_open": kept_protected_open,
        "skipped_candidates_count": len(skipped_low_score),
    }

    if enabled and not dry_run:
        reg_path = registry_path or ms.UNIVERSE_REGISTRY_PATH
        reg_payload = {
            "version": ms.SCANNER_VERSION,
            "updated_at": ts_str,
            "last_monthly_rebalance": summary,
            "assets": updated_list,
        }
        ms.save_json(reg_path, reg_payload, backup=True)
        if registry_path is None:
            ms.reload_universe(reg_path)

    return summary


def run_discovery(auto_update: bool | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Scan CoinGecko Top-100 outside UNIVERSE, auto-update UNIVERSE registry, and write DISCOVERY_RADAR.md."""
    now_str = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    ms.reload_universe()
    universe_syms = {u["symbol"].upper() for u in ms.UNIVERSE}
    universe_ids = {u["coingecko_id"].lower() for u in ms.UNIVERSE}

    top125 = ms.http_get_json_resilient(
        "https://api.coingecko.com/api/v3/coins/markets"
        "?vs_currency=usd&order=market_cap_desc&per_page=125&page=1&sparkline=false"
        "&price_change_percentage=24h,7d,30d",
        timeout=15,
        max_retries=3,
    )
    if not isinstance(top125, list):
        raise RuntimeError("Failed to fetch CoinGecko Top-100/125 markets.")

    top100 = [c for c in top125 if isinstance(c, dict) and int(c.get("market_cap_rank") or 999) <= 100]
    binance_spot = fetch_binance_spot_symbols()
    tko_supported: set[str] | None = None
    try:
        import tokocrypto_sync

        tko_supported = tokocrypto_sync.fetch_supported_usdt_symbols(timeout=6)
    except Exception:
        tko_supported = None

    pre_screened: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for coin in top100:
        sym = (coin.get("symbol") or "").upper()
        cid = (coin.get("id") or "").lower()
        if sym in universe_syms or cid in universe_ids:
            continue
        ok, reason = classify_external_pre_screen(coin)
        if not ok:
            excluded.append({"symbol": sym, "rank": coin.get("market_cap_rank"), "reason": reason})
            continue
        if binance_spot and f"{sym}USDT" not in binance_spot:
            excluded.append({"symbol": sym, "rank": coin.get("market_cap_rank"), "reason": "No active Binance SPOT USDT pair"})
            continue
        pre_screened.append(coin)

    config = ms.load_scanner_config()
    if auto_update is not None:
        config["auto_update_universe_enabled"] = bool(auto_update)

    evaluated: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(evaluate_external_candidate, c, binance_spot, config) for c in pre_screened]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            if res is not None:
                evaluated.append(res)

    evaluated.sort(
        key=lambda x: (x["discovery_score"], x.get("bt_expectancy_pct") or -99.0, -(x.get("bt_pvalue") or 1.0)),
        reverse=True,
    )
    top_candidates = evaluated[:10]
    universe_drift = ms.audit_universe_drift(top100, ms.UNIVERSE, top_candidates)
    watchlist = ms.load_json(ms.WATCHLIST_PATH, {"positions": []})
    universe_update = apply_auto_universe_update(
        current_universe=list(ms.UNIVERSE),
        evaluated_candidates=evaluated,
        top125_coins=top125,
        watchlist=watchlist,
        config=config,
        tokocrypto_supported=tko_supported,
        now_str=now_str,
        dry_run=dry_run,
    )

    added_rows = universe_update.get("added") or []
    pruned_rows = universe_update.get("pruned") or []
    prot_rows = universe_update.get("kept_protected_open") or []

    lines = [
        "# Monthly Discovery Radar & Auto-Universe Rebalance (CoinGecko Top-100)",
        "",
        f"**Last Scanned:** `{now_str}`  ",
        f"**UNIVERSE:** `{universe_update['universe_count_before']}` → **`{universe_update['universe_count_after']}`** aset (`+{len(added_rows)}` masuk / `-{len(pruned_rows)}` keluar) | **Top-100 Pre-Excluded:** `{len(excluded)}` | **Qualified Binance Spot >=365D Evaluated:** `{len(evaluated)}`  ",
        "",
        "## Auto-Universe Update Summary",
        "",
        f"- **Status:** `{'DRY_RUN' if dry_run else ('AUTO_UPDATED' if universe_update['enabled'] else 'DISABLED')}` | Ambang Skor `>= {universe_update['min_score_threshold']}/100` | Maks Kapasitas `{universe_update['max_universe_size']}` koin | Buffer Prune `> #{universe_update['prune_rank_buffer']}`",
    ]
    if added_rows:
        lines.append(
            "- **Koin Baru Masuk UNIVERSE (`+" + str(len(added_rows)) + "`):** "
            + ", ".join(
                f"**`{a['symbol']}`** (#{a['rank']}, {a['discovery_score']}/100, {'TKO ✅' if a.get('tokocrypto_supported') else 'Non-TKO ⚠️'})"
                for a in added_rows
            )
        )
    else:
        lines.append("- **Koin Baru Masuk UNIVERSE (`+0`):** Tidak ada kandidat baru yang melampaui ambang kualitas bulan ini.")
    if pruned_rows:
        lines.append(
            "- **Koin Keluar / Pruned (`-" + str(len(pruned_rows)) + "`):** "
            + ", ".join(f"`{p['symbol']}` ({p['reason']})" for p in pruned_rows)
        )
    else:
        lines.append("- **Koin Keluar / Pruned (`-0`):** Seluruh koin aktif masih bertahan di dalam Top-125 CoinGecko.")
    if prot_rows:
        lines.append(f"- **Dilindungi (Posisi Masih Terbuka):** `{', '.join(prot_rows)}`")

    lines.extend([
        "",
        "> Catatan: Proses ini **tidak mengubah `watchlist_state.json` atau `paper_wallet.json`** dan melindungi semua posisi terbuka dari pruning otomatis.",
        "",
        "## Top-10 External Candidates (Sorted by Discovery Fitness Score)",
        "",
        "| Rank | Aset (MCap#) | Harga Spot | Hist 1D | Circ% / Cap | 1500D Sigs / WR / EV | raw p / Stable | Score |",
        "| :---: | :--- | ---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for idx, c in enumerate(top_candidates, start=1):
        cap_tag = "Cap" if c.get("max_supply") else "Uncap"
        circ_s = f"{c['circ_ratio_pct']}%" if c.get("circ_ratio_pct") is not None else "N/A"
        ev_s = f"{c['bt_expectancy_pct']:+.2f}%" if c.get("bt_expectancy_pct") is not None else "N/A"
        wr_s = f"{c['bt_win_rate_pct']}%" if c.get("bt_win_rate_pct") is not None else "N/A"
        lines.append(
            f"| #{idx} | **{c['symbol']}** ({c['name']}, #{c['market_cap_rank']}) | {ms.fmt_price(c['price'])} | "
            f"{c['history_bars_1d']}d | {circ_s} / {cap_tag} | {c['bt_signals']} / {wr_s} / {ev_s} | "
            f"{c['bt_pvalue']} / {c['bt_regime_stable']} | **{c['discovery_score']}/100** |"
        )

    lines.extend(["", "## Universe Drift Audit (Active UNIVERSE vs CoinGecko Top-100)", ""])
    dropped = universe_drift.get("dropped_from_top100") or []
    weak_rank = universe_drift.get("weak_rank_warning") or []
    replacements = universe_drift.get("replacement_candidates") or []
    if dropped:
        lines.append(
            "- **Keluar Top-100 CoinGecko (Zona Monitoring / Prune >#125):** "
            + ", ".join(f"`{d['symbol']}` ({d.get('market_cap_rank') or 'Out'})" for d in dropped)
        )
    else:
        lines.append("- **Status Top-100 UNIVERSE:** Seluruh aset aktif non-benchmark masih berada di CoinGecko Top-100.")
    if weak_rank:
        lines.append(
            "- **Zona Peringatan Rank (#85–#100):** "
            + ", ".join(f"`{w['symbol']}` (#{w['market_cap_rank']})" for w in weak_rank)
        )
    if replacements:
        lines.append(
            "- **Kandidat Pengganti Eksternal (Discovery >=70):** "
            + ", ".join(f"`{r['symbol']}` (#{r['market_cap_rank']}, {r['discovery_score']}/100)" for r in replacements)
        )

    lines.extend(["", "## Filter Log (Excluded from CoinGecko Top-100)", ""])
    for ex in excluded[:35]:
        lines.append(f"- **#{ex.get('rank')} {ex['symbol']}:** {ex['reason']}")

    payload = {
        "generated_at": now_str,
        "universe_count": len(ms.UNIVERSE),
        "excluded_count": len(excluded),
        "evaluated_count": len(evaluated),
        "universe_drift": universe_drift,
        "universe_update": universe_update,
        "top_candidates": top_candidates,
        "all_evaluated": evaluated,
        "excluded_sample": excluded[:40],
    }
    if not dry_run:
        ms.atomic_write_text(DISCOVERY_MD_PATH, "\n".join(lines) + "\n")
        ms.save_json(DISCOVERY_JSON_PATH, payload)

    print(f"# MONTHLY DISCOVERY RADAR ({now_str})")
    print(
        f"Evaluated {len(evaluated)} eligible external assets (excluded {len(excluded)}) | "
        f"UNIVERSE: {universe_update['universe_count_before']} -> {universe_update['universe_count_after']} "
        f"(+{len(added_rows)} added, -{len(pruned_rows)} pruned)"
    )
    if added_rows:
        print("  ADDED : " + ", ".join(f"{a['symbol']}(#{a['rank']}, {a['discovery_score']}/100)" for a in added_rows))
    if pruned_rows:
        print("  PRUNED: " + ", ".join(f"{p['symbol']}({p['reason']})" for p in pruned_rows))
    for idx, c in enumerate(top_candidates, start=1):
        print(
            f"{idx}. {c['symbol']} (#{c['market_cap_rank']}) | Score {c['discovery_score']}/100 | "
            f"{c['history_bars_1d']}d | {c['bt_signals']} sigs WR {c['bt_win_rate_pct']}% EV {c['bt_expectancy_pct']}% p={c['bt_pvalue']} | Circ {c['circ_ratio_pct']}%"
        )
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Monthly Top-100 Discovery Radar & Auto-Universe Rebalance")
    parser.add_argument("--dry-run", action="store_true", help="Preview discovery & universe changes without writing files")
    parser.add_argument("--no-auto-update", action="store_true", help="Run discovery report without modifying universe_registry.json")
    cli_args = parser.parse_args()
    run_discovery(auto_update=(False if cli_args.no_auto_update else None), dry_run=cli_args.dry_run)
