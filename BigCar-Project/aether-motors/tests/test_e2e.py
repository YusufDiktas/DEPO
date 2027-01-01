"""End-to-end QA test suite for Aether GT-1 showcase website.

Uses Python 3.13 standard library ONLY (no pip dependencies, no Node/npm).
Verifies live server.py on an ephemeral port with an isolated temp SQLite DB:
  - Static assets & MIME types
  - HTML semantic structure, accessibility, ID/ARIA/anchor integrity
  - Full API flow & security protections
  - JS safety & DOM ID reference checks
  - Headless Chrome (CDP) console errors, image loading, horizontal overflow,
    interactive configurator / simulator / modal / lookup / newsletter / drawer
    flows, and desktop + mobile screenshots.
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import server  # noqa: E402

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(shutil.which("chrome") or ""),
    Path(shutil.which("chromium") or ""),
]


def find_chrome() -> Path | None:
    for candidate in CHROME_CANDIDATES:
        if candidate and str(candidate) not in ("", ".") and candidate.is_file():
            return candidate
    return None


class MinimalCDPClient:
    """Tiny RFC-6455 WebSocket client for Chrome DevTools Protocol (stdlib only)."""

    def __init__(self, ws_url: str, timeout: float = 20.0) -> None:
        parsed = urllib.parse.urlparse(ws_url)
        self.host = parsed.hostname or "127.0.0.1"
        self.port = parsed.port or 80
        self.path = parsed.path or "/"
        if parsed.query:
            self.path += f"?{parsed.query}"
        self.sock = socket.create_connection((self.host, self.port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._buf = bytearray()
        self._msg_id = 0
        self.events: list[dict[str, Any]] = []
        self._handshake()

    def _handshake(self) -> None:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake failed: connection closed")
            self._buf.extend(chunk)
        header_end = self._buf.index(b"\r\n\r\n") + 4
        header_text = bytes(self._buf[:header_end]).decode("latin-1")
        del self._buf[:header_end]
        if "101" not in header_text.splitlines()[0]:
            raise RuntimeError(f"WebSocket upgrade rejected: {header_text.splitlines()[0]}")
        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected.lower() not in header_text.lower():
            raise RuntimeError("WebSocket accept key mismatch")

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError("WebSocket closed unexpectedly")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _recv_frame(self) -> tuple[int, bytes]:
        while True:
            b1, b2 = self._read_exact(2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask_key = self._read_exact(4) if masked else b""
            payload = self._read_exact(length)
            if masked:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
            if opcode == 0x9:  # ping -> pong
                self._send_frame(payload, opcode=0xA)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode == 0x8:  # close
                raise RuntimeError("WebSocket closed by server")
            return opcode, payload

    def _send_frame(self, payload: bytes, opcode: int = 0x1) -> None:
        mask_key = os.urandom(4)
        header = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", n))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_message(self) -> dict[str, Any]:
        chunks = bytearray()
        opcode = 0
        while True:
            op, data = self._recv_frame()
            if op == 0x1:
                chunks = bytearray(data)
                opcode = op
                break
            elif op == 0x2:
                chunks = bytearray(data)
                opcode = op
                break
        if opcode == 0x1:
            return json.loads(chunks.decode("utf-8"))
        raise RuntimeError(f"Unexpected frame opcode {opcode}")

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._msg_id += 1
        req_id = self._msg_id
        msg: dict[str, Any] = {"id": req_id, "method": method}
        if params:
            msg["params"] = params
        self._send_frame(json.dumps(msg).encode("utf-8"))
        while True:
            resp = self._recv_message()
            if resp.get("id") == req_id:
                if "error" in resp:
                    raise RuntimeError(f"CDP error in {method}: {resp['error']}")
                return resp.get("result", {})
            self.events.append(resp)

    def evaluate(self, expression: str, await_promise: bool = True) -> Any:
        res = self.send(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": await_promise,
            },
        )
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS exception: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    def pump_events(self, duration: float = 0.25) -> None:
        end = time.time() + duration
        prev_timeout = self.sock.gettimeout()
        try:
            while time.time() < end:
                remaining = max(0.02, end - time.time())
                self.sock.settimeout(remaining)
                try:
                    msg = self._recv_message()
                    self.events.append(msg)
                except (TimeoutError, socket.timeout):
                    break
        finally:
            self.sock.settimeout(prev_timeout)

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


class HtmlAuditParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.meta_viewport: str | None = None
        self.ids: list[str] = []
        self.h1_count = 0
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.inline_styles: list[str] = []
        self.inline_handlers: list[str] = []
        self.assets: list[tuple[str, str]] = []
        self.imgs: list[dict[str, str]] = []
        self.hrefs: list[dict[str, str]] = []
        self.id_refs: list[tuple[str, str, str]] = []  # (tag, attr, value)
        self.has_main = False
        self.has_header = False
        self.has_footer = False
        self.nav_labels: list[str] = []
        self.dialogs: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        attrs = {k.lower(): (v if v is not None else "") for k, v in attrs_list}
        self.tags.append((tag, attrs))

        if tag == "html":
            self.html_lang = attrs.get("lang")
        elif tag == "meta" and attrs.get("name", "").lower() == "viewport":
            self.meta_viewport = attrs.get("content")
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "main":
            self.has_main = True
        elif tag == "header":
            self.has_header = True
        elif tag == "footer":
            self.has_footer = True
        elif tag == "nav":
            self.nav_labels.append(attrs.get("aria-label", ""))

        if "id" in attrs and attrs["id"]:
            self.ids.append(attrs["id"])
        if "style" in attrs:
            self.inline_styles.append(f"<{tag} id={attrs.get('id', '')}>")
        for attr_name in attrs:
            if attr_name.startswith("on"):
                self.inline_handlers.append(f"<{tag} {attr_name}>")

        if attrs.get("role") == "dialog":
            self.dialogs.append(attrs)

        if tag == "link" and attrs.get("rel") == "stylesheet" and attrs.get("href"):
            self.assets.append(("css", attrs["href"]))
        elif tag == "script" and attrs.get("src"):
            self.assets.append(("js", attrs["src"]))
        elif tag == "img":
            self.imgs.append(attrs)
            if attrs.get("src"):
                self.assets.append(("img", attrs["src"]))

        if tag == "a" and "href" in attrs:
            self.hrefs.append(attrs)

        for ref_attr in ("aria-labelledby", "aria-controls", "aria-describedby", "for"):
            if ref_attr in attrs and attrs[ref_attr]:
                for token in attrs[ref_attr].split():
                    self.id_refs.append((tag, ref_attr, token))


class AetherE2ETestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory(prefix="aether-e2e-")
        cls.db_path = Path(cls._tmpdir.name) / "e2e.db"
        cls.httpd = server.create_app_server(
            "127.0.0.1",
            0,
            db_path=cls.db_path,
            static_root=PROJECT_ROOT,
        )
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls._server_thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls._server_thread.start()

        env_dir = os.environ.get("QA_SCREENSHOT_DIR")
        cls.screenshot_dir = Path(env_dir) if env_dir else Path(cls._tmpdir.name) / "screenshots"
        cls.screenshot_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls._server_thread.join(timeout=5)
        cls._tmpdir.cleanup()

    def _http_raw(
        self,
        path: str,
        method: str = "GET",
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()

    def _http_json(
        self,
        path: str,
        method: str = "GET",
        payload: Any = None,
    ) -> tuple[int, dict[str, str], Any]:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        status, resp_headers, raw = self._http_raw(path, method=method, body=body, headers=headers)
        data = json.loads(raw.decode("utf-8")) if raw else None
        return status, resp_headers, data

    def test_01_static_assets_and_security_headers(self) -> None:
        status, headers, html_bytes = self._http_raw("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("content-type", ""))
        self.assertGreater(len(html_bytes), 1000)

        # Security headers on HTML response
        self.assertEqual(headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(headers.get("x-frame-options"), "DENY")
        self.assertEqual(headers.get("referrer-policy"), "strict-origin-when-cross-origin")
        self.assertIn("default-src", headers.get("content-security-policy", ""))

        expected_assets = [
            ("styles/tokens.css", "text/css"),
            ("styles/main.css", "text/css"),
            ("js/app.js", "javascript"),
            ("assets/hero-obsidian.png", "image/png"),
            ("assets/hero-titanium.png", "image/png"),
            ("assets/hero-glacier.png", "image/png"),
            ("assets/hero-crimson.png", "image/png"),
            ("assets/interior.png", "image/png"),
        ]
        for rel_path, expected_mime in expected_assets:
            st, hdrs, body = self._http_raw(f"/{rel_path}")
            self.assertEqual(st, 200, f"Asset failed: {rel_path}")
            self.assertIn(expected_mime, hdrs.get("content-type", ""), f"Bad MIME for {rel_path}")
            self.assertGreater(len(body), 0, f"Empty asset: {rel_path}")
            if rel_path.endswith(".png"):
                self.assertEqual(body[:8], b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {rel_path}")

    def test_02_html_semantics_aria_and_integrity(self) -> None:
        html_text = (PROJECT_ROOT / "index.html").read_text(encoding="utf-8")
        parser = HtmlAuditParser()
        parser.feed(html_text)

        self.assertEqual(parser.html_lang, "tr")
        self.assertEqual(parser.h1_count, 1)
        self.assertIsNotNone(parser.meta_viewport)
        self.assertIn("width=device-width", parser.meta_viewport or "")
        self.assertTrue(parser.has_main)
        self.assertTrue(parser.has_header)
        self.assertTrue(parser.has_footer)
        self.assertTrue(all(lbl.strip() for lbl in parser.nav_labels), "Nav missing aria-label")

        # Duplicate IDs
        seen: set[str] = set()
        dupes: set[str] = set()
        for el_id in parser.ids:
            if el_id in seen:
                dupes.add(el_id)
            seen.add(el_id)
        self.assertEqual(dupes, set(), f"Duplicate IDs found: {dupes}")

        # Broken ID references (aria-labelledby, aria-controls, aria-describedby, for)
        broken_refs = [ref for ref in parser.id_refs if ref[2] not in seen]
        self.assertEqual(broken_refs, [], f"Broken ID refs: {broken_refs}")

        # Dialogs & drawer accessibility
        self.assertGreaterEqual(len(parser.dialogs), 2)
        for dlg in parser.dialogs:
            self.assertEqual(dlg.get("aria-modal"), "true")
            self.assertTrue(
                dlg.get("aria-label") or dlg.get("aria-labelledby"),
                f"Dialog missing accessible name: {dlg}",
            )

        # Dead href="#" and broken internal anchor links
        for link in parser.hrefs:
            href = link.get("href", "").strip()
            self.assertNotEqual(href, "#", f"Dead href='#' link found: {link}")
            self.assertNotEqual(href, "", f"Empty href link found: {link}")
            if href.startswith("#"):
                target = href[1:]
                self.assertIn(target, seen, f"Broken anchor target #{target}")

        # No inline styles / inline handlers (CSP strictness)
        self.assertEqual(parser.inline_styles, [], f"Inline styles found: {parser.inline_styles}")
        self.assertEqual(parser.inline_handlers, [], f"Inline handlers found: {parser.inline_handlers}")

        # Every img has width, height, alt attribute
        for img in parser.imgs:
            self.assertIn("alt", img, f"Image missing alt: {img}")
            self.assertTrue(img.get("width") and img.get("height"), f"Image missing dimensions: {img}")

        # Every referenced local asset in HTML exists and returns 200
        for _kind, ref in parser.assets:
            if not ref.startswith(("http://", "https://", "data:")):
                st, _h, body = self._http_raw(f"/{ref.lstrip('/')}")
                self.assertEqual(st, 200, f"Referenced HTML asset failed: {ref}")
                self.assertGreater(len(body), 0)

    def test_03_js_safety_and_dom_references(self) -> None:
        js_text = (PROJECT_ROOT / "js" / "app.js").read_text(encoding="utf-8")
        html_text = (PROJECT_ROOT / "index.html").read_text(encoding="utf-8")
        parser = HtmlAuditParser()
        parser.feed(html_text)
        html_ids = set(parser.ids)

        # Disallow dangerous DOM sinks
        for bad_pattern in (r"\.innerHTML\s*=", r"\.outerHTML\s*=", r"document\.write\s*\(", r"\beval\s*\("):
            self.assertIsNone(
                re.search(bad_pattern, js_text),
                f"Unsafe JS sink found matching {bad_pattern}",
            )

        # Static getElementById references (excluding template literals)
        for match in re.finditer(r"getElementById\(['\"]([A-Za-z0-9_-]+)['\"]\)", js_text):
            ref_id = match.group(1)
            self.assertIn(ref_id, html_ids, f"JS references missing HTML id='{ref_id}'")

        # No broken CSS var() usages against styles/tokens.css
        tokens_css = (PROJECT_ROOT / "styles" / "tokens.css").read_text(encoding="utf-8")
        main_css = (PROJECT_ROOT / "styles" / "main.css").read_text(encoding="utf-8")
        defined_vars = set(re.findall(r"(--[a-zA-Z0-9-]+)\s*:", tokens_css + "\n" + main_css))
        used_vars = set(re.findall(r"var\(\s*(--[a-zA-Z0-9-]+)", main_css))
        missing_vars = sorted(used_vars - defined_vars)
        self.assertEqual(missing_vars, [], f"Undefined CSS variables: {missing_vars}")

    def test_04_full_api_flow_and_security(self) -> None:
        # Health
        st, hdrs, health = self._http_json("/api/health")
        self.assertEqual(st, 200)
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["db"], "connected")
        self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")

        # Models
        st, _h, models = self._http_json("/api/models")
        self.assertEqual(st, 200)
        self.assertEqual(len(models["trims"]), 3)
        self.assertEqual(len(models["paints"]), 4)
        self.assertEqual(len(models["wheels"]), 3)
        self.assertEqual(len(models["interiors"]), 3)

        # Configure valid
        st, _h, cfg = self._http_json(
            "/api/configure",
            method="POST",
            payload={
                "trimId": "performance",
                "paintId": "crimson",
                "wheelId": "forged-21",
                "interiorId": "alabaster-nappa",
            },
        )
        self.assertEqual(st, 200)
        self.assertEqual(cfg["totalPrice"], 5290000 + 110000 + 165000 + 120000)
        self.assertEqual(cfg["rangeKm"], 650)
        self.assertEqual(cfg["currency"], "TRY")
        self.assertEqual(cfg["imageUrl"], "assets/hero-crimson.png")

        # Configure invalid
        st, _h, _err = self._http_json(
            "/api/configure",
            method="POST",
            payload={"trimId": "invalid", "paintId": "obsidian", "wheelId": "aero-19", "interiorId": "obsidian-leather"},
        )
        self.assertEqual(st, 400)

        # Summary baseline
        st, _h, summary_before = self._http_json("/api/test-drives/summary")
        self.assertEqual(st, 200)
        base_count = summary_before["totalReservations"]

        # Book test drive
        tomorrow = (dt.date.today() + dt.timedelta(days=2)).isoformat()
        st, _h, booking = self._http_json(
            "/api/test-drives",
            method="POST",
            payload={
                "fullName": "QA Test Kullanıcısı",
                "email": "qa@aether-test.example",
                "phone": "0532 555 01 99",
                "city": "İstanbul",
                "preferredDate": tomorrow,
                "trimId": "performance",
                "notes": "E2E doğrulama testi",
            },
        )
        self.assertEqual(st, 201)
        code = booking["confirmationCode"]
        self.assertTrue(code.startswith("AET-"))
        self.assertNotIn("email", booking)
        self.assertNotIn("phone", booking)
        self.assertNotIn("fullName", booking)

        # Summary incremented
        st, _h, summary_after = self._http_json("/api/test-drives/summary")
        self.assertEqual(st, 200)
        self.assertEqual(summary_after["totalReservations"], base_count + 1)
        self.assertEqual(summary_after["popularTrim"], "performance")

        # Masked code lookup (case-insensitive)
        st, _h, lookup = self._http_json(f"/api/test-drives/{code.lower()}")
        self.assertEqual(st, 200)
        self.assertEqual(lookup["confirmationCode"], code)
        self.assertEqual(lookup["trimId"], "performance")
        self.assertNotIn("email", lookup)
        self.assertNotIn("fullName", lookup)

        # Missing code 404
        st, _h, _missing = self._http_json("/api/test-drives/AET-NOTFOUND")
        self.assertEqual(st, 404)

        # Invalid booking payload -> 400
        st, _h, _bad = self._http_json(
            "/api/test-drives",
            method="POST",
            payload={"fullName": "X", "email": "not-an-email", "phone": "123", "city": "İstanbul", "preferredDate": "2020-01-01", "trimId": "standart"},
        )
        self.assertEqual(st, 400)

        # Newsletter subscribe + idempotent re-subscribe
        nl_email = "qa-newsletter@aether-test.example"
        st1, _h, d1 = self._http_json("/api/newsletter", method="POST", payload={"email": nl_email})
        self.assertEqual(st1, 201)
        self.assertEqual(d1["status"], "subscribed")
        st2, _h, d2 = self._http_json("/api/newsletter", method="POST", payload={"email": nl_email.upper()})
        self.assertEqual(st2, 200)
        self.assertEqual(d2["status"], "already_subscribed")
        st3, _h, _d3 = self._http_json("/api/newsletter", method="POST", payload={"email": "bad-email"})
        self.assertEqual(st3, 400)

        # Oversized body -> 413
        huge_body = json.dumps({"email": "a" * 20000}).encode("utf-8")
        st_big, _h, _ = self._http_raw(
            "/api/newsletter",
            method="POST",
            body=huge_body,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_big, 413)

        # Path traversal & sensitive files blocked
        for bad_path in (
            "/../server.py",
            "/%2e%2e/server.py",
            "/server.py",
            "/data/aether.db",
            "/tests/test_api.py",
            "/docs/PLAN.md",
            "/.env",
        ):
            st_sec, _h, _ = self._http_raw(bad_path)
            self.assertEqual(st_sec, 403, f"Expected 403 for sensitive path {bad_path}, got {st_sec}")

    def test_05_headless_chrome_dom_interactions_and_screenshots(self) -> None:
        chrome_exe = find_chrome()
        self.assertIsNotNone(chrome_exe, "Headless Chrome executable not found")

        user_data_dir = Path(self._tmpdir.name) / "chrome-profile"
        user_data_dir.mkdir(parents=True, exist_ok=True)
        port_file = user_data_dir / "DevToolsActivePort"

        proc = subprocess.Popen(
            [
                str(chrome_exe),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--hide-scrollbars",
                "--remote-debugging-port=0",
                f"--user-data-dir={user_data_dir}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        cdp: MinimalCDPClient | None = None
        try:
            # Wait for DevToolsActivePort
            deadline = time.time() + 15
            while not port_file.exists() and time.time() < deadline:
                time.sleep(0.1)
            self.assertTrue(port_file.exists(), "Chrome did not write DevToolsActivePort")
            devtools_port = int(port_file.read_text(encoding="utf-8").splitlines()[0].strip())

            # Get page target WebSocket URL
            with urllib.request.urlopen(f"http://127.0.0.1:{devtools_port}/json/list", timeout=10) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
            page_targets = [t for t in targets if t.get("type") == "page"]
            self.assertTrue(page_targets, "No Chrome page target found")
            ws_url = page_targets[0]["webSocketDebuggerUrl"]

            cdp = MinimalCDPClient(ws_url, timeout=25.0)
            cdp.send("Page.enable")
            cdp.send("Runtime.enable")
            cdp.send("Network.enable")

            def collect_errors() -> tuple[list[str], list[str], list[str]]:
                cdp.pump_events(0.25)
                js_errs: list[str] = []
                console_errs: list[str] = []
                net_errs: list[str] = []
                for ev in cdp.events:
                    m = ev.get("method")
                    p = ev.get("params", {})
                    if m == "Runtime.exceptionThrown":
                        det = p.get("exceptionDetails", {})
                        js_errs.append(det.get("text", str(det)))
                    elif m == "Runtime.consoleAPICalled" and p.get("type") == "error":
                        console_errs.append(str(p.get("args", [])))
                    elif m == "Network.responseReceived":
                        resp_info = p.get("response", {})
                        url = resp_info.get("url", "")
                        status = resp_info.get("status", 200)
                        if status >= 400 and not url.endswith("/AET-BADCODE"):
                            net_errs.append(f"{status} {url}")
                return js_errs, console_errs, net_errs

            def save_shot(filename: str, beyond_viewport: bool = False) -> Path:
                params: dict[str, Any] = {"format": "png", "captureBeyondViewport": beyond_viewport}
                shot = cdp.send("Page.captureScreenshot", params)
                out_path = self.screenshot_dir / filename
                out_path.write_bytes(base64.b64decode(shot["data"]))
                return out_path

            # --- DESKTOP 1440x900 ---
            cdp.send(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
            )
            cdp.send("Page.navigate", {"url": self.base_url})
            # Wait for load event & initial API fetches
            time.sleep(1.5)
            cdp.pump_events(0.5)

            # Force reveal sections visible after scrolling so screenshots show real rendered state
            desktop_info = cdp.evaluate(
                """
                (() => {
                  const imgs = Array.from(document.querySelectorAll('img')).map(i => ({
                    src: i.getAttribute('src'),
                    complete: i.complete,
                    naturalWidth: i.naturalWidth
                  }));
                  return {
                    lang: document.documentElement.lang,
                    title: document.title,
                    scrollWidth: document.documentElement.scrollWidth,
                    innerWidth: window.innerWidth,
                    scrollHeight: document.body.scrollHeight,
                    offlineHidden: document.getElementById('config-offline-note').hidden,
                    imgs
                  };
                })()
                """
            )
            self.assertEqual(desktop_info["lang"], "tr")
            self.assertLessEqual(
                desktop_info["scrollWidth"],
                desktop_info["innerWidth"],
                f"Desktop horizontal overflow: {desktop_info['scrollWidth']} > {desktop_info['innerWidth']}",
            )
            self.assertTrue(desktop_info["offlineHidden"], "Configurator fell back to offline mode against live server!")

            # Screenshot 1: Desktop Hero (top 1440x900)
            save_shot("desktop-hero.png", beyond_viewport=False)

            # Scroll through entire page with instant scrolling to trigger IntersectionObserver + lazy loading
            cdp.evaluate(
                """
                (async () => {
                  const maxY = document.documentElement.scrollHeight;
                  const step = 450;
                  for (let y = 0; y <= maxY; y += step) {
                    window.scrollTo({ top: y, behavior: 'instant' });
                    await new Promise(r => setTimeout(r, 120));
                  }
                  window.scrollTo({ top: maxY, behavior: 'instant' });
                  await new Promise(r => setTimeout(r, 250));
                  const imgs = Array.from(document.querySelectorAll('img'));
                  await Promise.all(imgs.map(img => new Promise(resolve => {
                    const finish = () => {
                      if (typeof img.decode === 'function' && img.naturalWidth > 0) {
                        img.decode().catch(() => {}).finally(resolve);
                      } else {
                        resolve();
                      }
                    };
                    if (img.complete) {
                      finish();
                      return;
                    }
                    const timer = setTimeout(resolve, 6000);
                    img.addEventListener('load', () => { clearTimeout(timer); finish(); }, { once: true });
                    img.addEventListener('error', () => { clearTimeout(timer); resolve(); }, { once: true });
                  })));
                  // Wait for reveal CSS transitions to settle
                  await new Promise(r => setTimeout(r, 850));
                  window.scrollTo({ top: 0, behavior: 'instant' });
                  await new Promise(r => setTimeout(r, 250));
                  return true;
                })()
                """
            )
            time.sleep(0.4)

            hidden_reveals = cdp.evaluate(
                """
                Array.from(document.querySelectorAll('.reveal'))
                  .filter(el => !el.classList.contains('is-visible'))
                  .map(el => ({ tag: el.tagName, id: el.id, cls: el.className }))
                """
            )
            self.assertEqual(hidden_reveals, [], f"Desktop .reveal elements stayed hidden: {hidden_reveals}")

            # Re-verify ALL images loaded after scrolling (including lazy-loaded interior.png)
            all_imgs = cdp.evaluate(
                """
                Array.from(document.querySelectorAll('img')).map(i => ({
                  src: i.getAttribute('src'),
                  complete: i.complete,
                  naturalWidth: i.naturalWidth,
                  naturalHeight: i.naturalHeight
                }))
                """
            )
            broken_imgs = [img for img in all_imgs if not (img["complete"] and img["naturalWidth"] > 0)]
            self.assertEqual(broken_imgs, [], f"Broken or incomplete images: {broken_imgs}")

            # Screenshot 2: Desktop Full Page
            save_shot("desktop-full.png", beyond_viewport=True)

            # Capture Interior, Simulator, and Specs sections directly
            cdp.evaluate("document.getElementById('ic-mekan').scrollIntoView({ behavior: 'instant' });")
            time.sleep(0.35)
            save_shot("desktop-interior.png", beyond_viewport=False)

            # Interactive Configurator flow
            cfg_result = cdp.evaluate(
                """
                (async () => {
                  document.getElementById('konfigurator').scrollIntoView({ behavior: 'instant' });
                  document.querySelector('[data-trim-id="performance"]').click();
                  document.querySelector('[data-paint-id="crimson"]').click();
                  document.querySelector('[data-wheel-id="forged-21"]').click();
                  document.querySelector('[data-interior-id="alabaster-nappa"]').click();
                  await new Promise(r => setTimeout(r, 600));
                  return {
                    price: document.getElementById('cfg-price').textContent,
                    range: document.getElementById('cfg-range').textContent,
                    hp: document.getElementById('cfg-hp').textContent,
                    zero: document.getElementById('cfg-zero').textContent,
                    badge: document.getElementById('config-badge-text').textContent,
                    offlineHidden: document.getElementById('config-offline-note').hidden
                  };
                })()
                """
            )
            self.assertIn("5.685.000", cfg_result["price"])
            self.assertIn("650", cfg_result["range"])
            self.assertIn("980", cfg_result["hp"])
            self.assertTrue(cfg_result["offlineHidden"])

            # Wait briefly for crossfade transition to complete and capture configurator
            time.sleep(0.6)
            save_shot("desktop-configurator.png", beyond_viewport=False)

            # Interactive Range Simulator
            cdp.evaluate("document.getElementById('menzil-simulatoru').scrollIntoView({ behavior: 'instant' });")
            sim_res = cdp.evaluate(
                """
                (() => {
                  const before = document.getElementById('sim-range-val').textContent;
                  const temp = document.getElementById('sim-temp');
                  const speed = document.getElementById('sim-speed');
                  temp.value = '-5';
                  temp.dispatchEvent(new Event('input', { bubbles: true }));
                  speed.value = '130';
                  speed.dispatchEvent(new Event('input', { bubbles: true }));
                  return {
                    before,
                    after: document.getElementById('sim-range-val').textContent,
                    tempOut: document.getElementById('sim-temp-out').textContent,
                    speedOut: document.getElementById('sim-speed-out').textContent
                  };
                })()
                """
            )
            self.assertNotEqual(sim_res["before"], sim_res["after"])
            self.assertEqual(sim_res["tempOut"], "-5°C")
            self.assertEqual(sim_res["speedOut"], "130 km/s")
            time.sleep(0.35)
            save_shot("desktop-simulator.png", beyond_viewport=False)

            cdp.evaluate("document.getElementById('ozellikler').scrollIntoView({ behavior: 'instant' });")
            time.sleep(0.35)
            save_shot("desktop-specs.png", beyond_viewport=False)

            # Interactive Test Drive Modal -> Submit -> Lookup -> Escape
            tomorrow = (dt.date.today() + dt.timedelta(days=3)).isoformat()
            modal_res = cdp.evaluate(
                f"""
                (async () => {{
                  document.getElementById('btn-config-test-drive').click();
                  await new Promise(r => setTimeout(r, 350));
                  const trimPreselected = document.getElementById('td-trim').value;
                  const summaryVisible = !document.getElementById('modal-summary-pill').hidden;
                  document.getElementById('td-name').value = 'Chrome QA Test';
                  document.getElementById('td-phone').value = '0533 222 11 00';
                  document.getElementById('td-email').value = 'chrome-qa@aether-test.example';
                  document.getElementById('td-city').value = 'Ankara';
                  document.getElementById('td-date').value = '{tomorrow}';
                  document.getElementById('test-drive-form').dispatchEvent(new Event('submit', {{ cancelable: true, bubbles: true }}));
                  await new Promise(r => setTimeout(r, 500));
                  const code = document.getElementById('td-success-code').textContent;
                  const successVisible = !document.getElementById('td-success-card').hidden;
                  return {{ trimPreselected, summaryVisible, code, successVisible }};
                }})()
                """
            )
            self.assertEqual(modal_res["trimPreselected"], "performance")
            self.assertTrue(modal_res["summaryVisible"])
            self.assertTrue(modal_res["successVisible"])
            self.assertTrue(modal_res["code"].startswith("AET-"))

            # Screenshot 4: Modal showing confirmation card
            save_shot("desktop-modal-success.png", beyond_viewport=False)

            # Lookup tab check
            lookup_res = cdp.evaluate(
                f"""
                (async () => {{
                  document.getElementById('tab-lookup').click();
                  document.getElementById('lookup-code').value = '{modal_res["code"]}';
                  document.getElementById('lookup-form').dispatchEvent(new Event('submit', {{ cancelable: true, bubbles: true }}));
                  await new Promise(r => setTimeout(r, 400));
                  const visible = !document.getElementById('lookup-result').hidden;
                  const details = document.getElementById('lookup-details').textContent;
                  document.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Escape', bubbles: true }}));
                  await new Promise(r => setTimeout(r, 150));
                  return {{ visible, details, closedOnEsc: document.getElementById('test-drive-modal').hidden }};
                }})()
                """
            )
            self.assertTrue(lookup_res["visible"])
            self.assertIn("Ankara", lookup_res["details"])
            self.assertTrue(lookup_res["closedOnEsc"])

            # Newsletter submit
            nl_res = cdp.evaluate(
                """
                (async () => {
                  const inp = document.getElementById('newsletter-email');
                  inp.value = 'chrome-nl@aether-test.example';
                  document.getElementById('newsletter-form').dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
                  await new Promise(r => setTimeout(r, 400));
                  return {
                    cls: document.getElementById('newsletter-feedback').className,
                    text: document.getElementById('newsletter-feedback').textContent
                  };
                })()
                """
            )
            self.assertIn("is-success", nl_res["cls"])

            # --- MOBILE 390x844 ---
            cdp.send(
                "Emulation.setDeviceMetricsOverride",
                {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True},
            )
            cdp.send("Page.navigate", {"url": self.base_url})
            time.sleep(1.3)
            cdp.pump_events(0.4)

            mobile_info = cdp.evaluate(
                """
                (() => ({
                  scrollWidth: document.documentElement.scrollWidth,
                  innerWidth: window.innerWidth,
                  scrollHeight: document.body.scrollHeight
                }))()
                """
            )
            self.assertLessEqual(
                mobile_info["scrollWidth"],
                mobile_info["innerWidth"],
                f"Mobile horizontal overflow: {mobile_info['scrollWidth']} > {mobile_info['innerWidth']}",
            )
            save_shot("mobile-hero.png", beyond_viewport=False)

            # Scroll through mobile page with instant scrolling to trigger reveals & lazy images
            cdp.evaluate(
                """
                (async () => {
                  const maxY = document.documentElement.scrollHeight;
                  for (let y = 0; y <= maxY; y += 400) {
                    window.scrollTo({ top: y, behavior: 'instant' });
                    await new Promise(r => setTimeout(r, 110));
                  }
                  window.scrollTo({ top: maxY, behavior: 'instant' });
                  await new Promise(r => setTimeout(r, 250));
                  const imgs = Array.from(document.querySelectorAll('img'));
                  await Promise.all(imgs.map(img => new Promise(resolve => {
                    const finish = () => {
                      if (typeof img.decode === 'function' && img.naturalWidth > 0) {
                        img.decode().catch(() => {}).finally(resolve);
                      } else {
                        resolve();
                      }
                    };
                    if (img.complete) {
                      finish();
                      return;
                    }
                    const timer = setTimeout(resolve, 6000);
                    img.addEventListener('load', () => { clearTimeout(timer); finish(); }, { once: true });
                    img.addEventListener('error', () => { clearTimeout(timer); resolve(); }, { once: true });
                  })));
                  await new Promise(r => setTimeout(r, 850));
                  window.scrollTo({ top: 0, behavior: 'instant' });
                  await new Promise(r => setTimeout(r, 250));
                  return true;
                })()
                """
            )
            time.sleep(0.4)
            mobile_hidden_reveals = cdp.evaluate(
                """
                Array.from(document.querySelectorAll('.reveal'))
                  .filter(el => !el.classList.contains('is-visible'))
                  .map(el => ({ tag: el.tagName, id: el.id, cls: el.className }))
                """
            )
            self.assertEqual(mobile_hidden_reveals, [], f"Mobile .reveal elements stayed hidden: {mobile_hidden_reveals}")
            save_shot("mobile-full.png", beyond_viewport=True)

            # Check mobile drawer open & Escape close
            drawer_res = cdp.evaluate(
                """
                (async () => {
                  const toggle = document.getElementById('menu-toggle');
                  const drawer = document.getElementById('mobile-drawer');
                  toggle.click();
                  await new Promise(r => setTimeout(r, 150));
                  const opened = !drawer.hidden && toggle.getAttribute('aria-expanded') === 'true';
                  return { opened };
                })()
                """
            )
            self.assertTrue(drawer_res["opened"])
            save_shot("mobile-drawer.png", beyond_viewport=False)
            drawer_closed = cdp.evaluate(
                """
                (() => {
                  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
                  return document.getElementById('mobile-drawer').hidden;
                })()
                """
            )
            self.assertTrue(drawer_closed)

            js_errs, console_errs, net_errs = collect_errors()
            self.assertEqual(js_errs, [], f"Runtime JS exceptions: {js_errs}")
            self.assertEqual(console_errs, [], f"Console errors: {console_errs}")
            self.assertEqual(net_errs, [], f"Failed network requests: {net_errs}")

        finally:
            if cdp is not None:
                cdp.close()
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
