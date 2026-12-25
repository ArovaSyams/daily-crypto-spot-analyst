"""Quant Science v12.13.1 — Mobile LAN + PWA Local Server with Pure-Python QR Code & Live Auto-Refresh.

Zero external dependencies (100% Python stdlib). Serves the interactive dashboard over local WiFi/LAN
so you can scan a QR code from your phone and install it as a standalone PWA ("Add to Home Screen").

Security & Safety:
  - Strict route whitelist ONLY (no directory listing, no arbitrary file reads, no config/secret exposure).
  - Read-only viewing + local HTML regeneration (`POST /api/refresh`).
  - Zero changes to trading strategy or exchange write endpoints.

Usage:
  python dashboard_server.py              # Auto-regenerate, open desktop browser, print QR for mobile LAN
  python dashboard_server.py --port 8787  # Custom port
  python dashboard_server.py --no-browser # Headless server mode
"""
from __future__ import annotations

import argparse
import html
import json
import socket
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_PATH = BASE_DIR / "reports" / "dashboard.html"
DEFAULT_PORT = 8787

BRAND_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'
    '<defs>'
    '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#0b1f24"/>'
    '<stop offset="100%" stop-color="#050b0e"/>'
    '</linearGradient>'
    '<linearGradient id="teal" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#5eead4"/>'
    '<stop offset="55%" stop-color="#14b8a6"/>'
    '<stop offset="100%" stop-color="#0d9488"/>'
    '</linearGradient>'
    '</defs>'
    '<rect width="128" height="128" rx="28" fill="url(#bg)"/>'
    '<rect x="4" y="4" width="120" height="120" rx="24" fill="none" stroke="url(#teal)" stroke-width="3" opacity="0.55"/>'
    '<circle cx="62" cy="60" r="32" fill="none" stroke="url(#teal)" stroke-width="8"/>'
    '<path d="M84 82 L104 102" stroke="#5eead4" stroke-width="9" stroke-linecap="round"/>'
    '<polyline points="42,68 54,56 64,63 80,44" fill="none" stroke="#5eead4" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="80" cy="44" r="5" fill="#ffffff"/>'
    '</svg>'
)

SW_JS = """// Quant Science Spot PWA Service Worker (Network-First, never serves stale prices when online)
const CACHE_NAME = 'qs-spot-pwa-v1';
self.addEventListener('install', event => {
  self.skipWaiting();
});
self.addEventListener('activate', event => {
  event.waitUntil(self.clients.claim());
});
self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  event.respondWith(
    fetch(req)
      .then(resp => {
        if (resp && resp.ok && (req.url.endsWith('/') || req.url.endsWith('/dashboard.html') || req.url.endsWith('/icon.svg'))) {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then(c => c.put(req, clone)).catch(() => {});
        }
        return resp;
      })
      .catch(() => caches.match(req))
  );
});
"""

# ---------------------------------------------------------------------------
# Pure-Python ISO/IEC 18004 QR Code Encoder (Byte Mode, EC Level L, V1-V4)
# ---------------------------------------------------------------------------
_QR_VER_SPECS: list[tuple[int, int, int, int, list[int]]] = [
    # (version, size, data_codewords, ec_codewords, alignment_centers)
    (1, 21, 19, 7, []),
    (2, 25, 34, 10, [6, 18]),
    (3, 29, 55, 15, [6, 22]),
    (4, 33, 80, 20, [6, 26]),
]

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_v = 1
for _i in range(255):
    _GF_EXP[_i] = _v
    _GF_LOG[_v] = _i
    _v <<= 1
    if _v & 0x100:
        _v ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        factor = [1, _GF_EXP[i]]
        nxt = [0] * (len(poly) + 1)
        for j, p in enumerate(poly):
            nxt[j] ^= _gf_mul(p, factor[0])
            nxt[j + 1] ^= _gf_mul(p, factor[1])
        poly = nxt
    return poly


def _rs_encode(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator(ec_count)
    rem = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = rem[i]
        if coef != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], coef)
    return rem[len(data):]


def _qr_format_bits(mask_id: int) -> int:
    """Compute 15-bit BCH(15,5) format info for EC Level L (0b01) and mask_id (0..7)."""
    data = (0b01 << 3) | (mask_id & 0x7)
    rem = data << 10
    for shift in range(14, 9, -1):
        if rem & (1 << shift):
            rem ^= 0x537 << (shift - 10)
    return ((data << 10) | rem) ^ 0x5412


def _qr_mask_cond(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _qr_penalty(mat: list[list[bool]]) -> int:
    n = len(mat)
    score = 0
    # Rule 1: runs of >=5 same color
    for r in range(n):
        run = 1
        for c in range(1, n):
            if mat[r][c] == mat[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(n):
        run = 1
        for r in range(1, n):
            if mat[r][c] == mat[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    # Rule 2: 2x2 blocks
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if mat[r][c + 1] == v and mat[r + 1][c] == v and mat[r + 1][c + 1] == v:
                score += 3
    # Rule 4: dark ratio balance
    dark = sum(1 for row in mat for cell in row if cell)
    pct = (dark * 100) / (n * n)
    score += int(abs(pct - 50) // 5) * 10
    return score


def generate_qr_matrix(text: str) -> list[list[bool]]:
    """Encode UTF-8 text (up to 78 bytes) into a standard ISO/IEC 18004 QR boolean matrix (True = dark)."""
    raw = text.encode("utf-8")
    spec = None
    for s in _QR_VER_SPECS:
        # 4-bit mode + 8-bit length = 12 bits -> 2 bytes overhead -> max bytes = data_cw - 2
        if len(raw) <= s[2] - 2:
            spec = s
            break
    if spec is None:
        raise ValueError(f"QR payload too long ({len(raw)} bytes, max 78 bytes)")

    ver, size, data_cw, ec_cw, align = spec
    bits: list[int] = []

    def _push(val: int, width: int) -> None:
        for k in range(width - 1, -1, -1):
            bits.append((val >> k) & 1)

    _push(0b0100, 4)  # Byte mode
    _push(len(raw), 8)
    for b in raw:
        _push(b, 8)

    cap_bits = data_cw * 8
    term = min(4, cap_bits - len(bits))
    bits.extend([0] * term)
    while len(bits) % 8 != 0:
        bits.append(0)
    codewords = [
        sum(bits[i + k] << (7 - k) for k in range(8))
        for i in range(0, len(bits), 8)
    ]
    pad_bytes = (0xEC, 0x11)
    p_idx = 0
    while len(codewords) < data_cw:
        codewords.append(pad_bytes[p_idx % 2])
        p_idx += 1

    ec_bytes = _rs_encode(codewords, ec_cw)
    all_bytes = codewords + ec_bytes
    stream = [(b >> (7 - k)) & 1 for b in all_bytes for k in range(8)]

    mat: list[list[bool]] = [[False] * size for _ in range(size)]
    func: list[list[bool]] = [[False] * size for _ in range(size)]

    def _set_func(r: int, c: int, dark: bool) -> None:
        if 0 <= r < size and 0 <= c < size:
            mat[r][c] = dark
            func[r][c] = True

    def _draw_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if 0 <= dr <= 6 and 0 <= dc <= 6:
                    dark = (
                        dr in (0, 6)
                        or dc in (0, 6)
                        or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                else:
                    dark = False
                _set_func(r, c, dark)

    _draw_finder(0, 0)
    _draw_finder(0, size - 7)
    _draw_finder(size - 7, 0)

    # Alignment patterns (V2-V4)
    for cr in align:
        for cc in align:
            if func[cr][cc]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) != 1
                    _set_func(cr + dr, cc + dc, dark)

    # Timing patterns
    for i in range(8, size - 8):
        if not func[6][i]:
            _set_func(6, i, i % 2 == 0)
        if not func[i][6]:
            _set_func(i, 6, i % 2 == 0)

    # Dark module + reserve format info positions
    _set_func(4 * ver + 9, 8, True)
    fmt_coords_1 = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    fmt_coords_2 = [
        (size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8),
        (size - 5, 8), (size - 6, 8), (size - 7, 8),
        (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5),
        (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1),
    ]
    for r, c in fmt_coords_1 + fmt_coords_2:
        func[r][c] = True

    # Zigzag data bit placement
    bit_i = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r][c]:
                    mat[r][c] = bool(stream[bit_i]) if bit_i < len(stream) else False
                    bit_i += 1
        upward = not upward
        col -= 2

    # Pick lowest-penalty mask
    best_mat = None
    best_score = 10**9
    for mask_id in range(8):
        cand = [row[:] for row in mat]
        for r in range(size):
            for c in range(size):
                if not func[r][c] and _qr_mask_cond(mask_id, r, c):
                    cand[r][c] = not cand[r][c]
        fmt = _qr_format_bits(mask_id)
        for idx, (r, c) in enumerate(fmt_coords_1):
            cand[r][c] = bool((fmt >> (14 - idx)) & 1)
        for idx, (r, c) in enumerate(fmt_coords_2):
            cand[r][c] = bool((fmt >> (14 - idx)) & 1)
        sc = _qr_penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand

    assert best_mat is not None
    return best_mat


def qr_to_svg(text: str, module_px: int = 8, quiet: int = 4) -> str:
    """Render a crisp, high-contrast scannable QR code as inline SVG."""
    mat = generate_qr_matrix(text)
    n = len(mat)
    total = (n + 2 * quiet) * module_px
    rects: list[str] = []
    for r, row in enumerate(mat):
        for c, dark in enumerate(row):
            if dark:
                x = (c + quiet) * module_px
                y = (r + quiet) * module_px
                rects.append(f'<rect x="{x}" y="{y}" width="{module_px}" height="{module_px}"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="100%" height="100%" shape-rendering="crispEdges" role="img" aria-label="QR {html.escape(text)}">'
        f'<rect width="{total}" height="{total}" fill="#ffffff" rx="12"/>'
        f'<g fill="#060b0d">{"".join(rects)}</g>'
        f'</svg>'
    )


def qr_to_ascii(text: str, quiet: int = 2) -> str:
    """Render a compact terminal QR code using Unicode half-blocks (black on white via inverted polarity)."""
    mat = generate_qr_matrix(text)
    n = len(mat)
    padded: list[list[bool]] = (
        [[False] * (n + 2 * quiet) for _ in range(quiet)]
        + [[False] * quiet + row + [False] * quiet for row in mat]
        + [[False] * (n + 2 * quiet) for _ in range(quiet)]
    )
    lines: list[str] = []
    # White background (light module = filled block on dark terminal) makes phone scanning reliable
    for r in range(0, len(padded), 2):
        top_row = padded[r]
        bot_row = padded[r + 1] if r + 1 < len(padded) else [False] * len(top_row)
        chars: list[str] = []
        for top_dark, bot_dark in zip(top_row, bot_row):
            t_light = not top_dark
            b_light = not bot_dark
            if t_light and b_light:
                chars.append("█")
            elif t_light and not b_light:
                chars.append("▀")
            elif not t_light and b_light:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append("".join(chars))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# LAN Detection & Safe HTTP Server
# ---------------------------------------------------------------------------
def detect_lan_ip() -> str:
    """Detect primary local WiFi/LAN IPv4 without sending external network packets."""
    for target in (("8.8.8.8", 80), ("1.1.1.1", 80), ("192.168.1.1", 80)):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.settimeout(0.3)
            sock.connect(target)
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            continue
        finally:
            sock.close()
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return "127.0.0.1"


def _load_json_safe(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def build_status_payload(base_dir: Path, lan_ip: str, port: int) -> dict[str, Any]:
    """Build lightweight live status payload for auto-poll refresh & mobile connectivity."""
    dash_path = base_dir / "reports" / "dashboard.html"
    pw = _load_json_safe(base_dir / "state" / "paper_wallet.json", {})
    wl = _load_json_safe(base_dir / "state" / "watchlist_state.json", {})
    rw = _load_json_safe(base_dir / "state" / "real_money_wallet.json", {})
    guard = _load_json_safe(base_dir / "data" / "intraday_guard_latest.json", {})
    scan = _load_json_safe(base_dir / "data" / "latest_scan.json", {})
    cfg = _load_json_safe(base_dir / "config" / "scanner_config.json", {})

    state_files = [
        dash_path,
        base_dir / "state" / "paper_wallet.json",
        base_dir / "state" / "watchlist_state.json",
        base_dir / "state" / "real_money_wallet.json",
        base_dir / "data" / "latest_scan.json",
    ]
    mtimes = [p.stat().st_mtime for p in state_files if p.exists()]
    dash_mtime = dash_path.stat().st_mtime if dash_path.exists() else 0.0
    latest_mtime = max(mtimes) if mtimes else 0.0

    curve = pw.get("equity_curve") or []
    live_eq = float(curve[-1].get("equity_usd", pw.get("initial_balance_usd", 10000.0))) if curve else float(pw.get("initial_balance_usd", 10000.0))
    open_pos = [p for p in (wl.get("positions") or []) if str(p.get("status") or "") not in ("CLOSED", "STOPPED_OUT", "TP2_HIT", "TIME_STOPPED")]

    fx = float(rw.get("usd_to_idr") or 16500.0)
    rm_curve = rw.get("equity_curve") or []
    rm_eq_usd = float(rm_curve[-1].get("equity_usd", 0.0)) if rm_curve else 0.0
    rm_eq_idr = int(round(rm_eq_usd * fx))

    return {
        "server_mode": True,
        "version": str(cfg.get("version") or "12.13.1"),
        "dashboard_mtime": round(dash_mtime, 3),
        "state_mtime": round(latest_mtime, 3),
        "stale_html": bool(latest_mtime > dash_mtime + 1.0),
        "lan_url": f"http://{lan_ip}:{port}/",
        "local_url": f"http://127.0.0.1:{port}/",
        "live_eq_usd": round(live_eq, 2),
        "rm_eq_idr": rm_eq_idr,
        "guard_status": "ALERT" if guard.get("alert_triggered") else "SAFE",
        "open_positions": len(open_pos),
        "tickets_count": len(scan.get("real_money_order_tickets") or []),
        "server_time": int(time.time()),
    }


def make_handler_class(base_dir: Path, lan_ip: str, port: int) -> type[BaseHTTPRequestHandler]:
    """Create a request handler class bound to base_dir with strict route whitelisting."""
    regen_lock = threading.Lock()
    dash_path = base_dir / "reports" / "dashboard.html"

    def _regenerate_dashboard() -> Path:
        import web_dashboard as wd

        with regen_lock:
            return wd.generate_web_dashboard(base_dir=base_dir, output_path=dash_path)

    class QuantDashboardHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            # Keep terminal clean unless debugging
            pass

        def _send_bytes(self, code: int, content_type: str, payload: bytes, cache: str = "no-store") -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            self._send_bytes(code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            path_only, _, query = self.path.partition("?")
            if path_only in ("/", "/dashboard.html"):
                if "regen=1" in query or not dash_path.exists():
                    try:
                        _regenerate_dashboard()
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": str(exc)})
                        return
                try:
                    data = dash_path.read_bytes()
                except OSError as exc:
                    self._send_json(500, {"ok": False, "error": str(exc)})
                    return
                self._send_bytes(200, "text/html; charset=utf-8", data)
                return

            if path_only == "/manifest.webmanifest":
                manifest = {
                    "name": "Quant Science Spot Analyst",
                    "short_name": "Quant Spot",
                    "description": "Pure Spot Halal Crypto Quant Dashboard (Virtual & Tokocrypto Real-Money)",
                    "start_url": "/",
                    "display": "standalone",
                    "orientation": "portrait-primary",
                    "background_color": "#060b0d",
                    "theme_color": "#060b0d",
                    "icons": [
                        {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}
                    ],
                }
                self._send_bytes(
                    200,
                    "application/manifest+json; charset=utf-8",
                    json.dumps(manifest).encode("utf-8"),
                    cache="public, max-age=3600",
                )
                return

            if path_only == "/sw.js":
                self._send_bytes(200, "application/javascript; charset=utf-8", SW_JS.encode("utf-8"), cache="no-cache")
                return

            if path_only == "/icon.svg":
                self._send_bytes(200, "image/svg+xml; charset=utf-8", BRAND_ICON_SVG.encode("utf-8"), cache="public, max-age=86400")
                return

            if path_only == "/api/status":
                self._send_json(200, build_status_payload(base_dir, lan_ip, port))
                return

            if path_only == "/api/qr":
                lan_url = f"http://{lan_ip}:{port}/"
                self._send_json(
                    200,
                    {
                        "lan_url": lan_url,
                        "local_url": f"http://127.0.0.1:{port}/",
                        "lan_ip": lan_ip,
                        "port": port,
                        "qr_svg": qr_to_svg(lan_url, module_px=8, quiet=4),
                    },
                )
                return

            if path_only == "/api/tax-csv":
                import urllib.parse
                import ops_analytics as oa

                qs = urllib.parse.parse_qs(query)
                yr = (qs.get("year") or ["ALL"])[0]
                rw = _load_json_safe(base_dir / "state" / "real_money_wallet.json", {})
                rep = oa.build_pmk50_tax_report(rw, year=None if yr == "ALL" else yr)
                fname = f"rekap_pajak_pmk50_{yr}.csv"
                payload = rep["csv_text"].encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(payload)
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            path_only = self.path.partition("?")[0]
            if path_only == "/api/refresh":
                try:
                    _regenerate_dashboard()
                    st = build_status_payload(base_dir, lan_ip, port)
                    st["ok"] = True
                    self._send_json(200, st)
                except Exception as exc:
                    self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(404, {"error": "Not found"})

    return QuantDashboardHandler


def _probe_existing_server(port: int) -> bool:
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/status", method="GET")
        with urllib.request.urlopen(req, timeout=0.8) as resp:
            if resp.status == 200:
                body = json.loads(resp.read().decode("utf-8"))
                return bool(body.get("server_mode"))
    except Exception:
        return False
    return False


def start_server(
    host: str = "0.0.0.0",
    port: int = DEFAULT_PORT,
    base_dir: Path | None = None,
    open_browser: bool = True,
    regen_on_start: bool = True,
) -> None:
    root = base_dir or BASE_DIR
    lan_ip = detect_lan_ip()
    local_url = f"http://127.0.0.1:{port}/"
    lan_url = f"http://{lan_ip}:{port}/"

    if _probe_existing_server(port):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/refresh", method="POST", data=b"")
            urllib.request.urlopen(req, timeout=3.0).close()
        except Exception:
            pass
        print(f"[Quant Science Server] Sudah berjalan di {local_url} (HP WiFi: {lan_url})")
        if open_browser:
            webbrowser.open(local_url)
        return

    if regen_on_start:
        try:
            import web_dashboard as wd

            wd.generate_web_dashboard(base_dir=root, output_path=root / "reports" / "dashboard.html")
        except Exception as exc:
            print(f"[WARN] Gagal regenerate awal: {exc}")

    handler_cls = make_handler_class(root, lan_ip, port)
    server = ThreadingHTTPServer((host, port), handler_cls)
    actual_port = server.server_address[1]
    local_url = f"http://127.0.0.1:{actual_port}/"
    lan_url = f"http://{lan_ip}:{actual_port}/"

    print("=" * 62)
    print("  Quant Science Spot — Mobile LAN & PWA Dashboard Server")
    print("=" * 62)
    print(f"  Desktop URL : {local_url}")
    print(f"  Mobile WiFi : {lan_url}")
    print("  PWA Install : Buka link di Chrome/Safari HP -> Add to Home Screen")
    print("  Stop Server : Tekan Ctrl+C")
    print("=" * 62)
    try:
        print("\nScan QR ini dari kamera HP (WiFi sama dengan laptop):\n")
        print(qr_to_ascii(lan_url))
        print()
    except Exception:
        pass

    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(local_url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Quant Science Server] Dihentikan dengan aman.")
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Quant Science Mobile LAN + PWA Dashboard Server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0 for WiFi LAN access)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"HTTP port (default: {DEFAULT_PORT})")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open desktop browser")
    parser.add_argument("--no-regen", action="store_true", help="Serve existing dashboard.html without regenerating on start")
    args = parser.parse_args()
    start_server(
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
        regen_on_start=not args.no_regen,
    )


if __name__ == "__main__":
    main()
