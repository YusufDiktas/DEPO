"""Aether GT-1 backend HTTP and REST API server (Python 3.13 stdlib only)."""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import signal
import sqlite3
import sys
import threading
from typing import Any
from urllib.parse import unquote, urlsplit

APP_SERVICE = "aether-motors"
APP_VERSION = "1.0.0"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
MAX_BODY_BYTES = 16 * 1024  # 16 KB
MAX_DAYS_AHEAD = 365
CURRENCY = "TRY"

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "aether.db"

DENIED_TOP_LEVEL = frozenset(
    {
        "server.py",
        "data",
        "tests",
        "docs",
        "readme.md",
        "__pycache__",
        ".git",
        ".gitignore",
        ".env",
    }
)

ALLOWED_STATIC_EXTENSIONS = frozenset(
    {
        ".html",
        ".css",
        ".js",
        ".mjs",
        ".json",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".svg",
        ".ico",
        ".woff",
        ".woff2",
        ".txt",
        ".webmanifest",
    }
)

MIME_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}

CACHEABLE_EXTENSIONS = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".woff", ".woff2"}
)

CSP_HEADER = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "font-src 'self' data:; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

# Catalog data (single source of truth for /api/models and /api/configure)
TRIMS: list[dict[str, Any]] = [
    {
        "id": "standart",
        "name": "Standart",
        "tagline": "Saf elektrikli denge",
        "price": 3850000,
        "rangeKm": 560,
        "zeroToHundred": 4.1,
        "horsepower": 480,
        "deliveryWeeks": 10,
        "drivetrain": "Arkadan İtiş (RWD)",
        "batteryKwh": 82,
        "topSpeedKmh": 250,
    },
    {
        "id": "long-range",
        "name": "Long Range",
        "tagline": "Sınırları aşan menzil",
        "price": 4490000,
        "rangeKm": 740,
        "zeroToHundred": 3.4,
        "horsepower": 640,
        "deliveryWeeks": 12,
        "drivetrain": "Dört Çeker (AWD)",
        "batteryKwh": 108,
        "topSpeedKmh": 265,
    },
    {
        "id": "performance",
        "name": "Performance",
        "tagline": "Pist odaklı sessiz güç",
        "price": 5290000,
        "rangeKm": 680,
        "zeroToHundred": 2.3,
        "horsepower": 980,
        "deliveryWeeks": 14,
        "drivetrain": "Çift Motorlu Performans AWD",
        "batteryKwh": 108,
        "topSpeedKmh": 305,
    },
]

PAINTS: list[dict[str, Any]] = [
    {
        "id": "obsidian",
        "name": "Obsidyen Siyah",
        "price": 0,
        "swatch": "#111317",
        "imageUrl": "assets/hero-obsidian.png",
    },
    {
        "id": "titanium",
        "name": "Titanyum Gri",
        "price": 85000,
        "swatch": "#6E737B",
        "imageUrl": "assets/hero-titanium.png",
    },
    {
        "id": "glacier",
        "name": "Buzul Beyazı",
        "price": 65000,
        "swatch": "#CFD6DE",
        "imageUrl": "assets/hero-glacier.png",
    },
    {
        "id": "crimson",
        "name": "Kızıl Kadife",
        "price": 110000,
        "swatch": "#7C1D26",
        "imageUrl": "assets/hero-crimson.png",
    },
]

WHEELS: list[dict[str, Any]] = [
    {
        "id": "aero-19",
        "name": '19" Aero Akış',
        "price": 0,
        "rangeDeltaKm": 0,
        "deliveryWeeksDelta": 0,
    },
    {
        "id": "turbine-20",
        "name": '20" Türbin Siyah',
        "price": 95000,
        "rangeDeltaKm": -15,
        "deliveryWeeksDelta": 1,
    },
    {
        "id": "forged-21",
        "name": '21" Dövme Karbon',
        "price": 165000,
        "rangeDeltaKm": -30,
        "deliveryWeeksDelta": 2,
    },
]

INTERIORS: list[dict[str, Any]] = [
    {
        "id": "obsidian-leather",
        "name": "Obsidyen Deri",
        "price": 0,
        "swatch": "#181A1F",
        "deliveryWeeksDelta": 0,
    },
    {
        "id": "titanium-wool",
        "name": "Titanyum Yün Dokuma",
        "price": 75000,
        "swatch": "#5C616B",
        "deliveryWeeksDelta": 1,
    },
    {
        "id": "alabaster-nappa",
        "name": "Alabaster Nappa",
        "price": 120000,
        "swatch": "#E5E2DC",
        "deliveryWeeksDelta": 2,
    },
]

TRIMS_BY_ID = {item["id"]: item for item in TRIMS}
PAINTS_BY_ID = {item["id"]: item for item in PAINTS}
WHEELS_BY_ID = {item["id"]: item for item in WHEELS}
INTERIORS_BY_ID = {item["id"]: item for item in INTERIORS}

EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
PHONE_CHARS_RE = re.compile(r"^[0-9+\-\s()]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CODE_RE = re.compile(r"^AET-[A-Z0-9]{4,12}$")
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


class ApiError(Exception):
    """Structured HTTP API error with Turkish user-facing message."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format ending with Z."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def generate_confirmation_code() -> str:
    """Generate an unambiguous confirmation code like AET-7K9M2P4Q."""
    suffix = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
    return f"AET-{suffix}"


def _validate_non_empty_text(
    value: Any,
    field_label: str,
    min_len: int,
    max_len: int,
) -> str:
    if not isinstance(value, str):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"{field_label} metin formatında olmalıdır.")
    cleaned = value.strip()
    if CONTROL_CHARS_RE.search(cleaned):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"{field_label} geçersiz karakter içeriyor.")
    if len(cleaned) < min_len or len(cleaned) > max_len:
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            f"{field_label} {min_len} ile {max_len} karakter arasında olmalıdır.",
        )
    return cleaned


def _validate_email(value: Any) -> str:
    if not isinstance(value, str):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir e-posta adresi giriniz.")
    email = value.strip().lower()
    if not email or len(email) > 254 or CONTROL_CHARS_RE.search(email):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir e-posta adresi giriniz.")
    if ".." in email or not EMAIL_RE.fullmatch(email):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir e-posta adresi giriniz.")
    local, domain = email.split("@", 1)
    if local.startswith(".") or local.endswith(".") or len(local) > 64:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir e-posta adresi giriniz.")
    tld = domain.rsplit(".", 1)[-1]
    if len(tld) < 2 or not tld.isalpha():
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir e-posta adresi giriniz.")
    return email


def _validate_phone(value: Any) -> str:
    if not isinstance(value, str):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir telefon numarası giriniz.")
    phone = value.strip()
    if not phone or len(phone) > 30 or not PHONE_CHARS_RE.fullmatch(phone):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçerli bir telefon numarası giriniz.")
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 10 or len(digits) > 15:
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            "Telefon numarası 10 ile 15 rakam arasında olmalıdır.",
        )
    return phone


def _validate_preferred_date(value: Any) -> str:
    if not isinstance(value, str):
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            "Tercih edilen tarih YYYY-AA-GG formatında olmalıdır.",
        )
    raw = value.strip()
    if not DATE_RE.fullmatch(raw):
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            "Tercih edilen tarih YYYY-AA-GG formatında olmalıdır.",
        )
    try:
        parsed = date.fromisoformat(raw)
    except ValueError as exc:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz tarih değeri.") from exc
    today = date.today()
    if parsed < today:
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            "Test sürüşü tarihi geçmiş bir tarih olamaz.",
        )
    if parsed > today + timedelta(days=MAX_DAYS_AHEAD):
        raise ApiError(
            HTTPStatus.BAD_REQUEST,
            f"Test sürüşü tarihi en fazla {MAX_DAYS_AHEAD} gün sonrası için seçilebilir.",
        )
    return parsed.isoformat()


def _validate_notes(value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Notlar metin formatında olmalıdır.")
    cleaned = value.strip()
    if len(cleaned) > 500:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Notlar en fazla 500 karakter olabilir.")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", cleaned):
        raise ApiError(HTTPStatus.BAD_REQUEST, "Notlar geçersiz karakter içeriyor.")
    return cleaned


class AetherDatabase:
    """Thread-safe SQLite data access layer using short-lived connections."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).resolve()
        self._write_lock = threading.RLock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._write_lock, closing(self._connect()) as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS test_drives (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    confirmation_code TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    city TEXT NOT NULL,
                    preferred_date TEXT NOT NULL,
                    trim_id TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'confirmed',
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_test_drives_trim_id
                    ON test_drives(trim_id);

                CREATE TABLE IF NOT EXISTS newsletter_subscribers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.commit()

    def check_health(self) -> bool:
        try:
            with closing(self._connect()) as conn:
                row = conn.execute("SELECT 1").fetchone()
                return row is not None and row[0] == 1
        except sqlite3.Error:
            return False

    def create_test_drive(
        self,
        *,
        full_name: str,
        email: str,
        phone: str,
        city: str,
        preferred_date: str,
        trim_id: str,
        notes: str,
    ) -> dict[str, str]:
        created_at = utc_now_iso()
        with self._write_lock, closing(self._connect()) as conn:
            for _ in range(10):
                code = generate_confirmation_code()
                try:
                    conn.execute(
                        """
                        INSERT INTO test_drives (
                            confirmation_code,
                            full_name,
                            email,
                            phone,
                            city,
                            preferred_date,
                            trim_id,
                            notes,
                            status,
                            created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            code,
                            full_name,
                            email,
                            phone,
                            city,
                            preferred_date,
                            trim_id,
                            notes,
                            "confirmed",
                            created_at,
                        ),
                    )
                    conn.commit()
                    return {
                        "confirmationCode": code,
                        "status": "confirmed",
                        "city": city,
                        "preferredDate": preferred_date,
                        "trimId": trim_id,
                        "createdAt": created_at,
                    }
                except sqlite3.IntegrityError:
                    continue
        raise ApiError(
            HTTPStatus.INTERNAL_SERVER_ERROR,
            "Onay kodu üretilemedi. Lütfen tekrar deneyin.",
        )

    def get_test_drive_summary(self) -> dict[str, Any]:
        with closing(self._connect()) as conn:
            total_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM test_drives"
            ).fetchone()
            total = int(total_row["cnt"]) if total_row else 0
            popular_row = conn.execute(
                """
                SELECT trim_id, COUNT(*) AS cnt
                FROM test_drives
                GROUP BY trim_id
                ORDER BY cnt DESC, trim_id ASC
                LIMIT 1
                """
            ).fetchone()
            popular_trim = str(popular_row["trim_id"]) if popular_row else None
        return {
            "totalReservations": total,
            "popularTrim": popular_trim,
        }

    def get_test_drive_by_code(self, code: str) -> dict[str, str] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                SELECT confirmation_code, city, preferred_date, trim_id, status
                FROM test_drives
                WHERE confirmation_code = ?
                """,
                (code,),
            ).fetchone()
        if row is None:
            return None
        return {
            "confirmationCode": str(row["confirmation_code"]),
            "city": str(row["city"]),
            "preferredDate": str(row["preferred_date"]),
            "trimId": str(row["trim_id"]),
            "status": str(row["status"]),
        }

    def subscribe_newsletter(self, email: str) -> bool:
        """Insert email if new. Returns True if newly subscribed, False if already exists."""
        created_at = utc_now_iso()
        with self._write_lock, closing(self._connect()) as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO newsletter_subscribers (email, created_at)
                    VALUES (?, ?)
                    """,
                    (email, created_at),
                )
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False


def build_models_payload() -> dict[str, Any]:
    return {
        "brand": "AETHER",
        "model": "GT-1",
        "currency": CURRENCY,
        "trims": TRIMS,
        "paints": PAINTS,
        "wheels": WHEELS,
        "interiors": INTERIORS,
    }


def calculate_configuration(payload: dict[str, Any]) -> dict[str, Any]:
    trim_id = payload.get("trimId")
    paint_id = payload.get("paintId")
    wheel_id = payload.get("wheelId")
    interior_id = payload.get("interiorId")

    if not isinstance(trim_id, str) or trim_id not in TRIMS_BY_ID:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz donanım seçimi.")
    if not isinstance(paint_id, str) or paint_id not in PAINTS_BY_ID:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz dış renk seçimi.")
    if not isinstance(wheel_id, str) or wheel_id not in WHEELS_BY_ID:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz jant seçimi.")
    if not isinstance(interior_id, str) or interior_id not in INTERIORS_BY_ID:
        raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz iç mekân seçimi.")

    trim = TRIMS_BY_ID[trim_id]
    paint = PAINTS_BY_ID[paint_id]
    wheel = WHEELS_BY_ID[wheel_id]
    interior = INTERIORS_BY_ID[interior_id]

    total_price = int(trim["price"]) + int(paint["price"]) + int(wheel["price"]) + int(interior["price"])
    range_km = max(100, int(trim["rangeKm"]) + int(wheel["rangeDeltaKm"]))
    delivery_weeks = (
        int(trim["deliveryWeeks"])
        + int(wheel["deliveryWeeksDelta"])
        + int(interior["deliveryWeeksDelta"])
    )

    return {
        "trimId": trim_id,
        "paintId": paint_id,
        "wheelId": wheel_id,
        "interiorId": interior_id,
        "totalPrice": total_price,
        "rangeKm": range_km,
        "zeroToHundred": float(trim["zeroToHundred"]),
        "horsepower": int(trim["horsepower"]),
        "deliveryWeeks": delivery_weeks,
        "imageUrl": paint["imageUrl"],
        "currency": CURRENCY,
    }


def resolve_safe_static_path(raw_path: str, static_root: Path) -> tuple[Path | None, int]:
    """Resolve URL path safely within static_root.

    Returns (resolved_file_path, HTTP_status_on_error).
    """
    if "\x00" in raw_path or "\\" in raw_path:
        return None, HTTPStatus.FORBIDDEN

    decoded = raw_path
    for _ in range(3):
        next_decoded = unquote(decoded)
        if next_decoded == decoded:
            break
        decoded = next_decoded

    if "\x00" in decoded or "\\" in decoded:
        return None, HTTPStatus.FORBIDDEN

    if decoded == "" or decoded == "/":
        decoded = "/index.html"

    # Strip leading slash and inspect individual path segments
    relative_str = decoded.lstrip("/")
    if not relative_str:
        relative_str = "index.html"

    # Block NTFS alternate data streams (e.g. file::$DATA)
    if ":" in relative_str:
        return None, HTTPStatus.FORBIDDEN

    parts = [part for part in relative_str.split("/") if part != ""]
    if not parts:
        return None, HTTPStatus.FORBIDDEN

    for part in parts:
        if part in (".", ".."):
            return None, HTTPStatus.FORBIDDEN
        if part.startswith("."):
            return None, HTTPStatus.FORBIDDEN
        # Block Windows trailing dot/space filename normalization tricks
        if part.endswith(".") or part.endswith(" "):
            return None, HTTPStatus.FORBIDDEN

    if parts[0].lower() in DENIED_TOP_LEVEL:
        return None, HTTPStatus.FORBIDDEN

    root_resolved = static_root.resolve()
    candidate = root_resolved.joinpath(*parts)

    # Reject symlinks along the path directly before resolving
    current = root_resolved
    for part in parts:
        current = current / part
        if current.is_symlink():
            return None, HTTPStatus.FORBIDDEN

    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError:
        return None, HTTPStatus.NOT_FOUND
    except OSError:
        return None, HTTPStatus.FORBIDDEN

    try:
        rel_after_resolve = resolved.relative_to(root_resolved)
    except ValueError:
        return None, HTTPStatus.FORBIDDEN

    if not rel_after_resolve.parts:
        return None, HTTPStatus.FORBIDDEN

    if rel_after_resolve.parts[0].lower() in DENIED_TOP_LEVEL:
        return None, HTTPStatus.FORBIDDEN

    for part in rel_after_resolve.parts:
        if part.startswith("."):
            return None, HTTPStatus.FORBIDDEN

    if not resolved.is_file():
        return None, HTTPStatus.FORBIDDEN

    if resolved.suffix.lower() not in ALLOWED_STATIC_EXTENSIONS:
        return None, HTTPStatus.FORBIDDEN

    return resolved, HTTPStatus.OK


class AetherHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer holding shared database and static root config."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type[BaseHTTPRequestHandler],
        *,
        db: AetherDatabase,
        static_root: Path,
    ) -> None:
        self.db = db
        self.static_root = static_root.resolve()
        super().__init__(server_address, handler_class)


class AetherRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving the Aether GT-1 static site and REST API."""

    protocol_version = "HTTP/1.1"
    server: AetherHTTPServer

    def version_string(self) -> str:
        return "AetherServer/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Keep stdout clean unless running interactively; emit concise logs to stderr
        sys.stderr.write(f"[{self.log_date_time_string()}] {self.address_string()} - {format % args}\n")

    def _apply_security_headers(self, *, cache_control: str) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Content-Security-Policy", CSP_HEADER)
        self.send_header("Cache-Control", cache_control)

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        *,
        extra_headers: dict[str, str] | None = None,
        head_only: bool = False,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._apply_security_headers(cache_control="no-store, no-cache, must-revalidate, private")
        if self.close_connection:
            self.send_header("Connection", "close")
        if extra_headers:
            for key, val in extra_headers.items():
                self.send_header(key, val)
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _send_api_error(
        self,
        status: int,
        message: str,
        *,
        extra_headers: dict[str, str] | None = None,
        head_only: bool = False,
    ) -> None:
        self._send_json(
            status,
            {"error": message},
            extra_headers=extra_headers,
            head_only=head_only,
        )

    def _read_json_body(self) -> dict[str, Any]:
        transfer_encoding = self.headers.get("Transfer-Encoding")
        if transfer_encoding:
            self.close_connection = True
            raise ApiError(HTTPStatus.BAD_REQUEST, "Chunked istek gövdesi desteklenmiyor.")

        content_type = self.headers.get("Content-Type", "")
        media_type = content_type.split(";", 1)[0].strip().lower()
        if media_type != "application/json":
            self.close_connection = True
            raise ApiError(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                "Content-Type application/json olmalıdır.",
            )

        length_header = self.headers.get("Content-Length")
        if length_header is None:
            raise ApiError(HTTPStatus.BAD_REQUEST, "İstek gövdesi boş olamaz.")

        try:
            content_length = int(length_header)
        except ValueError as exc:
            self.close_connection = True
            raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz Content-Length başlığı.") from exc

        if content_length <= 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "İstek gövdesi boş olamaz.")

        if content_length > MAX_BODY_BYTES:
            self.close_connection = True
            raise ApiError(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                "İstek gövdesi çok büyük (maksimum 16 KB).",
            )

        raw = self.rfile.read(content_length)
        if len(raw) != content_length:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Eksik istek gövdesi alındı.")

        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "İstek gövdesi geçerli UTF-8 olmalıdır.") from exc

        def _reject_constants(val: str) -> Any:
            raise ValueError(f"Geçersiz JSON sabiti: {val}")

        try:
            data = json.loads(text, parse_constant=_reject_constants)
        except (ValueError, json.JSONDecodeError) as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz JSON formatı.") from exc

        if not isinstance(data, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "JSON gövdesi bir nesne olmalıdır.")

        return data

    def _get_raw_path(self) -> str:
        # Preserve raw path before decoding for strict traversal inspection
        split = urlsplit(self.path)
        return split.path

    def do_GET(self) -> None:
        self._dispatch(method="GET", head_only=False)

    def do_HEAD(self) -> None:
        self._dispatch(method="GET", head_only=True)

    def do_POST(self) -> None:
        self._dispatch(method="POST", head_only=False)

    def do_PUT(self) -> None:
        self._handle_disallowed_method()

    def do_PATCH(self) -> None:
        self._handle_disallowed_method()

    def do_DELETE(self) -> None:
        self._handle_disallowed_method()

    def do_OPTIONS(self) -> None:
        self._handle_disallowed_method()

    def _handle_disallowed_method(self) -> None:
        self.close_connection = True
        raw_path = self._get_raw_path()
        if raw_path.startswith("/api/"):
            self._send_api_error(
                HTTPStatus.METHOD_NOT_ALLOWED,
                "Bu HTTP yöntemi desteklenmiyor.",
                extra_headers={"Allow": "GET, HEAD, POST"},
            )
            return
        self._send_api_error(
            HTTPStatus.METHOD_NOT_ALLOWED,
            "Bu HTTP yöntemi desteklenmiyor.",
            extra_headers={"Allow": "GET, HEAD"},
        )

    def _dispatch(self, *, method: str, head_only: bool) -> None:
        raw_path = self._get_raw_path()
        try:
            if raw_path.startswith("/api/") or raw_path == "/api":
                self._handle_api(raw_path, method=method, head_only=head_only)
            else:
                if method != "GET":
                    self.close_connection = True
                    self._send_api_error(
                        HTTPStatus.METHOD_NOT_ALLOWED,
                        "Bu HTTP yöntemi desteklenmiyor.",
                        extra_headers={"Allow": "GET, HEAD"},
                    )
                    return
                self._handle_static(raw_path, head_only=head_only)
        except ApiError as exc:
            self._send_api_error(exc.status, exc.message, head_only=head_only)
        except Exception:
            self._send_api_error(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "Beklenmeyen bir sunucu hatası oluştu.",
                head_only=head_only,
            )

    def _handle_api(self, raw_path: str, *, method: str, head_only: bool) -> None:
        # Reject encoded separators or null bytes in API paths too
        if "\x00" in raw_path or "\\" in raw_path:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz istek yolu.")

        path = unquote(raw_path)

        if path == "/api/health":
            if method != "GET":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "GET, HEAD"},
                    head_only=head_only,
                )
                return
            healthy = self.server.db.check_health()
            if not healthy:
                self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {
                        "status": "error",
                        "service": APP_SERVICE,
                        "version": APP_VERSION,
                        "db": "disconnected",
                    },
                    head_only=head_only,
                )
                return
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "service": APP_SERVICE,
                    "version": APP_VERSION,
                    "db": "connected",
                },
                head_only=head_only,
            )
            return

        if path == "/api/models":
            if method != "GET":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "GET, HEAD"},
                    head_only=head_only,
                )
                return
            self._send_json(HTTPStatus.OK, build_models_payload(), head_only=head_only)
            return

        if path == "/api/configure":
            if method != "POST":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "POST"},
                )
                return
            payload = self._read_json_body()
            result = calculate_configuration(payload)
            self._send_json(HTTPStatus.OK, result)
            return

        if path == "/api/test-drives":
            if method != "POST":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "POST"},
                )
                return
            payload = self._read_json_body()
            full_name = _validate_non_empty_text(payload.get("fullName"), "Ad soyad", 2, 100)
            email = _validate_email(payload.get("email"))
            phone = _validate_phone(payload.get("phone"))
            city = _validate_non_empty_text(payload.get("city"), "Şehir", 2, 60)
            preferred_date = _validate_preferred_date(payload.get("preferredDate"))
            trim_id = payload.get("trimId")
            if not isinstance(trim_id, str) or trim_id not in TRIMS_BY_ID:
                raise ApiError(HTTPStatus.BAD_REQUEST, "Geçersiz donanım seçimi.")
            notes = _validate_notes(payload.get("notes"))

            created = self.server.db.create_test_drive(
                full_name=full_name,
                email=email,
                phone=phone,
                city=city,
                preferred_date=preferred_date,
                trim_id=trim_id,
                notes=notes,
            )
            self._send_json(HTTPStatus.CREATED, created)
            return

        if path == "/api/test-drives/summary":
            if method != "GET":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "GET, HEAD"},
                )
                return
            summary = self.server.db.get_test_drive_summary()
            self._send_json(HTTPStatus.OK, summary, head_only=head_only)
            return

        if path.startswith("/api/test-drives/"):
            if method != "GET":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "GET, HEAD"},
                )
                return
            code_part = path[len("/api/test-drives/") :].strip()
            if not code_part or "/" in code_part:
                raise ApiError(HTTPStatus.NOT_FOUND, "Rezervasyon bulunamadı.")
            normalized = code_part.upper()
            if not CODE_RE.fullmatch(normalized):
                raise ApiError(HTTPStatus.NOT_FOUND, "Rezervasyon bulunamadı.")
            record = self.server.db.get_test_drive_by_code(normalized)
            if record is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "Rezervasyon bulunamadı.")
            self._send_json(HTTPStatus.OK, record, head_only=head_only)
            return

        if path == "/api/newsletter":
            if method != "POST":
                self.close_connection = True
                self._send_api_error(
                    HTTPStatus.METHOD_NOT_ALLOWED,
                    "Bu HTTP yöntemi desteklenmiyor.",
                    extra_headers={"Allow": "POST"},
                )
                return
            payload = self._read_json_body()
            email = _validate_email(payload.get("email"))
            is_new = self.server.db.subscribe_newsletter(email)
            if is_new:
                self._send_json(
                    HTTPStatus.CREATED,
                    {"status": "subscribed", "email": email},
                )
            else:
                self._send_json(
                    HTTPStatus.OK,
                    {"status": "already_subscribed", "email": email},
                )
            return

        raise ApiError(HTTPStatus.NOT_FOUND, "İstenen API uç noktası bulunamadı.")

    def _handle_static(self, raw_path: str, *, head_only: bool) -> None:
        resolved, status = resolve_safe_static_path(raw_path, self.server.static_root)
        if resolved is None:
            if status == HTTPStatus.FORBIDDEN:
                self._send_api_error(status, "Bu kaynağa erişim izniniz yok.", head_only=head_only)
            else:
                self._send_api_error(status, "İstenen dosya bulunamadı.", head_only=head_only)
            return

        try:
            if head_only:
                content_length = resolved.stat().st_size
                data = b""
            else:
                data = resolved.read_bytes()
                content_length = len(data)
        except OSError:
            self._send_api_error(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "Dosya okunamadı.",
                head_only=head_only,
            )
            return

        ext = resolved.suffix.lower()
        content_type = MIME_TYPES.get(ext, "application/octet-stream")
        cache_control = "public, max-age=3600" if ext in CACHEABLE_EXTENSIONS else "no-cache"

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(content_length))
        self._apply_security_headers(cache_control=cache_control)
        self.end_headers()
        if not head_only:
            self.wfile.write(data)


def create_app_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    *,
    db_path: Path | str | None = None,
    static_root: Path | str | None = None,
) -> AetherHTTPServer:
    """Create a configured AetherHTTPServer instance (used by CLI and tests)."""
    resolved_db = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    resolved_root = Path(static_root) if static_root is not None else PROJECT_ROOT
    database = AetherDatabase(resolved_db)
    return AetherHTTPServer(
        (host, port),
        AetherRequestHandler,
        db=database,
        static_root=resolved_root,
    )


def _parse_port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Port bir tam sayı olmalıdır.") from exc
    if port < 1 or port > 65535:
        raise argparse.ArgumentTypeError("Port 1 ile 65535 arasında olmalıdır.")
    return port


def main(argv: list[str] | None = None) -> int:
    env_port_raw = os.environ.get("PORT")
    default_port = DEFAULT_PORT
    if env_port_raw:
        try:
            default_port = _parse_port(env_port_raw)
        except argparse.ArgumentTypeError as exc:
            sys.stderr.write(f"Geçersiz PORT ortam değişkeni: {exc}\n")
            return 2

    parser = argparse.ArgumentParser(description="Aether GT-1 web ve API sunucusu")
    parser.add_argument(
        "--port",
        type=_parse_port,
        default=default_port,
        help=f"Dinlenecek port numarası (varsayılan: {default_port})",
    )
    args = parser.parse_args(argv)

    server = create_app_server(DEFAULT_HOST, args.port)
    bound_host, bound_port = server.server_address[0], server.server_address[1]
    print(f"Aether GT-1 sunucusu çalışıyor: http://{bound_host}:{bound_port}", flush=True)

    def _shutdown_handler(signum: int, _frame: Any) -> None:
        print("\nSunucu güvenli şekilde kapatılıyor...", flush=True)
        threading.Thread(target=server.shutdown, daemon=True).start()

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                signal.signal(sig, _shutdown_handler)
            except (ValueError, OSError):
                pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
