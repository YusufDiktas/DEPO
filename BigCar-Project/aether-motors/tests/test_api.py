"""Unit and integration tests for Aether GT-1 backend API and static security."""

from __future__ import annotations

from contextlib import closing
from datetime import date, timedelta
import http.client
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import server as aether_server  # noqa: E402


class AetherApiTestCase(unittest.TestCase):
    """Test suite covering every REST endpoint, validation, and security control."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_aether.db"
        self.static_root = Path(self._tmpdir.name) / "site"
        self.static_root.mkdir(parents=True, exist_ok=True)
        (self.static_root / "styles").mkdir()
        (self.static_root / "assets").mkdir()
        (self.static_root / "data").mkdir()
        (self.static_root / "docs").mkdir()
        (self.static_root / "tests").mkdir()

        # Safe static files
        (self.static_root / "index.html").write_text(
            "<!doctype html><html lang='tr'><title>Aether</title></html>",
            encoding="utf-8",
        )
        (self.static_root / "styles" / "main.css").write_text(
            "body { color: white; }",
            encoding="utf-8",
        )
        (self.static_root / "assets" / "logo.svg").write_text(
            "<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            encoding="utf-8",
        )
        # Sensitive files that MUST be denied
        (self.static_root / "server.py").write_text("# secret", encoding="utf-8")
        (self.static_root / "data" / "aether.db").write_bytes(b"sqlite-secret")
        (self.static_root / "docs" / "PLAN.md").write_text("internal", encoding="utf-8")
        (self.static_root / "tests" / "test_api.py").write_text("tests", encoding="utf-8")
        (self.static_root / ".env").write_text("SECRET=123", encoding="utf-8")

        self.httpd = aether_server.create_app_server(
            "127.0.0.1",
            0,
            db_path=self.db_path,
            static_root=self.static_root,
        )
        self.port = self.httpd.server_address[1]
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self._thread.join(timeout=3)
        self._tmpdir.cleanup()

    def _request(
        self,
        method: str,
        path: str,
        body: bytes | dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        req_headers = dict(headers or {})
        payload_bytes: bytes | None = None
        if isinstance(body, dict):
            payload_bytes = json.dumps(body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, bytes):
            payload_bytes = body
        conn.request(method, path, body=payload_bytes, headers=req_headers)
        resp = conn.getresponse()
        data = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, resp_headers, data

    def _assert_security_headers(self, headers: dict[str, str]) -> None:
        self.assertEqual(headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(headers.get("x-frame-options"), "DENY")
        self.assertEqual(headers.get("referrer-policy"), "strict-origin-when-cross-origin")
        self.assertIn("default-src 'self'", headers.get("content-security-policy", ""))
        self.assertIn("cache-control", headers)

    def _future_date(self, days: int = 7) -> str:
        return (date.today() + timedelta(days=days)).isoformat()

    def test_health_endpoint(self) -> None:
        status, headers, data = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self._assert_security_headers(headers)
        self.assertIn("no-store", headers["cache-control"])
        payload = json.loads(data)
        self.assertEqual(
            payload,
            {
                "status": "ok",
                "service": "aether-motors",
                "version": "1.0.0",
                "db": "connected",
            },
        )

    def test_models_endpoint(self) -> None:
        status, headers, data = self._request("GET", "/api/models")
        self.assertEqual(status, 200)
        self._assert_security_headers(headers)
        payload = json.loads(data)
        self.assertEqual(payload["brand"], "AETHER")
        self.assertEqual(payload["model"], "GT-1")
        self.assertEqual([t["id"] for t in payload["trims"]], ["standart", "long-range", "performance"])
        self.assertEqual([p["id"] for p in payload["paints"]], ["obsidian", "titanium", "glacier", "crimson"])
        self.assertEqual([w["id"] for w in payload["wheels"]], ["aero-19", "turbine-20", "forged-21"])
        self.assertEqual(
            [i["id"] for i in payload["interiors"]],
            ["obsidian-leather", "titanium-wool", "alabaster-nappa"],
        )

        # Verify contract prices
        trims = {t["id"]: t for t in payload["trims"]}
        self.assertEqual(trims["standart"]["price"], 3850000)
        self.assertEqual(trims["long-range"]["rangeKm"], 740)
        self.assertEqual(trims["performance"]["zeroToHundred"], 2.3)
        self.assertEqual(trims["performance"]["horsepower"], 980)

    def test_configure_valid_and_invalid(self) -> None:
        status, headers, data = self._request(
            "POST",
            "/api/configure",
            {
                "trimId": "performance",
                "paintId": "crimson",
                "wheelId": "forged-21",
                "interiorId": "alabaster-nappa",
            },
        )
        self.assertEqual(status, 200)
        self._assert_security_headers(headers)
        cfg = json.loads(data)
        self.assertEqual(cfg["totalPrice"], 5290000 + 110000 + 165000 + 120000)
        self.assertEqual(cfg["rangeKm"], 650)
        self.assertEqual(cfg["zeroToHundred"], 2.3)
        self.assertEqual(cfg["horsepower"], 980)
        self.assertEqual(cfg["deliveryWeeks"], 18)
        self.assertEqual(cfg["imageUrl"], "assets/hero-crimson.png")
        self.assertEqual(cfg["currency"], "TRY")

        # Base standart configuration
        status, _, data = self._request(
            "POST",
            "/api/configure",
            {
                "trimId": "standart",
                "paintId": "obsidian",
                "wheelId": "aero-19",
                "interiorId": "obsidian-leather",
            },
        )
        self.assertEqual(status, 200)
        base = json.loads(data)
        self.assertEqual(base["totalPrice"], 3850000)
        self.assertEqual(base["rangeKm"], 560)
        self.assertEqual(base["horsepower"], 480)
        self.assertEqual(base["zeroToHundred"], 4.1)

        # Invalid IDs
        for bad_payload in [
            {"trimId": "unknown", "paintId": "obsidian", "wheelId": "aero-19", "interiorId": "obsidian-leather"},
            {"trimId": "standart", "paintId": "neon", "wheelId": "aero-19", "interiorId": "obsidian-leather"},
            {"trimId": "standart", "paintId": "obsidian", "wheelId": "wood-15", "interiorId": "obsidian-leather"},
            {"trimId": "standart", "paintId": "obsidian", "wheelId": "aero-19", "interiorId": "velvet"},
            {},
        ]:
            st, _, err = self._request("POST", "/api/configure", bad_payload)
            self.assertEqual(st, 400)
            self.assertIn("error", json.loads(err))

        # Malformed JSON
        st, _, err = self._request(
            "POST",
            "/api/configure",
            b"{invalid json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st, 400)
        self.assertIn("error", json.loads(err))

    def test_test_drive_lifecycle_and_masked_lookup(self) -> None:
        # Initial summary should be empty with no PII
        status, _, data = self._request("GET", "/api/test-drives/summary")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data), {"totalReservations": 0, "popularTrim": None})

        # Create reservation
        booking = {
            "fullName": "Ayşe Yılmaz",
            "email": "ayse.yilmaz@example.com",
            "phone": "+90 532 555 01 99",
            "city": "İstanbul",
            "preferredDate": self._future_date(5),
            "trimId": "long-range",
            "notes": "Hafta sonu sabah seansı tercih ediyorum.",
        }
        status, headers, data = self._request("POST", "/api/test-drives", booking)
        self.assertEqual(status, 201)
        self._assert_security_headers(headers)
        created = json.loads(data)
        code = created["confirmationCode"]
        self.assertTrue(code.startswith("AET-"))
        self.assertEqual(created["status"], "confirmed")
        self.assertEqual(created["city"], "İstanbul")
        self.assertEqual(created["trimId"], "long-range")
        self.assertIn("createdAt", created)
        # Ensure PII is not echoed in POST response
        self.assertNotIn("email", created)
        self.assertNotIn("phone", created)
        self.assertNotIn("fullName", created)

        # Create two more for performance so it becomes popularTrim
        for i in range(2):
            st, _, _ = self._request(
                "POST",
                "/api/test-drives",
                {
                    "fullName": f"Deneme Kullanıcı {i}",
                    "email": f"user{i}@example.com",
                    "phone": "05321112233",
                    "city": "Ankara",
                    "preferredDate": self._future_date(10 + i),
                    "trimId": "performance",
                },
            )
            self.assertEqual(st, 201)

        # Summary reflects counts and popularTrim without PII
        status, _, data = self._request("GET", "/api/test-drives/summary")
        self.assertEqual(status, 200)
        summary = json.loads(data)
        self.assertEqual(summary, {"totalReservations": 3, "popularTrim": "performance"})

        # Masked lookup (case-insensitive)
        status, _, data = self._request("GET", f"/api/test-drives/{code.lower()}")
        self.assertEqual(status, 200)
        lookup = json.loads(data)
        self.assertEqual(
            lookup,
            {
                "confirmationCode": code,
                "city": "İstanbul",
                "preferredDate": booking["preferredDate"],
                "trimId": "long-range",
                "status": "confirmed",
            },
        )
        for forbidden_key in ("fullName", "email", "phone", "notes"):
            self.assertNotIn(forbidden_key, lookup)

        # Missing code -> 404
        st, _, _ = self._request("GET", "/api/test-drives/AET-ZZZZ9999")
        self.assertEqual(st, 404)

    def test_test_drive_validation_and_sql_injection(self) -> None:
        base = {
            "fullName": "Mehmet Kaya",
            "email": "mehmet@example.com",
            "phone": "+90 530 123 45 67",
            "city": "İzmir",
            "preferredDate": self._future_date(3),
            "trimId": "standart",
        }
        invalid_cases = [
            {**base, "fullName": "A"},
            {**base, "fullName": "X" * 101},
            {**base, "email": "not-an-email"},
            {**base, "email": "a..b@example.com"},
            {**base, "phone": "12345"},
            {**base, "phone": "abc-def-ghij"},
            {**base, "city": ""},
            {**base, "preferredDate": "2020-01-01"},
            {**base, "preferredDate": "2027/05/01"},
            {**base, "preferredDate": "2027-02-30"},
            {**base, "trimId": "ultra-fake"},
            {**base, "notes": "N" * 501},
        ]
        for payload in invalid_cases:
            st, _, data = self._request("POST", "/api/test-drives", payload)
            self.assertEqual(st, 400, f"Expected 400 for {payload}")
            self.assertIn("error", json.loads(data))

        # SQL injection payload stored safely as parameterized text
        sqli = {
            **base,
            "fullName": "Robert'); DROP TABLE test_drives; --",
            "city": "İstanbul' OR '1'='1",
            "notes": "' UNION SELECT * FROM newsletter_subscribers --",
        }
        st, _, data = self._request("POST", "/api/test-drives", sqli)
        self.assertEqual(st, 201)
        code = json.loads(data)["confirmationCode"]

        # Verify table still intact and parameterized lookup rejects SQLi string
        st, _, _ = self._request("GET", "/api/test-drives/'%20OR%20'1'='1")
        self.assertEqual(st, 404)
        st, _, data = self._request("GET", f"/api/test-drives/{code}")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(data)["city"], sqli["city"])

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM test_drives").fetchone()[0]
            self.assertEqual(cnt, 1)

    def test_newsletter_idempotency_and_validation(self) -> None:
        st, _, data = self._request("POST", "/api/newsletter", {"email": "  Lider@Example.COM "})
        self.assertEqual(st, 201)
        self.assertEqual(json.loads(data), {"status": "subscribed", "email": "lider@example.com"})

        # Re-subscribe same email -> 200 already_subscribed
        st, _, data = self._request("POST", "/api/newsletter", {"email": "lider@example.com"})
        self.assertEqual(st, 200)
        self.assertEqual(
            json.loads(data),
            {"status": "already_subscribed", "email": "lider@example.com"},
        )

        # Invalid emails
        for bad in [{"email": ""}, {"email": "bad@domain"}, {}]:
            st, _, err = self._request("POST", "/api/newsletter", bad)
            self.assertEqual(st, 400)
            self.assertIn("error", json.loads(err))

    def test_oversized_body_and_unsupported_content_type(self) -> None:
        oversized = b'{"email":"' + (b"a" * (aether_server.MAX_BODY_BYTES + 100)) + b'@example.com"}'
        st, _, data = self._request(
            "POST",
            "/api/newsletter",
            oversized,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st, 413)
        self.assertIn("error", json.loads(data))

        st, headers, _ = self._request(
            "POST",
            "/api/newsletter",
            b"email=a@b.com",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(st, 415)
        self.assertEqual(headers.get("connection"), "close")

        # Missing Content-Type -> 415
        st, headers, _ = self._request(
            "POST",
            "/api/newsletter",
            b'{"email":"missing-ct@example.com"}',
        )
        self.assertEqual(st, 415)
        self.assertEqual(headers.get("connection"), "close")

        # Empty Content-Type -> 415
        st, _, _ = self._request(
            "POST",
            "/api/newsletter",
            b'{"email":"empty-ct@example.com"}',
            headers={"Content-Type": ""},
        )
        self.assertEqual(st, 415)

        # Transfer-Encoding: chunked -> 400
        st, headers, _ = self._request(
            "POST",
            "/api/newsletter",
            b'0\r\n\r\n',
            headers={"Content-Type": "application/json", "Transfer-Encoding": "chunked"},
        )
        self.assertEqual(st, 400)
        self.assertEqual(headers.get("connection"), "close")

        # Array JSON body -> 400
        st, _, err = self._request(
            "POST",
            "/api/configure",
            b"[]",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st, 400)
        self.assertIn("error", json.loads(err))

        # Date more than 365 days ahead -> 400
        st, _, err = self._request(
            "POST",
            "/api/test-drives",
            {
                "fullName": "Uzak Tarih Test",
                "email": "uzak@example.com",
                "phone": "+90 532 555 00 11",
                "city": "Bursa",
                "preferredDate": self._future_date(366),
                "trimId": "standart",
            },
        )
        self.assertEqual(st, 400)
        self.assertIn("error", json.loads(err))

    def test_concurrent_test_drive_creation(self) -> None:
        errors: list[Exception] = []
        codes: list[str] = []
        lock = threading.Lock()

        def _worker(idx: int) -> None:
            try:
                st, _, data = self._request(
                    "POST",
                    "/api/test-drives",
                    {
                        "fullName": f"Paralel Kullanıcı {idx}",
                        "email": f"paralel{idx}@example.com",
                        "phone": f"+90 532 555 {idx:02d} 99",
                        "city": "İstanbul",
                        "preferredDate": self._future_date(4 + (idx % 10)),
                        "trimId": "long-range",
                    },
                )
                if st != 201:
                    raise AssertionError(f"Expected 201, got {st}: {data!r}")
                code = json.loads(data)["confirmationCode"]
                with lock:
                    codes.append(code)
            except Exception as exc:
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=_worker, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertEqual(errors, [])
        self.assertEqual(len(codes), 10)
        self.assertEqual(len(set(codes)), 10)
        st, _, data = self._request("GET", "/api/test-drives/summary")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(data)["totalReservations"], 10)

    def test_static_serving_and_path_traversal_protection(self) -> None:
        # Allowed files
        st, headers, data = self._request("GET", "/")
        self.assertEqual(st, 200)
        self._assert_security_headers(headers)
        self.assertIn("text/html", headers["content-type"])
        self.assertIn(b"Aether", data)

        st, headers, _ = self._request("GET", "/styles/main.css")
        self.assertEqual(st, 200)
        self.assertIn("text/css", headers["content-type"])

        st, headers, _ = self._request("GET", "/assets/logo.svg")
        self.assertEqual(st, 200)
        self.assertEqual(headers["content-type"], "image/svg+xml")
        self.assertIn("max-age=3600", headers["cache-control"])

        # HEAD request works and reports accurate Content-Length without body
        expected_len = (self.static_root / "index.html").stat().st_size
        st, headers, data = self._request("HEAD", "/index.html")
        self.assertEqual(st, 200)
        self.assertEqual(data, b"")
        self.assertEqual(int(headers["content-length"]), expected_len)

        # Forbidden paths & traversal attempts
        blocked_paths = [
            "/server.py",
            "/SERVER.PY",
            "/data/aether.db",
            "/docs/PLAN.md",
            "/tests/test_api.py",
            "/.env",
            "/../server.py",
            "/styles/../../server.py",
            "/%2e%2e/server.py",
            "/%252e%252e/server.py",
            "/styles\\..\\server.py",
            "/server.py::$DATA",
            "/server.py.",
        ]
        for path in blocked_paths:
            st, headers, _ = self._request("GET", path)
            self.assertEqual(st, 403, f"Expected 403 for blocked path: {path}")
            self._assert_security_headers(headers)

        # Missing file -> 404
        st, _, _ = self._request("GET", "/does-not-exist.html")
        self.assertEqual(st, 404)

    def test_unknown_api_and_disallowed_methods(self) -> None:
        st, _, data = self._request("GET", "/api/nonexistent")
        self.assertEqual(st, 404)
        self.assertIn("error", json.loads(data))

        st, headers, _ = self._request("DELETE", "/api/models")
        self.assertEqual(st, 405)
        self.assertIn("allow", headers)
        self.assertEqual(headers.get("connection"), "close")

        st, headers, _ = self._request("GET", "/api/configure")
        self.assertEqual(st, 405)
        self.assertEqual(headers.get("allow"), "POST")
        self.assertEqual(headers.get("connection"), "close")

        st, _, _ = self._request("POST", "/index.html", {"a": 1})
        self.assertEqual(st, 405)


if __name__ == "__main__":
    unittest.main()
