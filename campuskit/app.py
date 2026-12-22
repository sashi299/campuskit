"""CampusKit - campus inventory and asset management, built with Streamlit.

Run:  streamlit run app.py --server.address 0.0.0.0 --server.port 8501
Data: SQLite database next to this file (campuskit.db). QR codes encode
      <base>/?asset=<code> so scanning one opens that asset directly.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import uuid
from collections import Counter
from datetime import date, timedelta

import pandas as pd
import streamlit as st

_USE_FIREBASE = bool(
    os.environ.get("FIREBASE_DB_URL", "").strip()
    and (
        os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH", "").strip()
        or os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
    )
)
if _USE_FIREBASE:
    try:
        import firebase_db as db
    except ImportError:
        import campuskit.firebase_db as db
else:
    try:
        import db
    except ImportError:
        import campuskit.db as db

db.init_db()

# --- Login / Session State Initialisation ---
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_role = None
    st.session_state.user_dept = None

import qr
import ui
from ui import badge, esc, fmt_date, inr, inr_compact

st.set_page_config(page_title="CampusKit", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()

# --- Login Check ---
if not st.session_state.authenticated:
    # Show login page
    st.title("🏫 CampusKit Login")

    with st.form("login_form"):
        col1, col2 = st.columns(2)
        with col1:
            username = st.text_input("Username / Asset Code", placeholder="e.g. student01")
        with col2:
            password = st.text_input("Password", type="password", placeholder="e.g. cse001")
        
        submitted = st.form_submit_button("Login")
        
        if submitted:
            user = db.login(username, password)
            if user:
                st.session_state.authenticated = True
                st.session_state.user_role = user["role"]
                st.session_state.user_dept = user["department_id"]
                st.rerun()
            else:
                st.error("❌ Invalid username or password. Please try again.")
    
    st.stop()  # Don't show any further content

# --- Authenticated User Content ---
st.sidebar.success(f"Logged in as: {st.session_state.user_role}")
if st.sidebar.button("Logout"):
    st.session_state.authenticated = False
    st.session_state.user_role = None
    st.session_state.user_dept = None
    st.rerun()

# --- Now show the rest of the app ---
TODAY = db.today_str()

PAGES = [
    "Dashboard",
    "Inventory",
    "Lending",
    "Repairs",
    "QR Center",
    "Supplies",
    "Departments",
    "Reports",
]

for _k, _v in {
    "page": "Dashboard",
    "asset_id": None,
    "dialog": None,
    "dialog_args": {},
    "dialog_nonce": "",
    "flash": None,
    "scan_result": None,
    "_qp_asset": None,
}.items():
    st.session_state.setdefault(_k, _v)


# ---------------------------------------------------------------------------
# Navigation helpers
# ---------------------------------------------------------------------------
def sync_query() -> None:
    """Keep ?asset=<code> in the address bar in step with the open asset page."""
    if st.session_state.page == "Asset" and st.session_state.asset_id:
        a = db.get_asset(st.session_state.asset_id)
        if a:
            st.query_params["asset"] = a["code"]
            st.session_state._qp_asset = a["code"]
            return
    if "asset" in st.query_params:
        del st.query_params["asset"]
    st.session_state._qp_asset = None


def goto(page: str, asset_id: str | None = None) -> None:
    st.session_state.page = page
    if asset_id is not None:
        st.session_state.asset_id = asset_id
    sync_query()
    st.rerun()


def set_flash(kind: str, message: str) -> None:
    st.session_state.flash = (kind, message)


def open_dialog(name: str, **args) -> None:
    st.session_state.dialog = name
    st.session_state.dialog_args = args
    st.session_state.dialog_nonce = uuid.uuid4().hex[:6]
    st.rerun()


def close_dialog() -> None:
    st.session_state.dialog = None
    st.session_state.dialog_args = {}
    st.rerun()


def dkey(field: str) -> str:
    """Unique widget key for the currently open dialog (fresh defaults each time)."""
    return f"dlg_{st.session_state.dialog}_{st.session_state.dialog_nonce}_{field}"


def days_between(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _handle_scan(data: bytes) -> None:
    text = qr.decode_qr(data)
    if not text:
        st.session_state.scan_result = {"ok": False, "msg": "No QR code found in that image. Try a clearer photo or type the code below."}
        st.rerun()
    code = qr.extract_asset_code(text)
    asset = db.find_asset(code) if code else None
    if asset:
        st.session_state.scan_result = None
        set_flash("success", f"Scanned {asset['code']} - {asset['name']}.")
        goto("Asset", asset["id"])
    st.session_state.scan_result = {"ok": False, "msg": f"QR code decoded to “{text}”, but no asset in the database matches it."}
    st.rerun()


# ---------------------------------------------------------------------------
# Dialogs
# ---------------------------------------------------------------------------
@st.dialog("Asset", width="large")
def asset_form_dialog(asset_id: str | None = None):
    a = db.get_asset(asset_id) if asset_id else None
    depts = db.list_departments()
    dept_ids = [d["id"] for d in depts]
    cats = sorted({x["category"] for x in db.list_assets()})

    st.markdown(f"#### {'Edit asset' if a else 'Add asset'}")
    with st.form(dkey("form")):
        c1, c2 = st.columns(2)
        code = c1.text_input("Inventory code *", value=a["code"] if a else f"CK-{len(db.list_assets()) + 1:04d}")
        category = c2.text_input("Category *", value=a["category"] if a else "", placeholder="e.g. Computers, Lab Equipment")
        name = st.text_input("Asset name *", value=a["name"] if a else "", placeholder="e.g. Dell Latitude Laptop")
        c1, c2 = st.columns(2)
        model = c1.text_input("Model", value=a["model"] if a else "")
        serial = c2.text_input("Serial number", value=a["serial"] if a else "")
        c1, c2 = st.columns(2)
        dept = c1.selectbox(
            "Department *", dept_ids,
            index=dept_ids.index(a["department_id"]) if a and a["department_id"] in dept_ids else 0,
            format_func=lambda i: next((f"{d['code']} - {d['name']}" for d in depts if d["id"] == i), i),
        )
        room = c2.text_input("Room / location", value=a["room"] if a else "")
        c1, c2, c3 = st.columns(3)
        conditions = ["Excellent", "Good", "Fair", "Poor"]
        cond = c1.selectbox("Condition", conditions, index=conditions.index(a["condition"]) if a and a["condition"] in conditions else 1)
        try:
            default_date = date.fromisoformat(a["purchase_date"]) if a and a["purchase_date"] else date.today()
        except ValueError:
            default_date = date.today()
        purchase = c2.date_input("Purchase date", value=default_date)
        price = c3.number_input("Price (₹)", min_value=0.0, step=500.0, value=float(a["price"] or 0) if a else 0.0)
        c1, c2 = st.columns([1, 2])
        statuses = ["active", "retired"]
        status = c1.selectbox("Record status", statuses, index=statuses.index(a["status"]) if a and a["status"] in statuses else 0,
                              format_func=lambda s: "Active" if s == "active" else "Retired")
        c2.markdown('<div class="ck-sub" style="padding-top:26px">Retired assets stay in history but cannot be lent.</div>', unsafe_allow_html=True)
        notes = st.text_area("Notes", value=a["notes"] if a else "", height=70)

        submitted = st.form_submit_button("Save changes" if a else "Add asset", type="primary", width="stretch")

    if st.button("Cancel", key=dkey("cancel"), width="stretch"):
        close_dialog()

    if submitted:
        data = {
            "code": code.strip().upper(), "name": name.strip(), "model": model.strip(), "category": category.strip(),
            "serial": serial.strip(), "department_id": dept, "room": room.strip(), "status": status,
            "condition": cond, "purchase_date": purchase.isoformat() if purchase else "", "price": price, "notes": notes.strip(),
        }
        if not data["code"] or not data["name"] or not data["category"]:
            ui.alert("error", "Inventory code, asset name and category are required.")
            return
        duplicate = next((x for x in db.list_assets() if x["code"].lower() == data["code"].lower() and x["id"] != asset_id), None)
        if duplicate:
            ui.alert("error", f"Inventory code {data['code']} is already used by another asset.")
            return
        if a:
            db.update_asset(asset_id, data)
            set_flash("success", f"Saved changes to {data['code']}.")
        else:
            db.add_asset(data)
            set_flash("success", f"Asset {data['code']} added.")
        close_dialog()


@st.dialog("Delete asset")
def delete_asset_dialog(asset_id: str):
    a = db.get_asset(asset_id)
    if not a:
        close_dialog()
    if a["active_loan"]:
        ui.alert("warning", f"{a['code']} is on loan to {a['active_loan']['borrower']}. Record the return before deleting it.")
        if st.button("Close", width="stretch"):
            close_dialog()
        return
    st.markdown(
        f"Delete **{esc(a['code'])} - {esc(a['name'])}**? Its loan and repair history will be removed as well. "
        "This cannot be undone."
    )
    c1, c2 = st.columns(2)
    if c1.button("Delete asset", type="primary", width="stretch"):
        db.delete_asset(asset_id)
        st.session_state.dialog = None
        st.session_state.page = "Inventory"
        set_flash("success", f"Asset {a['code']} deleted.")
        sync_query()
        st.rerun()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


@st.dialog("Lend asset", width="large")
def lend_dialog(asset_id: str | None = None):
    assets = [a for a in db.list_assets() if a["state_key"] == "available"]
    if not assets:
        ui.alert("info", "No assets are available to lend right now.")
        if st.button("Close", width="stretch"):
            close_dialog()
        return
    ids = [a["id"] for a in assets]
    default_id = asset_id if asset_id in ids else ids[0]

    st.markdown("#### Hand over an asset")
    with st.form(dkey("form")):
        asset_sel = st.selectbox(
            "Asset *", ids, index=ids.index(default_id),
            format_func=lambda i: next((f"{a['code']} - {a['name']} ({a['room']})" for a in assets if a["id"] == i), i),
        )
        c1, c2 = st.columns(2)
        borrower = c1.text_input("Borrower name *", placeholder="e.g. M. Kiran")
        bdept = c2.text_input("Borrower department", placeholder="e.g. CSE")
        c1, c2 = st.columns(2)
        bemail = c1.text_input("Email / ID", placeholder="optional")
        due = c2.date_input("Due date *", value=date.today() + timedelta(days=7), min_value=date.today())
        notes = st.text_input("Purpose / notes", placeholder="e.g. Final year project")
        submitted = st.form_submit_button("Confirm hand-over", type="primary", width="stretch")

    if st.button("Cancel", key=dkey("cancel"), width="stretch"):
        close_dialog()

    if submitted:
        if not borrower.strip():
            ui.alert("error", "Borrower name is required.")
            return
        asset = db.get_asset(asset_sel)
        db.lend_asset(asset_sel, borrower.strip(), bdept.strip(), bemail.strip(), due.isoformat(), notes.strip())
        set_flash("success", f"{asset['code']} lent to {borrower.strip()}, due {fmt_date(due.isoformat())}.")
        close_dialog()


@st.dialog("Return asset")
def return_dialog(loan_id: str):
    loan = db.get_loan(loan_id)
    if not loan or loan["returned_at"]:
        close_dialog()
    late = loan["due_at"] < TODAY
    st.markdown(
        f"Record the return of **{esc(loan['asset_code'])} - {esc(loan['asset_name'])}** from **{esc(loan['borrower'])}**."
        + (f" This loan is {days_between(loan['due_at'], TODAY)} day(s) overdue." if late else "")
    )
    note = st.text_input("Return note", placeholder="optional, e.g. returned in good condition")
    c1, c2 = st.columns(2)
    if c1.button("Confirm return", type="primary", width="stretch"):
        db.return_loan(loan_id, note.strip())
        set_flash("success", f"{loan['asset_code']} returned by {loan['borrower']}.")
        close_dialog()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


@st.dialog("Report an issue", width="large")
def repair_dialog(asset_id: str | None = None):
    assets = [a for a in db.list_assets() if a["status"] != "retired" and not a["active_loan"] and not a["open_repairs"]]
    if not assets:
        ui.alert("info", "Every lendable asset is currently on loan or already has an open repair.")
        if st.button("Close", width="stretch"):
            close_dialog()
        return
    ids = [a["id"] for a in assets]
    default_id = asset_id if asset_id in ids else ids[0]
    with st.form(dkey("form")):
        asset_sel = st.selectbox(
            "Asset *", ids, index=ids.index(default_id),
            format_func=lambda i: next((f"{a['code']} - {a['name']} ({a['room']})" for a in assets if a["id"] == i), i),
        )
        issue = st.text_area("What is wrong? *", height=90, placeholder="Describe the fault")
        c1, c2 = st.columns(2)
        reported_by = c1.text_input("Reported by", placeholder="Your name")
        technician = c2.text_input("Assign technician", placeholder="optional")
        submitted = st.form_submit_button("Report issue", type="primary", width="stretch")
    if st.button("Cancel", key=dkey("cancel"), width="stretch"):
        close_dialog()
    if submitted:
        if not issue.strip():
            ui.alert("error", "Please describe the issue.")
            return
        asset = db.get_asset(asset_sel)
        db.report_repair(asset_sel, issue.strip(), reported_by.strip(), technician.strip())
        set_flash("success", f"Repair reported for {asset['code']}. The asset is now marked as in repair.")
        close_dialog()


@st.dialog("Resolve repair")
def resolve_dialog(repair_id: str):
    r = db.get_repair(repair_id)
    if not r:
        close_dialog()
    st.markdown(f"**{esc(r['asset_code'])} - {esc(r['asset_name'])}**  \n{esc(r['issue'])}")
    technician = st.text_input("Technician", value=r["technician"] or "")
    resolution = st.text_area("What was done? *", height=90, placeholder="Describe the fix")
    c1, c2 = st.columns(2)
    if c1.button("Mark resolved", type="primary", width="stretch"):
        if not resolution.strip():
            ui.alert("error", "Please describe the fix.")
            return
        db.resolve_repair(repair_id, technician.strip(), resolution.strip())
        set_flash("success", f"Repair on {r['asset_code']} resolved. The asset is available again.")
        close_dialog()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


@st.dialog("Supply", width="large")
def supply_form_dialog(supply_id: str | None = None):
    s = db.get_supply(supply_id) if supply_id else None
    st.markdown(f"#### {'Edit supply' if s else 'Add supply'}")
    with st.form(dkey("form")):
        name = st.text_input("Item name *", value=s["name"] if s else "", placeholder="e.g. A4 Paper Ream (500 sheets)")
        c1, c2 = st.columns(2)
        category = c1.text_input("Category", value=s["category"] if s else "", placeholder="e.g. Stationery")
        unit = c2.text_input("Unit", value=s["unit"] if s else "piece", placeholder="e.g. ream, box, piece")
        c1, c2, c3 = st.columns(3)
        quantity = c1.number_input("Quantity *", min_value=0, step=1, value=int(s["quantity"]) if s else 0)
        min_level = c2.number_input("Minimum level *", min_value=0, step=1, value=int(s["min_level"]) if s else 5)
        location = c3.text_input("Location", value=s["location"] if s else "")
        submitted = st.form_submit_button("Save changes" if s else "Add supply", type="primary", width="stretch")
    if st.button("Cancel", key=dkey("cancel"), width="stretch"):
        close_dialog()
    if submitted:
        if not name.strip():
            ui.alert("error", "Item name is required.")
            return
        data = {"name": name.strip(), "category": category.strip() or "General", "unit": unit.strip() or "piece",
                "quantity": int(quantity), "min_level": int(min_level), "location": location.strip()}
        if s:
            db.update_supply(supply_id, data)
            set_flash("success", f"Supply “{data['name']}” updated.")
        else:
            db.add_supply(data)
            set_flash("success", f"Supply “{data['name']}” added.")
        close_dialog()


@st.dialog("Restock supply")
def restock_dialog(supply_id: str):
    s = db.get_supply(supply_id)
    if not s:
        close_dialog()
    st.markdown(f"**{esc(s['name'])}**  \nCurrent stock: {s['quantity']} {esc(s['unit'])} (minimum {s['min_level']})")
    qty = st.number_input("Quantity to add *", min_value=1, step=1, value=10)
    c1, c2 = st.columns(2)
    if c1.button("Add stock", type="primary", width="stretch"):
        db.restock_supply(supply_id, int(qty))
        set_flash("success", f"Restocked “{s['name']}” (+{int(qty)} {s['unit']}).")
        close_dialog()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


@st.dialog("Delete supply")
def delete_supply_dialog(supply_id: str):
    s = db.get_supply(supply_id)
    if not s:
        close_dialog()
    st.markdown(f"Delete **{esc(s['name'])}** from supplies?")
    c1, c2 = st.columns(2)
    if c1.button("Delete supply", type="primary", width="stretch"):
        db.delete_supply(supply_id)
        set_flash("success", f"Supply “{s['name']}” deleted.")
        close_dialog()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


@st.dialog("Department")
def dept_form_dialog(dept_id: str | None = None):
    d = db.get_department(dept_id) if dept_id else None
    st.markdown(f"#### {'Edit department' if d else 'Add department'}")
    with st.form(dkey("form")):
        c1, c2 = st.columns(2)
        code = c1.text_input("Code *", value=d["code"] if d else "", placeholder="e.g. CSE")
        head = c2.text_input("Head of department", value=d["head"] if d else "")
        name = st.text_input("Department name *", value=d["name"] if d else "", placeholder="e.g. Computer Science & Engineering")
        submitted = st.form_submit_button("Save changes" if d else "Add department", type="primary", width="stretch")
    if st.button("Cancel", key=dkey("cancel"), width="stretch"):
        close_dialog()
    if submitted:
        code_v, name_v = code.strip().upper(), name.strip()
        if not code_v or not name_v:
            ui.alert("error", "Code and name are required.")
            return
        dup = next((x for x in db.list_departments() if x["code"].lower() == code_v.lower() and x["id"] != dept_id), None)
        if dup:
            ui.alert("error", f"Department code {code_v} already exists.")
            return
        if d:
            db.update_department(dept_id, code_v, name_v, head.strip())
            set_flash("success", f"Department {code_v} updated.")
        else:
            db.add_department(code_v, name_v, head.strip())
            set_flash("success", f"Department {code_v} added.")
        close_dialog()


@st.dialog("Delete department")
def delete_dept_dialog(dept_id: str):
    d = db.get_department(dept_id)
    if not d:
        close_dialog()
    used = sum(1 for a in db.list_assets() if a["department_id"] == dept_id)
    if used:
        ui.alert("warning", f"{d['code']} - {d['name']} still has {used} asset(s). Move or delete them first.")
        if st.button("Close", width="stretch"):
            close_dialog()
        return
    st.markdown(f"Delete department **{esc(d['code'])} - {esc(d['name'])}**?")
    c1, c2 = st.columns(2)
    if c1.button("Delete department", type="primary", width="stretch"):
        db.delete_department(dept_id)
        set_flash("success", f"Department {d['code']} deleted.")
        close_dialog()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


@st.dialog("Reset demo data")
def reset_demo_dialog():
    st.markdown(
        "This replaces every asset, loan, repair, supply, department and activity entry in the database "
        "with the original demo data. Continue?"
    )
    c1, c2 = st.columns(2)
    if c1.button("Reset data", type="primary", width="stretch"):
        db.seed_demo()
        st.session_state.dialog = None
        st.session_state.page = "Dashboard"
        set_flash("success", "Demo data restored.")
        sync_query()
        st.rerun()
    if c2.button("Cancel", width="stretch"):
        close_dialog()


DIALOGS = {
    "asset_form": asset_form_dialog,
    "delete_asset": delete_asset_dialog,
    "lend": lend_dialog,
    "return": return_dialog,
    "repair": repair_dialog,
    "resolve": resolve_dialog,
    "supply_form": supply_form_dialog,
    "restock": restock_dialog,
    "delete_supply": delete_supply_dialog,
    "dept_form": dept_form_dialog,
    "delete_dept": delete_dept_dialog,
    "reset_demo": reset_demo_dialog,
}


# ---------------------------------------------------------------------------
# Page: Dashboard
# ---------------------------------------------------------------------------
def page_dashboard() -> None:
    assets = db.list_assets()
    counts = Counter(a["state_key"] for a in assets)
    active_loans = db.list_loans(active=True)
    overdue = [l for l in active_loans if l["due_at"] < TODAY]
    open_reps = db.list_repairs("open")
    supplies = db.list_supplies()
    low = [s for s in supplies if s["quantity"] <= s["min_level"]]
    depts = db.list_departments()
    total_value = sum((a["price"] or 0) for a in assets if a["status"] != "retired")

    h1, h2 = st.columns([3.8, 1.6], vertical_alignment="bottom")
    with h1:
        ui.page_header("Dashboard", "Overview of campus assets, loans, repairs and stock.")
    with h2:
        if st.button("QR Center", width="stretch"):
            goto("QR Center")

    ui.kpi_cards([
        {"label": "Total assets", "value": len(assets), "sub": f"{len(depts)} departments", "tone": "teal", "icon": "box"},
        {"label": "Available", "value": counts.get("available", 0), "sub": "ready to lend", "tone": "green", "icon": "check"},
        {"label": "On loan", "value": counts.get("lent", 0) + counts.get("overdue", 0), "sub": f"{counts.get('overdue', 0)} overdue", "tone": "blue", "icon": "loan"},
        {"label": "In repair", "value": counts.get("repair", 0), "sub": f"{len(open_reps)} open repair(s)", "tone": "amber", "icon": "wrench"},
        {"label": "Active value", "value": inr_compact(total_value), "sub": "excluding retired", "tone": "gray", "icon": "chart"},
    ])

    left, right = st.columns([1.45, 1], gap="medium")
    with left, st.container(border=True):
        ui.section_title("Overdue loans", f"{len(overdue)} overdue")
        if not overdue:
            ui.empty_state("No overdue loans.")
        for l in overdue:
            c1, c2 = st.columns([2.55, 1.35], vertical_alignment="center")
            with c1:
                late = days_between(l["due_at"], TODAY)
                st.markdown(
                    f'<div class="ck-row-title"><span class="ck-mono">{esc(l["asset_code"])}</span> &nbsp;{esc(l["asset_name"])}</div>'
                    f'<div class="ck-sub">{esc(l["borrower"])} · {esc(l["borrower_dept"] or "—")} · due {fmt_date(l["due_at"])} '
                    f'{badge("overdue", f"{late} day(s) late")}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                if st.button("Return", key=f"dash_return_{l['id']}", width="stretch"):
                    open_dialog("return", loan_id=l["id"])

    with right, st.container(border=True):
        ui.section_title("Open repairs", f"{len(open_reps)} open")
        if not open_reps:
            ui.empty_state("No open repairs.")
        for r in open_reps:
            st.markdown(
                f'<div class="ck-row-title"><span class="ck-mono">{esc(r["asset_code"])}</span> &nbsp;{esc(r["asset_name"])}</div>'
                f'<div class="ck-sub">{esc(r["issue"])}</div>'
                f'<div style="margin-top:4px">{badge(r["status"], "Open" if r["status"] == "open" else "In progress")}'
                f'<span class="ck-sub"> &nbsp;{esc(r["technician"] or "Unassigned")}</span></div>'
                '<div class="ck-row-divider"></div>',
                unsafe_allow_html=True,
            )

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        ui.section_title("Department availability")
        rows = []
        for d in depts:
            da = [a for a in assets if a["department_id"] == d["id"]]
            avail = sum(1 for a in da if a["state_key"] == "available")
            rows.append(
                f'<div class="ck-avail-row"><span><b>{esc(d["code"])}</b> &nbsp;{esc(d["name"])}</span>'
                f'<span class="ck-sub">{avail} / {len(da)} available</span></div>'
            )
        st.markdown('<div class="ck-avail">' + "".join(rows) + "</div>", unsafe_allow_html=True)
    with right, st.container(border=True):
        ui.section_title("Low stock alerts", f"{len(low)} item(s)")
        if not low:
            ui.empty_state("All stock levels are healthy.")
        for s in low:
            low_badge = badge("low", f"{s['quantity']} {s['unit']} left")
            st.markdown(
                f'<div class="ck-avail-row"><span><b>{esc(s["name"])}</b><div class="ck-sub">{esc(s["location"]) or "—"}</div></span>'
                f'<span>{low_badge}</span></div>',
                unsafe_allow_html=True,
            )

    st.write("")
    with st.container(border=True):
        ui.section_title("Recent activity")
        acts = db.list_activity(8)
        if not acts:
            ui.empty_state("No activity recorded yet.")
        for e in acts:
            st.markdown(
                f'<div class="ck-avail-row"><span>{esc(e["text"])}</span><span class="ck-sub">{fmt_date(e["at"])}</span></div>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# Page: Inventory
# ---------------------------------------------------------------------------
def inventory_csv(assets: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Code", "Name", "Model", "Category", "Serial", "Department", "Room", "Status", "Condition", "Purchase date", "Price", "Notes"])
    for a in assets:
        w.writerow([a["code"], a["name"], a["model"], a["category"], a["serial"], a["dept_name"], a["room"],
                    a["state_label"], a["condition"], a["purchase_date"], a["price"], a["notes"]])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def page_inventory() -> None:
    assets = db.list_assets()
    depts = db.list_departments()
    dept_codes = [d["code"] for d in depts]
    cats = sorted({a["category"] for a in assets})
    status_opts = {"All statuses": "all", "Available": "available", "On loan": "lent", "Overdue": "overdue", "In repair": "repair", "Retired": "retired"}

    st.session_state.setdefault("inv_q", "")
    st.session_state.setdefault("inv_dept", "All")
    st.session_state.setdefault("inv_cat", "All")
    st.session_state.setdefault("inv_status", "All statuses")
    if st.session_state.inv_dept not in ["All"] + dept_codes:
        st.session_state.inv_dept = "All"
    if st.session_state.inv_cat not in ["All"] + cats:
        st.session_state.inv_cat = "All"
    if st.session_state.inv_status not in status_opts:
        st.session_state.inv_status = "All statuses"

    h1, h2 = st.columns([3.6, 1.8], vertical_alignment="bottom")
    with h1:
        ui.page_header("Inventory", f"{len(assets)} assets across {len(depts)} departments.")
    with h2:
        if st.button("Add asset", type="primary", width="stretch"):
            open_dialog("asset_form")

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([2.0, 1.05, 1.15, 1.25])
        q = f1.text_input("Search", key="inv_q", placeholder="Code, name, model, room")
        dept = f2.selectbox("Department", ["All"] + dept_codes, key="inv_dept")
        cat = f3.selectbox("Category", ["All"] + cats, key="inv_cat")
        status_label = f4.selectbox("Status", list(status_opts.keys()), key="inv_status")

        ql = q.strip().lower()
        status_key = status_opts[status_label]
        filtered = []
        for a in assets:
            if dept != "All" and a["dept_code"] != dept:
                continue
            if cat != "All" and a["category"] != cat:
                continue
            if status_key != "all" and a["state_key"] != status_key:
                continue
            if ql:
                hay = " ".join([a["code"], a["name"], a["model"], a["serial"], a["category"], a["room"], a["dept_name"], a["dept_code"]]).lower()
                if ql not in hay:
                    continue
            filtered.append(a)

        t1, t2 = st.columns([3.4, 1.5], vertical_alignment="center")
        t1.markdown(f'<div class="ck-sub">Showing <b>{len(filtered)}</b> of {len(assets)} assets</div>', unsafe_allow_html=True)
        t2.download_button(
            "Export CSV", data=inventory_csv(filtered), file_name=f"campuskit-inventory-{TODAY}.csv",
            mime="text/csv", width="stretch", disabled=not filtered,
        )

        df = pd.DataFrame([
            {"Code": a["code"], "Asset": a["name"], "Category": a["category"], "Department": a["dept_code"], "Room": a["room"], "Status": a["state_label"]}
            for a in filtered
        ], columns=["Code", "Asset", "Category", "Department", "Room", "Status"])
        if filtered:
            height = min(560, 40 + 35 * len(df))
            event = st.dataframe(
                df, hide_index=True, width="stretch", height=height, on_select="rerun", selection_mode="single-row",
                key="inv_table",
                column_config={
                    "Code": st.column_config.TextColumn(width="small"),
                    "Asset": st.column_config.TextColumn(width="medium"),
                    "Category": st.column_config.TextColumn(width="small"),
                    "Department": st.column_config.TextColumn(width="small"),
                    "Room": st.column_config.TextColumn(width="small"),
                    "Status": st.column_config.TextColumn(width="small"),
                },
            )
            sel_rows = list(getattr(getattr(event, "selection", None), "rows", []) or [])
        else:
            sel_rows = []
            ui.empty_state("No assets match these filters.")

        selected = filtered[sel_rows[0]] if sel_rows and sel_rows[0] < len(filtered) else None
        has_sel = selected is not None
        with st.container(horizontal=True, gap="small"):
            if st.button("Open asset", type="primary", disabled=not has_sel, key="inv_open"):
                goto("Asset", selected["id"])
            if st.button("QR code", disabled=not has_sel, key="inv_qr"):
                st.session_state.qr_select = selected["code"]
                goto("QR Center")
            if st.button("Edit", disabled=not has_sel, key="inv_edit"):
                open_dialog("asset_form", asset_id=selected["id"])
            if st.button("Delete", disabled=not has_sel, key="inv_delete"):
                open_dialog("delete_asset", asset_id=selected["id"])
        if not has_sel and filtered:
            st.markdown('<div class="ck-sub" style="margin-top:6px">Select a row in the table to open, edit or delete that asset.</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Page: Asset details
# ---------------------------------------------------------------------------
def page_asset() -> None:
    a = db.get_asset(st.session_state.asset_id) if st.session_state.asset_id else None
    if not a:
        set_flash("error", "That asset could not be found.")
        st.session_state.page = "Inventory"
        sync_query()
        st.rerun()
        return

    if st.button("Back to inventory", type="tertiary", key="asset_back"):
        goto("Inventory")

    st.markdown(
        f'<div class="ck-asset-head"><h1>{esc(a["name"])}</h1>{badge(a["state_key"], a["state_label"])}</div>'
        f'<div class="ck-asset-sub"><span class="ck-mono">{esc(a["code"])}</span> &nbsp;·&nbsp; {esc(a["model"] or "No model")} '
        f'&nbsp;·&nbsp; {esc(a["category"])}</div>',
        unsafe_allow_html=True,
    )

    loan = a["active_loan"]
    with st.container(horizontal=True, gap="small"):
        if a["state_key"] == "available":
            if st.button("Lend asset", type="primary", key="asset_lend"):
                open_dialog("lend", asset_id=a["id"])
        if loan:
            if st.button("Return asset", type="primary", key="asset_return"):
                open_dialog("return", loan_id=loan["id"])
        if a["status"] != "retired" and not loan and not a["open_repairs"]:
            if st.button("Report issue", key="asset_repair"):
                open_dialog("repair", asset_id=a["id"])
        if st.button("Edit", key="asset_edit"):
            open_dialog("asset_form", asset_id=a["id"])
        if st.button("Delete", key="asset_delete"):
            open_dialog("delete_asset", asset_id=a["id"])
    st.write("")

    if loan:
        late = loan["due_at"] < TODAY
        extra = ""
        if late:
            extra = " " + badge("overdue", f"Overdue by {days_between(loan['due_at'], TODAY)} day(s)")
        note = f'<div class="ck-sub" style="margin-top:2px">{esc(loan["notes"])}</div>' if loan["notes"] else ""
        st.markdown(
            f'<div class="ck-banner"><b>Currently with {esc(loan["borrower"])}</b>'
            f'{" (" + esc(loan["borrower_dept"]) + ")" if loan["borrower_dept"] else ""} - due {fmt_date(loan["due_at"])} {extra}{note}</div>',
            unsafe_allow_html=True,
        )
    for r in a["open_repairs"]:
        st.markdown(
            f'<div class="ck-banner ck-banner-warn"><b>In repair:</b> {esc(r["issue"])} &nbsp; {badge(r["status"], "Open" if r["status"] == "open" else "In progress")}</div>',
            unsafe_allow_html=True,
        )

    url = qr.asset_url(a["code"])
    left, right = st.columns([1.5, 1], gap="medium")
    with left, st.container(border=True):
        ui.section_title("Asset information")
        rows = [
            ("Inventory code", f'<span class="ck-mono">{esc(a["code"])}</span>'),
            ("Serial number", esc(a["serial"] or "—")),
            ("Category", esc(a["category"])),
            ("Condition", esc(a["condition"] or "—")),
            ("Department", esc(a["dept_name"])),
            ("Location", esc(a["room"] or "—")),
            ("Purchase date", fmt_date(a["purchase_date"])),
            ("Purchase price", inr(a["price"])),
            ("Record status", "Retired" if a["status"] == "retired" else "Active"),
            ("Notes", esc(a["notes"] or "—")),
        ]
        st.markdown(
            '<div class="ck-info">' + "".join(
                f'<div class="ck-info-row"><div class="ck-info-k">{esc(k)}</div><div class="ck-info-v">{v}</div></div>' for k, v in rows
            ) + "</div>",
            unsafe_allow_html=True,
        )

    with right, st.container(border=True):
        ui.section_title("Asset QR code")
        st.markdown(
            f'<div class="ck-qr-wrap"><img class="ck-qr-img" src="{qr.qr_data_uri(url, box_size=8, border=2)}" width="168" height="168" alt="QR code for {esc(a["code"])}"/>'
            f'<div class="ck-qr-code">{esc(a["code"])}</div>'
            f'<div class="ck-qr-name">{esc(a["name"])}</div>'
            f'<div class="ck-qr-url">{esc(url)}</div></div>',
            unsafe_allow_html=True,
        )
        st.write("")
        label_item = [{"code": a["code"], "name": a["name"], "url": url}]
        with st.container(horizontal=True, gap="small"):
            st.download_button("PNG", data=qr.qr_png(url, box_size=12, border=4), file_name=f"campuskit-qr-{a['code']}.png",
                               mime="image/png", key="asset_dl_png")
            st.download_button("Label", data=qr.label_sheet_html(label_item), file_name=f"campuskit-label-{a['code']}.html",
                               mime="text/html", key="asset_dl_label")
            if st.button("QR Center", key="asset_goto_qr"):
                st.session_state.qr_select = a["code"]
                goto("QR Center")

    st.write("")
    tab_loans, tab_repairs = st.tabs(["Loan history", "Repair history"])
    loans = [l for l in db.list_loans(active=None) if l["asset_id"] == a["id"]]
    with tab_loans:
        if loans:
            ldf = pd.DataFrame([
                {"Borrower": l["borrower"], "Department": l["borrower_dept"] or "—", "Lent": fmt_date(l["lent_at"]),
                 "Due": fmt_date(l["due_at"]), "Returned": fmt_date(l["returned_at"]) if l["returned_at"] else "Not yet",
                 "Status": "Returned" if l["returned_at"] else ("Overdue" if l["due_at"] < TODAY else "On loan")}
                for l in loans
            ])
            st.dataframe(ldf, hide_index=True, width="stretch")
        else:
            ui.empty_state("This asset has never been lent.")
    repairs = [r for r in db.list_repairs() if r["asset_id"] == a["id"]]
    with tab_repairs:
        if repairs:
            rdf = pd.DataFrame([
                {"Issue": r["issue"], "Reported": fmt_date(r["reported_at"]), "Technician": r["technician"] or "—",
                 "Status": {"open": "Open", "in_progress": "In progress", "resolved": "Resolved"}.get(r["status"], r["status"]),
                 "Resolution": r["resolution"] or "—"}
                for r in repairs
            ])
            st.dataframe(rdf, hide_index=True, width="stretch")
        else:
            ui.empty_state("No repair history for this asset.")


# ---------------------------------------------------------------------------
# Page: Lending
# ---------------------------------------------------------------------------
def page_lending() -> None:
    active = db.list_loans(active=True)
    history = db.list_loans(active=False)

    h1, h2 = st.columns([3.6, 1.8], vertical_alignment="bottom")
    with h1:
        ui.page_header("Lending", "Hand over assets, track due dates and record returns.")
    with h2:
        if st.button("New loan", type="primary", width="stretch"):
            open_dialog("lend")

    tab_active, tab_history = st.tabs([f"Active loans ({len(active)})", f"History ({len(history)})"])
    with tab_active, st.container(border=True):
        if not active:
            ui.empty_state("No active loans.")
        for ix, l in enumerate(active):
            if ix:
                st.markdown('<div class="ck-row-divider"></div>', unsafe_allow_html=True)
            late = l["due_at"] < TODAY
            c1, c2 = st.columns([3.7, 1.15], vertical_alignment="center")
            with c1:
                contact = " · ".join(x for x in [l["borrower_dept"], l["borrower_email"]] if x)
                st.markdown(
                    f'<div class="ck-row-title"><span class="ck-mono">{esc(l["asset_code"])}</span> &nbsp;{esc(l["asset_name"])}</div>'
                    f'<div class="ck-sub">{esc(l["borrower"])}{" · " + esc(contact) if contact else ""}</div>'
                    f'<div class="ck-sub">Lent {fmt_date(l["lent_at"])} &nbsp;→&nbsp; due {fmt_date(l["due_at"])} '
                    f'{badge("overdue", f"{days_between(l['due_at'], TODAY)} day(s) late") if late else badge("lent", "On loan")}'
                    f'{" &nbsp;" + esc(l["notes"]) if l["notes"] else ""}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                if st.button("Return", key=f"loan_return_{l['id']}", width="stretch"):
                    open_dialog("return", loan_id=l["id"])
    with tab_history:
        if history:
            hdf = pd.DataFrame([
                {"Asset": f"{l['asset_code']} - {l['asset_name']}", "Borrower": l["borrower"], "Department": l["borrower_dept"] or "—",
                 "Lent": fmt_date(l["lent_at"]), "Due": fmt_date(l["due_at"]), "Returned": fmt_date(l["returned_at"])}
                for l in history
            ])
            st.dataframe(hdf, hide_index=True, width="stretch")
        else:
            ui.empty_state("No returned loans yet.")


# ---------------------------------------------------------------------------
# Page: Repairs
# ---------------------------------------------------------------------------
def page_repairs() -> None:
    open_reps = db.list_repairs("open")
    done = db.list_repairs("resolved")

    h1, h2 = st.columns([3.6, 1.8], vertical_alignment="bottom")
    with h1:
        ui.page_header("Repairs", "Report faults and track them until the asset is back in service.")
    with h2:
        if st.button("Report issue", type="primary", width="stretch"):
            open_dialog("repair")

    tab_open, tab_done = st.tabs([f"Open ({len(open_reps)})", f"Resolved ({len(done)})"])
    with tab_open, st.container(border=True):
        if not open_reps:
            ui.empty_state("No open repairs.")
        for ix, r in enumerate(open_reps):
            if ix:
                st.markdown('<div class="ck-row-divider"></div>', unsafe_allow_html=True)
            c1, c2 = st.columns([3.5, 1.35], vertical_alignment="center")
            with c1:
                st.markdown(
                    f'<div class="ck-row-title"><span class="ck-mono">{esc(r["asset_code"])}</span> &nbsp;{esc(r["asset_name"])}</div>'
                    f'<div class="ck-sub">{esc(r["issue"])}</div>'
                    f'<div class="ck-sub">Reported by {esc(r["reported_by"] or "—")} on {fmt_date(r["reported_at"])} · '
                    f'Technician: {esc(r["technician"] or "unassigned")} &nbsp;{badge(r["status"], "Open" if r["status"] == "open" else "In progress")}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                with st.container(horizontal=True, gap="small"):
                    if r["status"] == "open":
                        if st.button("Start", key=f"rep_start_{r['id']}", help="Start work", width="stretch"):
                            db.start_repair(r["id"])
                            set_flash("success", f"Repair on {r['asset_code']} marked in progress.")
                            st.rerun()
                    if st.button("Resolve", key=f"rep_resolve_{r['id']}", help="Mark resolved", type="primary", width="stretch"):
                        open_dialog("resolve", repair_id=r["id"])
    with tab_done:
        if done:
            ddf = pd.DataFrame([
                {"Asset": f"{r['asset_code']} - {r['asset_name']}", "Issue": r["issue"], "Technician": r["technician"] or "—",
                 "Resolved": fmt_date(r["resolved_at"]), "Resolution": r["resolution"] or "—"}
                for r in done
            ])
            st.dataframe(ddf, hide_index=True, width="stretch")
        else:
            ui.empty_state("No resolved repairs yet.")


# ---------------------------------------------------------------------------
# Page: QR Center
# ---------------------------------------------------------------------------
def page_qr() -> None:
    ui.page_header("QR Center", "Print QR labels for assets and scan a code to open that asset.")

    assets = [a for a in db.list_assets() if a["status"] != "retired"]
    codes = [a["code"] for a in assets]
    if not codes:
        ui.empty_state("Add an asset first to generate a QR code.")
        return
    if st.session_state.get("qr_select") not in codes:
        st.session_state.qr_select = codes[0]

    # --- Generate ---------------------------------------------------------
    with st.container(border=True):
        ui.section_title("Asset QR code")
        sel_code = st.selectbox(
            "Choose an asset", codes, key="qr_select",
            format_func=lambda c: next((f"{a['code']} - {a['name']} ({a['room']})" for a in assets if a["code"] == c), c),
        )
        sel = next(a for a in assets if a["code"] == sel_code)
        url = qr.asset_url(sel["code"])
        c1, c2 = st.columns([1, 1.55], gap="medium", vertical_alignment="center")
        with c1:
            st.markdown(
                f'<div class="ck-qr-wrap"><img class="ck-qr-img" src="{qr.qr_data_uri(url, box_size=8, border=2)}" width="170" height="170" alt="QR code for {esc(sel["code"])}"/></div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f'<div class="ck-qr-code">{esc(sel["code"])}</div>'
                f'<div class="ck-qr-name">{esc(sel["name"])}</div>',
                unsafe_allow_html=True,
            )
            st.write("")
            item = [{"code": sel["code"], "name": sel["name"], "url": url}]
            with st.container(horizontal=True, gap="small"):
                st.download_button("PNG", data=qr.qr_png(url, box_size=12, border=4), file_name=f"campuskit-qr-{sel['code']}.png",
                                   mime="image/png", key="qr_dl_png")
                st.download_button("Print label", data=qr.label_sheet_html(item), file_name=f"campuskit-label-{sel['code']}.html",
                                   mime="text/html", key="qr_dl_label")
                if st.button("Open asset", key="qr_open_asset"):
                    goto("Asset", sel["id"])

    # --- Scan -------------------------------------------------------------
    with st.container(border=True):
        ui.section_title("Scan a QR code")
        res = st.session_state.get("scan_result")
        if res:
            st.markdown(f'<div class="ck-banner ck-banner-err">{esc(res["msg"])}</div>', unsafe_allow_html=True)

        cam = st.camera_input("Scan with camera", key="qr_cam")
        if cam is not None:
            data = cam.getvalue()
            digest = hashlib.md5(data).hexdigest()
            if st.session_state.get("_cam_seen") != digest:
                st.session_state._cam_seen = digest
                _handle_scan(data)

        up = st.file_uploader("Or upload a photo of a QR code", type=["png", "jpg", "jpeg", "webp", "bmp"], key="qr_upload")
        if up is not None:
            data = up.getvalue()
            digest = hashlib.md5(data).hexdigest()
            if st.session_state.get("_upload_seen") != digest:
                st.session_state._upload_seen = digest
                _handle_scan(data)

        with st.form("scan_manual_form", border=False):
            c1, c2 = st.columns([3.2, 1.1], vertical_alignment="bottom")
            text = c1.text_input("Or type an asset code or paste the scanned link", placeholder="e.g. CK-0005")
            go = c2.form_submit_button("Open asset", width="stretch")
        if go:
            code = qr.extract_asset_code(text)
            asset = db.find_asset(code) if code else None
            if asset:
                st.session_state.scan_result = None
                goto("Asset", asset["id"])
            st.session_state.scan_result = {"ok": False, "msg": f"No asset found for “{text.strip()}”."}
            st.rerun()
        st.markdown(
            '<div class="ck-sub" style="margin-top:8px">Scanning a printed label with a phone camera opens the asset link directly. '
            'Inside the app, the camera or an uploaded photo is decoded on this machine.</div>',
            unsafe_allow_html=True,
        )

    # --- Print sheet ------------------------------------------------------
    depts = db.list_departments()
    with st.container(border=True):
        ui.section_title("Print a sheet of labels")
        c1, c2, c3 = st.columns([1.5, 1.2, 1.5], vertical_alignment="bottom")
        dept = c1.selectbox("Department", ["All"] + [d["code"] for d in depts], key="sheet_dept")
        only_avail = c2.checkbox("Only available", value=True, key="sheet_avail")
        items = [
            a for a in assets
            if (dept == "All" or a["dept_code"] == dept) and (not only_avail or a["state_key"] == "available")
        ]
        sheet = qr.label_sheet_html([{"code": a["code"], "name": a["name"], "url": qr.asset_url(a["code"])} for a in items])
        c3.download_button(f"Download sheet ({len(items)})", data=sheet, file_name="campuskit-qr-labels.html", mime="text/html",
                           width="stretch", disabled=not items, key="qr_dl_sheet")
        st.markdown(
            f'<div class="ck-sub">{len(items)} label(s), one per asset. Each label shows the inventory code, the asset name and a QR code. '
            'Open the downloaded file and print it.</div>',
            unsafe_allow_html=True,
        )

    # --- Link settings ----------------------------------------------------
    with st.expander("QR link settings"):
        detected = qr.detected_base_url()
        saved = db.get_setting("qr_base_url", "")
        current = qr.base_url()
        st.markdown(
            f'<div class="ck-sub">QR codes currently point to <span class="ck-mono">{esc(current)}</span>. '
            'A phone must be on the same Wi-Fi network as this computer to open that address.</div>',
            unsafe_allow_html=True,
        )
        if "localhost" in current or "127.0.0.1" in current:
            st.markdown(
                '<div class="ck-banner ck-banner-warn" style="margin-top:8px">This address only works on this computer. '
                'Use the Wi-Fi address below (or a public tunnel URL) so phones can open the link.</div>',
                unsafe_allow_html=True,
            )
        with st.form("qr_base_form", border=False):
            val = st.text_input("Base URL used in QR codes", value=saved or detected, placeholder=detected)
            b1, b2 = st.columns(2)
            save = b1.form_submit_button("Save", type="primary", width="stretch")
            reset = b2.form_submit_button("Use detected address", width="stretch")
        if save:
            v = val.strip().rstrip("/")
            if v and not v.startswith(("http://", "https://")):
                v = "http://" + v
            db.set_setting("qr_base_url", v)
            set_flash("success", f"QR links now use {v}.")
            st.rerun()
        if reset:
            db.set_setting("qr_base_url", "")
            set_flash("success", f"QR links now use the detected address {detected}.")
            st.rerun()


# ---------------------------------------------------------------------------
# Page: Supplies
# ---------------------------------------------------------------------------
def page_supplies() -> None:
    supplies = db.list_supplies()
    low_count = sum(1 for s in supplies if s["quantity"] <= s["min_level"])

    h1, h2 = st.columns([3.6, 1.8], vertical_alignment="bottom")
    with h1:
        ui.page_header("Supplies", "Consumables that are not tracked as individual assets.")
    with h2:
        if st.button("Add supply", type="primary", width="stretch"):
            open_dialog("supply_form")

    if low_count:
        st.markdown(f'<div class="ck-banner ck-banner-warn"><b>{low_count} item(s)</b> at or below minimum stock level.</div>', unsafe_allow_html=True)

    with st.container(border=True):
        if not supplies:
            ui.empty_state("No supplies yet.")
        for ix, s in enumerate(supplies):
            if ix:
                st.markdown('<div class="ck-row-divider"></div>', unsafe_allow_html=True)
            c1, c2 = st.columns([3.2, 1.3], vertical_alignment="center")
            is_low = s["quantity"] <= s["min_level"]
            with c1:
                st.markdown(
                    f'<div class="ck-row-title">{esc(s["name"])}</div>'
                    f'<div class="ck-sub">{esc(s["category"])} · {esc(s["location"] or "No location")} · minimum {s["min_level"]} {esc(s["unit"])}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(
                    f'<div class="ck-row-title ck-mono">{s["quantity"]} {esc(s["unit"])}</div>'
                    f'{ui.stock_bar(s["quantity"], s["min_level"])}'
                    f'<div style="margin-top:5px">{badge("low", "Low stock") if is_low else badge("ok", "In stock")}</div>',
                    unsafe_allow_html=True,
                )
            with st.container(horizontal=True, gap="small"):
                if st.button("Restock", key=f"sup_restock_{s['id']}", help="Add stock"):
                    open_dialog("restock", supply_id=s["id"])
                if st.button("Use 1", key=f"sup_use_{s['id']}", help="Use one unit", disabled=s["quantity"] <= 0):
                    db.consume_supply(s["id"])
                    set_flash("success", f"Used 1 {s['unit']} of {s['name']}.")
                    st.rerun()
                if st.button("Edit", key=f"sup_edit_{s['id']}", help="Edit supply"):
                    open_dialog("supply_form", supply_id=s["id"])
                if st.button("Delete", key=f"sup_del_{s['id']}", help="Delete supply"):
                    open_dialog("delete_supply", supply_id=s["id"])


# ---------------------------------------------------------------------------
# Page: Departments
# ---------------------------------------------------------------------------
def page_departments() -> None:
    depts = db.list_departments()
    assets = db.list_assets()

    h1, h2 = st.columns([3.6, 1.8], vertical_alignment="bottom")
    with h1:
        ui.page_header("Departments", "Every asset belongs to a department and a room.")
    with h2:
        if st.button("Add department", type="primary", width="stretch"):
            open_dialog("dept_form")

    if not depts:
        ui.empty_state("No departments yet.")
        return

    for start in range(0, len(depts), 2):
        cols = st.columns(2, gap="medium")
        for col, d in zip(cols, depts[start:start + 2]):
            da = [a for a in assets if a["department_id"] == d["id"]]
            cnt = Counter(a["state_key"] for a in da)
            with col, st.container(border=True):
                st.markdown(
                    f'<div class="ck-dept"><span class="ck-dept-code">{esc(d["code"])}</span>'
                    f'<span class="ck-row-title">{esc(d["name"])}</span></div>'
                    f'<div class="ck-sub">Head: {esc(d["head"] or "—")}</div>'
                    '<div class="ck-dept-stats">'
                    f'<div><div class="ck-dept-num">{len(da)}</div><div class="ck-sub">Assets</div></div>'
                    f'<div><div class="ck-dept-num" style="color:#15803d">{cnt.get("available", 0)}</div><div class="ck-sub">Available</div></div>'
                    f'<div><div class="ck-dept-num" style="color:#1d4ed8">{cnt.get("lent", 0)}</div><div class="ck-sub">On loan</div></div>'
                    f'<div><div class="ck-dept-num" style="color:#b45309">{cnt.get("repair", 0) + cnt.get("overdue", 0)}</div><div class="ck-sub">Attention</div></div>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                with st.container(horizontal=True, gap="small"):
                    if st.button("Assets", key=f"dept_view_{d['id']}", help="Open this department's assets in Inventory"):
                        st.session_state.inv_dept = d["code"]
                        st.session_state.inv_cat = "All"
                        st.session_state.inv_status = "All statuses"
                        st.session_state.inv_q = ""
                        goto("Inventory")
                    if st.button("Edit", key=f"dept_edit_{d['id']}"):
                        open_dialog("dept_form", dept_id=d["id"])
                    if st.button("Delete", key=f"dept_del_{d['id']}"):
                        open_dialog("delete_dept", dept_id=d["id"])


# ---------------------------------------------------------------------------
# Page: Reports
# ---------------------------------------------------------------------------
def page_reports() -> None:
    assets = db.list_assets()
    counts = Counter(a["state_key"] for a in assets)
    supplies = db.list_supplies()
    total = len(assets) or 1

    ui.page_header("Reports", "Inventory health at a glance, plus backup and restore.")

    ui.kpi_cards([
        {"label": "Total assets", "value": len(assets), "tone": "teal", "icon": "box"},
        {"label": "Available", "value": counts.get("available", 0), "tone": "green", "icon": "check"},
        {"label": "On loan", "value": counts.get("lent", 0) + counts.get("overdue", 0), "sub": f"{counts.get('overdue', 0)} overdue", "tone": "blue", "icon": "loan"},
        {"label": "In repair", "value": counts.get("repair", 0), "tone": "amber", "icon": "wrench"},
        {"label": "Supply items", "value": len(supplies), "tone": "gray", "icon": "layers"},
    ])

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        ui.section_title("Assets by category")
        cats = Counter(a["category"] for a in assets)
        rows = []
        for c, n in sorted(cats.items(), key=lambda kv: (-kv[1], kv[0])):
            pct = round(n / total * 100)
            rows.append(
                f'<div class="ck-cat-row"><span>{esc(c)}</span>'
                f'<span class="ck-cat-bar"><span class="ck-bar"><span style="width:{pct}%"></span></span><b>{n}</b></span></div>'
            )
        st.markdown('<div class="ck-cats">' + "".join(rows) + "</div>", unsafe_allow_html=True)
    with right, st.container(border=True):
        ui.section_title("Status breakdown")
        st.markdown(
            '<div class="ck-status-list">'
            f'<div class="ck-avail-row"><span>{badge("available", "Available")}</span><b>{counts.get("available", 0)}</b></div>'
            f'<div class="ck-avail-row"><span>{badge("lent", "On loan")}</span><b>{counts.get("lent", 0)}</b></div>'
            f'<div class="ck-avail-row"><span>{badge("overdue", "Overdue")}</span><b>{counts.get("overdue", 0)}</b></div>'
            f'<div class="ck-avail-row"><span>{badge("repair", "In repair")}</span><b>{counts.get("repair", 0)}</b></div>'
            f'<div class="ck-avail-row"><span>{badge("retired", "Retired")}</span><b>{counts.get("retired", 0)}</b></div>'
            '</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    with st.container(border=True):
        ui.section_title("Department summary")
        depts = db.list_departments()
        rows = []
        for d in depts:
            da = [a for a in assets if a["department_id"] == d["id"]]
            c = Counter(a["state_key"] for a in da)
            rows.append({
                "Department": f"{d['code']} - {d['name']}", "Assets": len(da), "Available": c.get("available", 0),
                "On loan": c.get("lent", 0) + c.get("overdue", 0), "In repair": c.get("repair", 0),
                "Value": inr(sum((a["price"] or 0) for a in da if a["status"] != "retired")),
            })
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        else:
            ui.empty_state("No departments yet.")

    st.write("")
    with st.container(border=True):
        ui.section_title("Data and backup")
        st.markdown('<div class="ck-sub">All records live in the server-side SQLite database. Exports are generated from that database.</div>', unsafe_allow_html=True)
        st.write("")
        with st.container(horizontal=True, gap="small"):
            st.download_button("Inventory CSV", data=inventory_csv(assets), file_name=f"campuskit-inventory-{TODAY}.csv",
                               mime="text/csv", key="rep_csv")
            st.download_button("JSON backup", data=json.dumps(db.export_snapshot(), indent=2, ensure_ascii=False).encode("utf-8"),
                               file_name=f"campuskit-backup-{TODAY}.json", mime="application/json", key="rep_json")
            if st.button("Reset demo data", key="rep_reset"):
                open_dialog("reset_demo")
        st.write("")
        up = st.file_uploader("Restore from a JSON backup", type=["json"], key="import_file")
        if up is not None and st.button("Restore this backup", type="primary", key="rep_restore"):
            try:
                db.import_snapshot(json.loads(up.getvalue().decode("utf-8")))
                set_flash("success", "Backup restored.")
                st.session_state.page = "Dashboard"
                sync_query()
                st.rerun()
            except Exception as exc:  # noqa: BLE001
                ui.alert("error", f"Could not restore that file: {exc}")


# ---------------------------------------------------------------------------
# Shell
# ---------------------------------------------------------------------------
PAGE_FUNCS = {
    "Dashboard": page_dashboard,
    "Inventory": page_inventory,
    "Asset": page_asset,
    "Lending": page_lending,
    "Repairs": page_repairs,
    "QR Center": page_qr,
    "Supplies": page_supplies,
    "Departments": page_departments,
    "Reports": page_reports,
}

# Incoming QR link: /?asset=CK-0005
_qp_asset = st.query_params.get("asset")
if _qp_asset:
    if st.session_state._qp_asset != _qp_asset:
        _a = db.find_asset(_qp_asset)
        if _a:
            if st.session_state.page != "Asset" or st.session_state.asset_id != _a["id"]:
                set_flash("success", f"Opened {_a['code']} from scanned QR code.")
            st.session_state.page = "Asset"
            st.session_state.asset_id = _a["id"]
        else:
            set_flash("error", f"No asset matches code “{_qp_asset}”.")
            st.session_state.page = "Dashboard"
        st.session_state._qp_asset = _qp_asset
else:
    st.session_state._qp_asset = None
sync_query()

# Sidebar
with st.sidebar:
    st.markdown(
        '<div class="ck-brand"><div class="ck-brand-mark">'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3.5" y="3.5" width="7" height="7" rx="1.2"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.2"/>'
        '<rect x="3.5" y="13.5" width="7" height="7" rx="1.2"/><path d="M14 14h2.5v2.5H14zM19.5 19.5v1"/></svg>'
        '</div><div><div class="ck-brand-name">CampusKit</div><div class="ck-brand-sub">Campus inventory</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="ck-side-label">Workspace</div>', unsafe_allow_html=True)
    for _name in PAGES:
        _active = st.session_state.page == _name or (_name == "Inventory" and st.session_state.page == "Asset")
        if st.button(_name, key=f"nav_{_name}", type="primary" if _active else "secondary", width="stretch"):
            goto(_name)
    st.markdown(
        '<div class="ck-side-foot">Data is stored in a local SQLite database on this machine.</div>',
        unsafe_allow_html=True,
    )

# Flash message
_flash = st.session_state.get("flash")
if _flash:
    _kind, _msg = _flash
    st.session_state.flash = None
    ui.alert(_kind if _kind in ("success", "error", "warning", "info") else "info", _msg)

# Page
PAGE_FUNCS.get(st.session_state.page, page_dashboard)()

# Open dialog (if any)
_dialog = st.session_state.get("dialog")
if _dialog in DIALOGS:
    DIALOGS[_dialog](**(st.session_state.get("dialog_args") or {}))
