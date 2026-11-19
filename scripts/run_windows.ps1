$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (!(Test-Path .venv)) { py -3 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
$env:PYTHONPATH = (Join-Path (Get-Location) 'backend')
& .\.venv\Scripts\python.exe -m sigtp.seed
& .\.venv\Scripts\python.exe -m uvicorn sigtp.api:app --reload --host 127.0.0.1 --port 8000
