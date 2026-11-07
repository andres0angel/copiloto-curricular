@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Copiloto curricular - captura de vacantes

rem El entorno virtual va fuera de OneDrive para que no sincronice miles de archivos.
set "VENV=%LOCALAPPDATA%\copiloto-curricular-venv"

where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")

if not exist "%VENV%\Scripts\python.exe" (
    echo Creando el entorno de Python...
    %PY% -m venv "%VENV%" || goto :error
)
set "PYV=%VENV%\Scripts\python.exe"

echo Instalando dependencias...
"%PYV%" -m pip install --quiet --upgrade pip
"%PYV%" -m pip install --quiet -r requirements.txt || goto :error

echo.
echo === Captura de vacantes: tarda unos 10 minutos, no cierres esta ventana ===
echo (lo que ya se capturo hoy no se vuelve a descargar)
echo.
"%PYV%" -m src.scrapers.vacantes || goto :error

echo.
echo Listo. El resumen quedo en data\vacantes\reporte_2026-2.md
pause
exit /b 0

:error
echo.
echo Termino con errores. Lo que si se capturo quedo guardado.
echo Copia el texto de esta ventana y pegaselo a Claude.
pause
exit /b 1
