#!/usr/bin/env python3
"""Monthly Discovery Radar — External Universe Screener (Top-100 CoinGecko + Binance Spot).

Scans candidates OUTSIDE `market_scanner.UNIVERSE`, filters out stablecoins, wrapped/LSD tokens,
memes, ribawi lending/yield protocols, derivatives/perp DEXs, gambling tokens, and centralized
exchange tokens, then runs 1500D 3-tranche purged backtests & tokenomics checks without
modifying daily watchlist_state.json, paper_wallet.json, or api_cache.json.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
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


def evaluate_external_candidate(
    coin: dict[str, Any],
    binance_symbols: set[str],
    config: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Fetch >=365D history on Binance Spot and compute 1500D backtest + discovery score."""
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
    cfg = config if config is not None else ms.DEFAULT_CONFIG
    bt = ms.run_walk_forward_backtest(
        highs,
        lows,
        closes,
        opens=opens,
        entry_slip_bps=float(cfg.get("backtest_entry_slippage_bps", 10.0)),
        sl_slip_bps=float(cfg.get("backtest_sl_slippage_bps", 25.0)),
        fee_bps=float(cfg.get("paper_fee_bps", 12.5)),
    )

    # Compute Discovery Fitness Score (0..100)
    emp_pts = 0.0
    ev = bt.get("bt_expectancy_pct")
    wr = bt.get("bt_win_rate_pct")
    sigs = bt.get("bt_signals") or 0
    pv = bt.get("bt_pvalue")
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
        "adx_14": adx_bbw.get("adx_14"),
        "falling_knife_risk": adx_bbw.get("falling_knife_risk"),
        "bt_signals": sigs,
        "bt_win_rate_pct": wr,
        "bt_expectancy_pct": ev,
        "bt_pvalue": pv,
        "bt_regime_stable": bt.get("bt_regime_stable"),
        "discovery_score": total_score,
        "shariah_pre_note": "Verify Stage-2 Shariah compliance before adding to UNIVERSE",
    }


def run_discovery() -> dict[str, Any]:
    """Scan CoinGecko Top-100 outside UNIVERSE and write DISCOVERY_RADAR.md + discovery_latest.json."""
    now_str = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    universe_syms = {u["symbol"].upper() for u in ms.UNIVERSE}
    universe_ids = {u["coingecko_id"].lower() for u in ms.UNIVERSE}

    top100 = ms.http_get_json_resilient(
        "https://api.coingecko.com/api/v3/coins/markets"
        "?vs_currency=usd&order=market_cap_desc&per_page=100&page=1&sparkline=false"
        "&price_change_percentage=24h,7d,30d",
        timeout=15,
        max_retries=3,
    )
    if not isinstance(top100, list):
        raise RuntimeError("Failed to fetch CoinGecko Top-100 markets.")

    binance_spot = fetch_binance_spot_symbols()

    pre_screened: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for coin in top100:
        if not isinstance(coin, dict):
            continue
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

    config = ms.load_config()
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

    lines = [
        "# Monthly Discovery Radar — External Candidates Outside UNIVERSE",
        "",
        f"**Last Scanned:** `{now_str}`  ",
        f"**Universe Excluded:** `{len(ms.UNIVERSE)}` active core assets | **Top-100 Pre-Excluded:** `{len(excluded)}` | **Qualified Binance Spot >=365D Evaluated:** `{len(evaluated)}`  ",
        "",
        "> Catatan: Laporan ini **tidak mengubah `watchlist_state.json`, `paper_wallet.json`, atau `api_cache.json`**. Kandidat terbaik di bawah ini perlu verifikasi Syariah Stage-2 sebelum dimasukkan ke `UNIVERSE`.",
        "",
        "## Top-10 External Candidates (Sorted by Discovery Fitness Score)",
        "",
        "| Rank | Aset (MCap#) | Harga Spot | Hist 1D | Circ% / Cap | 1500D Sigs / WR / EV | raw p / Stable | Score |",
        "| :---: | :--- | ---: | :---: | :---: | :---: | :---: | :---: |",
    ]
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
            "- **Keluar Top-100 CoinGecko (Kandidat Prune):** "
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

    ms.atomic_write_text(DISCOVERY_MD_PATH, "\n".join(lines) + "\n")
    payload = {
        "generated_at": now_str,
        "universe_count": len(ms.UNIVERSE),
        "excluded_count": len(excluded),
        "evaluated_count": len(evaluated),
        "universe_drift": universe_drift,
        "top_candidates": top_candidates,
        "all_evaluated": evaluated,
        "excluded_sample": excluded[:40],
    }
    ms.save_json(DISCOVERY_JSON_PATH, payload)

    print(f"# MONTHLY DISCOVERY RADAR ({now_str})")
    print(f"Evaluated {len(evaluated)} eligible external assets (excluded {len(excluded)} stablecoins/memes/ribawi/perps/no-spot).")
    for idx, c in enumerate(top_candidates, start=1):
        print(
            f"{idx}. {c['symbol']} (#{c['market_cap_rank']}) | Score {c['discovery_score']}/100 | "
            f"{c['history_bars_1d']}d | {c['bt_signals']} sigs WR {c['bt_win_rate_pct']}% EV {c['bt_expectancy_pct']}% p={c['bt_pvalue']} | Circ {c['circ_ratio_pct']}%"
        )
    return payload


if __name__ == "__main__":
    run_discovery()
