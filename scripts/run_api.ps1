# Start FastAPI backend in the active conda env (e.g. nvidia_project)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

Write-Host "Checking dependencies..."
python -c "import fastapi, uvicorn, reportlab, pydantic_settings, pandas, yaml" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing requirements.txt..."
    pip install -r requirements.txt
}

Write-Host "Starting API at http://127.0.0.1:8000"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
