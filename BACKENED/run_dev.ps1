# Fast local development startup script (watches only ./app instead of scanning .venv)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
.\.venv\Scripts\uvicorn.exe app.main:app --reload --reload-dir app --host 127.0.0.1 --port 8000

