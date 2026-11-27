$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting Keystone International School A2UI 1.0 Chatbot on http://127.0.0.1:8080 ..." -ForegroundColor Cyan
Set-Location (Join-Path $Root "server")
& ".\.venv\Scripts\uvicorn.exe" main:app --host 127.0.0.1 --port 8080
