"""Nivel 1 del catálogo: conceptos que agrupan las herramientas (decisión D14).

El modelo, el vínculo asignatura–concepto y el recomendador trabajan con los
conceptos de data/catalogo/conceptos.yaml. Las herramientas de catalogo.yaml
son el detalle: las detectan los patrones y cada una pertenece exactamente a un
concepto.

Uso:
    python -m src.catalogo.conceptos     # valida y muestra la frecuencia por concepto en el lote
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

CAMPOS = ("etiqueta", "area", "curricular", "descripcion", "se_marca", "muestra", "herramientas")


def cargar_conceptos(raiz: Path) -> dict:
    """Lee conceptos.yaml y agrega su versión (hash del archivo)."""
    ruta = Path(raiz) / "data/catalogo/conceptos.yaml"
    crudo = ruta.read_bytes()
    datos = yaml.safe_load(crudo.decode("utf-8"))
    datos["version"] = hashlib.sha256(crudo).hexdigest()[:12]
    return datos


def validar(datos: dict, catalogo: dict) -> list[str]:
    """Errores de estructura: campos, áreas y que cada herramienta esté en exactamente un concepto."""
    errores = []
    areas = {a["id"] for a in datos.get("areas", [])}
    vistas: dict[str, str] = {}
    for slug, c in datos.get("conceptos", {}).items():
        faltan = [k for k in CAMPOS if k not in c]
        if faltan:
            errores.append(f"{slug}: faltan campos {faltan}")
            continue
        if c["area"] not in areas:
            errores.append(f"{slug}: área desconocida {c['area']!r}")
        if not c["herramientas"]:
            errores.append(f"{slug}: no agrupa ninguna herramienta")
        for h in c["herramientas"]:
            if h not in catalogo:
                errores.append(f"{slug}: la herramienta {h!r} no está en catalogo.yaml")
            elif h in vistas:
                errores.append(f"{h!r} está en {vistas[h]!r} y en {slug!r}")
            else:
                vistas[h] = slug
    sin_concepto = sorted(set(catalogo) - set(vistas))
    if sin_concepto:
        errores.append(f"herramientas sin concepto: {sin_concepto}")
    return errores


def concepto_de_herramienta(datos: dict) -> dict[str, str]:
    return {h: slug for slug, c in datos["conceptos"].items() for h in c["herramientas"]}


def conceptos_de(herramientas: set[str], datos: dict) -> set[str]:
    mapa = concepto_de_herramienta(datos)
    return {mapa[h] for h in herramientas if h in mapa}


def main(argv: list[str] | None = None) -> int:
    from src.catalogo.frecuencias import detectar
    from src.vacantes.texto import normalizar

    args = list(argv if argv is not None else sys.argv[1:])
    lote = (args or ["2026-2"])[0]
    raiz = Path(".")
    catalogo = yaml.safe_load((raiz / "data/catalogo/catalogo.yaml").read_text(encoding="utf-8"))
    datos = cargar_conceptos(raiz)
    errores = validar(datos, catalogo)
    if errores:
        print("conceptos.yaml no es válido:\n  " + "\n  ".join(errores))
        return 1
    for c in catalogo.values():
        c["_re"] = [re.compile(p) for p in c["patrones"]]
    with open(raiz / f"data/vacantes/vacantes_{lote}.csv", encoding="utf-8") as f:
        vacantes = list(csv.DictReader(f))
    cuenta = Counter()
    for v in vacantes:
        cuenta.update(conceptos_de(detectar(normalizar(f"{v['titulo_raw']} {v['texto']}"), catalogo), datos))
    print(f"conceptos.yaml versión {datos['version']}: {len(datos['conceptos'])} conceptos, "
          f"{len(catalogo)} herramientas, {len(vacantes)} vacantes")
    for slug, c in sorted(datos["conceptos"].items(), key=lambda x: -cuenta[x[0]]):
        marca = "" if c["curricular"] else "  (no curricular)"
        print(f"  {100 * cuenta[slug] / len(vacantes):5.1f} %  {c['etiqueta']}{marca}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
