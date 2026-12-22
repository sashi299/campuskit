# CampusKit — Campus Inventory & Asset Management (web app)

A Leihs-style inventory and asset management website for a college campus, with
CampusKit's own **QR code** feature on top. Runs entirely in the browser — no
backend, no database, no internet connection needed.

## Run it

Option 1 — double-click `index.html` (works offline; everything except camera
scanning works from `file://`).

Option 2 — serve it locally (recommended, camera scanning needs `localhost`):

```bash
node serve.js
# open http://localhost:4173
```

Any static server works too (e.g. `python -m http.server 4173`).

## Features

- **Dashboard** — totals, available/on-loan/overdue/in-repair counts, overdue
  loans, open repairs, low-stock alerts, department availability, recent activity.
- **Inventory** — searchable, filterable asset register (code, name, model,
  category, serial, department, room, condition, purchase date, price, notes).
  Add, edit, retire and delete assets. Export CSV.
- **Asset detail** — full record, loan history, repair history, and the asset's
  **QR code** with Print QR label / Download PNG / Copy link.
- **Lending** — hand over an available asset to a borrower with a due date;
  active loans with overdue highlighting; return with one click; loan history.
- **Repairs** — report an issue (asset moves to "In repair" and cannot be lent),
  start work, resolve with fix notes, full history.
- **QR Center** — generate a QR for any asset, print sheets of QR labels by
  department, scan with the camera (browser BarcodeDetector API), scan from an
  image, or type an asset code. Scanning opens that asset directly.
- **Supplies** — consumables stock with minimum levels, stock-level bars,
  low-stock badges, restock / use / edit / delete.
- **Departments** — departments and rooms with per-department asset counts.
- **Reports** — category and department summaries, status breakdown, JSON
  backup export and import, reset demo data.

## QR codes

Each QR encodes the asset's in-app URL (`…/#/asset/<asset-id>`). Scan it with a
phone camera or the built-in QR Center to open that asset. QR images are
generated locally by the vendored MIT-licensed `qrcode-generator@1.4.4`
(`js/qrcode.js`); nothing is sent to any external service.

## Data

All data is stored in this browser's `localStorage` under
`campuskit_state_v1`. The app starts with realistic demo data (26 assets,
7 departments, loans, repairs, supplies). Use **Reports → Export JSON backup**
to keep a copy and **Import JSON** to restore it on another machine/browser.

## Files

```
index.html        app shell (sidebar, topbar, mount points)
css/styles.css    styling
js/app.js         all app logic (views, actions, QR, scanning, storage)
js/qrcode.js      vendored qrcode-generator (MIT)
serve.js          tiny zero-dependency static server
```
