param(
    [ValidateSet('demo','real')][string]$Mode = 'demo',
    [switch]$AcceptAcademicTerms
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ($Mode -eq 'real' -and -not $AcceptAcademicTerms) { throw 'Review the Chicago Booth academic-use terms before passing -AcceptAcademicTerms.' }
if (-not (Test-Path '.venv/Scripts/python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment setup failed.' }
}
$Py = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
& $Py -m pip install -r requirements-shap.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
if ($Mode -eq 'real') { & $Py finish.py --mode real --accept-academic-terms } else { & $Py finish.py --mode demo }
if ($LASTEXITCODE -ne 0) { throw 'Build failed; see error above. No synthetic fallback is used.' }
Start-Process (Join-Path $PSScriptRoot "outputs/$Mode/dashboard.html")
