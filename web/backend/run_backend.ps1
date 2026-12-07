<#
.SYNOPSIS
  Installe et lance le backend FastAPI de Intelligent Handover Simulator (Windows).

.EXAMPLE
  .\run_backend.ps1 -Setup            # cree .venv et installe les dependances
  .\run_backend.ps1 -CheckMatlab      # teste MATLAB (matlab -batch) sans lancer l'API
  .\run_backend.ps1 -CheckMatlab -Validate   # compare en plus aux CSV de reference
  .\run_backend.ps1                   # lance l'API sur http://127.0.0.1:8000
  .\run_backend.ps1 -Test             # tests unitaires (sans MATLAB)
  .\run_backend.ps1 -TestMatlab       # tests necessitant MATLAB

  Si PowerShell bloque le script :
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
#>
param(
    [int]$Port = 8000,
    [string]$BindHost = "127.0.0.1",
    [string]$PythonVersion = "3.14",
    [switch]$Setup,
    [switch]$CheckMatlab,
    [switch]$Validate,
    [switch]$Test,
    [switch]$TestMatlab,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$VenvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

function Write-Step([string]$Message) { Write-Host "==> $Message" -ForegroundColor Cyan }

if ($Setup) {
    if (-not (Test-Path $VenvPython)) {
        Write-Step "Creation de l'environnement virtuel .venv (Python $PythonVersion)"
        if (Get-Command py -ErrorAction SilentlyContinue) {
            & py "-$PythonVersion" -m venv .venv
            if ($LASTEXITCODE -ne 0) {
                Write-Host "Python $PythonVersion introuvable via 'py'. Essai avec 'python'..." -ForegroundColor Yellow
                & python -m venv .venv
            }
        } else {
            & python -m venv .venv
        }
    }
    if (-not (Test-Path $VenvPython)) { throw "Echec de creation de .venv. Voir README.md (section Installation)." }
    Write-Step "Installation des dependances"
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -r requirements-dev.txt
    Write-Host ""
    Write-Host "Etape suivante : .\run_backend.ps1 -CheckMatlab" -ForegroundColor Green
    exit 0
}

if (-not (Test-Path $VenvPython)) {
    throw "Environnement .venv introuvable. Lancez d'abord : .\run_backend.ps1 -Setup"
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Fichier .env cree a partir de .env.example : verifiez les chemins." -ForegroundColor Yellow
}

if ($CheckMatlab) {
    Write-Step "Test de MATLAB Batch"
    if ($Validate) { & $VenvPython -m app.check_matlab --validate } else { & $VenvPython -m app.check_matlab }
    exit $LASTEXITCODE
}

if ($Test) {
    Write-Step "Tests unitaires (sans MATLAB)"
    & $VenvPython -m pytest -m "not matlab"
    exit $LASTEXITCODE
}

if ($TestMatlab) {
    Write-Step "Tests avec le vrai MATLAB (matlab -batch ; plusieurs minutes)"
    & $VenvPython -m pytest -m matlab
    exit $LASTEXITCODE
}

Write-Step "Lancement de l'API sur http://${BindHost}:${Port}  (Swagger : /docs)"
if ($Reload) {
    Write-Host "Mode -Reload : MATLAB est reverifie a chaque modification de code (lent)." -ForegroundColor Yellow
}
$UvicornArgs = @("-m", "uvicorn", "app.main:app", "--host", $BindHost, "--port", "$Port")
if ($Reload) { $UvicornArgs += "--reload" }
& $VenvPython @UvicornArgs
