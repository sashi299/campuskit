"""Presentation helpers: styles, icons and small HTML components."""
from __future__ import annotations

import html

import streamlit as st

# ---------------------------------------------------------------------------
# Icons (simple stroke icons, no emoji)
# ---------------------------------------------------------------------------
_ICON_PATHS = {
    "box": '<path d="M21 8.2 12 3.3 3 8.2v7.6l9 4.9 9-4.9V8.2Z"/><path d="M3.3 7.9 12 12.7l8.7-4.8"/><path d="M12 12.7v8"/>',
    "check": '<circle cx="12" cy="12" r="8.6"/><path d="m8.4 12.3 2.5 2.5 4.7-5.1"/>',
    "loan": '<path d="M4 8.5h14"/><path d="m14.5 5 3.5 3.5-3.5 3.5"/><path d="M20 15.5H6"/><path d="m9.5 12-3.5 3.5L9.5 19"/>',
    "alert": '<path d="M12 4.2 20.6 19H3.4L12 4.2Z"/><path d="M12 10v4"/><path d="M12 16.9v.1"/>',
    "wrench": '<path d="M14.9 6.2a4.2 4.2 0 0 0-5.6 5.4L4 16.9 7.1 20l5.3-5.3a4.2 4.2 0 0 0 5.4-5.6l-2.6 2.6-2.7-.6-.6-2.7 3-2.2Z"/>',
    "qr": '<rect x="4" y="4" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1"/><path d="M13.5 13.5h3v3h-3z"/><path d="M19 19v1.2"/><path d="M15.5 20h4.5"/>',
    "clock": '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.6V12l3 1.8"/>',
    "users": '<circle cx="9" cy="8.5" r="3.3"/><path d="M3.2 19.2c.5-3.2 2.8-5 5.8-5s5.3 1.8 5.8 5"/><path d="M16 5.6a3.3 3.3 0 0 1 0 6.3"/><path d="M17.6 14.5c1.8.5 3 2.1 3.3 4.7"/>',
    "layers": '<path d="m12 4 8.5 4.4L12 12.8 3.5 8.4 12 4Z"/><path d="m4.5 12.2 7.5 3.9 7.5-3.9"/><path d="m4.5 15.9 7.5 3.9 7.5-3.9"/>',
    "chart": '<path d="M4.5 19.5h15"/><path d="M7 19.5v-6"/><path d="M12 19.5V7.5"/><path d="M17 19.5v-9"/>',
    "scan": '<path d="M4 8.5V5.5A1.5 1.5 0 0 1 5.5 4h3"/><path d="M15.5 4h3A1.5 1.5 0 0 1 20 5.5v3"/><path d="M20 15.5v3a1.5 1.5 0 0 1-1.5 1.5h-3"/><path d="M8.5 20h-3A1.5 1.5 0 0 1 4 18.5v-3"/><path d="M4 12h16"/>',
}


def icon(name: str, size: int = 18) -> str:
    path = _ICON_PATHS.get(name, _ICON_PATHS["box"])
    return (
        f'<svg class="ck-ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{path}</svg>'
    )


def esc(value) -> str:
    return html.escape("" if value is None else str(value))


def badge(key: str, label: str) -> str:
    return f'<span class="ck-badge ck-b-{esc(key)}">{esc(label)}</span>'


def inr(value) -> str:
    """Format a number in Indian rupees with Indian digit grouping."""
    try:
        n = float(value or 0)
    except (TypeError, ValueError):
        n = 0
    negative = n < 0
    n = abs(n)
    whole = int(round(n))
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if negative else "") + "₹" + s


def inr_compact(value) -> str:
    try:
        n = float(value or 0)
    except (TypeError, ValueError):
        n = 0
    if n >= 1_00_00_000:
        return f"₹{n / 1_00_00_000:.1f} Cr"
    if n >= 1_00_000:
        return f"₹{n / 1_00_000:.1f} L"
    if n >= 1_000:
        return f"₹{n / 1_000:.0f}k"
    return inr(n)


def fmt_date(value: str | None) -> str:
    if not value:
        return "—"
    from datetime import date, datetime

    try:
        if len(value) <= 10:
            d = date.fromisoformat(value)
            return d.strftime("%d %b %Y")
        d = datetime.fromisoformat(value)
        return d.strftime("%d %b %Y, %H:%M")
    except ValueError:
        return value


def page_header(title: str, subtitle: str = "") -> None:
    sub = f'<p>{esc(subtitle)}</p>' if subtitle else ""
    st.markdown(f'<div class="ck-page-head"><h1>{esc(title)}</h1>{sub}</div>', unsafe_allow_html=True)


def section_title(title: str, extra: str = "") -> None:
    right = f'<span class="ck-section-extra">{extra}</span>' if extra else ""
    st.markdown(f'<div class="ck-section-title"><span>{esc(title)}</span>{right}</div>', unsafe_allow_html=True)


def kpi_cards(items: list[dict]) -> None:
    """items: [{label, value, sub, tone, icon}]"""
    cards = []
    for it in items:
        sub = f'<div class="ck-kpi-sub">{esc(it["sub"])}</div>' if it.get("sub") else ""
        cards.append(
            '<div class="ck-kpi">'
            f'<div class="ck-kpi-top"><span class="ck-kpi-label">{esc(it["label"])}</span>'
            f'<span class="ck-kpi-ico ck-tone-{esc(it.get("tone", "gray"))}">{icon(it.get("icon", "box"), 17)}</span></div>'
            f'<div class="ck-kpi-num">{esc(it["value"])}</div>{sub}'
            "</div>"
        )
    st.markdown('<div class="ck-kpi-grid">' + "".join(cards) + "</div>", unsafe_allow_html=True)


def empty_state(text: str) -> None:
    st.markdown(f'<div class="ck-empty">{esc(text)}</div>', unsafe_allow_html=True)


_ALERT_ICONS = {
    "success": '<circle cx="12" cy="12" r="8.6"/><path d="m8.4 12.3 2.5 2.5 4.7-5.1"/>',
    "error": '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.8v4.7"/><path d="M12 15.8v.1"/>',
    "warning": '<path d="M12 4.2 20.6 19H3.4L12 4.2Z"/><path d="M12 10v4"/><path d="M12 16.9v.1"/>',
    "info": '<circle cx="12" cy="12" r="8.6"/><path d="M12 11v5"/><path d="M12 7.9v.1"/>',
}


def alert_html(kind: str, message: str) -> str:
    """Inline banner used for flash messages and inline form feedback."""
    path = _ALERT_ICONS.get(kind, _ALERT_ICONS["info"])
    ico = (
        f'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>'
    )
    return f'<div class="ck-alert ck-alert-{esc(kind)}">{ico}<span>{esc(message)}</span></div>'


def alert(kind: str, message: str) -> None:
    st.markdown(alert_html(kind, message), unsafe_allow_html=True)


def stock_bar(quantity: int, min_level: int) -> str:
    target = max(1, min_level * 2)
    pct = max(0, min(100, round(quantity / target * 100)))
    cls = "low" if quantity <= min_level else ("warn" if quantity <= min_level * 1.5 else "")
    return f'<div class="ck-bar {cls}"><span style="width:{pct}%"></span></div>'


# ---------------------------------------------------------------------------
# Global styles
# ---------------------------------------------------------------------------
CSS = """
<style>
:root {
  --ck-bg: #f3f4f6;
  --ck-panel: #ffffff;
  --ck-ink: #111827;
  --ck-muted: #6b7280;
  --ck-line: #e5e7eb;
  --ck-line-strong: #d1d5db;
  --ck-brand: #0f766e;
  --ck-brand-dark: #115e59;
  --ck-brand-soft: #e6f4f1;
  --ck-sidebar: #101826;
  --ck-sidebar-ink: #c7d0dc;
}

html, body, [data-testid="stAppViewContainer"] {
  font-family: "Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif;
}
[data-testid="stAppViewContainer"] { background: var(--ck-bg); color: var(--ck-ink); }
[data-testid="stHeader"] { background: transparent; height: 2.2rem; }
[data-testid="stToolbar"] { display: none; }
#MainMenu, footer { visibility: hidden; }

[data-testid="stMainBlockContainer"], .block-container {
  padding-top: 1.1rem;
  padding-bottom: 3rem;
  padding-left: 1.4rem;
  padding-right: 1.4rem;
  max-width: 1180px;
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: var(--ck-sidebar);
  width: 212px !important;
  min-width: 212px !important;
  border-right: 0;
}
[data-testid="stSidebar"] > div:first-child { background: var(--ck-sidebar); }
[data-testid="stSidebarHeader"] { height: 40px; padding: 0; }
[data-testid="stSidebarContent"] { padding: 0 6px; }
[data-testid="stSidebarUserContent"] { padding: 2px 8px 16px; }
[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarCollapsedControl"] button {
  color: #c7d0dc;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: var(--ck-sidebar-ink); }

.ck-brand { display: flex; align-items: center; gap: 10px; padding: 2px 6px 0; }
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.ck-brand) { margin-bottom: 10px; }
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.ck-side-label) { margin: 8px 0 4px; height: auto !important; }
.ck-brand-mark {
  width: 32px; height: 32px; border-radius: 9px; background: var(--ck-brand);
  display: grid; place-items: center; color: #fff; flex: 0 0 auto;
}
.ck-brand-name { color: #fff; font-weight: 700; font-size: 16px; letter-spacing: .2px; line-height: 1.15; }
.ck-brand-sub { color: #8b98aa; font-size: 11px; margin-top: 1px; }
.ck-side-label {
  color: #6f7c8f; font-size: 10.5px; font-weight: 600; letter-spacing: .09em;
  text-transform: uppercase; padding: 0 8px; line-height: 14px;
}
.ck-side-foot {
  color: #7c889a; font-size: 11px; line-height: 1.45;
  padding: 10px 8px 0; margin-top: 8px; border-top: 1px solid rgba(255,255,255,.08);
}
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.ck-side-foot) { margin-top: 12px; height: auto !important; }

/* Sidebar buttons (navigation) */
[data-testid="stSidebar"] .stButton > button {
  width: 100%;
  justify-content: flex-start;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
  color: var(--ck-sidebar-ink);
  font-weight: 500;
  font-size: 13.5px;
  padding: 7px 10px;
  border-radius: 8px;
  min-height: 36px;
  box-shadow: none;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: rgba(255,255,255,.07);
  color: #fff;
  border-color: transparent;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
  background: var(--ck-brand);
  border-color: var(--ck-brand);
  color: #fff;
  font-weight: 600;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover { background: var(--ck-brand-dark); }
[data-testid="stSidebar"] .stButton > button p { font-size: 13.5px; }
[data-testid="stSidebar"] .stButton > button > div { justify-content: flex-start; width: 100%; }
[data-testid="stSidebar"] .stButton > button > div > span { width: 100%; justify-content: flex-start; }
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] { gap: 3px; }

/* Main buttons */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: 8px;
  font-weight: 600;
  font-size: 13px;
  padding: 6px 13px;
  min-height: 36px;
  border: 1px solid var(--ck-line-strong);
  background: #fff;
  color: var(--ck-ink);
  box-shadow: none;
  transition: background .12s, border-color .12s;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #9ca3af;
  background: #f9fafb;
  color: var(--ck-ink);
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--ck-brand);
  border-color: var(--ck-brand);
  color: #fff;
}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover, button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: var(--ck-brand-dark);
  border-color: var(--ck-brand-dark);
  color: #fff;
}
.stButton > button[kind="tertiary"], button[data-testid="stBaseButton-tertiary"] {
  background: transparent;
  border-color: transparent;
  color: var(--ck-brand);
  padding-left: 4px;
  padding-right: 6px;
}
.stButton > button[kind="tertiary"]:hover { background: var(--ck-brand-soft); border-color: transparent; color: var(--ck-brand-dark); }
.stButton > button:disabled { opacity: .45; }

/* Inputs */
[data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-baseweb="textarea"] > div {
  border-radius: 8px !important;
  border-color: var(--ck-line-strong) !important;
  background: #fff !important;
  font-size: 13px;
}
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input { font-size: 13px; }
[data-testid="stWidgetLabel"] p { font-size: 12px; font-weight: 600; color: #374151; }

/* Bordered containers -> cards. Streamlit renders st.container(border=True)
   as a stVerticalBlock carrying an explicit overflow="visible" attribute. */
[data-testid="stVerticalBlock"][overflow="visible"] {
  background: var(--ck-panel);
  border: 1px solid var(--ck-line) !important;
  border-radius: 12px;
  box-shadow: 0 1px 2px rgba(17,24,39,.04);
  padding: 15px 17px 16px !important;
  gap: 0.65rem;
}

/* Page header */
.ck-page-head { margin: 0 0 12px; }
.ck-page-head h1 { font-size: 23px; font-weight: 700; color: var(--ck-ink); margin: 0; padding: 0; letter-spacing: -.2px; }
.ck-page-head p { margin: 3px 0 0; color: var(--ck-muted); font-size: 13px; }
.ck-section-title {
  display: flex; align-items: baseline; justify-content: space-between; gap: 10px;
  font-size: 14px; font-weight: 700; color: var(--ck-ink); margin: 0 0 8px;
}
.ck-section-extra { font-size: 12px; font-weight: 500; color: var(--ck-muted); }

/* KPI cards */
.ck-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(148px, 1fr)); gap: 10px; margin: 4px 0 14px; }
.ck-kpi {
  background: #fff; border: 1px solid var(--ck-line); border-radius: 12px; padding: 12px 13px 11px;
  box-shadow: 0 1px 2px rgba(17,24,39,.04);
}
.ck-kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.ck-kpi-label { font-size: 11.5px; font-weight: 600; color: var(--ck-muted); text-transform: uppercase; letter-spacing: .35px; }
.ck-kpi-ico { width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; flex: 0 0 auto; }
.ck-kpi-num { font-size: 22px; font-weight: 700; color: var(--ck-ink); line-height: 1.15; margin-top: 6px; }
.ck-kpi-sub { font-size: 11.5px; color: var(--ck-muted); margin-top: 2px; }
.ck-tone-teal { background: #e3f2ef; color: #0f766e; }
.ck-tone-green { background: #e4f5e9; color: #15803d; }
.ck-tone-blue { background: #e5eefc; color: #1d4ed8; }
.ck-tone-red { background: #fde8e8; color: #b91c1c; }
.ck-tone-amber { background: #fdf0d9; color: #b45309; }
.ck-tone-gray { background: #eceff3; color: #374151; }

/* Badges */
.ck-badge {
  display: inline-flex; align-items: center; padding: 2px 9px; border-radius: 999px;
  font-size: 11.5px; font-weight: 600; white-space: nowrap; line-height: 1.5;
}
.ck-b-available { background: #e4f5e9; color: #166534; }
.ck-b-lent { background: #e5eefc; color: #1d4ed8; }
.ck-b-overdue { background: #fde8e8; color: #b91c1c; }
.ck-b-repair { background: #fdf0d9; color: #b45309; }
.ck-b-retired { background: #e9ecef; color: #475569; }
.ck-b-open { background: #fdf0d9; color: #b45309; }
.ck-b-in_progress { background: #e5eefc; color: #1d4ed8; }
.ck-b-resolved { background: #e4f5e9; color: #166534; }
.ck-b-low { background: #fde8e8; color: #b91c1c; }
.ck-b-ok { background: #e4f5e9; color: #166534; }

/* Generic text bits */
.ck-mono { font-family: Consolas, "Cascadia Mono", "Courier New", monospace; font-size: 12.5px; }
.ck-muted { color: var(--ck-muted); }
.ck-sub { color: var(--ck-muted); font-size: 12px; line-height: 1.4; }
.ck-strong { font-weight: 600; color: var(--ck-ink); }
.ck-empty { padding: 14px 4px; color: var(--ck-muted); font-size: 13px; }
.ck-row-title { font-weight: 600; color: var(--ck-ink); font-size: 13.5px; line-height: 1.35; }
.ck-row-title a { color: var(--ck-brand); text-decoration: none; }
.ck-row-divider { border-top: 1px solid var(--ck-line); margin: 6px 0; }
.ck-text-right { text-align: right; }

/* Info grid (asset details) */
.ck-info { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0 20px; }
.ck-info-row { padding: 8px 0; border-bottom: 1px dashed var(--ck-line); }
.ck-info-row:last-child { border-bottom: 0; }
.ck-info-k { font-size: 11px; font-weight: 600; color: var(--ck-muted); text-transform: uppercase; letter-spacing: .35px; }
.ck-info-v { font-size: 13.5px; color: var(--ck-ink); margin-top: 1px; word-break: break-word; }

/* Asset header */
.ck-asset-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin: 2px 0 4px; }
.ck-asset-head h1 { font-size: 23px; font-weight: 700; margin: 0; padding: 0; letter-spacing: -.2px; }
.ck-asset-sub { color: var(--ck-muted); font-size: 13px; margin-bottom: 10px; }

/* Simple list rows (dashboard, activity) */
.ck-avail-row {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 8px 0; border-bottom: 1px dashed var(--ck-line); font-size: 13px; color: var(--ck-ink);
}
.ck-avail-row:last-child { border-bottom: 0; padding-bottom: 0; }
.ck-avail-row:first-child { padding-top: 2px; }
.ck-avail-row .ck-sub { text-align: right; }

/* QR image */
.ck-qr-img { display: block; border: 1px solid var(--ck-line); border-radius: 10px; background: #fff; padding: 6px; width: 170px; height: 170px; image-rendering: pixelated; }

/* Department cards */
.ck-dept { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px; }
.ck-dept-code {
  display: inline-block; background: var(--ck-brand-soft); color: var(--ck-brand-dark);
  font-weight: 700; font-size: 11.5px; letter-spacing: .4px; padding: 2px 7px; border-radius: 6px;
}
.ck-dept-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin: 12px 0 10px; }
.ck-dept-num { font-size: 18px; font-weight: 700; line-height: 1.2; color: var(--ck-ink); }

/* Reports */
.ck-cat-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 6px 0; font-size: 13px; }
.ck-cat-bar { display: flex; align-items: center; gap: 8px; min-width: 150px; flex: 0 1 55%; }
.ck-cat-bar .ck-bar { flex: 1; }
.ck-cat-bar b { width: 22px; text-align: right; font-weight: 600; }
.ck-status-list .ck-avail-row { padding: 7px 0; }

/* Banners */
.ck-banner {
  border-radius: 10px; padding: 10px 14px; font-size: 13px; margin: 2px 0 12px;
  border: 1px solid #bfdbfe; background: #eff6ff; color: #1e3a8a;
}
.ck-banner.ck-banner-warn { border-color: #fde68a; background: #fffbeb; color: #92400e; }
.ck-banner.ck-banner-ok { border-color: #bbf7d0; background: #f0fdf4; color: #166534; }
.ck-banner.ck-banner-err { border-color: #fecaca; background: #fef2f2; color: #991b1b; }
.ck-banner b { font-weight: 700; }

/* Inline alert banners (flash + form feedback) */
.ck-alert {
  display: flex; align-items: flex-start; gap: 9px; border-radius: 10px;
  padding: 10px 13px; font-size: 13px; line-height: 1.45; margin: 0 0 12px;
  border: 1px solid #bfdbfe; background: #eff6ff; color: #1e3a8a;
}
.ck-alert svg { flex: 0 0 auto; margin-top: 1px; }
.ck-alert-success { border-color: #bbf7d0; background: #f0fdf4; color: #166534; }
.ck-alert-warning { border-color: #fde68a; background: #fffbeb; color: #92400e; }
.ck-alert-error { border-color: #fecaca; background: #fef2f2; color: #991b1b; }
[data-testid="stDialog"] .ck-alert { margin-bottom: 4px; }

/* QR panel */
.ck-qr-wrap { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 2px; }
.ck-qr-code { font-family: Consolas, "Courier New", monospace; font-weight: 700; font-size: 17px; margin-top: 6px; letter-spacing: .3px; }
.ck-qr-name { color: var(--ck-muted); font-size: 12.5px; }
.ck-qr-url { font-family: Consolas, "Courier New", monospace; font-size: 11.5px; color: #4b5563; word-break: break-all; margin-top: 4px; }

/* Stock bar */
.ck-bar { height: 7px; background: #e5e7eb; border-radius: 99px; overflow: hidden; min-width: 70px; }
.ck-bar > span { display: block; height: 100%; border-radius: 99px; background: var(--ck-brand); }
.ck-bar.warn > span { background: #d97706; }
.ck-bar.low > span { background: #dc2626; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--ck-line); }
.stTabs [data-baseweb="tab"] { height: 36px; padding: 0 12px; font-size: 13px; font-weight: 600; color: var(--ck-muted); }
.stTabs [aria-selected="true"] { color: var(--ck-brand) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--ck-brand); }
.stTabs [data-baseweb="tab-border"] { display: none; }

/* Dataframe */
[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; border: 1px solid var(--ck-line); }

/* Expander */
[data-testid="stExpander"] details { border-radius: 10px; border-color: var(--ck-line); background: #fff; }

/* Dialogs */
[data-testid="stDialog"] > div { border-radius: 14px; }
[data-testid="stDialog"] h2 { font-size: 17px; font-weight: 700; padding-bottom: 4px; }

/* Toast / alerts */
[data-testid="stAlert"] { border-radius: 10px; font-size: 13px; }

/* Small screens */
@media (max-width: 720px) {
  .ck-info { grid-template-columns: 1fr; }
  [data-testid="stMainBlockContainer"], .block-container { padding-left: .8rem; padding-right: .8rem; }
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
