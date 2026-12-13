"""Quant Science v12.10 — Skenario A: Tokocrypto Read-Only Portfolio Sync & Real-vs-Paper Tracker.

Zero-dependency Pure Python stdlib module for Indonesian OJK-regulated spot trading (Tokocrypto USDT):
  1. TokocryptoReadOnlyClient: HMAC-SHA256 signed GET /open/v1/account/spot & GET /open/v1/orders
     - Strictly READ-ONLY (never calls POST/DELETE order or withdrawal endpoints)
     - Automatically audits `canWithdraw` and `canTrade` permissions and raises security warnings
  2. Dual-Ledger State (`state/real_money_wallet.json`, gitignored):
     - Supports both automated Tokocrypto Read-Only sync AND manual fallback (`--log-real-trade`)
  3. PMK 50/2025 Indonesia Crypto Tax & Slippage Reconciliation:
     - Models PPh Pasal 22 Final (0.21%) + PPN Crypto (0%) + Exchange Fee (default 0.15%)
     - Computes exact Real-vs-Paper ROI gap and realized execution slippage (bps)
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import os
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USER_AGENT = "DailyCryptoSpotAnalyst/12.10 (ReadOnlySync)"
TOKOCRYPTO_BASE_URL = "https://www.tokocrypto.com"
STABLE_QUOTE_ASSETS = {"USDT", "USDC", "BUSD", "FDUSD"}
IDR_QUOTE_ASSETS = {"IDR", "BIDR"}


def fetch_live_usdt_idr_rate(timeout: int = 5) -> float | None:
    """Fetch live USDT/IDR exchange rate from Tokocrypto public depth (fallback Binance spot)."""
    urls = [
        ("tokocrypto", f"{TOKOCRYPTO_BASE_URL}/open/v1/market/depth?symbol=USDT_IDR&limit=1"),
        ("binance", "https://api.binance.com/api/v3/ticker/price?symbol=USDTIDR"),
    ]
    for kind, url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            px = 0.0
            if kind == "tokocrypto":
                dd = data.get("data") or {}
                bids = dd.get("bids") or []
                asks = dd.get("asks") or []
                if bids and asks:
                    px = (float(bids[0][0]) + float(asks[0][0])) / 2.0
                elif bids:
                    px = float(bids[0][0])
            else:
                px = float(data.get("price") or 0.0)
            if 10000.0 <= px <= 35000.0:
                return round(px, 2)
        except Exception:
            continue
    return None


def fetch_supported_quote_symbols(timeout: int = 5) -> dict[str, set[str]] | None:
    """Fetch spot-tradable _USDT and _IDR/_BIDR base symbols from Tokocrypto /open/v1/common/symbols in one call."""
    url = f"{TOKOCRYPTO_BASE_URL}/open/v1/common/symbols"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        rows = (payload.get("data") or {}).get("list") or []
        usdt_supported: set[str] = set()
        idr_supported: set[str] = set()
        for r in rows:
            if not isinstance(r, dict):
                continue
            if r.get("spotTradingEnable") is False:
                continue
            quote = str(r.get("quoteAsset") or "").upper().strip()
            base = str(r.get("baseAsset") or "").upper().strip()
            if not base:
                continue
            if quote == "USDT":
                usdt_supported.add(base)
            elif quote in IDR_QUOTE_ASSETS:
                idr_supported.add(base)
        if len(usdt_supported) < 20:
            return None
        return {"USDT": usdt_supported, "IDR": idr_supported}
    except Exception:
        return None


def fetch_supported_usdt_symbols(timeout: int = 5) -> set[str] | None:
    """Fetch spot-tradable _USDT base symbols from Tokocrypto public /open/v1/common/symbols."""
    res = fetch_supported_quote_symbols(timeout=timeout)
    return res["USDT"] if res else None


def fetch_supported_idr_symbols(timeout: int = 5) -> set[str] | None:
    """Fetch spot-tradable _IDR/_BIDR base symbols from Tokocrypto public /open/v1/common/symbols."""
    res = fetch_supported_quote_symbols(timeout=timeout)
    return res["IDR"] if res else None


def compute_tokocrypto_pair_availability(
    universe_symbols: set[str] | list[str] | tuple[str, ...],
    timeout: int = 5,
) -> tuple[set[str] | None, set[str] | None]:
    """Return (unsupported_usdt_symbols, supported_idr_symbols) for universe_symbols in one API call."""
    res = fetch_supported_quote_symbols(timeout=timeout)
    if res is None:
        return None, None
    usdt_sup = res["USDT"]
    idr_sup = res["IDR"]
    cleaned = {str(s).upper().strip() for s in universe_symbols if str(s).strip()}
    unsupp_usdt = {s for s in cleaned if s not in usdt_sup}
    supp_idr = {s for s in cleaned if s in idr_sup}
    return unsupp_usdt, supp_idr


def compute_tokocrypto_unsupported_symbols(
    universe_symbols: set[str] | list[str] | tuple[str, ...],
    timeout: int = 5,
) -> set[str] | None:
    """Return subset of universe_symbols lacking spot _USDT support on Tokocrypto (or None offline)."""
    supported = fetch_supported_usdt_symbols(timeout=timeout)
    if supported is None:
        return None
    return {str(s).upper().strip() for s in universe_symbols if str(s).strip() and str(s).upper().strip() not in supported}


def fetch_live_spot_prices(symbols: set[str] | list[str] | None = None, timeout: int = 6) -> dict[str, float]:
    """Fetch live USDT spot ticker prices from Binance public REST for requested symbols (fails gracefully offline)."""
    wanted = {str(s).upper().strip() for s in (symbols or []) if s}
    try:
        req = urllib.request.Request(
            "https://api.binance.com/api/v3/ticker/price",
            headers={"User-Agent": USER_AGENT},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            rows = json.loads(resp.read().decode("utf-8"))
        out: dict[str, float] = {}
        for item in rows or []:
            bsym = str(item.get("symbol") or "").upper()
            if not bsym.endswith("USDT"):
                continue
            base = bsym[:-4]
            if wanted and base not in wanted:
                continue
            px = float(item.get("price") or 0.0)
            if px > 0.0:
                out[base] = px
        return out
    except Exception:
        return {}


class TokocryptoAPIError(RuntimeError):
    """Raised when Tokocrypto Read-Only API returns an HTTP or business error."""


class TokocryptoReadOnlyClient:
    """Strictly Read-Only HMAC-SHA256 REST client for Tokocrypto Spot API."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TOKOCRYPTO_BASE_URL,
        timeout: int = 10,
        recv_window: int = 5000,
    ) -> None:
        self.api_key = str(api_key or "").strip()
        self.api_secret = str(api_secret or "").strip()
        self.base_url = str(base_url or TOKOCRYPTO_BASE_URL).rstrip("/")
        self.timeout = int(timeout)
        self.recv_window = min(60000, max(1000, int(recv_window)))

    @staticmethod
    def sign_params(params: dict[str, Any], secret_key: str) -> tuple[str, str]:
        """Build URL-encoded query string and return (signed_query, hex_signature)."""
        pairs = [(str(k), str(v)) for k, v in params.items() if v is not None]
        query = urllib.parse.urlencode(pairs)
        sig = hmac.new(
            secret_key.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return f"{query}&signature={sig}" if query else f"signature={sig}", sig

    def _signed_get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.api_key or not self.api_secret:
            raise TokocryptoAPIError("API key/secret Tokocrypto kosong.")
        req_params: dict[str, Any] = dict(params or {})
        req_params["recvWindow"] = self.recv_window
        req_params["timestamp"] = int(time.time() * 1000)
        signed_query, _ = self.sign_params(req_params, self.api_secret)
        url = f"{self.base_url}{endpoint}?{signed_query}"
        req = urllib.request.Request(
            url,
            headers={
                "X-MBX-APIKEY": self.api_key,
                "User-Agent": USER_AGENT,
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="ignore")[:300]
            except Exception:
                pass
            raise TokocryptoAPIError(f"HTTP {exc.code} pada {endpoint}: {body}") from exc
        except Exception as exc:
            raise TokocryptoAPIError(f"Gagal terhubung ke {endpoint}: {exc}") from exc

        try:
            payload = json.loads(raw)
        except Exception as exc:
            raise TokocryptoAPIError(f"Respons JSON tidak valid dari {endpoint}: {exc}") from exc

        code = payload.get("code")
        if code not in (0, "0", None):
            raise TokocryptoAPIError(f"Tokocrypto API code={code}: {payload.get('msg')}")
        return payload

    def get_spot_account(self) -> dict[str, Any]:
        """Fetch GET /open/v1/account/spot (balances + permission flags)."""
        payload = self._signed_get("/open/v1/account/spot")
        data = payload.get("data") or {}
        raw_assets = data.get("accountAssets") or data.get("balances") or []
        assets: list[dict[str, Any]] = []
        for item in raw_assets:
            sym = str(item.get("asset") or "").upper().strip()
            free_q = float(item.get("free") or 0.0)
            locked_q = float(item.get("locked") or 0.0)
            tot_q = free_q + locked_q
            if sym and tot_q > 0.0:
                assets.append(
                    {
                        "asset": sym,
                        "free": free_q,
                        "locked": locked_q,
                        "total": tot_q,
                    }
                )
        return {
            "can_trade": bool(int(data.get("canTrade") or 0)),
            "can_withdraw": bool(int(data.get("canWithdraw") or 0)),
            "can_deposit": bool(int(data.get("canDeposit") or 0)),
            "maker_commission_bps": float(data.get("makerCommission") or 0.0),
            "taker_commission_bps": float(data.get("takerCommission") or 0.0),
            "assets": assets,
            "timestamp_ms": payload.get("timestamp"),
        }

    def get_order_trades(
        self,
        symbol_pair: str,
        start_time_ms: int | None = None,
        limit: int = 50,
    ) -> dict[str, dict[str, Any]]:
        """Fetch GET /open/v1/orders/trades aggregated by orderId for exact fees, PPh22 tax, and USDT/IDR rate."""
        params: dict[str, Any] = {
            "symbol": symbol_pair.upper(),
            "limit": max(1, min(100, int(limit))),
        }
        if start_time_ms is not None:
            params["startTime"] = int(start_time_ms)
        try:
            payload = self._signed_get("/open/v1/orders/trades", params=params)
        except Exception:
            return {}
        data = payload.get("data") or {}
        rows = data.get("list") if isinstance(data, dict) else (data or [])
        parts = symbol_pair.upper().split("_")
        quote_part = parts[1] if len(parts) > 1 else "USDT"
        by_order: dict[str, dict[str, Any]] = {}
        for tr in rows or []:
            if not isinstance(tr, dict):
                continue
            oid = str(tr.get("orderId") or "").strip()
            if not oid:
                continue
            agg = by_order.setdefault(
                oid,
                {
                    "quote_qty": 0.0,
                    "quote_fee": 0.0,
                    "total_fee_idr": 0.0,
                    "quote_fee_idr": 0.0,
                    "tax_amount": 0.0,
                    "usdt_idr_price": 0.0,
                    "commission_asset": "",
                },
            )
            q_qty = float(tr.get("quoteQty") or 0.0)
            px = float(tr.get("price") or 0.0)
            comm = float(tr.get("commission") or 0.0)
            comm_idr = float(tr.get("commissionInIDR") or 0.0)
            tax_amt = float(tr.get("taxAmount") or 0.0)
            cfx_amt = float(tr.get("cfxFee") or 0.0)
            ext_amt = float(tr.get("extraFee") or 0.0)
            c_asset = str(tr.get("commissionAsset") or "").upper()
            u_idr = float(tr.get("usdtIdrPrice") or 0.0)
            agg["quote_qty"] += q_qty
            agg["tax_amount"] += tax_amt
            agg["commission_asset"] = c_asset or agg["commission_asset"]
            if u_idr > 0.0:
                agg["usdt_idr_price"] = u_idr
            if c_asset == quote_part or (quote_part in IDR_QUOTE_ASSETS and c_asset in IDR_QUOTE_ASSETS):
                q_fee = comm + cfx_amt + ext_amt
                agg["quote_fee"] += q_fee
                if quote_part in IDR_QUOTE_ASSETS:
                    agg["quote_fee_idr"] += q_fee
                    agg["total_fee_idr"] += q_fee
                elif u_idr > 0.0:
                    agg["quote_fee_idr"] += q_fee * u_idr
                    agg["total_fee_idr"] += q_fee * u_idr
            else:
                # Fee deducted in base asset (e.g. BTC on BUY): does not reduce quote cash proceeds
                if quote_part in IDR_QUOTE_ASSETS:
                    base_extra_idr = (cfx_amt + ext_amt) * px
                    agg["total_fee_idr"] += (comm_idr if comm_idr > 0.0 else comm * px) + base_extra_idr
                elif comm_idr > 0.0:
                    agg["total_fee_idr"] += comm_idr
        return by_order

    def get_filled_orders(
        self,
        symbol_pair: str,
        start_time_ms: int | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Fetch GET /open/v1/orders (type=-1: open + historical) for a symbol pair and keep filled orders."""
        params: dict[str, Any] = {
            "symbol": symbol_pair.upper(),
            "type": -1,
            "limit": max(1, min(100, int(limit))),
        }
        if start_time_ms is not None:
            params["startTime"] = int(start_time_ms)
        payload = self._signed_get("/open/v1/orders", params=params)
        rows = payload.get("data") or []
        if isinstance(rows, dict):
            rows = rows.get("list") or []
        parts = symbol_pair.upper().split("_")
        base_sym = parts[0]
        quote_part = parts[1] if len(parts) > 1 else "USDT"
        filled: list[dict[str, Any]] = []
        for o in rows:
            exec_qty = float(o.get("executedQty") or 0.0)
            if exec_qty <= 0.0:
                continue
            exec_quote = float(o.get("executedQuoteQty") or 0.0)
            exec_px = float(o.get("executedPrice") or 0.0)
            if exec_px <= 0.0 and exec_quote > 0.0:
                exec_px = exec_quote / exec_qty
            if exec_quote <= 0.0 and exec_px > 0.0:
                exec_quote = exec_px * exec_qty
            raw_side = o.get("side")
            if str(raw_side).upper() in {"0", "BUY"}:
                side_str = "BUY"
            elif str(raw_side).upper() in {"1", "SELL"}:
                side_str = "SELL"
            else:
                side_str = str(raw_side or "UNKNOWN").upper()
            ts_ms = int(o.get("createTime") or o.get("updateTime") or 0)
            dt_iso = (
                datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).astimezone().date().isoformat()
                if ts_ms > 0
                else datetime.now(timezone.utc).astimezone().date().isoformat()
            )
            filled.append(
                {
                    "order_id": str(o.get("orderId") or o.get("bOrderId") or f"{base_sym}-{ts_ms}"),
                    "source": "tokocrypto_api",
                    "date": dt_iso,
                    "timestamp_ms": ts_ms,
                    "symbol": base_sym,
                    "pair": symbol_pair.upper(),
                    "quote_asset": quote_part,
                    "side": side_str,
                    "price": round(exec_px, 6),
                    "qty": round(exec_qty, 8),
                    "quote_price": round(exec_px, 6),
                    "quote_amount": round(exec_quote, 2),
                    "usd_amount": round(exec_quote, 2) if quote_part in STABLE_QUOTE_ASSETS else None,
                }
            )
        if filled:
            trades_by_oid = self.get_order_trades(symbol_pair, start_time_ms=start_time_ms, limit=max(limit, 50))
            for item in filled:
                tinfo = trades_by_oid.get(str(item["order_id"]))
                if tinfo:
                    item["actual_quote_fee"] = round(float(tinfo["quote_fee"]), 6)
                    item["actual_quote_fee_idr"] = round(float(tinfo["quote_fee_idr"]), 4)
                    item["actual_total_fee_idr"] = round(float(tinfo["total_fee_idr"]), 4)
                    item["actual_tax_amount"] = round(float(tinfo["tax_amount"]), 4)
                    if float(tinfo.get("usdt_idr_price") or 0.0) > 0.0:
                        item["usdt_idr_price"] = round(float(tinfo["usdt_idr_price"]), 2)
        return filled

    def get_crypto_deposits(self, start_time_ms: int | None = None) -> list[dict[str, Any]]:
        """Fetch GET /open/v1/deposits (confirmed on-chain crypto deposits, status=1)."""
        params: dict[str, Any] = {"status": 1}
        if start_time_ms is not None:
            params["startTime"] = int(start_time_ms)
        try:
            payload = self._signed_get("/open/v1/deposits", params=params)
        except Exception:
            return []
        d = payload.get("data")
        rows = d.get("list") if isinstance(d, dict) else (d or [])
        out: list[dict[str, Any]] = []
        for r in rows or []:
            if not isinstance(r, dict):
                continue
            if int(r.get("status") or 0) != 1:
                continue
            amt = float(r.get("amount") or 0.0)
            asset = str(r.get("asset") or "").upper().strip()
            if not asset or amt <= 0.0:
                continue
            ts_ms = int(r.get("insertTime") or r.get("applyTime") or 0)
            dt_iso = (
                datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).date().isoformat()
                if ts_ms > 0
                else datetime.now(timezone.utc).date().isoformat()
            )
            dep_id = str(r.get("id") or r.get("txId") or f"{asset}-{ts_ms}-{amt}")
            out.append(
                {
                    "deposit_id": dep_id,
                    "asset": asset,
                    "amount": amt,
                    "timestamp_ms": ts_ms,
                    "date": dt_iso,
                }
            )
        return out


def default_real_wallet(
    initial_capital_usd: float = 1000.0,
    usd_to_idr: float = 16000.0,
) -> dict[str, Any]:
    """Initialize an empty real-money tracking ledger (stored in gitignored state/real_money_wallet.json)."""
    return {
        "exchange": "tokocrypto",
        "quote_currency": "USDT",
        "mode": "MANUAL_ONLY",
        "initial_capital_usd": round(float(initial_capital_usd), 2),
        "initial_capital_idr": int(round(float(initial_capital_usd) * float(usd_to_idr))),
        "net_contributed_usd": round(float(initial_capital_usd), 2),
        "net_contributed_idr": int(round(float(initial_capital_usd) * float(usd_to_idr))),
        "nav_index": 100.0,
        "nav_units": 0.0,
        "usd_to_idr": round(float(usd_to_idr), 2),
        "usdt_free": round(float(initial_capital_usd), 2),
        "usdt_locked": 0.0,
        "idr_free": 0.0,
        "idr_locked": 0.0,
        "holdings": [],
        "synced_fills": [],
        "manual_fills": [],
        "cashflows": [],
        "seen_deposit_ids": [],
        "equity_curve": [],
        "security_warnings": [],
        "last_synced_at": None,
        "last_error": None,
    }


def real_wallet_path(base_dir: Path) -> Path:
    return base_dir / "state" / "real_money_wallet.json"


def load_real_wallet(base_dir: Path, config: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = config or {}
    init_cap = float(cfg.get("real_money_capital_usd", 1000.0))
    fx_idr = float(cfg.get("usd_to_idr_rate", 16000.0))
    path = real_wallet_path(base_dir)
    if not path.exists():
        return default_real_wallet(initial_capital_usd=init_cap, usd_to_idr=fx_idr)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return default_real_wallet(initial_capital_usd=init_cap, usd_to_idr=fx_idr)
        base = default_real_wallet(initial_capital_usd=init_cap, usd_to_idr=fx_idr)
        base.update(data)
        return base
    except Exception:
        return default_real_wallet(initial_capital_usd=init_cap, usd_to_idr=fx_idr)


def save_real_wallet(base_dir: Path, wallet: dict[str, Any]) -> Path:
    path = real_wallet_path(base_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(wallet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def _resolve_credentials(config: dict[str, Any] | None) -> tuple[bool, str, str, dict[str, Any]]:
    cfg = config or {}
    rm_cfg = dict(cfg.get("real_money_sync") or {})
    env_key = os.environ.get("TOKOCRYPTO_API_KEY", "").strip()
    env_sec = os.environ.get("TOKOCRYPTO_API_SECRET", "").strip()
    api_key = env_key or str(rm_cfg.get("api_key") or "").strip()
    api_secret = env_sec or str(rm_cfg.get("api_secret") or "").strip()
    enabled = bool(rm_cfg.get("enabled", False)) or bool(env_key and env_sec)
    return enabled, api_key, api_secret, rm_cfg


def _lookup_signal_ref_price(
    symbol: str,
    fill_date: str,
    latest_scan: dict[str, Any] | None,
    paper_wallet: dict[str, Any] | None,
    side: str | None = None,
) -> float | None:
    """Return signal reference price ONLY when symbol had a matching paper execution or qualified scan signal on that date."""
    sym = symbol.upper()
    sd = str(side or "").upper().strip()
    if paper_wallet:
        for t in reversed(paper_wallet.get("trade_history") or paper_wallet.get("trades") or []):
            if str(t.get("symbol") or "").upper() != sym or str(t.get("date") or "")[:10] != fill_date[:10]:
                continue
            t_act = str(t.get("action") or "").upper()
            if sd == "BUY" and not t_act.startswith("BUY"):
                continue
            if sd == "SELL" and not t_act.startswith(("SELL", "EXIT", "TP", "SL", "TRAIL")):
                continue
            px = float(t.get("price") or 0.0)
            if px > 0.0:
                return px
    if latest_scan and (sd in {"", "BUY"}):
        scan_date = str(latest_scan.get("generated_at") or "")[:10]
        if scan_date and scan_date != fill_date[:10]:
            return None
        for tk in latest_scan.get("real_money_order_tickets") or []:
            if str(tk.get("symbol") or "").upper() == sym:
                px = float(tk.get("entry_limit_price") or tk.get("price") or 0.0)
                if px > 0.0:
                    return px
        for list_key in ("trend_top3", "mom_top2", "top3"):
            for cand in latest_scan.get(list_key) or []:
                if str(cand.get("symbol") or "").upper() == sym:
                    px = float(cand.get("price") or 0.0)
                    if px > 0.0:
                        return px
    return None


def _compute_slippage_bps(side: str, fill_price: float, ref_price: float | None) -> float | None:
    if not ref_price or ref_price <= 0.0 or fill_price <= 0.0:
        return None
    # Positive bps = adverse slippage (paid higher on BUY, sold lower on SELL)
    if side.upper() == "BUY":
        return round(((fill_price - ref_price) / ref_price) * 10000.0, 2)
    if side.upper() == "SELL":
        return round(((ref_price - fill_price) / ref_price) * 10000.0, 2)
    return None


def _update_equity_curve(
    wallet: dict[str, Any],
    date_iso: str,
    equity_usd: float,
    roi_pct_override: float | None = None,
    equity_idr: int | None = None,
) -> None:
    init_cap = max(1.0, float(wallet.get("initial_capital_usd") or 1000.0))
    roi_pct = round(float(roi_pct_override), 2) if roi_pct_override is not None else round(((equity_usd / init_cap) - 1.0) * 100.0, 2)
    point: dict[str, Any] = {"date": date_iso, "equity_usd": round(equity_usd, 2), "roi_pct": roi_pct}
    if equity_idr is not None:
        point["equity_idr"] = int(equity_idr)
    curve = list(wallet.get("equity_curve") or [])
    if curve and str(curve[-1].get("date") or "") == date_iso:
        curve[-1] = point
    else:
        curve.append(point)
    wallet["equity_curve"] = curve[-365:]


def sync_real_money_portfolio(
    base_dir: Path,
    config: dict[str, Any] | None = None,
    live_prices: dict[str, float] | None = None,
    universe_symbols: set[str] | None = None,
    latest_scan: dict[str, Any] | None = None,
    paper_wallet: dict[str, Any] | None = None,
    dry_run: bool = False,
    client: TokocryptoReadOnlyClient | None = None,
    now_dt: datetime | None = None,
    live_fx_idr: float | None = None,
) -> dict[str, Any]:
    """Synchronize Tokocrypto Read-Only spot balances & filled orders into state/real_money_wallet.json."""
    now = now_dt or datetime.now(timezone.utc).astimezone()
    now_iso = now.isoformat(timespec="seconds")
    today_iso = now.date().isoformat()
    cfg = config or {}
    enabled, api_key, api_secret, rm_cfg = _resolve_credentials(cfg)
    wallet = load_real_wallet(base_dir, config=cfg)
    fetched_fx = live_fx_idr if (live_fx_idr and float(live_fx_idr) > 0.0) else (fetch_live_usdt_idr_rate() if client is None else None)
    if fetched_fx and 10000.0 <= float(fetched_fx) <= 35000.0:
        fx_idr = float(fetched_fx)
        wallet["usd_to_idr_source"] = "tokocrypto_live"
    else:
        fx_idr = float(cfg.get("usd_to_idr_rate", wallet.get("usd_to_idr", 16000.0)))
        wallet.setdefault("usd_to_idr_source", "config")
    wallet["usd_to_idr"] = round(fx_idr, 2)
    fee_bps = float(rm_cfg.get("fee_bps", 15.0))
    tax_bps = float(rm_cfg.get("pph22_tax_bps", 21.0))

    # Seed from latest_scan first, then overlay live Binance spot prices (when online & no explicit mock live_prices)
    prices: dict[str, float] = {}
    if latest_scan:
        for a in latest_scan.get("assets") or []:
            if a.get("symbol") and a.get("price"):
                prices[str(a["symbol"]).upper()] = float(a["price"])
    if client is None and live_prices is None:
        held_syms_prev = {str(h.get("symbol") or "").upper() for h in (wallet.get("holdings") or []) if h.get("symbol")}
        fetch_set = (set(universe_symbols or set()) | held_syms_prev | set(prices.keys()))
        prices.update(fetch_live_spot_prices(fetch_set))
    for k, v in (live_prices or {}).items():
        if v and float(v) > 0.0:
            prices[str(k).upper()] = float(v)

    if client is None and (not enabled or not api_key or not api_secret):
        wallet["mode"] = "MANUAL_ONLY"
        return {
            "synced": False,
            "mode": "MANUAL_ONLY",
            "reason": "real_money_sync nonaktif atau API Key/Secret Tokocrypto belum diisi (mode Manual Ledger).",
            "wallet": wallet,
        }

    api_client = client or TokocryptoReadOnlyClient(api_key=api_key, api_secret=api_secret)
    try:
        acct = api_client.get_spot_account()
    except Exception as exc:
        wallet["last_error"] = str(exc)
        if not dry_run:
            save_real_wallet(base_dir, wallet)
        return {
            "synced": False,
            "mode": "ERROR",
            "reason": str(exc),
            "wallet": wallet,
        }

    # Security audit on API key / account permissions
    # Note: Tokocrypto /open/v1/account/spot reports `canTrade=1` at the KYC-account level even on Read-Only keys,
    # whereas `canWithdraw=1` is the critical withdrawal hazard we must always flag loudly.
    sec_warnings: list[str] = []
    if acct.get("can_withdraw"):
        sec_warnings.append(
            "BAHAYA KEAMANAN: API Key / Akun Tokocrypto Anda memiliki izin WITHDRAW aktif (canWithdraw=1)! "
            "Segera matikan izin Withdraw di API Management Tokocrypto."
        )

    filter_univ = bool(rm_cfg.get("filter_to_universe", True))
    ignore_set = {str(x).upper() for x in (rm_cfg.get("ignore_assets") or [])}
    univ_set = {str(x).upper() for x in (universe_symbols or set())}
    quote_ccy = str(rm_cfg.get("quote_currency") or "USDT").upper()

    prev_holdings_map = {
        str(h.get("symbol") or "").upper(): dict(h)
        for h in (wallet.get("holdings") or [])
        if h.get("symbol")
    }
    prev_sync_ms: int | None = None
    if wallet.get("last_synced_at"):
        try:
            prev_sync_ms = int(datetime.fromisoformat(str(wallet["last_synced_at"])).timestamp() * 1000)
        except Exception:
            prev_sync_ms = None
    bootstrap_ts_ms = int(wallet["bootstrap_timestamp_ms"]) if wallet.get("bootstrap_timestamp_ms") else None

    usdt_free = 0.0
    usdt_locked = 0.0
    idr_free = 0.0
    idr_locked = 0.0
    holdings: list[dict[str, Any]] = []
    total_holdings_usd = 0.0
    account_query_syms: list[str] = []

    for a in acct.get("assets") or []:
        sym = str(a["asset"]).upper()
        if sym in ignore_set:
            continue
        if sym == quote_ccy or (quote_ccy == "USDT" and sym in STABLE_QUOTE_ASSETS):
            usdt_free += float(a["free"])
            usdt_locked += float(a["locked"])
            continue
        if sym in IDR_QUOTE_ASSETS:
            idr_free += float(a["free"])
            idr_locked += float(a["locked"])
            continue
        in_univ = (sym in univ_set) if univ_set else True
        if filter_univ and univ_set and not in_univ:
            continue
        # Always query orders even if only sub-$1 dust remains after a partial/full sell
        if sym not in account_query_syms:
            account_query_syms.append(sym)
        px = prices.get(sym, 0.0)
        val_usd = float(a["total"]) * px if px > 0.0 else 0.0
        # Ignore sub-$1 exchange dust
        if px > 0.0 and val_usd < 1.0:
            continue
        total_holdings_usd += val_usd
        holdings.append(
            {
                "symbol": sym,
                "free": round(float(a["free"]), 8),
                "locked": round(float(a["locked"]), 8),
                "qty": round(float(a["total"]), 8),
                "live_price_usd": round(px, 6) if px > 0.0 else None,
                "value_usd": round(val_usd, 2),
                "value_idr": int(round(val_usd * fx_idr)),
                "in_universe": in_univ,
            }
        )

    # Prioritize active/dust assets, previously held assets (in case 100% sold), BTC anchor, then paper symbols
    ordered_query_syms: list[str] = list(account_query_syms)
    for sym_prev in sorted(prev_holdings_map):
        if sym_prev not in ordered_query_syms and (not univ_set or sym_prev in univ_set):
            ordered_query_syms.append(sym_prev)
    if (not univ_set or "BTC" in univ_set) and "BTC" not in ordered_query_syms:
        ordered_query_syms.append("BTC")
    if paper_wallet:
        for t in reversed(paper_wallet.get("trade_history") or paper_wallet.get("trades") or []):
            s_p = str(t.get("symbol") or "").upper()
            if s_p and (not univ_set or s_p in univ_set) and s_p not in ordered_query_syms:
                ordered_query_syms.append(s_p)
            if len(ordered_query_syms) >= 10:
                break

    existing_fills = {str(f.get("order_id")): f for f in (wallet.get("synced_fills") or []) if f.get("order_id")}
    if prev_sync_ms is not None:
        query_start_ms: int | None = max(bootstrap_ts_ms or 0, prev_sync_ms - 86_400_000)
    elif client is None:
        # On first live bootstrap, look back up to 7 days instead of pulling ancient multi-year history
        query_start_ms = int((now.timestamp() - 7 * 86400) * 1000)
    else:
        query_start_ms = None

    new_fills_list: list[dict[str, Any]] = []
    for sym_q in ordered_query_syms[:10]:
        pairs_to_check = [f"{sym_q}_{quote_ccy}"]
        if quote_ccy != "IDR":
            pairs_to_check.append(f"{sym_q}_IDR")
        for pair in pairs_to_check:
            try:
                orders = api_client.get_filled_orders(pair, start_time_ms=query_start_ms, limit=30)
            except Exception:
                continue
            for o in orders:
                oid = str(o["order_id"])
                if oid in existing_fills:
                    continue
                ts_ms_o = int(o.get("timestamp_ms") or 0)
                if bootstrap_ts_ms and ts_ms_o > 0 and ts_ms_o < bootstrap_ts_ms:
                    continue
                q_asset = str(o.get("quote_asset") or (pair.split("_")[1] if "_" in pair else quote_ccy)).upper()
                o_fx = float(o.get("usdt_idr_price") or fx_idr)
                if q_asset in IDR_QUOTE_ASSETS and (o.get("usd_amount") is None or not o.get("_fx_normalized")):
                    q_amt_raw = float(o.get("quote_amount") if o.get("quote_amount") is not None else (o.get("usd_amount") or 0.0))
                    q_px_raw = float(o.get("quote_price") if o.get("quote_price") is not None else (o.get("price") or 0.0))
                    usd_exact = q_amt_raw / max(1.0, o_fx)
                    o["quote_asset"] = q_asset
                    o["quote_amount"] = round(q_amt_raw, 2)
                    o["quote_price"] = round(q_px_raw, 6)
                    o["price"] = round(q_px_raw / max(1.0, o_fx), 6)
                    o["usd_amount"] = round(usd_exact, 2)
                    o["fx_idr_at_fill"] = round(o_fx, 2)
                    o["_fx_normalized"] = True
                else:
                    usd_exact = float(o.get("usd_amount") or 0.0)

                ref_px = _lookup_signal_ref_price(sym_q, o["date"], latest_scan, paper_wallet, side=o.get("side"))
                usd_amt = float(o.get("usd_amount") or 0.0)
                if o.get("actual_total_fee_idr") is not None:
                    est_fee = round(float(o["actual_total_fee_idr"]) / max(1.0, o_fx), 4)
                    raw_tax = float(o.get("actual_tax_amount") or 0.0)
                    est_tax = round((raw_tax / max(1.0, o_fx)) if q_asset in IDR_QUOTE_ASSETS else raw_tax, 4)
                    if q_asset in IDR_QUOTE_ASSETS:
                        quote_fee_usd = (float(o.get("actual_quote_fee_idr") or 0.0) + raw_tax) / max(1.0, o_fx)
                    else:
                        quote_fee_usd = float(o.get("actual_quote_fee") or 0.0) + est_tax
                    cash_delta_u = -(usd_exact + quote_fee_usd) if str(o.get("side") or "").upper() == "BUY" else (usd_exact - quote_fee_usd)
                else:
                    est_fee = round(usd_amt * (fee_bps / 10000.0), 4)
                    est_tax = round(usd_amt * (tax_bps / 10000.0), 4)
                    cash_delta_u = -(usd_amt + est_fee + est_tax) if str(o.get("side") or "").upper() == "BUY" else (usd_amt - est_fee - est_tax)

                o["signal_ref_price"] = round(ref_px, 6) if ref_px else None
                o["slippage_bps"] = _compute_slippage_bps(o["side"], float(o["price"]), ref_px)
                o["est_fee_usd"] = est_fee
                o["est_pph22_tax_usd"] = est_tax
                o["cash_delta_usd"] = round(cash_delta_u, 4)
                existing_fills[oid] = o
                new_fills_list.append(o)

    new_fills_count = len(new_fills_list)
    all_synced = sorted(existing_fills.values(), key=lambda x: (str(x.get("date") or ""), int(x.get("timestamp_ms") or 0)))

    # Previous cash & NAV state before updating balances
    prev_idr_usd = (float(wallet.get("idr_free") or 0.0) + float(wallet.get("idr_locked") or 0.0)) / max(1.0, fx_idr)
    prev_cash_usd = float(wallet.get("usdt_free") or 0.0) + float(wallet.get("usdt_locked") or 0.0) + prev_idr_usd
    idr_cash_usd = (idr_free + idr_locked) / max(1.0, fx_idr)
    cur_cash_usd = usdt_free + usdt_locked + idr_cash_usd
    total_equity_usd = cur_cash_usd + total_holdings_usd
    exact_equity_idr = int(round((idr_free + idr_locked) + (usdt_free + usdt_locked + total_holdings_usd) * fx_idr))

    # Auto-Cashflow (Crypto Deposits API + Fiat/Bank Delta Detector) & Time-Weighted Return (NAV) Engine
    cashflows = list(wallet.get("cashflows") or [])
    seen_dep_ids = set(str(x) for x in (wallet.get("seen_deposit_ids") or []))
    nav_units = float(wallet.get("nav_units") or 0.0)
    nav_index = float(wallet.get("nav_index") or 100.0)
    net_contrib = float(wallet.get("net_contributed_usd") or 0.0)
    net_contrib_idr = (
        int(round(float(wallet["net_contributed_idr"])))
        if wallet.get("net_contributed_idr") is not None
        else int(round(net_contrib * fx_idr))
    )
    auto_cf_events: list[dict[str, Any]] = []

    if nav_units <= 1e-8 or not wallet.get("last_synced_at"):
        # First live sync / NAV bootstrap: anchor cleanly at NAV=100.00 (0.00% TWR)
        nav_index = 100.0
        nav_units = round(total_equity_usd / 100.0, 8) if total_equity_usd > 0.0 else 0.0
        net_contrib = round(total_equity_usd, 2)
        net_contrib_idr = exact_equity_idr
        wallet["initial_capital_usd"] = net_contrib
        wallet["initial_capital_idr"] = exact_equity_idr
        if bootstrap_ts_ms is None:
            wallet["bootstrap_timestamp_ms"] = int(now.timestamp() * 1000)
        # Record existing crypto deposit IDs so historical deposits aren't double-counted later
        for d_init in api_client.get_crypto_deposits():
            seen_dep_ids.add(str(d_init["deposit_id"]))
    else:
        # 1. Expected cash & holdings qty change from newly synced BUY/SELL orders since prev_sync
        trade_cash_delta = 0.0
        trade_qty_deltas: dict[str, float] = {}
        for nf in new_fills_list:
            ts_nf = int(nf.get("timestamp_ms") or 0)
            if prev_sync_ms is not None and ts_nf > 0 and ts_nf < (prev_sync_ms - 5000):
                continue
            sym_nf = str(nf.get("symbol") or "").upper()
            q_nf_asset = str(nf.get("quote_asset") or quote_ccy).upper()
            side_nf = str(nf.get("side") or "").upper()
            qty_nf = float(nf.get("qty") or 0.0)
            if sym_nf in STABLE_QUOTE_ASSETS and q_nf_asset in IDR_QUOTE_ASSETS:
                # Internal USDT<->IDR conversion keeps total cash invariant aside from friction
                trade_cash_delta -= (float(nf.get("est_fee_usd") or 0.0) + float(nf.get("est_pph22_tax_usd") or 0.0))
                continue
            if nf.get("cash_delta_usd") is not None:
                trade_cash_delta += float(nf["cash_delta_usd"])
            else:
                amt_u = float(nf.get("usd_amount") or 0.0)
                fr_u = float(nf.get("est_fee_usd") or 0.0) + float(nf.get("est_pph22_tax_usd") or 0.0)
                if side_nf == "BUY":
                    trade_cash_delta -= (amt_u + fr_u)
                elif side_nf == "SELL":
                    trade_cash_delta += (amt_u - fr_u)
            if side_nf == "BUY":
                trade_qty_deltas[sym_nf] = trade_qty_deltas.get(sym_nf, 0.0) + qty_nf
            elif side_nf == "SELL":
                trade_qty_deltas[sym_nf] = trade_qty_deltas.get(sym_nf, 0.0) - qty_nf

        # 2. Confirmed on-chain crypto deposits from GET /open/v1/deposits
        crypto_dep_total_usd = 0.0
        crypto_cash_dep_usd = 0.0
        crypto_dep_qty_by_sym: dict[str, float] = {}
        for dep in api_client.get_crypto_deposits():
            did = str(dep["deposit_id"])
            if did in seen_dep_ids:
                continue
            seen_dep_ids.add(did)
            d_asset = str(dep["asset"]).upper()
            d_amt = float(dep["amount"])
            if d_asset in STABLE_QUOTE_ASSETS:
                d_usd = d_amt
                crypto_cash_dep_usd += d_usd
            elif d_asset in IDR_QUOTE_ASSETS:
                d_usd = d_amt / max(1.0, fx_idr)
                crypto_cash_dep_usd += d_usd
            else:
                d_usd = d_amt * prices.get(d_asset, 0.0)
                crypto_dep_qty_by_sym[d_asset] = crypto_dep_qty_by_sym.get(d_asset, 0.0) + d_amt
            if d_usd >= 0.5:
                crypto_dep_total_usd += d_usd
                auto_cf_events.append(
                    {
                        "id": f"DEP-{did}",
                        "date": dep["date"],
                        "type": "CRYPTO_DEPOSIT",
                        "asset": d_asset,
                        "amount_usd": round(d_usd, 2),
                        "amount_idr": int(round(d_usd * fx_idr)),
                        "source": "tokocrypto_deposits_api",
                    }
                )

        # 3. Auto Fiat/Bank Deposit & Withdraw Delta Detector (guarded against uncaptured trades / Convert swaps)
        cur_holdings_map = {str(h["symbol"]).upper(): h for h in holdings}
        unexplained_holdings_qty_usd = 0.0
        for s_chk in set(prev_holdings_map) | set(cur_holdings_map):
            prev_q = float((prev_holdings_map.get(s_chk) or {}).get("qty") or 0.0)
            cur_q = float((cur_holdings_map.get(s_chk) or {}).get("qty") or 0.0)
            unexplained_dq = (cur_q - prev_q) - trade_qty_deltas.get(s_chk, 0.0) - crypto_dep_qty_by_sym.get(s_chk, 0.0)
            if abs(unexplained_dq) > 1e-12:
                px_chk = prices.get(s_chk) or float(
                    (cur_holdings_map.get(s_chk) or {}).get("live_price_usd")
                    or (prev_holdings_map.get(s_chk) or {}).get("live_price_usd")
                    or 0.0
                )
                unexplained_holdings_qty_usd += unexplained_dq * px_chk

        unexplained_cash_delta = (cur_cash_usd - prev_cash_usd) - trade_cash_delta - crypto_cash_dep_usd
        if abs(unexplained_cash_delta) >= 1.0 and (unexplained_cash_delta * unexplained_holdings_qty_usd) < 0.0:
            # Cash rose while holdings fell (or vice versa): asset swap/Convert, not external bank cashflow
            net_residual = unexplained_cash_delta + unexplained_holdings_qty_usd
            fiat_cf_usd = net_residual if ((net_residual * unexplained_cash_delta) > 0.0 and abs(net_residual) >= 1.0) else 0.0
        else:
            fiat_cf_usd = unexplained_cash_delta if abs(unexplained_cash_delta) >= 1.0 else 0.0
        if fiat_cf_usd != 0.0:
            auto_cf_events.append(
                {
                    "id": f"AUTO-CF-{now.strftime('%Y%m%d%H%M%S')}",
                    "date": today_iso,
                    "type": "AUTO_DEPOSIT" if fiat_cf_usd > 0.0 else "AUTO_WITHDRAW",
                    "asset": "IDR/USDT",
                    "amount_usd": round(fiat_cf_usd, 2),
                    "amount_idr": int(round(fiat_cf_usd * fx_idr)),
                    "source": "auto_cashflow_delta",
                }
            )

        # 4. Exact NAV / Time-Weighted Return update (external cashflows mint/burn units without distorting NAV)
        ext_cf_usd = crypto_dep_total_usd + fiat_cf_usd
        pre_cf_equity = max(0.0, total_equity_usd - ext_cf_usd)
        if pre_cf_equity > 0.0 and nav_units > 1e-8:
            nav_index = pre_cf_equity / nav_units
        elif total_equity_usd <= 0.0:
            nav_units = 0.0
        if ext_cf_usd != 0.0 and nav_index > 1e-6:
            nav_units = max(0.0, nav_units + (ext_cf_usd / nav_index))
            net_contrib = round(max(0.0, net_contrib + ext_cf_usd), 2)
            ext_cf_idr = sum(int(ev.get("amount_idr") or 0) for ev in auto_cf_events)
            net_contrib_idr = int(max(0, net_contrib_idr + ext_cf_idr))
            for ev in auto_cf_events:
                ev["nav_at_event"] = round(nav_index, 4)
            cashflows.extend(auto_cf_events)

    wallet["mode"] = "TOKOCRYPTO_READ_ONLY"
    wallet["quote_currency"] = quote_ccy
    wallet["usdt_free"] = round(usdt_free, 2)
    wallet["usdt_locked"] = round(usdt_locked, 2)
    wallet["idr_free"] = round(idr_free, 2)
    wallet["idr_locked"] = round(idr_locked, 2)
    wallet["nav_index"] = round(nav_index, 4)
    wallet["nav_units"] = round(nav_units, 8)
    wallet["net_contributed_usd"] = round(net_contrib, 2)
    wallet["net_contributed_idr"] = int(net_contrib_idr)
    wallet["last_equity_idr"] = exact_equity_idr
    wallet["cashflows"] = cashflows[-100:]
    wallet["seen_deposit_ids"] = sorted(seen_dep_ids)[-500:]
    wallet["holdings"] = sorted(holdings, key=lambda h: -float(h.get("value_usd") or 0.0))
    wallet["synced_fills"] = all_synced[-200:]
    wallet["security_warnings"] = sec_warnings
    wallet["last_synced_at"] = now_iso
    wallet["last_error"] = None
    _update_equity_curve(
        wallet,
        today_iso,
        total_equity_usd,
        roi_pct_override=round(nav_index - 100.0, 2),
        equity_idr=exact_equity_idr,
    )

    if not dry_run:
        save_real_wallet(base_dir, wallet)

    return {
        "synced": True,
        "mode": "TOKOCRYPTO_READ_ONLY",
        "new_fills": new_fills_count,
        "total_equity_usd": round(total_equity_usd, 2),
        "total_equity_idr": exact_equity_idr,
        "holdings_count": len(holdings),
        "security_warnings": sec_warnings,
        "live_prices_used": prices,
        "wallet": wallet,
    }


def log_manual_real_trade(
    base_dir: Path,
    symbol: str,
    side: str,
    price: float,
    qty: float,
    fee_usd: float | None = None,
    tax_usd: float | None = None,
    signal_ref_price: float | None = None,
    note: str = "",
    config: dict[str, Any] | None = None,
    dry_run: bool = False,
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    """Record a manual real-money spot trade (fallback before connecting API or for non-Tokocrypto exchanges)."""
    now = now_dt or datetime.now(timezone.utc).astimezone()
    sym = str(symbol or "").upper().strip()
    sd = str(side or "").upper().strip()
    if sd not in {"BUY", "SELL"}:
        raise ValueError(f"side harus BUY atau SELL, bukan '{side}'")
    px = float(price)
    q = float(qty)
    if px <= 0.0 or q <= 0.0:
        raise ValueError("price dan qty harus > 0")

    cfg = config or {}
    rm_cfg = cfg.get("real_money_sync") or {}
    fee_bps = float(rm_cfg.get("fee_bps", 15.0))
    tax_bps = float(rm_cfg.get("pph22_tax_bps", 21.0))
    fx_idr = float(cfg.get("usd_to_idr_rate", 16000.0))

    wallet = load_real_wallet(base_dir, config=cfg)
    wallet["usd_to_idr"] = round(fx_idr, 2)
    usd_amt = round(px * q, 2)
    eff_fee = round(float(fee_usd) if fee_usd is not None else usd_amt * (fee_bps / 10000.0), 4)
    eff_tax = round(float(tax_usd) if tax_usd is not None else usd_amt * (tax_bps / 10000.0), 4)
    slip_bps = _compute_slippage_bps(sd, px, signal_ref_price)

    entry = {
        "order_id": f"MANUAL-{now.strftime('%Y%m%d%H%M%S')}-{sym}-{sd}",
        "source": "manual_ledger",
        "date": now.date().isoformat(),
        "timestamp_ms": int(now.timestamp() * 1000),
        "symbol": sym,
        "pair": f"{sym}_{wallet.get('quote_currency', 'USDT')}",
        "side": sd,
        "price": round(px, 6),
        "qty": round(q, 8),
        "usd_amount": usd_amt,
        "signal_ref_price": round(float(signal_ref_price), 6) if signal_ref_price else None,
        "slippage_bps": slip_bps,
        "est_fee_usd": eff_fee,
        "est_pph22_tax_usd": eff_tax,
        "note": str(note or ""),
    }

    # Update manual cash & holdings state when not driven by live API
    holdings_map = {str(h["symbol"]).upper(): dict(h) for h in (wallet.get("holdings") or [])}
    cur_h = holdings_map.get(sym, {"symbol": sym, "free": 0.0, "locked": 0.0, "qty": 0.0, "live_price_usd": px, "value_usd": 0.0, "value_idr": 0, "in_universe": True})
    if sd == "BUY":
        wallet["usdt_free"] = round(max(0.0, float(wallet.get("usdt_free", 0.0)) - usd_amt - eff_fee - eff_tax), 2)
        cur_h["qty"] = round(float(cur_h["qty"]) + q, 8)
        cur_h["free"] = cur_h["qty"]
    else:
        wallet["usdt_free"] = round(float(wallet.get("usdt_free", 0.0)) + usd_amt - eff_fee - eff_tax, 2)
        cur_h["qty"] = round(max(0.0, float(cur_h["qty"]) - q), 8)
        cur_h["free"] = cur_h["qty"]
    cur_h["live_price_usd"] = round(px, 6)
    cur_h["value_usd"] = round(cur_h["qty"] * px, 2)
    cur_h["value_idr"] = int(round(cur_h["value_usd"] * fx_idr))
    if cur_h["qty"] > 1e-8:
        holdings_map[sym] = cur_h
    else:
        holdings_map.pop(sym, None)

    wallet["holdings"] = sorted(holdings_map.values(), key=lambda h: -float(h.get("value_usd") or 0.0))
    manual_fills = list(wallet.get("manual_fills") or [])
    manual_fills.append(entry)
    wallet["manual_fills"] = manual_fills[-200:]
    wallet["last_synced_at"] = now.isoformat(timespec="seconds")

    tot_eq = float(wallet.get("usdt_free", 0.0)) + float(wallet.get("usdt_locked", 0.0)) + sum(
        float(h.get("value_usd") or 0.0) for h in wallet["holdings"]
    )
    _update_equity_curve(wallet, now.date().isoformat(), tot_eq)

    if not dry_run:
        save_real_wallet(base_dir, wallet)
    return {"entry": entry, "total_equity_usd": round(tot_eq, 2), "wallet": wallet}


def reconcile_real_vs_paper(
    real_wallet: dict[str, Any] | None,
    paper_wallet: dict[str, Any] | None,
    live_prices: dict[str, float] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare real-money holdings/fills (including PMK 50/2025 PPh 22 0.21% tax) against virtual paper portfolio."""
    cfg = config or {}
    rw = real_wallet or {}
    pw = paper_wallet or {}
    if rw.get("usd_to_idr_source") == "tokocrypto_live" and float(rw.get("usd_to_idr") or 0.0) > 0.0:
        fx_idr = float(rw["usd_to_idr"])
    else:
        fx_idr = float(cfg.get("usd_to_idr_rate", rw.get("usd_to_idr", 16000.0)))
    prices = {str(k).upper(): float(v) for k, v in (live_prices or {}).items() if v and float(v) > 0.0}

    has_data = bool(rw.get("last_synced_at") or rw.get("synced_fills") or rw.get("manual_fills") or rw.get("holdings"))
    init_real = max(1.0, float(rw.get("initial_capital_usd") or cfg.get("real_money_capital_usd", 1000.0)))

    # Mark-to-market holdings with latest prices if available
    holdings_mtm: list[dict[str, Any]] = []
    holdings_val_usd = 0.0
    for h in rw.get("holdings") or []:
        sym = str(h.get("symbol") or "").upper()
        qty = float(h.get("qty") or 0.0)
        px = prices.get(sym) or float(h.get("live_price_usd") or 0.0)
        val_u = qty * px if px > 0.0 else float(h.get("value_usd") or 0.0)
        holdings_val_usd += val_u
        holdings_mtm.append(
            {
                **h,
                "live_price_usd": round(px, 6) if px > 0.0 else None,
                "value_usd": round(val_u, 2),
                "value_idr": int(round(val_u * fx_idr)),
            }
        )

    idr_raw = float(rw.get("idr_free") or 0.0) + float(rw.get("idr_locked") or 0.0)
    usdt_raw = float(rw.get("usdt_free") or 0.0) + float(rw.get("usdt_locked") or 0.0)
    idr_cash_usd = idr_raw / max(1.0, fx_idr)
    cash_usd = usdt_raw + idr_cash_usd
    real_eq_exact_usd = (cash_usd + holdings_val_usd) if has_data else init_real
    real_eq_usd = round(real_eq_exact_usd, 2)
    real_eq_idr = int(round(idr_raw + (usdt_raw + holdings_val_usd) * fx_idr)) if has_data else int(round(real_eq_usd * fx_idr))

    # NAV / Time-Weighted Return (TWR) & Net Contributed Capital (immune to monthly deposits/withdrawals & FX re-inflation)
    net_contrib_usd = float(rw.get("net_contributed_usd") if rw.get("net_contributed_usd") is not None else init_real)
    net_contrib_idr = (
        int(round(float(rw["net_contributed_idr"])))
        if (has_data and rw.get("net_contributed_idr") is not None)
        else int(round(net_contrib_usd * fx_idr))
    )
    net_profit_usd = round(real_eq_exact_usd - net_contrib_usd, 2) if has_data else 0.0
    net_profit_idr = int(real_eq_idr - net_contrib_idr) if has_data else 0
    nav_units = float(rw.get("nav_units") or 0.0)
    if has_data and nav_units > 1e-8:
        live_nav = round(real_eq_exact_usd / nav_units, 4)
        real_twr_pct = round(live_nav - 100.0, 2)
    else:
        live_nav = float(rw.get("nav_index") or 100.0)
        real_twr_pct = round(((real_eq_usd / max(1.0, net_contrib_usd)) - 1.0) * 100.0, 2) if (has_data and net_contrib_usd > 0.0) else 0.0
    real_roi_pct = real_twr_pct

    # Net-After-Fee Paper ROI reference (consistent with Overview Net Equity)
    p_init = max(1.0, float(pw.get("initial_balance_usd") or 10000.0))
    p_curve = pw.get("equity_curve") or []
    p_eq = float(p_curve[-1].get("equity_usd", p_init)) if p_curve else p_init
    p_fees = float(pw.get("total_fees_paid_usd") or 0.0) if not pw.get("deduct_fees_from_cash", False) else 0.0
    paper_roi_pct = round((((p_eq - p_fees) / p_init) - 1.0) * 100.0, 2)
    roi_gap_pct = round(real_roi_pct - paper_roi_pct, 2) if has_data else 0.0

    all_fills = list(rw.get("synced_fills") or []) + list(rw.get("manual_fills") or [])
    all_fills.sort(key=lambda x: (str(x.get("date") or ""), int(x.get("timestamp_ms") or 0)))

    slip_vals = [float(f["slippage_bps"]) for f in all_fills if f.get("slippage_bps") is not None]
    avg_slip_bps = round(statistics.mean(slip_vals), 2) if slip_vals else None
    tot_fees = round(sum(float(f.get("est_fee_usd") or 0.0) for f in all_fills), 2)
    tot_tax = round(sum(float(f.get("est_pph22_tax_usd") or 0.0) for f in all_fills), 2)

    return {
        "configured": has_data,
        "mode": str(rw.get("mode") or "MANUAL_ONLY"),
        "exchange": str(rw.get("exchange") or "tokocrypto").upper(),
        "quote_currency": str(rw.get("quote_currency") or "USDT").upper(),
        "initial_capital_usd": round(init_real, 2),
        "net_contributed_usd": round(net_contrib_usd, 2),
        "net_contributed_idr": net_contrib_idr,
        "net_profit_usd": net_profit_usd,
        "net_profit_idr": net_profit_idr,
        "nav_index": round(live_nav, 2),
        "real_twr_pct": real_twr_pct,
        "usdt_cash_usd": round(cash_usd, 2),
        "real_equity_usd": real_eq_usd,
        "real_equity_idr": real_eq_idr,
        "usd_to_idr": round(fx_idr, 2),
        "real_roi_pct": real_roi_pct,
        "paper_roi_pct": paper_roi_pct,
        "roi_gap_pct": roi_gap_pct,
        "avg_real_slippage_bps": avg_slip_bps,
        "total_fees_usd": tot_fees,
        "total_pph22_tax_usd": tot_tax,
        "total_friction_usd": round(tot_fees + tot_tax, 2),
        "fills_count": len(all_fills),
        "holdings": holdings_mtm,
        "recent_fills": list(reversed(all_fills[-12:])),
        "cashflows": list(reversed((rw.get("cashflows") or [])[-12:])),
        "security_warnings": list(rw.get("security_warnings") or []),
        "last_synced_at": rw.get("last_synced_at"),
        "last_error": rw.get("last_error"),
    }


def format_real_money_telegram_line(reconcile: dict[str, Any], show_nominal: bool = False) -> str:
    """Format privacy-preserving 1-line Telegram summary (default hides nominal USD/IDR, shows only ROI% & slippage)."""
    if not reconcile or not reconcile.get("configured"):
        return ""
    roi_r = float(reconcile.get("real_roi_pct") or 0.0)
    roi_p = float(reconcile.get("paper_roi_pct") or 0.0)
    slip = reconcile.get("avg_real_slippage_bps")
    slip_txt = f" · Slip <code>{slip:+.1f} bps</code>" if slip is not None else ""
    nom_txt = (
        f" · Eq <b>${float(reconcile.get('real_equity_usd') or 0):,.2f}</b> "
        f"(<code>Rp {int(reconcile.get('real_equity_idr') or 0):,}</code>)"
        if show_nominal
        else ""
    )
    warn_txt = " ⚠️ <b>CEK IZIN API!</b>" if reconcile.get("security_warnings") else ""
    return (
        f"💳 <b>Real-Money ({html.escape(str(reconcile.get('exchange', 'TOKOCRYPTO')))}):</b> "
        f"ROI <b>{roi_r:+.2f}%</b> vs Paper <code>{roi_p:+.2f}%</code>{slip_txt}{nom_txt}{warn_txt}"
    )
