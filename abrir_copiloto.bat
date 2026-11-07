@echo off
title Copiloto de ruta curricular
chcp 65001 >nul
cd /d "%~dp0"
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
echo Abriendo el copiloto en el navegador (http://localhost:8501).
echo Para cerrarlo, cierra esta ventana.
"%PYV%" -m streamlit run src\app\streamlit_app.py --server.headless false || goto :error
exit /b 0

:error
echo.
echo No se pudo abrir el copiloto. Copia el texto de esta ventana y pegaselo a Claude.
pause
exit /b 1
