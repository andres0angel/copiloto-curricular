@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Copiloto curricular - modelo de embeddings y etiquetado con Gemini

rem Mismo entorno de Python que capturar_vacantes.bat (fuera de OneDrive).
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

if not exist ".env" (
    echo.
    echo Falta el archivo .env con la clave de Gemini.
    echo Se abrira el Bloc de notas: escribe una sola linea asi y guarda:
    echo     GEMINI_API_KEY=tu_clave
    echo La clave se crea en https://aistudio.google.com/apikey
    echo GEMINI_API_KEY=> .env
    notepad .env
)

echo.
echo === 1/3 Modelo de embeddings (una sola vez, unos 120 MB) ===
if exist "data\models\embeddings\paraphrase-multilingual-MiniLM-L12-v2\manifiesto.json" (
    echo Ya estaba descargado.
) else (
    "%PYV%" -m src.modelo.descargar_embeddings || goto :error
)

echo.
echo === 2/3 Gemini sobre tus 100 vacantes de prueba (solo para medir su acuerdo contigo) ===
"%PYV%" -m src.etiquetado.gemini --conjunto prueba
if %errorlevel%==2 goto :sinclave
if %errorlevel%==4 goto :clave
if %errorlevel%==1 goto :error

echo.
echo === 3/3 Gemini sobre las vacantes de entrenamiento: puede tardar 30 a 60 minutos ===
echo (si se corta o se agota la cuota del dia, vuelve a abrir este archivo: continua donde quedo)
"%PYV%" -m src.etiquetado.gemini --conjunto entrenamiento
if %errorlevel%==3 goto :cuota
if %errorlevel%==4 goto :clave
if %errorlevel%==1 goto :error

echo.
echo Listo. Avisale a Claude: el resto lo hace desde tu carpeta.
pause
exit /b 0

:cuota
echo.
echo Se agoto la cuota diaria de Gemini. Lo hecho quedo guardado.
echo Manana vuelve a abrir este archivo y continua donde quedo.
pause
exit /b 0

:sinclave
echo.
echo No encontre la clave en .env. Abre .env, deja una linea GEMINI_API_KEY=tu_clave y vuelve a correr.
pause
exit /b 1

:clave
echo.
echo Google rechazo la clave de Gemini. Avisale a Claude: el detalle quedo en
echo data\etiquetado\gemini_error.log (sin la clave), no hace falta copiar nada.
pause
exit /b 1

:error
echo.
echo Termino con errores. Lo que si se hizo quedo guardado.
echo Avisale a Claude. Si el error fue de Gemini, el detalle quedo en
echo data\etiquetado\gemini_error.log; si no, copia el texto de esta ventana.
pause
exit /b 1
