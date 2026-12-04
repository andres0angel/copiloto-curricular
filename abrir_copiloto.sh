#!/usr/bin/env bash
# Abre el copiloto en macOS o Linux (en Windows: abrir_copiloto.bat).
set -e
cd "$(dirname "$0")"
VENV="${HOME}/.copiloto-curricular-venv"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet -r requirements.txt
echo "Abriendo el copiloto en http://localhost:8501 (Ctrl+C para cerrarlo)."
exec "$VENV/bin/python" -m streamlit run src/app/streamlit_app.py
