"""Convierte las marcas guardadas en la página de etiquetado en el CSV de etiquetas manuales.

Entrada: un directorio con un JSON por documento de la colección "etiquetas"
(como lo descarga ArtifactData con `out_dir`, o el respaldo CSV que copia la
página). Salida: data/etiquetado/etiquetas_manuales_<lote>.csv con una fila por
vacante etiquetada: vid, conceptos (separados por ';'), ninguna, nota.

Valida contra la partición y los conceptos (data/catalogo/conceptos.yaml, D14):
solo vacantes de prueba, solo conceptos vigentes, y reporta las vacantes que
faltan. El campo del documento se llama `competencias` por compatibilidad.

Uso:
    python -m src.etiquetado.exportar DIRECTORIO_JSON [lote]
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from src.catalogo.conceptos import cargar_conceptos
from src.etiquetado.particion import leer_particion


def leer_documentos(directorio: Path) -> list[dict]:
    docs = []
    for ruta in sorted(Path(directorio).rglob("*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        cuerpo = d["data"] if isinstance(d.get("data"), dict) else d
        cuerpo = {**cuerpo, "vid": cuerpo.get("vid") or d.get("id") or ruta.stem}
        docs.append(cuerpo)
    return docs


def exportar(docs: list[dict], particion: dict[str, str], conceptos: set[str]) -> tuple[list[dict], dict]:
    filas, avisos = [], {"fuera_de_prueba": [], "competencias_desconocidas": {}, "vacias": []}
    for d in docs:
        vid = d["vid"]
        if particion.get(vid) != "test":
            avisos["fuera_de_prueba"].append(vid)
            continue
        comps = [c for c in d.get("competencias", []) if c in conceptos]
        desconocidas = [c for c in d.get("competencias", []) if c not in conceptos]
        if desconocidas:
            avisos["competencias_desconocidas"][vid] = desconocidas
        ninguna = bool(d.get("ninguna"))
        if not comps and not ninguna:
            avisos["vacias"].append(vid)
            continue
        filas.append({"vid": vid, "conceptos": ";".join(sorted(comps)), "ninguna": "si" if ninguna else "no",
                      "nota": d.get("nota", ""), "version_conceptos": d.get("version_conceptos", "")})
    prueba = {v for v, s in particion.items() if s == "test"}
    avisos["faltantes"] = sorted(prueba - {f["vid"] for f in filas})
    return sorted(filas, key=lambda f: f["vid"]), avisos


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if not args:
        print(__doc__)
        return 2
    directorio, lote = Path(args[0]), (args[1] if len(args) > 1 else "2026-2")
    raiz = Path(".")
    particion = leer_particion(raiz / f"data/etiquetado/particion_{lote}.csv")
    conceptos = set(cargar_conceptos(raiz)["conceptos"])
    filas, avisos = exportar(leer_documentos(directorio), particion, conceptos)
    salida = raiz / f"data/etiquetado/etiquetas_manuales_{lote}.csv"
    with open(salida, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["vid", "conceptos", "ninguna", "nota", "version_conceptos"])
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} vacantes etiquetadas -> {salida}")
    print(f"faltan {len(avisos['faltantes'])} de la muestra de prueba")
    for k in ("fuera_de_prueba", "vacias"):
        if avisos[k]:
            print(f"{k}: {avisos[k]}")
    if avisos["competencias_desconocidas"]:
        print(f"conceptos desconocidos (descartados): {avisos['competencias_desconocidas']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
