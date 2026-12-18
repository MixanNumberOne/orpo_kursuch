# Запуск веб-приложения на Windows.
# Создаёт .venv и ставит зависимости, если их ещё нет.
# OpenSSL нужен main.py, чтобы выпустить локальный HTTPS-сертификат.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

$opensslDirs = @(
    "C:\Program Files\Git\usr\bin",
    "C:\Program Files\Git\mingw64\bin",
    "C:\Program Files (x86)\Git\usr\bin"
)
foreach ($dir in $opensslDirs) {
    if (Test-Path (Join-Path $dir "openssl.exe")) {
        $env:Path = "$dir;" + $env:Path
        break
    }
}
if (-not (Get-Command openssl -ErrorAction SilentlyContinue)) {
    throw "openssl не найден. Установите Git for Windows: https://git-scm.com/download/win"
}

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Создаю виртуальное окружение..."
    python -m venv (Join-Path $root ".venv")
    & $python -m pip install -r (Join-Path $root "web\requirements.txt")
}

Set-Location (Join-Path $root "web")
Write-Host "Запуск: https://127.0.0.1:5000"
& $python main.py
