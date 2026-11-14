"""Eero API."""

from __future__ import annotations

import io

import pyqrcode

from .const import STATE_ACTIVE, STATE_TRIALING


def _escape_wifi_field(value: str) -> str:
    """Escape the characters the Wi-Fi QR format reserves (backslash, semicolon, comma, quote, colon)."""
    for char in ("\\", ";", ",", '"', ":"):
        value = value.replace(char, "\\" + char)
    return value


def generate_qr_code(ssid: str, password: str | None) -> bytes | None:
    """Generate QR code."""
    if ssid is None:
        return None
    if password:
        wifi_code = "WIFI:S:{ssid};H:{hidden};T:{auth_type};P:{password};;".format(
            ssid=_escape_wifi_field(ssid),
            hidden="false",
            auth_type="WPA/WPA2",
            password=_escape_wifi_field(password),
        )
    else:
        wifi_code = "WIFI:S:{ssid};H:{hidden};T:{auth_type};;".format(
            ssid=_escape_wifi_field(ssid),
            hidden="false",
            auth_type="nopass",
        )
    qr_stream = io.BytesIO()
    # UTF-8, not pyqrcode's default Latin-1, so names like "Derek’s Guest" (a curly apostrophe) encode (issue #183)
    qr_code = pyqrcode.create(wifi_code, encoding="utf-8")
    qr_code.png(qr_stream, scale=5, module_color="#000", background="#FFF")
    return qr_stream.getvalue()


def backup_access_point_ok(capable: bool | None, requirements: dict | None) -> bool:
    """Backup access point OK."""
    return capable and all(bool(value) for value in requirements.values())


def premium_ok(capable: bool | None, status: str | None) -> bool:
    """Premium OK."""
    return all(
        [
            capable,
            status in [STATE_ACTIVE, STATE_TRIALING],
        ]
    )
