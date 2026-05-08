# Script de PowerShell para subir actualizaciones de can_slim_app a GitHub
# Este script automatiza el limpiado de submódulos, confirmación de cambios y subida.
# Al subir a GitHub, si tu servicio en Render está configurado con "Auto-Deploy: Yes",
# Render detectará el push y se actualizará automáticamente sin intervención adicional.

# Configuración de codificación para caracteres especiales en consola de Windows
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Clear-Host
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "       ACTUALIZADOR AUTOMÁTICO DE CAN_SLIM_APP            " -ForegroundColor Cyan -Bold
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Comprobar estado de Git
if (!(Test-Path ".git")) {
    Write-Host "[ERROR] No se detectó un repositorio de Git en este directorio." -ForegroundColor Red
    Write-Host "Asegúrate de ejecutar este script desde la raíz del proyecto can_slim_app." -ForegroundColor Yellow
    Read-Host "Presiona Enter para salir..."
    Exit
}

# 2. Manejo automático del submódulo frontend para evitar carpetas vacías en GitHub
if (Test-Path "frontend\.git") {
    Write-Host "[INFO] Se detectó una carpeta Git interna en frontend." -ForegroundColor Yellow
    Write-Host "Preparando integración automática..." -ForegroundColor Gray
    
    # Desvincular del índice si estaba registrado
    git rm --cached frontend -f 2>$null
    
    # Si ya existe .git_backup, eliminarlo para renombrar el nuevo limpiamente
    if (Test-Path "frontend\.git_backup") {
        Remove-Item -Path "frontend\.git_backup" -Recurse -Force -ErrorAction SilentlyContinue
    }
    
    # Renombrar .git a .git_backup
    Rename-Item -Path "frontend\.git" -NewName ".git_backup" -Force -ErrorAction SilentlyContinue
    Write-Host "[OK] Carpeta frontend Git integrada con éxito." -ForegroundColor Green
}

# 3. Solicitar mensaje de commit al usuario
Write-Host ""
Write-Host "Escribe el mensaje de los cambios realizados (ej: 'Mejoras en el gráfico de trading'):" -ForegroundColor White
$msg = Read-Host "Mensaje [Presiona Enter para usar mensaje por defecto]"

if ([string]::IsNullOrWhiteSpace($msg)) {
    $fecha = Get-Date -Format "yyyy-MM-dd HH:mm"
    $msg = "Actualización automática del sistema - $fecha"
}

Write-Host ""
Write-Host "Preparando archivos para subir..." -ForegroundColor Gray

# 4. Añadir cambios
git add .

# 5. Crear el commit
Write-Host "Creando commit..." -ForegroundColor Gray
$commitOut = git commit -m "$msg" 2>&1
Write-Host $commitOut -ForegroundColor Gray

# Comprobar si hay cambios para subir
if ($commitOut -match "nothing to commit" -or $commitOut -match "no hay nada para confirmar") {
    Write-Host ""
    Write-Host "[INFO] No se detectaron cambios nuevos para subir." -ForegroundColor Yellow
    Write-Host "Tu código local ya está sincronizado con GitHub." -ForegroundColor Green
    Write-Host ""
    Read-Host "Presiona Enter para finalizar..."
    Exit
}

# 6. Push a GitHub
Write-Host ""
Write-Host "Subiendo código a GitHub (can_slim_app)..." -ForegroundColor Cyan
git push origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host "   ¡CÓDIGO SUBIDO CON ÉXITO A GITHUB!                     " -ForegroundColor Green -Bold
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "📢 DETALLES DE DESPLIEGUE EN RENDER:" -ForegroundColor Cyan
    Write-Host "Si tu proyecto de Render está enlazado a este repositorio de GitHub:" -ForegroundColor Gray
    Write-Host "1. Render detectará este cambio de forma instantánea y AUTOMÁTICA." -ForegroundColor Gray
    Write-Host "2. Iniciará una nueva compilación y despliegue del backend/frontend." -ForegroundColor Gray
    Write-Host "3. Puedes monitorear el progreso en tu panel de Render.com." -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "[ERROR] Hubo un problema al subir los cambios a GitHub." -ForegroundColor Red
    Write-Host "Comprueba tu conexión de red o tus credenciales de GitHub." -ForegroundColor Yellow
    Write-Host ""
}

Read-Host "Presiona Enter para cerrar..."
