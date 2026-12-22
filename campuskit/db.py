"""CampusKit data layer: SQLite storage, seed data and queries.

Everything the UI shows lives here on the server side (campuskit.db).
"""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("CAMPUSKIT_DB", str(APP_DIR / "campuskit.db")))


# ---------------------------------------------------------------------------
# Connection / schema
# ---------------------------------------------------------------------------
@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS departments (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name TEXT NOT NULL,
    head TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student',
    department_id TEXT REFERENCES departments(id),
    is_active INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name TEXT NOT NULL,
    model TEXT DEFAULT '',
    category TEXT NOT NULL,
    serial TEXT DEFAULT '',
    department_id TEXT NOT NULL REFERENCES departments(id),
    room TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    condition TEXT DEFAULT 'Good',
    purchase_date TEXT DEFAULT '',
    price REAL DEFAULT 0,
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS loans (
    id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    borrower TEXT NOT NULL,
    borrower_dept TEXT DEFAULT '',
    borrower_email TEXT DEFAULT '',
    lent_at TEXT NOT NULL,
    due_at TEXT NOT NULL,
    returned_at TEXT,
    notes TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS repairs (
    id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    issue TEXT NOT NULL,
    reported_by TEXT DEFAULT '',
    reported_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    technician TEXT DEFAULT '',
    resolution TEXT DEFAULT '',
    resolved_at TEXT
);
CREATE TABLE IF NOT EXISTS supplies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT DEFAULT 'General',
    unit TEXT DEFAULT 'piece',
    quantity INTEGER NOT NULL DEFAULT 0,
    min_level INTEGER NOT NULL DEFAULT 0,
    location TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def init_db(force_seed: bool = False) -> None:
    """Create tables and seed demo data on first run."""
    with connect() as conn:
        conn.executescript(SCHEMA)
        has_data = conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0] > 0
    if force_seed or not has_data:
        seed_demo()


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:7]}"


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def today_str() -> str:
    return date.today().isoformat()


def add_days(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def log(conn: sqlite3.Connection, text: str) -> None:
    conn.execute("INSERT INTO activity (at, text) VALUES (?, ?)", (now_iso(), text))


# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------
def seed_demo() -> None:
    """Reset all tables to the original demo dataset (dates relative to today)."""
    with connect() as conn:
        conn.executescript(SCHEMA)
        for table in ("loans", "repairs", "activity", "supplies", "assets", "users", "departments", "settings"):
            conn.execute(f"DELETE FROM {table}")
        conn.execute("DELETE FROM sqlite_sequence WHERE name = 'activity'")

        departments = [
            ("dep-cse", "CSE", "Computer Science & Engineering", "Dr. K. Srinivas"),
            ("dep-ece", "ECE", "Electronics & Communication", "Dr. M. Padmaja"),
            ("dep-mec", "MEC", "Mechanical Engineering", "Dr. R. Varma"),
            ("dep-civ", "CIV", "Civil Engineering", "Dr. S. Rao"),
            ("dep-lab", "LAB", "Central Science Labs", "Dr. A. Lakshmi"),
            ("dep-lib", "LIB", "Central Library", "Mr. P. Naidu"),
            ("dep-adm", "ADM", "Administration", "Mrs. G. Roja"),
        ]
        conn.executemany("INSERT INTO departments (id, code, name, head) VALUES (?, ?, ?, ?)", departments)

        users = [
            ("user-std-001", "student01", "hashed_pw", "student", "dep-cse", 1),
            ("user-std-002", "student02", "hashed_pw", "student", "dep-cse", 1),
            ("user-stf-001", "prof.prasad", "hashed_pw", "staff", "dep-cse", 1),
            ("user-adm-001", "admin", "hashed_pw", "admin", "dep-adm", 1),
        ]
        conn.executemany(
            "INSERT INTO users (id, username, password, role, department_id, is_active) VALUES (?, ?, ?, ?, ?, ?)",
            users,
        )

        assets = [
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
            ("ast-026", "CK-0026", "Old CRT Monitor", "Samsung SyncMaster", "Computers", "SM-0091", "dep-cse", "Store Room", "Poor", "2012-03-01", 5000, "Retired - beyond repair."),
        ]
        created = now_iso()
        conn.executemany(
            """INSERT INTO assets (id, code, name, model, category, serial, department_id, room,
                                   status, condition, purchase_date, price, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [(a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], "active", a[8], a[9], a[10], a[11], created) for a in assets],
        )
        conn.execute("UPDATE assets SET status = 'retired' WHERE id = 'ast-026'")

        loans = [
            ("loan-001", "ast-005", "Prof. R. Prasad", "CSE", "prasad@college.edu", add_days(-4), add_days(3), None, "Workshop on AI"),
            ("loan-002", "ast-007", "S. Harika", "ECE", "harika@college.edu", add_days(-9), add_days(-2), None, "Final year project"),
            ("loan-003", "ast-001", "M. Kiran", "CSE", "kiran@college.edu", add_days(-1), add_days(6), None, "Hackathon team"),
            ("loan-004", "ast-023", "Cultural Committee", "ADM", "events@college.edu", add_days(-15), add_days(-8), add_days(-9), "Annual day photos"),
        ]
        conn.executemany(
            """INSERT INTO loans (id, asset_id, borrower, borrower_dept, borrower_email, lent_at, due_at, returned_at, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            loans,
        )

        repairs = [
            ("rep-001", "ast-013", "Spindle making unusual noise and vibration.", "Workshop Assistant", add_days(-3), "in_progress", "Ravi Kumar", "", None),
            ("rep-002", "ast-010", "Centrifuge does not reach set speed.", "Dr. A. Lakshmi", add_days(-6), "open", "", "", None),
            ("rep-003", "ast-004", "Paper jam error even with empty tray.", "Admin Office", add_days(-12), "resolved", "Ravi Kumar", "Replaced pick-up roller and cleaned sensor.", add_days(-10)),
        ]
        conn.executemany(
            """INSERT INTO repairs (id, asset_id, issue, reported_by, reported_at, status, technician, resolution, resolved_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            repairs,
        )

        supplies = [
            ("sup-001", "A4 Paper Ream (500 sheets)", "Stationery", "ream", 18, 10, "Admin Store"),
            ("sup-002", "Printer Toner HP 88A", "Printer Consumables", "cartridge", 3, 5, "Admin Store"),
            ("sup-003", "Whiteboard Marker (Blue)", "Stationery", "box of 10", 22, 8, "CSE Lab-1"),
            ("sup-004", "Nitrile Gloves (M)", "Lab Consumables", "box of 100", 6, 6, "Chemistry Lab"),
            ("sup-005", "USB-C Charger 65W", "IT Accessories", "piece", 9, 4, "CSE Lab-1"),
            ("sup-006", "HDMI Cable 2m", "IT Accessories", "piece", 2, 5, "AV Store"),
            ("sup-007", "Chart Paper (White)", "Stationery", "sheet", 120, 40, "Library Store"),
            ("sup-008", "Filter Paper Grade 1", "Lab Consumables", "pack of 100", 14, 5, "Chemistry Lab"),
        ]
        conn.executemany(
            "INSERT INTO supplies (id, name, category, unit, quantity, min_level, location) VALUES (?, ?, ?, ?, ?, ?, ?)",
            supplies,
        )

        now = datetime.now()
        activity = [
            (now - timedelta(minutes=30), "Demo data loaded for CampusKit."),
            (now - timedelta(hours=5), "Laptop CK-0001 lent to M. Kiran (CSE)."),
            (now - timedelta(hours=26), "Repair started on Lathe Machine CK-0013."),
            (now - timedelta(hours=50), "Projector CK-0005 lent to Prof. R. Prasad (CSE)."),
        ]
        conn.executemany(
            "INSERT INTO activity (at, text) VALUES (?, ?)",
            [(t.isoformat(timespec="seconds"), text) for t, text in activity],
        )


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
def get_setting(key: str, default: str = "") -> str:
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row and row["value"] is not None else default


def set_setting(key: str, value: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def login(username: str, password: str) -> dict | None:
    """Verify credentials and return user info if valid."""
    with connect() as conn:
        row = conn.execute(
            "SELECT id, username, role, department_id, is_active, password FROM users WHERE username = ? AND is_active = 1",
            (username,),
        ).fetchone()
    if row:
        if row[5] == password:  # password is at index 5
            return {
                "id": row[0],
                "username": row[1],
                "role": row[2],
                "department_id": row[3],
            }
    return None


# ---------------------------------------------------------------------------
# Activity
# ---------------------------------------------------------------------------
def list_activity(limit: int = 10) -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM activity ORDER BY at DESC, id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------
def list_departments() -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM departments ORDER BY code").fetchall()
    return [dict(r) for r in rows]


def get_department(dept_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM departments WHERE id = ?", (dept_id,)).fetchone()
    return dict(row) if row else None


def add_department(code: str, name: str, head: str = "") -> str:
    dept_id = new_id("dep")
    with connect() as conn:
        conn.execute("INSERT INTO departments (id, code, name, head) VALUES (?, ?, ?, ?)", (dept_id, code, name, head))
        log(conn, f"Department {code.upper()} added.")
    return dept_id


def update_department(dept_id: str, code: str, name: str, head: str = "") -> None:
    with connect() as conn:
        conn.execute("UPDATE departments SET code = ?, name = ?, head = ? WHERE id = ?", (code, name, head, dept_id))
        log(conn, f"Department {code.upper()} updated.")


def delete_department(dept_id: str) -> None:
    with connect() as conn:
        row = conn.execute("SELECT code FROM departments WHERE id = ?", (dept_id,)).fetchone()
        conn.execute("DELETE FROM departments WHERE id = ?", (dept_id,))
        if row:
            log(conn, f"Department {row['code']} deleted.")


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------
def _decorate_assets(conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[dict]:
    today = today_str()
    active_loans = {
        r["asset_id"]: dict(r)
        for r in conn.execute("SELECT * FROM loans WHERE returned_at IS NULL").fetchall()
    }
    open_repairs: dict[str, list[dict]] = {}
    for r in conn.execute("SELECT * FROM repairs WHERE status != 'resolved'").fetchall():
        open_repairs.setdefault(r["asset_id"], []).append(dict(r))
    out = []
    for row in rows:
        a = dict(row)
        loan = active_loans.get(a["id"])
        reps = open_repairs.get(a["id"], [])
        if a["status"] == "retired":
            key, label = "retired", "Retired"
        elif loan:
            if loan["due_at"] < today:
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
        out.append(a)
    return out


def list_assets() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT a.*, d.code AS dept_code, d.name AS dept_name
               FROM assets a JOIN departments d ON d.id = a.department_id
               ORDER BY a.code"""
        ).fetchall()
        return _decorate_assets(conn, rows)


def get_asset(asset_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """SELECT a.*, d.code AS dept_code, d.name AS dept_name
               FROM assets a JOIN departments d ON d.id = a.department_id
               WHERE a.id = ?""",
            (asset_id,),
        ).fetchone()
        if not row:
            return None
        return _decorate_assets(conn, [row])[0]


def find_asset(code_or_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """SELECT a.*, d.code AS dept_code, d.name AS dept_name
               FROM assets a JOIN departments d ON d.id = a.department_id
               WHERE LOWER(a.code) = LOWER(?) OR a.id = ?""",
            (code_or_id.strip(), code_or_id.strip()),
        ).fetchone()
        if not row:
            return None
        return _decorate_assets(conn, [row])[0]


def add_asset(data: dict) -> str:
    asset_id = new_id("ast")
    with connect() as conn:
        conn.execute(
            """INSERT INTO assets (id, code, name, model, category, serial, department_id, room,
                                   status, condition, purchase_date, price, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                asset_id, data["code"], data["name"], data.get("model", ""), data["category"],
                data.get("serial", ""), data["department_id"], data.get("room", ""),
                data.get("status", "active"), data.get("condition", "Good"),
                data.get("purchase_date", ""), float(data.get("price") or 0), data.get("notes", ""), now_iso(),
            ),
        )
        log(conn, f"Asset {data['code']} ({data['name']}) added.")
    return asset_id


def update_asset(asset_id: str, data: dict) -> None:
    with connect() as conn:
        conn.execute(
            """UPDATE assets SET code = ?, name = ?, model = ?, category = ?, serial = ?, department_id = ?,
               room = ?, status = ?, condition = ?, purchase_date = ?, price = ?, notes = ? WHERE id = ?""",
            (
                data["code"], data["name"], data.get("model", ""), data["category"], data.get("serial", ""),
                data["department_id"], data.get("room", ""), data.get("status", "active"),
                data.get("condition", "Good"), data.get("purchase_date", ""),
                float(data.get("price") or 0), data.get("notes", ""), asset_id,
            ),
        )
        log(conn, f"Asset {data['code']} ({data['name']}) updated.")


def delete_asset(asset_id: str) -> None:
    with connect() as conn:
        row = conn.execute("SELECT code FROM assets WHERE id = ?", (asset_id,)).fetchone()
        conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
        if row:
            log(conn, f"Asset {row['code']} deleted.")


def asset_has_active_loan(asset_id: str) -> bool:
    with connect() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM loans WHERE asset_id = ? AND returned_at IS NULL", (asset_id,)
        ).fetchone()[0] > 0


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------
def list_loans(active: bool | None = True) -> list[dict]:
    sql = """SELECT l.*, a.code AS asset_code, a.name AS asset_name
             FROM loans l JOIN assets a ON a.id = l.asset_id"""
    params: tuple = ()
    if active is True:
        sql += " WHERE l.returned_at IS NULL ORDER BY l.due_at"
    elif active is False:
        sql += " WHERE l.returned_at IS NOT NULL ORDER BY l.returned_at DESC"
    else:
        sql += " ORDER BY l.lent_at DESC"
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_loan(loan_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """SELECT l.*, a.code AS asset_code, a.name AS asset_name
               FROM loans l JOIN assets a ON a.id = l.asset_id WHERE l.id = ?""",
            (loan_id,),
        ).fetchone()
    return dict(row) if row else None


def lend_asset(asset_id: str, borrower: str, borrower_dept: str, borrower_email: str, due_at: str, notes: str = "") -> str:
    loan_id = new_id("loan")
    with connect() as conn:
        asset = conn.execute("SELECT code FROM assets WHERE id = ?", (asset_id,)).fetchone()
        conn.execute(
            """INSERT INTO loans (id, asset_id, borrower, borrower_dept, borrower_email, lent_at, due_at, returned_at, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?)""",
            (loan_id, asset_id, borrower, borrower_dept, borrower_email, today_str(), due_at, notes),
        )
        log(conn, f"{asset['code'] if asset else 'Asset'} lent to {borrower}" + (f" ({borrower_dept})" if borrower_dept else "") + ".")
    return loan_id


def return_loan(loan_id: str, note: str = "") -> None:
    with connect() as conn:
        row = conn.execute(
            """SELECT l.borrower, a.code FROM loans l JOIN assets a ON a.id = l.asset_id WHERE l.id = ?""",
            (loan_id,),
        ).fetchone()
        conn.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (today_str(), loan_id))
        if row:
            log(conn, f"{row['code']} returned by {row['borrower']}." + (f" {note}" if note else ""))


# ---------------------------------------------------------------------------
# Repairs
# ---------------------------------------------------------------------------
def list_repairs(status: str | None = None) -> list[dict]:
    sql = """SELECT r.*, a.code AS asset_code, a.name AS asset_name
             FROM repairs r JOIN assets a ON a.id = r.asset_id"""
    params: tuple = ()
    if status == "open":
        sql += " WHERE r.status != 'resolved' ORDER BY r.reported_at"
    elif status == "resolved":
        sql += " WHERE r.status = 'resolved' ORDER BY r.resolved_at DESC"
    else:
        sql += " ORDER BY r.reported_at DESC"
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_repair(repair_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """SELECT r.*, a.code AS asset_code, a.name AS asset_name
               FROM repairs r JOIN assets a ON a.id = r.asset_id WHERE r.id = ?""",
            (repair_id,),
        ).fetchone()
    return dict(row) if row else None


def report_repair(asset_id: str, issue: str, reported_by: str = "", technician: str = "") -> str:
    repair_id = new_id("rep")
    with connect() as conn:
        asset = conn.execute("SELECT code, name FROM assets WHERE id = ?", (asset_id,)).fetchone()
        conn.execute(
            """INSERT INTO repairs (id, asset_id, issue, reported_by, reported_at, status, technician, resolution, resolved_at)
               VALUES (?, ?, ?, ?, ?, 'open', ?, '', NULL)""",
            (repair_id, asset_id, issue, reported_by, today_str(), technician),
        )
        log(conn, f"Repair reported on {asset['code']} ({asset['name']}).")
    return repair_id


def start_repair(repair_id: str) -> None:
    with connect() as conn:
        row = conn.execute(
            """SELECT a.code FROM repairs r JOIN assets a ON a.id = r.asset_id WHERE r.id = ?""", (repair_id,)
        ).fetchone()
        conn.execute("UPDATE repairs SET status = 'in_progress' WHERE id = ?", (repair_id,))
        if row:
            log(conn, f"Repair started on {row['code']}.")


def resolve_repair(repair_id: str, technician: str, resolution: str) -> None:
    with connect() as conn:
        row = conn.execute(
            """SELECT a.code FROM repairs r JOIN assets a ON a.id = r.asset_id WHERE r.id = ?""", (repair_id,)
        ).fetchone()
        conn.execute(
            "UPDATE repairs SET status = 'resolved', technician = ?, resolution = ?, resolved_at = ? WHERE id = ?",
            (technician, resolution, today_str(), repair_id),
        )
        if row:
            log(conn, f"Repair resolved on {row['code']}.")


# ---------------------------------------------------------------------------
# Supplies
# ---------------------------------------------------------------------------
def list_supplies() -> list[dict]:
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM supplies ORDER BY name").fetchall()]


def get_supply(supply_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM supplies WHERE id = ?", (supply_id,)).fetchone()
    return dict(row) if row else None


def add_supply(data: dict) -> str:
    supply_id = new_id("sup")
    with connect() as conn:
        conn.execute(
            "INSERT INTO supplies (id, name, category, unit, quantity, min_level, location) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (supply_id, data["name"], data.get("category") or "General", data.get("unit") or "piece",
             int(data.get("quantity") or 0), int(data.get("min_level") or 0), data.get("location", "")),
        )
        log(conn, f'Supply "{data["name"]}" added.')
    return supply_id


def update_supply(supply_id: str, data: dict) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE supplies SET name = ?, category = ?, unit = ?, quantity = ?, min_level = ?, location = ? WHERE id = ?",
            (data["name"], data.get("category") or "General", data.get("unit") or "piece",
             int(data.get("quantity") or 0), int(data.get("min_level") or 0), data.get("location", ""), supply_id),
        )
        log(conn, f'Supply "{data["name"]}" updated.')


def delete_supply(supply_id: str) -> None:
    with connect() as conn:
        row = conn.execute("SELECT name FROM supplies WHERE id = ?", (supply_id,)).fetchone()
        conn.execute("DELETE FROM supplies WHERE id = ?", (supply_id,))
        if row:
            log(conn, f'Supply "{row["name"]}" deleted.')


def restock_supply(supply_id: str, qty: int) -> None:
    with connect() as conn:
        row = conn.execute("SELECT name, unit FROM supplies WHERE id = ?", (supply_id,)).fetchone()
        conn.execute("UPDATE supplies SET quantity = quantity + ? WHERE id = ?", (qty, supply_id))
        if row:
            log(conn, f'Restocked "{row["name"]}" (+{qty} {row["unit"]}).')


def consume_supply(supply_id: str) -> None:
    with connect() as conn:
        row = conn.execute("SELECT name, unit, quantity, min_level FROM supplies WHERE id = ?", (supply_id,)).fetchone()
        if not row:
            return
        new_qty = max(0, row["quantity"] - 1)
        conn.execute("UPDATE supplies SET quantity = ? WHERE id = ?", (new_qty, supply_id))
        if new_qty <= row["min_level"]:
            log(conn, f'Supply "{row["name"]}" is at or below minimum level ({new_qty} {row["unit"]}).')


# ---------------------------------------------------------------------------
# Backup / restore
# ---------------------------------------------------------------------------
TABLES = ("departments", "assets", "loans", "repairs", "supplies", "activity")


def export_snapshot() -> dict:
    with connect() as conn:
        snap = {t: [dict(r) for r in conn.execute(f"SELECT * FROM {t}").fetchall()] for t in TABLES}
    snap["exported_at"] = now_iso()
    snap["app"] = "CampusKit"
    return snap


def import_snapshot(data: dict) -> None:
    if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
        raise ValueError("Not a CampusKit backup file")
    with connect() as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("loans", "repairs", "activity", "supplies", "assets", "departments"):
            conn.execute(f"DELETE FROM {table}")
        for table in TABLES:
            rows = data.get(table) or []
            if not rows:
                continue
            cols = [c for c in rows[0].keys() if c in _table_columns(conn, table)]
            placeholders = ", ".join("?" for _ in cols)
            conn.executemany(
                f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})",
                [tuple(r.get(c) for c in cols) for r in rows],
            )
        conn.execute("PRAGMA foreign_keys = ON")
        log(conn, "Data restored from backup file.")


def _table_columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
