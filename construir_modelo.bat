@echo off
title Copiloto curricular - construir modelo y datos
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

if not exist "data\models\embeddings\paraphrase-multilingual-MiniLM-L12-v2\manifiesto.json" (
    echo.
    echo === Descargando el modelo de embeddings (una sola vez) ===
    "%PYV%" -m src.modelo.descargar_embeddings || goto :error
)
echo.
echo === Entrenar, evaluar, mapa de mercado, vinculo y base de datos (2 a 4 minutos) ===
"%PYV%" scripts\run_pipeline.py --todas || goto :error
echo.
echo === Validacion de los 10 casos ===
"%PYV%" scripts\validar_casos.py
echo.
echo Listo. Resultados en docs\evaluacion_modelo.md, docs\mapa_mercado.md y docs\validacion_casos.md
pause
exit /b 0

:error
echo.
echo Termino con errores. Copia el texto de esta ventana y pegaselo a Claude.
pause
exit /b 1
