# CampusKit

Campus inventory and asset management platform with QR code tracking.

- **Live Web App:** https://campuskit-sashi-299.web.app
- **Backend Database:** Firebase Realtime Database (`campuskit-sashi-299`, Singapore `asia-southeast1`)

## Architecture

- **`campuskit-web/`** — Frontend web app (HTML/CSS/JS) hosted on **Firebase Hosting**, synced in real time with **Firebase Realtime Database** (`/campuskit/state`).
  - **Rust (WebAssembly):** `js/engines.js` loads `wasm/campuskit_core.wasm` (built from `campuskit-rust/` via GitHub Actions) to compute health score, active value, average value, and straight-line depreciated book value in the browser.
  - **Python (Pyodide):** `js/engines.js` lazy-loads Pyodide in the browser and executes `py/analytics.py` on demand from **Reports → Compute engines**.
- **`campuskit-rust/`** — Zero-dependency Rust crate (`campuskit-core`) compiled to `wasm32-unknown-unknown` via `.github/workflows/build-wasm.yml`.
- **`campuskit/`** — Standalone Python **Streamlit** app with automatic Firebase Realtime Database (`firebase_db.py`) or SQLite (`db.py`) backend selection.

## Run `campuskit-web` locally

```bash
cd campuskit-web
node serve.js
# open http://localhost:4173
```

## Deploy to Firebase

```bash
npx -y firebase-tools@latest deploy --only database,hosting --project campuskit-sashi-299
```

## Run `campuskit` (Streamlit) locally

```bash
cd campuskit
pip install -r requirements.txt
streamlit run app.py
```

To use Firebase Realtime Database instead of SQLite, copy `campuskit/.env.template` to `campuskit/.env`, fill in `FIREBASE_SERVICE_ACCOUNT_PATH` and `FIREBASE_DB_URL`, and run `campuskit/setup_firebase.ps1`.
