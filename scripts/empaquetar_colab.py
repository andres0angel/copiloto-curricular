"""Empaqueta el proyecto en dist/copiloto_colab.zip para correr el notebook en Google Colab sin GitHub.

Incluye código, configuración, datos procesados y capturas pequeñas (malla y SIA). Excluye lo que el notebook
regenera o descarga (modelos, cachés, base SQLite), los crudos grandes y, siempre, el archivo .env con la clave.

Uso:
    python scripts/empaquetar_colab.py
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
EXCLUIR_DIR = {"__pycache__", ".pytest_cache", ".ipynb_checkpoints", ".git", ".venv", "dist"}
EXCLUIR_PREFIJO = ("data/models/", "data/cache/", "data/copiloto.db")
CRUDOS_PERMITIDOS = ("data/raw/malla/", "data/raw/sia/")


def incluir(rel: str) -> bool:
    nombre = rel.rsplit("/", 1)[-1]
    if nombre == ".env" or nombre.endswith((".pyc", ".log")):
        return False
    if any(parte in EXCLUIR_DIR for parte in rel.split("/")):
        return False
    if rel.startswith(EXCLUIR_PREFIJO):
        return False
    if rel.startswith("data/raw/") and not rel.startswith(CRUDOS_PERMITIDOS):
        return False
    return True


def main() -> int:
    salida = RAIZ / "dist" / "copiloto_colab.zip"
    salida.parent.mkdir(exist_ok=True)
    n = 0
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for ruta in sorted(RAIZ.rglob("*")):
            if not ruta.is_file():
                continue
            rel = ruta.relative_to(RAIZ).as_posix()
            if incluir(rel):
                z.write(ruta, f"copiloto-curricular/{rel}")
                n += 1
    with zipfile.ZipFile(salida) as z:
        assert not any(i.filename.endswith("/.env") for i in z.infolist()), "el .env no puede ir en el paquete"
    print(f"{salida} ({n} archivos, {salida.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
