$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$scoutPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $scoutPython)) {
    $scoutPython = 'python'
}
& $scoutPython -m streamlit run streamlit_app.py --server.address 127.0.0.1 @args
exit $LASTEXITCODE
