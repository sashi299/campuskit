"""QR helpers: generate QR images, print-ready label sheets, and decode scans."""
from __future__ import annotations

import base64
import html
import io
import os
import socket

import qrcode
from qrcode.constants import ERROR_CORRECT_M

DEFAULT_PORT = int(os.environ.get("CAMPUSKIT_PORT", "8501"))


# ---------------------------------------------------------------------------
# Base URL used inside QR codes
# ---------------------------------------------------------------------------
def lan_ip() -> str:
    """Best-effort local network address of this machine (no traffic is sent)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
        finally:
            s.close()
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return "127.0.0.1"


def detected_base_url() -> str:
    return f"http://{lan_ip()}:{DEFAULT_PORT}"


def clean_url(url: str) -> str:
    """
    Remove any query string that starts with “?asset=” and trim trailing
    whitespace.  Used only for UI display – the QR code itself still
    contains the full URL (including the asset param).
    """
    if "?" in url:
        url = url.split("?", 1)[0]
    return url.strip()


def base_url() -> str:
    """Base URL encoded into QR codes: setting > env > auto-detected LAN address."""
    override = os.environ.get("CAMPUSKIT_BASE_URL", "").strip()
    if override:
        return override.rstrip("/")
    try:
        import db

        saved = db.get_setting("qr_base_url", "").strip()
        if saved:
            return saved.rstrip("/")
    except Exception:
        pass
    return detected_base_url()


def asset_url(code: str, base: str | None = None) -> str:
    base = (base or base_url()).rstrip("/")
    return f"{base}/?asset={code}"


# ---------------------------------------------------------------------------
# QR images
# ---------------------------------------------------------------------------
def _make_qr(data: str, box_size: int = 10, border: int = 4) -> qrcode.QRCode:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=box_size, border=border)
    qr.add_data(data)
    qr.make(fit=True)
    return qr


def qr_png(data: str, box_size: int = 10, border: int = 4, dark: str = "#111827") -> bytes:
    qr = _make_qr(data, box_size=box_size, border=border)
    img = qr.make_image(fill_color=dark, back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def qr_data_uri(data: str, box_size: int = 10, border: int = 2) -> str:
    b64 = base64.b64encode(qr_png(data, box_size=box_size, border=border)).decode("ascii")
    return f"data:image/png;base64,{b64}"


# ---------------------------------------------------------------------------
# Print-ready label sheet (opens the browser print dialog on load)
# ---------------------------------------------------------------------------
def label_sheet_html(labels: list[dict], base: str | None = None, auto_print: bool = True) -> str:
    """labels: [{code, name, url}] -> one page of labels (QR + code + name)."""
    base = base or base_url()
    cards = []
    for item in labels:
        url = item.get("url") or asset_url(item["code"], base)
        cards.append(
            '<div class="label">'
            f'<div class="label-code">{html.escape(item["code"])}</div>'
            f'<div class="label-qr"><img alt="QR code for {html.escape(item["code"])}" src="{qr_data_uri(url, box_size=10, border=2)}"></div>'
            f'<div class="label-name">{html.escape(item.get("name", ""))}</div>'
            '<div class="label-hint">Scan to open this asset in CampusKit</div>'
            "</div>"
        )
    script = "<script>window.addEventListener('load', function () { setTimeout(function () { window.focus(); window.print(); }, 250); });</script>" if auto_print else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>CampusKit asset QR labels</title>
<style>
  @page {{ margin: 10mm; }}
  body {{ font-family: "Segoe UI", Arial, sans-serif; margin: 0; padding: 12px; color: #111827; background: #fff; }}
  .label {{ display: inline-block; vertical-align: top; width: 56mm; margin: 0 4mm 4mm 0; padding: 3mm 3mm 2.5mm;
           border: 1px solid #cbd5e1; border-radius: 2mm; text-align: center; page-break-inside: avoid; box-sizing: border-box; }}
  .label-code {{ font-weight: 700; font-size: 11pt; font-family: Consolas, "Courier New", monospace; letter-spacing: .3px; }}
  .label-qr img {{ width: 40mm; height: 40mm; display: block; margin: 1.5mm auto; image-rendering: pixelated; }}
  .label-name {{ font-size: 8pt; font-weight: 600; }}
  .label-hint {{ font-size: 6.5pt; color: #64748b; margin-top: 0.8mm; }}
</style>
</head>
<body>
{''.join(cards)}
{script}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# QR decoding (for camera / uploaded images inside the app)
# ---------------------------------------------------------------------------
def decode_qr(image_bytes: bytes) -> str | None:
    """Decode the first QR code found in an image. Returns the text or None."""
    try:
        import cv2
        import numpy as np
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        arr = np.array(img)[:, :, ::-1]  # RGB -> BGR for OpenCV
        detector = cv2.QRCodeDetector()
        data, _pts, _straight = detector.detectAndDecode(arr)
        if data:
            return data
        # Retry with a grayscale version and an upscaled copy for small photos.
        gray = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
        data, _pts, _straight = detector.detectAndDecode(gray)
        if data:
            return data
        big = cv2.resize(gray, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC)
        data, _pts, _straight = detector.detectAndDecode(big)
        return data or None
    except Exception:
        return None


def extract_asset_code(text: str) -> str | None:
    """Accept 'CK-0005', a full app URL with ?asset=CK-0005, or a bare asset id."""
    import re
    from urllib.parse import parse_qs, urlparse

    text = (text or "").strip()
    if not text:
        return None
    if "?" in text or text.startswith("http"):
        try:
            qs = parse_qs(urlparse(text).query)
            if qs.get("asset"):
                return qs["asset"][0].strip()
        except Exception:
            pass
    m = re.search(r"asset=([A-Za-z0-9_-]+)", text)
    if m:
        return m.group(1).strip()
    m = re.search(r"\b(CK-\d+)\b", text, re.IGNORECASE)
    if m:
        return m.group(1).upper().strip()
    return text
