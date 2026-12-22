# CampusKit

Campus inventory and asset management platform with QR code tracking.

## Structure

- **`campuskit-web/`** — Standalone static web app (HTML/CSS/JS, `localStorage`, built-in QR generation & scanning). Deployed via **Firebase Hosting** (`firebase.json`).
- **`campuskit/`** — Python **Streamlit** app with SQLite (`db.py`) and optional **Firebase Realtime Database** (`firebase_db.py`) backends.

## Run `campuskit-web` locally

```bash
cd campuskit-web
node serve.js
# open http://localhost:4173
```

## Deploy `campuskit-web` to Firebase Hosting

```bash
npx firebase-tools login
npx firebase-tools use --add
npx firebase-tools deploy --only hosting
```

## Run `campuskit` (Streamlit) locally

```bash
cd campuskit
pip install -r requirements.txt
streamlit run app.py
```

To use Firebase Realtime Database instead of SQLite, copy `campuskit/.env.template` to `campuskit/.env`, fill in your `FIREBASE_SERVICE_ACCOUNT_PATH` and `FIREBASE_DB_URL`, and run `campuskit/setup_firebase.ps1`.
