"""CampusKit data layer backed by Firebase Realtime Database.

This module mimics the interface of the original ``db.py`` (SQLite) so that the
UI code can be switched over with minimal changes.  All functions return the
same types as the SQLite version; the implementation uses ``firebase_admin`` and
the Realtime Database JSON backend.

Setup
-----
1. Create a Firebase project and enable the Realtime Database.
2. Place a service‑account JSON key file somewhere accessible and set the
   environment variable ``FIREBASE_SERVICE_ACCOUNT_PATH`` to its absolute path
   (or put the JSON content in ``FIREBASE_SERVICE_ACCOUNT_JSON``).
3. Set ``FIREBASE_DB_URL`` to your Realtime Database URL, e.g.
   https://<project>.firebaseio.com
4. Run the app: ``streamlit run app.py``

Typical environment variables

.. code-block:: bash

   export FIREBASE_SERVICE_ACCOUNT_PATH="/path/to/serviceAccount.json"
   export FIREBASE_DB_URL="https://<project>.firebaseio.com"
"""
from __future__ import annotations

import base64
import os
import uuid as uuid_mod
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import firebase_admin
from firebase_admin import credentials, db as realtime_db

# ---------------------------------------------------------------------------
# Lazy initialisation
# ---------------------------------------------------------------------------

_firebase_initialised = False


def _init_firebase() -> None:
    global _firebase_initialised
    if _firebase_initialised:
        return

    # ---- try service-account JSON file path ----
    sac_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH", "").strip()
    # ---- or base64‑encoded JSON via env var ----
    sac_b64 = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()

    if sac_path:
        cred = credentials.Certificate(sac_path)
    elif sac_b64:
        try:
            sac_bytes = base64.b64decode(sac_b64)
            tmp_path = os.path.join(os.getcwd(), "service_account.json")
            with open(tmp_path, "wb") as f:
                f.write(sac_bytes)
            cred = credentials.Certificate(tmp_path)
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(f"Failed to decode FIREBASE_SERVICE_ACCOUNT_JSON: {exc}")
    else:  # pragma: no cover
        raise RuntimeError(
            "No Firebase service‑account credentials found. "
            "Set FIREBASE_SERVICE_ACCOUNT_PATH or FIREBASE_SERVICE_ACCOUNT_JSON."
        )

    db_url = os.environ.get("FIREBASE_DB_URL", "").strip()
    firebase_admin.initialize_app(cred, {"databaseURL": db_url})
    _firebase_initialised = True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid_mod.uuid4().hex[:7]}"


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def today_str() -> str:
    return date.today().isoformat()


def add_days(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _to_dict(val: Any) -> dict:
    if val is None:
        return {}
    if isinstance(val, dict):
        return {k: _to_dict(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_to_dict(item) for item in val]
    return val


def _ref(path: str):
    _init_firebase()
    return realtime_db.reference(path)


# ---------------------------------------------------------------------------
# init_db / seed_demo
# ---------------------------------------------------------------------------

DEPARTMENTS_SEED = [
    ("dep-cse", "CSE", "Computer Science & Engineering", "Dr. K. Srinivas"),
    ("dep-ece", "ECE", "Electronics & Communication", "Dr. M. Padmaja"),
    ("dep-mec", "MEC", "Mechanical Engineering", "Dr. R. Varma"),
    ("dep-civ", "CIV", "Civil Engineering", "Dr. S. Rao"),
    ("dep-lab", "LAB", "Central Science Labs", "Dr. A. Lakshmi"),
    ("dep-lib", "LIB", "Central Library", "Mr. P. Naidu"),
    ("dep-adm", "ADM", "Administration", "Mrs. G. Roja"),
]

USERS_SEED = [
    ("user-std-001", "student01", "student", "dep-cse"),
    ("user-std-002", "student02", "student", "dep-cse"),
    ("user-stf-001", "prof.prasad", "staff", "dep-cse"),
    ("user-adm-001", "admin", "admin", "dep-adm"),
]

ASSETS_SEED = [
    ("ast-001", "CK-0001", "Dell Latitude Laptop", "Latitude 5440", "Computers", "DL5440-88213", "dep-cse", "CSE Lab-1", "Good", "2024-06-12", 72000, "Used for programming labs."),
    ("ast-002", "CK-0002", "Dell Latitude Laptop", "Latitude 5440", "Computers", "DL5440-88214", "dep-cse", "CSE Lab-1", "Good", "2024-06-12", 72000, ""),
    ("ast-003", "CK-0003", "Dell OptiPlex Desktop", "OptiPlex 7010", "Computers", "DO7010-11290", "dep-cse", "CSE Lab-2", "Good", "2023-08-01", 54000, ""),
    ("ast-004", "CK-0004", "HP LaserJet Printer", "LaserJet Pro M404", "Printers", "HP404-55120", "dep-adm", "Admin Office", "Excellent", "2024-01-20", 28500, ""),
    ("ast-005", "CK-0005", "Epson Projector", "EB-X49", "Projectors", "EPX49-33019", "dep-cse", "Seminar Hall A", "Good", "2023-11-05", 46000, ""),
    ("ast-006", "CK-0006", "Epson Projector", "EB-X49", "Projectors", "EPX49-33020", "dep-ece", "ECE Seminar Hall", "Good", "2023-11-05", 46000, ""),
    ("ast-007", "CK-0007", "Digital Storage Oscilloscope", "Tektronix TBS1052B", "Lab Equipment", "TK1052-7741", "dep-ece", "ECE Lab-1", "Excellent", "2024-03-18", 68000, ""),
    ("ast-008", "CK-0008", "Function Generator", "Rigol DG1022Z", "Lab Equipment", "RG1022-4410", "dep-ece", "ECE Lab-1", "Good", "2024-03-18", 42000, ""),
    ("ast-009", "CK-0009", "Microscope (Binocular)", "Olympus CX23", "Lab Equipment", "OLCX23-9087", "dep-lab", "Biology Lab", "Excellent", "2023-07-22", 95000, ""),
    ("ast-010", "CK-0010", "Centrifuge Machine", "Remi R-8C", "Lab Equipment", "RM8C-2201", "dep-lab", "Chemistry Lab", "Good", "2023-07-22", 38000, ""),
    ("ast-011", "CK-0011", "Digital Multimeter", "Fluke 117", "Lab Equipment", "FL117-6632", "dep-ece", "ECE Lab-2", "Good", "2024-02-10", 18500, ""),
    ("ast-012", "CK-0012", "3D Printer", "Creality Ender-3 V3", "Lab Equipment", "CRV3-5508", "dep-mec", "Mechanical CAD Lab", "Good", "2024-09-02", 32000, ""),
    ("ast-013", "CK-0013", "Lathe Machine", "Kirloskar 4.5 ft", "Machinery", "KL45-0019", "dep-mec", "Workshop", "Fair", "2021-05-14", 185000, "Heavy equipment."),
    ("ast-014", "CK-0014", "Welding Machine", "ESAB Arc 400", "Machinery", "ES400-7745", "dep-mec", "Workshop", "Good", "2022-01-11", 52000, ""),
    ("ast-015", "CK-0015", "Total Station", "Leica FlexLine TS02", "Survey Equipment", "LTS02-3320", "dep-civ", "Survey Lab", "Excellent", "2024-04-06", 245000, ""),
    ("ast-016", "CK-0016", "Concrete Mixer", "Ajax Fiori 10/7", "Machinery", "AF107-8821", "dep-civ", "Civil Workshop", "Fair", "2021-09-30", 210000, ""),
    ("ast-017", "CK-0017", "Study Table", "Steel Frame 4ft", "Furniture", "ST-1101", "dep-lib", "Reading Hall", "Good", "2022-06-15", 6500, ""),
    ("ast-018", "CK-0018", "Study Table", "Steel Frame 4ft", "Furniture", "ST-1102", "dep-lib", "Reading Hall", "Good", "2022-06-15", 6500, ""),
    ("ast-019", "CK-0019", "Office Chair", "Mesh Back Ergonomic", "Furniture", "OC-2201", "dep-adm", "Admin Office", "Good", "2023-02-20", 8200, ""),
    ("ast-020", "CK-0020", "Steel Almirah", "Godrej 6 Shelf", "Furniture", "GA-3301", "dep-adm", "Records Room", "Good", "2021-12-01", 14500, ""),
    ("ast-021", "CK-0021", "Wi-Fi Router", "TP-Link Archer AX55", "Networking", "TPAX55-9901", "dep-cse", "Server Room", "Good", "2024-07-19", 9800, ""),
    ("ast-022", "CK-0022", "Network Switch 24-Port", "Cisco CBS250", "Networking", "CS250-4412", "dep-cse", "Server Room", "Excellent", "2024-07-19", 32000, ""),
    ("ast-023", "CK-0023", "DSLR Camera", "Canon EOS 1500D", "Media Equipment", "CN1500D-2205", "dep-adm", "Media Room", "Good", "2023-10-10", 41000, "Used for college events."),
    ("ast-024", "CK-0024", "Portable Speaker", "JBL PartyBox 110", "Media Equipment", "JBL110-7710", "dep-adm", "Media Room", "Good", "2024-01-25", 26000, ""),
    ("ast-025", "CK-0025", "Water Cooler", "Voltas 150L", "Appliances", "VT150-6650", "dep-adm", "Main Block Corridor", "Fair", "2020-04-12", 28000, ""),
    ("ast-026", "CK-0026", "Old CRT Monitor", "Samsung SyncMaster", "Computers", "SM-0091", "dep-cse", "Store Room", "Poor", "2012-03-01", 5000, "Retired — beyond repair."),
]

LOANS_SEED = [
    ("loan-001", "ast-005", "Prof. R. Prasad", "CSE", "prasad@college.edu", add_days(-4), add_days(3), None, "Workshop on AI"),
    ("loan-002", "ast-007", "S. Harika", "ECE", "harika@college.edu", add_days(-9), add_days(-2), None, "Final year project"),
    ("loan-003", "ast-001", "M. Kiran", "CSE", "kiran@college.edu", add_days(-1), add_days(6), None, "Hackathon team"),
    ("loan-004", "ast-023", "Cultural Committee", "ADM", "events@college.edu", add_days(-15), add_days(-8), add_days(-9), "Annual day photos"),
]

REPAIRS_SEED = [
    ("rep-001", "ast-013", "Spindle making unusual noise and vibration.", "Workshop Assistant", add_days(-3), "in_progress", "Ravi Kumar", "", None),
    ("rep-002", "ast-010", "Centrifuge does not reach set speed.", "Dr. A. Lakshmi", add_days(-6), "open", "", "", None),
    ("rep-003", "ast-004", "Paper jam error even with empty tray.", "Admin Office", add_days(-12), "resolved", "Ravi Kumar", "Replaced pick-up roller and cleaned sensor.", add_days(-10)),
]

SUPPLIES_SEED = [
    ("sup-001", "A4 Paper Ream (500 sheets)", "Stationery", "ream", 18, 10, "Admin Store"),
    ("sup-002", "Printer Toner HP 88A", "Printer Consumables", "cartridge", 3, 5, "Admin Store"),
    ("sup-003", "Whiteboard Marker (Blue)", "Stationery", "box of 10", 22, 8, "CSE Lab-1"),
    ("sup-004", "Nitrile Gloves (M)", "Lab Consumables", "box of 100", 6, 6, "Chemistry Lab"),
    ("sup-005", "USB-C Charger 65W", "IT Accessories", "piece", 9, 4, "CSE Lab-1"),
    ("sup-006", "HDMI Cable 2m", "IT Accessories", "piece", 2, 5, "AV Store"),
    ("sup-007", "Chart Paper (White)", "Stationery", "sheet", 120, 40, "Library Store"),
    ("sup-008", "Filter Paper Grade 1", "Lab Consumables", "pack of 100", 14, 5, "Chemistry Lab"),
]

ACTIVITY_SEED = [
    ("Demo data loaded for CampusKit.", -30, "minutes"),
    ("Laptop CK-0001 lent to M. Kiran (CSE).", -5, "hours"),
    ("Repair started on Lathe Machine CK-0013.", -26, "hours"),
    ("Projector CK-0005 lent to Prof. R. Prasad (CSE).", -50, "hours"),
]


def init_db(force_seed: bool = False) -> None:
    """Create default data on first run (mirrors SQLite init_db)."""
    _init_firebase()
    root = realtime_db.reference()
    departments = _ref("departments").get() or {}
    if force_seed or not departments:
        seed_demo()


def seed_demo() -> None:
    """Reset all collections to the original demo dataset."""
    _init_firebase()
    root = realtime_db.reference()
    now = now_iso()

    # Clear existing collections
    for collection in ("departments", "users", "assets", "loans", "repairs", "supplies", "activity", "settings"):
        _ref(collection).delete()

    created = now_iso()

    for dept_id, code, name, head in DEPARTMENTS_SEED:
        _ref(f"departments/{dept_id}").set({"id": dept_id, "code": code, "name": name, "head": head})

    for user_id, username, role, department_id in USERS_SEED:
        _ref(f"users/{user_id}").set({
            "id": user_id, "username": username, "password": "hashed_pw",
            "role": role, "department_id": department_id, "is_active": 1,
        })

    for a in ASSETS_SEED:
        (aid, code, name, model, category, serial, dept_id, room, condition, purchase_date, price, notes) = a
        status = "retired" if aid == "ast-026" else "active"
        _ref(f"assets/{aid}").set({
            "id": aid, "code": code, "name": name, "model": model, "category": category,
            "serial": serial, "department_id": dept_id, "room": room, "status": status,
            "condition": condition, "purchase_date": purchase_date, "price": price,
            "notes": notes, "created_at": created,
        })

    for loan in LOANS_SEED:
        (lid, asset_id, borrower, borrower_dept, borrower_email, lent_at, due_at, returned_at, notes) = loan
        _ref(f"loans/{lid}").set({
            "id": lid, "asset_id": asset_id, "borrower": borrower, "borrower_dept": borrower_dept,
            "borrower_email": borrower_email, "lent_at": lent_at, "due_at": due_at,
            "returned_at": returned_at, "notes": notes,
        })

    for repair in REPAIRS_SEED:
        (rid, asset_id, issue, reported_by, reported_at, status, technician, resolution, resolved_at) = repair
        _ref(f"repairs/{rid}").set({
            "id": rid, "asset_id": asset_id, "issue": issue, "reported_by": reported_by,
            "reported_at": reported_at, "status": status, "technician": technician,
            "resolution": resolution, "resolved_at": resolved_at,
        })

    for sup in SUPPLIES_SEED:
        (sid, name, category, unit, quantity, min_level, location) = sup
        _ref(f"supplies/{sid}").set({
            "id": sid, "name": name, "category": category, "unit": unit, "quantity": quantity,
            "min_level": min_level, "location": location,
        })

    now_dt = datetime.now()
    activity_rows = [
        (now_dt - timedelta(minutes=30), "Demo data loaded for CampusKit."),
        (now_dt - timedelta(hours=5), "Laptop CK-0001 lent to M. Kiran (CSE)."),
        (now_dt - timedelta(hours=26), "Repair started on Lathe Machine CK-0013."),
        (now_dt - timedelta(hours=50), "Projector CK-0005 lent to Prof. R. Prasad (CSE)."),
    ]
    for i, (at, text) in enumerate(activity_rows):
        _ref(f"activity/act-{i:03d}").set({"id": f"act-{i:03d}", "at": at.isoformat(timespec="seconds"), "text": text})


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def login(username: str, password: str) -> dict | None:
    """Verify credentials and return user info if valid."""
    _init_firebase()
    users = _ref("users").get() or {}
    for row in users.values():
        if row.get("username") == username and row.get("is_active") == 1:
            if row.get("password") == password:
                return {
                    "id": row.get("id"),
                    "username": row.get("username"),
                    "role": row.get("role"),
                    "department_id": row.get("department_id"),
                }
    return None


# ---------------------------------------------------------------------------
# Activity
# ---------------------------------------------------------------------------

def log(text: str) -> None:
    _init_firebase()
    aid = f"act-{uuid_mod.uuid4().hex[:6]}"
    _ref(f"activity/{aid}").set({"id": aid, "at": now_iso(), "text": text})


def list_activity(limit: int = 10) -> list[dict]:
    _init_firebase()
    val = _ref("activity").get() or {}
    items = [_to_dict(v) for v in val.values()]
    items.sort(key=lambda x: x.get("at", ""), reverse=True)
    return items[:limit]


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def get_setting(key: str, default: str = "") -> str:
    _init_firebase()
    snap = _ref("settings/global").get()
    if isinstance(snap, dict):
        return snap.get(key, default)
    return default


def set_setting(key: str, value: str) -> None:
    _init_firebase()
    _ref("settings/global").update({key: value})


# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------

def list_departments() -> list[dict]:
    _init_firebase()
    val = _ref("departments").get() or {}
    return [_to_dict(v) for v in val.values()]


def get_department(dept_id: str) -> dict | None:
    _init_firebase()
    val = _ref(f"departments/{dept_id}").get()
    return _to_dict(val) if val else None


def add_department(code: str, name: str, head: str = "") -> str:
    dept_id = new_id("dep")
    _ref(f"departments/{dept_id}").set({"id": dept_id, "code": code, "name": name, "head": head})
    log(f"Department {code.upper()} added.")
    return dept_id


def update_department(dept_id: str, code: str, name: str, head: str = "") -> None:
    _ref(f"departments/{dept_id}").update({"code": code, "name": name, "head": head})
    log(f"Department {code.upper()} updated.")


def delete_department(dept_id: str) -> None:
    d = get_department(dept_id)
    _ref(f"departments/{dept_id}").delete()
    if d:
        log(f"Department {d['code']} deleted.")


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

def _dept_lookup() -> dict[str, dict]:
    val = _ref("departments").get() or {}
    return {k: _to_dict(v) for k, v in val.items()}


def _asset_state(asset: dict, today: str, active_loans: dict, open_repairs: dict) -> dict:
    a = dict(asset)
    loan = active_loans.get(a["id"])
    reps = open_repairs.get(a["id"], [])
    if a.get("status") == "retired":
        key, label = "retired", "Retired"
    elif loan:
        if loan.get("due_at", "") < today:
            key, label = "overdue", "Overdue"
        else:
            key, label = "lent", "On loan"
    elif reps:
        key, label = "repair", "In repair"
    else:
        key, label = "available", "Available"
    a["state_key"] = key
    a["state_label"] = label
    a["active_loan"] = loan
    a["open_repairs"] = reps
    return a


def list_assets() -> list[dict]:
    _init_firebase()
    depts = _dept_lookup()
    active_loans: dict[str, dict] = {}
    for v in (_ref("loans").get() or {}).values():
        d = _to_dict(v)
        if d.get("returned_at") is None:
            active_loans[d["asset_id"]] = d
    open_repairs: dict[str, list[dict]] = {}
    for v in (_ref("repairs").get() or {}).values():
        d = _to_dict(v)
        if d.get("status") != "resolved":
            open_repairs.setdefault(d["asset_id"], []).append(d)

    today = today_str()
    assets = _ref("assets").get() or {}
    out = []
    for v in assets.values():
        a = _to_dict(v)
        dept = depts.get(a.get("department_id", ""), {})
        a["dept_code"] = dept.get("code", "")
        a["dept_name"] = dept.get("name", "")
        out.append(_asset_state(a, today, active_loans, open_repairs))
    out.sort(key=lambda x: x.get("code", ""))
    return out


def get_asset(asset_id: str) -> dict | None:
    _init_firebase()
    depts = _dept_lookup()
    active_loans: dict[str, dict] = {}
    for v in (_ref("loans").get() or {}).values():
        d = _to_dict(v)
        if d.get("returned_at") is None:
            active_loans[d["asset_id"]] = d
    open_repairs: dict[str, list[dict]] = {}
    for v in (_ref("repairs").get() or {}).values():
        d = _to_dict(v)
        if d.get("status") != "resolved":
            open_repairs.setdefault(d["asset_id"], []).append(d)

    a = _ref(f"assets/{asset_id}").get()
    if not a:
        return None
    a = _to_dict(a)
    dept = depts.get(a.get("department_id", ""), {})
    a["dept_code"] = dept.get("code", "")
    a["dept_name"] = dept.get("name", "")
    return _asset_state(a, today_str(), active_loans, open_repairs)


def find_asset(code_or_id: str) -> dict | None:
    _init_firebase()
    lower = code_or_id.strip().lower()
    assets = _ref("assets").get() or {}
    for v in assets.values():
        d = _to_dict(v)
        if d.get("code", "").lower() == lower or d.get("id") == code_or_id.strip():
            return get_asset(d["id"])
    return None


def add_asset(data: dict) -> str:
    asset_id = new_id("ast")
    data = dict(data)
    data["id"] = asset_id
    data.setdefault("status", "active")
    data.setdefault("condition", "Good")
    data.setdefault("created_at", now_iso())
    _ref(f"assets/{asset_id}").set(data)
    log(f'Asset {data.get("code")} ({data.get("name")}) added.')
    return asset_id


def update_asset(asset_id: str, data: dict) -> None:
    data = {k: v for k, v in data.items() if k != "id"}
    _ref(f"assets/{asset_id}").update(data)
    log(f'Asset {data.get("code")} ({data.get("name")}) updated.')


def delete_asset(asset_id: str) -> None:
    a = get_asset(asset_id)
    _ref(f"assets/{asset_id}").delete()
    # Clean up related loans/repairs
    for lid, loan in ((_ref("loans").get() or {}).items()):
        ld = _to_dict(loan)
        if ld.get("asset_id") == asset_id:
            _ref(f"loans/{lid}").delete()
    for rid, rep in ((_ref("repairs").get() or {}).items()):
        rd = _to_dict(rep)
        if rd.get("asset_id") == asset_id:
            _ref(f"repairs/{rid}").delete()
    if a:
        log(f"Asset {a['code']} deleted.")


def asset_has_active_loan(asset_id: str) -> bool:
    _init_firebase()
    val = _ref("loans").get()
    if not isinstance(val, dict):
        return False
    for v in val.values():
        d = _to_dict(v)
        if d.get("asset_id") == asset_id and d.get("returned_at") is None:
            return True
    return False


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

def _assets_lookup() -> dict[str, dict]:
    val = _ref("assets").get() or {}
    return {k: _to_dict(v) for k, v in val.items()}


def list_loans(active: bool | None = True) -> list[dict]:
    _init_firebase()
    assets = _assets_lookup()
    val = _ref("loans").get()
    if not isinstance(val, dict):
        return []
    items = [_to_dict(v) for v in val.values()]
    for it in items:
        a = assets.get(it.get("asset_id", ""), {})
        it["asset_code"] = a.get("code", "—")
        it["asset_name"] = a.get("name", "Deleted asset")

    if active is True:
        items = [it for it in items if it.get("returned_at") is None]
        items.sort(key=lambda x: x.get("due_at", ""))
    elif active is False:
        items = [it for it in items if it.get("returned_at") is not None]
        items.sort(key=lambda x: x.get("returned_at", ""), reverse=True)
    else:
        items.sort(key=lambda x: x.get("lent_at", ""), reverse=True)
    return items


def get_loan(loan_id: str) -> dict | None:
    _init_firebase()
    assets = _assets_lookup()
    val = _ref(f"loans/{loan_id}").get()
    if not val:
        return None
    d = _to_dict(val)
    a = assets.get(d.get("asset_id", ""), {})
    d["asset_code"] = a.get("code", "—")
    d["asset_name"] = a.get("name", "Deleted asset")
    return d


def lend_asset(
    asset_id: str,
    borrower: str,
    borrower_dept: str,
    borrower_email: str,
    due_at: str,
    notes: str = "",
) -> str:
    loan_id = new_id("loan")
    asset = get_asset(asset_id)
    _ref(f"loans/{loan_id}").set({
        "id": loan_id, "asset_id": asset_id, "borrower": borrower, "borrower_dept": borrower_dept,
        "borrower_email": borrower_email, "lent_at": today_str(), "due_at": due_at,
        "returned_at": None, "notes": notes,
    })
    if asset:
        log(f"{asset['code']} lent to {borrower}" + (f" ({borrower_dept})" if borrower_dept else "") + ".")
    _ref(f"assets/{asset_id}").update({"status": "lent"})
    return loan_id


def return_loan(loan_id: str, note: str = "") -> None:
    _init_firebase()
    loan = get_loan(loan_id)
    update_data: dict = {"returned_at": today_str()}
    if note:
        update_data["notes"] = note
    _ref(f"loans/{loan_id}").update(update_data)
    if loan:
        log(f"{loan.get('asset_code')} returned by {loan.get('borrower')}." + (f" {note}" if note else ""))
    # Recompute asset status (available unless it has open repairs)
    asset_id = loan.get("asset_id") if loan else None
    if asset_id:
        asset = get_asset(asset_id)
        if asset and asset.get("status") == "lent":
            _ref(f"assets/{asset_id}").update({"status": "active"})


# ---------------------------------------------------------------------------
# Repairs
# ---------------------------------------------------------------------------

def list_repairs(status: str | None = None) -> list[dict]:
    _init_firebase()
    assets = _assets_lookup()
    val = _ref("repairs").get()
    if not isinstance(val, dict):
        return []
    items = [_to_dict(v) for v in val.values()]
    for it in items:
        a = assets.get(it.get("asset_id", ""), {})
        it["asset_code"] = a.get("code", "—")
        it["asset_name"] = a.get("name", "Deleted asset")

    if status == "open":
        items = [it for it in items if it.get("status") != "resolved"]
        items.sort(key=lambda x: x.get("reported_at", ""))
    elif status == "resolved":
        items = [it for it in items if it.get("status") == "resolved"]
        items.sort(key=lambda x: x.get("resolved_at", ""), reverse=True)
    else:
        items.sort(key=lambda x: x.get("reported_at", ""), reverse=True)
    return items


def get_repair(repair_id: str) -> dict | None:
    _init_firebase()
    assets = _assets_lookup()
    val = _ref(f"repairs/{repair_id}").get()
    if not val:
        return None
    d = _to_dict(val)
    a = assets.get(d.get("asset_id", ""), {})
    d["asset_code"] = a.get("code", "—")
    d["asset_name"] = a.get("name", "Deleted asset")
    return d


def report_repair(
    asset_id: str,
    issue: str,
    reported_by: str = "",
    technician: str = "",
) -> str:
    repair_id = new_id("rep")
    asset = get_asset(asset_id)
    _ref(f"repairs/{repair_id}").set({
        "id": repair_id, "asset_id": asset_id, "issue": issue, "reported_by": reported_by,
        "reported_at": today_str(), "status": "open", "technician": technician or "",
        "resolution": "", "resolved_at": None,
    })
    if asset:
        log(f"Repair reported on {asset['code']} ({asset['name']}).")
    return repair_id


def start_repair(repair_id: str) -> None:
    _init_firebase()
    r = get_repair(repair_id)
    _ref(f"repairs/{repair_id}").update({"status": "in_progress"})
    if r:
        log(f"Repair started on {r.get('asset_code')}.")


def resolve_repair(
    repair_id: str,
    technician: str,
    resolution: str,
) -> None:
    _init_firebase()
    r = get_repair(repair_id)
    _ref(f"repairs/{repair_id}").update({
        "status": "resolved",
        "technician": technician,
        "resolution": resolution,
        "resolved_at": today_str(),
    })
    if r:
        log(f"Repair resolved on {r.get('asset_code')}.")


# ---------------------------------------------------------------------------
# Supplies
# ---------------------------------------------------------------------------

def list_supplies() -> list[dict]:
    _init_firebase()
    val = _ref("supplies").get() or {}
    return [_to_dict(v) for v in val.values()]


def get_supply(supply_id: str) -> dict | None:
    _init_firebase()
    val = _ref(f"supplies/{supply_id}").get()
    return _to_dict(val) if val else None


def add_supply(data: dict) -> str:
    supply_id = new_id("sup")
    data = dict(data)
    data["id"] = supply_id
    data.setdefault("category", "General")
    data.setdefault("unit", "piece")
    data.setdefault("quantity", 0)
    data.setdefault("min_level", 0)
    data.setdefault("location", "")
    _ref(f"supplies/{supply_id}").set(data)
    log(f'Supply "{data.get("name")}" added.')
    return supply_id


def update_supply(supply_id: str, data: dict) -> None:
    data = {k: v for k, v in data.items() if k != "id"}
    _ref(f"supplies/{supply_id}").update(data)
    log(f'Supply "{data.get("name")}" updated.')


def delete_supply(supply_id: str) -> None:
    s = get_supply(supply_id)
    _ref(f"supplies/{supply_id}").delete()
    if s:
        log(f'Supply "{s["name"]}" deleted.')


def restock_supply(supply_id: str, qty: int) -> None:
    _init_firebase()
    s = get_supply(supply_id)
    _ref(f"supplies/{supply_id}").update({"quantity": int(s.get("quantity", 0)) + int(qty)})
    if s:
        log(f'Restocked "{s["name"]}" (+{qty} {s.get("unit")}).')


def consume_supply(supply_id: str) -> None:
    _init_firebase()
    s = get_supply(supply_id)
    if not s:
        return
    new_qty = max(0, int(s.get("quantity", 0)) - 1)
    _ref(f"supplies/{supply_id}").update({"quantity": new_qty})
    if new_qty <= int(s.get("min_level", 0)):
        log(f'Supply "{s["name"]}" is at or below minimum level ({new_qty} {s.get("unit")}).')


# ---------------------------------------------------------------------------
# Backup / restore (JSON snapshot)
# ---------------------------------------------------------------------------

def export_snapshot() -> dict:
    _init_firebase()
    snap: dict = {}
    for collection in ("departments", "assets", "loans", "repairs", "supplies", "activity"):
        ref = _ref(collection)
        val = ref.get()
        if isinstance(val, dict):
            snap[collection] = [_to_dict(v) for v in val.values()]
        else:
            snap[collection] = []
    snap["exported_at"] = now_iso()
    snap["app"] = "CampusKit"
    snap["settings"] = _ref("settings/global").get() or {}
    return snap


def import_snapshot(data: dict) -> None:
    if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
        raise ValueError("Not a CampusKit backup file")

    _init_firebase()
    # Clear and re‑populate each collection
    for collection in ("departments", "users", "assets", "loans", "repairs", "supplies", "activity"):
        ref = _ref(collection)
        children = ref.get()
        if isinstance(children, dict):
            for key in children:
                ref.child(key).delete()

    for collection in ("departments", "users", "assets", "loans", "repairs", "supplies", "activity"):
        for item in data.get(collection, []):
            doc_id = item.get("id")
            if doc_id:
                _ref(f"{collection}/{doc_id}").set(item)
            else:
                _ref(collection).push().set(item)

    settings_data = data.get("settings", {})
    if isinstance(settings_data, dict):
        _ref("settings/global").set(settings_data)
    log("Data restored from backup file.")
