"""Validaciones de la malla curricular, independientes de la fuente.

Sirven tanto al extractor del PDF como a la etapa `cargar_malla`, que puede
llamar a `validar_csv` antes de poblar la base de datos (ESPECIFICACION §7.1).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import networkx as nx
import yaml

COMPONENTES_AVANCE = {"fundamentacion", "disciplinar"}


@dataclass
class Hallazgo:
    """Resultado de una regla de validación."""

    nivel: str  # "error" invalida la malla; "aviso" exige revisión humana
    regla: str
    detalle: str

    def __str__(self) -> str:
        return f"[{self.nivel.upper()}] {self.regla}: {self.detalle}"


def _lista(valor: str | list | None) -> list[str]:
    if not valor:
        return []
    if isinstance(valor, list):
        return valor
    return [v for v in valor.split(";") if v]


def parsear_requisito_avance(valor: str | None) -> dict[str, float]:
    """'fundamentacion:1.0;disciplinar:0.7' -> {'fundamentacion': 1.0, ...}."""
    salida: dict[str, float] = {}
    for parte in _lista(valor):
        comp, _, frac = parte.partition(":")
        salida[comp] = float(frac)
    return salida


def construir_grafo(asignaturas: list[dict]) -> nx.DiGraph:
    """Grafo de prerrequisitos internos al plan (arista prerrequisito -> asignatura)."""
    g = nx.DiGraph()
    codigos = {a["codigo"] for a in asignaturas}
    for a in asignaturas:
        g.add_node(a["codigo"])
    for a in asignaturas:
        for p in _lista(a.get("prerrequisitos")):
            if p in codigos:
                g.add_edge(p, a["codigo"])
    return g


def validar_plan(
    asignaturas: list[dict],
    agrupaciones: dict[str, dict],
    creditos_totales: int | None = None,
    libre_eleccion: int | None = None,
) -> list[Hallazgo]:
    """Aplica todas las reglas. `asignaturas` usa las columnas del CSV."""
    h: list[Hallazgo] = []
    codigos = [a["codigo"] for a in asignaturas]
    conjunto = set(codigos)

    # 1. Códigos únicos
    repetidos = sorted({c for c in codigos if codigos.count(c) > 1})
    if repetidos:
        h.append(Hallazgo("error", "codigos_unicos", f"códigos repetidos: {repetidos}"))

    # 2. Créditos y campos obligatorios
    for a in asignaturas:
        if int(a["creditos"]) <= 0:
            h.append(Hallazgo("error", "creditos_positivos", f"{a['codigo']} tiene {a['creditos']} créditos"))
        if not a.get("nombre"):
            h.append(Hallazgo("error", "nombre_presente", f"{a['codigo']} sin nombre"))
        if a.get("tipologia") not in {
            "fundamentacion_obligatoria", "fundamentacion_optativa",
            "disciplinar_obligatoria", "disciplinar_optativa",
        }:
            h.append(Hallazgo("error", "tipologia_valida", f"{a['codigo']}: '{a.get('tipologia')}'"))

    # 3. Prerrequisitos: los internos deben existir; los externos se reportan
    for a in asignaturas:
        for p in _lista(a.get("prerrequisitos")):
            if p not in conjunto:
                h.append(Hallazgo("error", "prerrequisitos_existentes",
                                  f"{a['codigo']} exige {p}, que no está en el plan"))
            if p == a["codigo"]:
                h.append(Hallazgo("error", "prerrequisitos_existentes", f"{p} se exige a sí misma"))
        for p in _lista(a.get("prerrequisitos_externos")):
            h.append(Hallazgo("aviso", "prerrequisito_externo",
                              f"{a['codigo']} ({a['nombre']}) exige {p}, que no pertenece a este plan"))

    # 4. Requisitos por avance bien formados
    for a in asignaturas:
        for comp, frac in parsear_requisito_avance(a.get("requisito_avance")).items():
            if comp not in COMPONENTES_AVANCE or not 0 < frac <= 1:
                h.append(Hallazgo("error", "requisito_avance",
                                  f"{a['codigo']}: '{comp}:{frac}' no es válido"))

    # 5. Aciclicidad
    g = construir_grafo(asignaturas)
    if not nx.is_directed_acyclic_graph(g):
        ciclo = nx.find_cycle(g)
        h.append(Hallazgo("error", "grafo_aciclico", f"ciclo de prerrequisitos: {ciclo}"))

    # 6. Créditos por agrupación contra los totales publicados
    for slug, ag in agrupaciones.items():
        filas = [a for a in asignaturas if a["agrupacion"] == slug]
        obl = sum(int(a["creditos"]) for a in filas if a["obligatoria"] == "si")
        opt_disp = sum(int(a["creditos"]) for a in filas if a["obligatoria"] == "no")
        if ag.get("exigidos") is None:
            h.append(Hallazgo("error", "totales_agrupacion", f"{slug}: sin fila de CRÉDITOS"))
            continue
        if obl != ag["obligatorios"]:
            h.append(Hallazgo("error", "totales_agrupacion",
                              f"{slug}: las obligatorias suman {obl}, el PDF dice {ag['obligatorios']}"))
        if ag["obligatorios"] + ag["optativos"] != ag["exigidos"]:
            h.append(Hallazgo("error", "totales_agrupacion",
                              f"{slug}: obligatorios + optativos ≠ exigidos"))
        if opt_disp < ag["optativos"]:
            h.append(Hallazgo("error", "totales_agrupacion",
                              f"{slug}: hay {opt_disp} créditos optativos ofrecidos y se exigen {ag['optativos']}"))

    # 7. Total del plan
    if creditos_totales is not None and libre_eleccion is not None:
        exigidos = sum(ag["exigidos"] or 0 for ag in agrupaciones.values())
        if exigidos + libre_eleccion != creditos_totales:
            h.append(Hallazgo("error", "total_plan",
                              f"agrupaciones ({exigidos}) + libre elección ({libre_eleccion}) "
                              f"≠ total del plan ({creditos_totales})"))
    return h


def validar_csv(ruta_csv: str | Path, ruta_topes: str | Path) -> list[Hallazgo]:
    """Valida un `plan_sistemas.csv` ya generado, junto con su `topes.yaml`."""
    with open(ruta_csv, encoding="utf-8", newline="") as f:
        asignaturas = list(csv.DictReader(f))
    topes = yaml.safe_load(Path(ruta_topes).read_text(encoding="utf-8"))
    return validar_plan(
        asignaturas,
        topes["agrupaciones"],
        topes.get("creditos_totales_plan"),
        topes["topes_reglamento"].get("libre_eleccion"),
    )
