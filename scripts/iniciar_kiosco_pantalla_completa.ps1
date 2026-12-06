# Script de referencia (Fase 3) para abrir la interfaz web de Rimay en Modo Kiosco Bloqueado (Pantalla Completa)
# Impide cerrar con pestañas, barra de direcciones o navegación externa en Windows 10/11.

param(
    [string]$KioskUrl = "http://127.0.0.1:8000/kiosco"
)

$edgePaths = @(
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
    "${env:ProgramFiles}\Microsoft\Edge\Application\msedge.exe"
)

$edgeExe = $edgePaths | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $edgeExe) {
    Write-Error "No se encontró Microsoft Edge instalado."
    exit 1
}

Write-Host "Iniciando Rimay en Modo Kiosco Pantalla Completa: $KioskUrl" -ForegroundColor Cyan
Start-Process -FilePath $edgeExe -ArgumentList @(
    "--kiosk",
    $KioskUrl,
    "--edge-kiosk-type=fullscreen",
    "--no-first-run",
    "--disable-pinch",
    "--overscroll-history-navigation=0"
)
