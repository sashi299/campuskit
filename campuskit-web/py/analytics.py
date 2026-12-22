"""CampusKit in-browser Python analytics module (executed via Pyodide)."""
import json
from collections import Counter


def analyze_inventory(state_json: str, today: str) -> str:
    data = json.loads(state_json)
    assets = data.get("assets", []) or []
    loans = data.get("loans", []) or []
    repairs = data.get("repairs", []) or []
    supplies = data.get("supplies", []) or []
    departments = {d.get("id"): d for d in (data.get("departments", []) or []) if isinstance(d, dict)}

    active_assets = [a for a in assets if a.get("status") != "retired"]
    active_count = len(active_assets)

    active_loans = [l for l in loans if not l.get("returnedAt")]
    overdue_loans = [l for l in active_loans if (l.get("dueAt") or "") < today]
    open_repair_asset_ids = {r.get("assetId") for r in repairs if r.get("status") != "resolved"}

    cat_counts = Counter(a.get("category") or "Uncategorized" for a in assets)
    top_cat, top_cat_count = cat_counts.most_common(1)[0] if cat_counts else ("—", 0)
    top_cat_share = round((top_cat_count / len(assets)) * 100, 1) if assets else 0.0

    dept_values = {}
    for a in active_assets:
        did = a.get("departmentId")
        dcode = (departments.get(did) or {}).get("code") or "OTHER"
        price = float(a.get("price") or 0)
        dept_values[dcode] = dept_values.get(dcode, 0.0) + price

    top_depts = [
        {"code": code, "value": round(val)}
        for code, val in sorted(dept_values.items(), key=lambda kv: kv[1], reverse=True)[:3]
    ]

    low_stock_shortfall = 0
    low_stock_items = 0
    for s in supplies:
        qty = float(s.get("quantity") or 0)
        min_lvl = float(s.get("minLevel") or 0)
        if qty < min_lvl:
            low_stock_items += 1
            low_stock_shortfall += int(round(min_lvl - qty))

    utilization_pct = round((len(active_loans) / active_count) * 100, 1) if active_count else 0.0
    overdue_pct = round((len(overdue_loans) / len(active_loans)) * 100, 1) if active_loans else 0.0
    repair_pct = round((len(open_repair_asset_ids) / active_count) * 100, 1) if active_count else 0.0

    result = {
        "totalAssets": len(assets),
        "activeAssets": active_count,
        "utilizationPct": utilization_pct,
        "overdueRatePct": overdue_pct,
        "repairRatePct": repair_pct,
        "topCategory": top_cat,
        "topCategoryCount": top_cat_count,
        "topCategorySharePct": top_cat_share,
        "topDepartments": top_depts,
        "lowStockItems": low_stock_items,
        "lowStockShortfall": low_stock_shortfall,
    }
    return json.dumps(result)
