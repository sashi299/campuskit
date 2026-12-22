# CampusKit Firebase one-click setup
# 1. Fill in .env with your service account path and database URL
# 2. Run this script:  .\setup_firebase.ps1

$ErrorActionPreference = "Stop"

$envFile = Join-Path $PSScriptRoot ".env"
$templateFile = Join-Path $PSScriptRoot ".env.template"

if (-not (Test-Path $envFile)) {
    if (Test-Path $templateFile) {
        Copy-Item $templateFile $envFile
        Write-Host "Created .env from .env.template — EDIT IT with your Firebase values before continuing." -ForegroundColor Yellow
        Write-Host "Then re-run this script." -ForegroundColor Yellow
        exit
    } else {
        Write-Host "No .env or .env.template found." -ForegroundColor Red
        exit 1
    }
}

# Load .env into environment
Get-Content $envFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and $line -notmatch "^#" -and $line -match "=") {
        $key, $value = $line -split "=", 2
        $env:$key = $value.Trim().Trim('"')
    }
}

# Validate required vars
$missing = @()
if (-not $env:FIREBASE_SERVICE_ACCOUNT_PATH -or $env:FIREBASE_SERVICE_ACCOUNT_PATH -eq "C:\path\to\serviceAccount.json") {
    $missing += "FIREBASE_SERVICE_ACCOUNT_PATH"
}
if (-not $env:FIREBASE_DB_URL -or $env:FIREBASE_DB_URL -eq "https://<your-project>.firebaseio.com") {
    $missing += "FIREBASE_DB_URL"
}
if ($missing.Count -gt 0) {
    Write-Host "Missing or placeholder values in .env: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "Edit .env and re-run." -ForegroundColor Yellow
    exit 1
}

Write-Host "Firebase env loaded:" -ForegroundColor Green
Write-Host "  FIREBASE_SERVICE_ACCOUNT_PATH = $env:FIREBASE_SERVICE_ACCOUNT_PATH" -ForegroundColor Cyan
Write-Host "  FIREBASE_DB_URL = $env:FIREBASE_DB_URL" -ForegroundColor Cyan

# Install dependencies
Write-Host "`nInstalling Python dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt

# Seed demo data into Firebase
Write-Host "`nSeeding demo data into Firebase Realtime Database..." -ForegroundColor Cyan
python -c "import firebase_db as db; db.init_db(force_seed=True); print('Seed complete.')"

# Launch the app
Write-Host "`nLaunching CampusKit on http://localhost:8501 ..." -ForegroundColor Green
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
