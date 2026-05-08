@echo off
:: Moverse al directorio raíz del proyecto (un nivel arriba de la carpeta 'subida')
cd /d "%~dp0.."

:: Ejecutar el script de PowerShell ignorando políticas restrictivas de ejecución de Windows
powershell -NoProfile -ExecutionPolicy Bypass -File "subida\subir.ps1"
