"""Créditos pendientes por agrupación y de libre elección (RF-12, §9.13).

Reglas del plan (data/malla/topes.yaml, D9):
  - cada agrupación exige unos créditos: los de sus obligatorias más unos optativos;
  - libre elección exige 32 créditos;
  - los créditos optativos aprobados por encima de lo exigido en su agrupación se
    contabilizan como libre elección (supuesto declarado, D17; se desactiva con
    planificador.excedente_optativo_a_libre: false. Sin él, los casos de validación no cambian).
"""
from __future__ import annotations

from dataclasses import dataclass

from src.malla.rutas import Plan


@dataclass
class EstadoCreditos:
    optativos_exigidos: dict[str, int]      # por agrupación
    optativos_aprobados: dict[str, int]
    optativos_pendientes: dict[str, int]
    libre_exigidos: int
    libre_aprobados: int                    # cursos externos al plan + excedente optativo
    libre_pendientes: int
    excedente_optativo: int
    extra_componente: dict[str, int] = None   # créditos optativos que da el SIA y no salen de materias marcadas

    def por_componente(self, plan: Plan) -> dict[str, int]:
        out: dict[str, int] = {}
        for g, n in self.optativos_pendientes.items():
            comp = plan.agrupaciones[g]["componente"]
            out[comp] = out.get(comp, 0) + n
        return out


def estado_creditos(plan: Plan, cursadas: set[str], libre_externos: int = 0,
                    excedente_a_libre: bool = True, sia: dict[str, int] | None = None) -> EstadoCreditos:
    """`sia`: resumen de créditos aprobados del SIA por tipología ("fundamentacion_optativa",
    "disciplinar_optativa", "libre_eleccion"). Si se da, manda sobre lo que se deduce de las materias
    marcadas, porque el SIA ya cuenta cursos de otros programas y traslada el excedente a libre elección."""
    exigidos = {g: int(d["optativos"]) for g, d in plan.agrupaciones.items() if int(d["optativos"]) > 0}
    aprobados = {g: 0 for g in exigidos}
    for c in cursadas:
        a = plan.asignaturas.get(c)
        if a and not a.obligatoria and a.agrupacion in aprobados:
            aprobados[a.agrupacion] += a.creditos
    sia = {k: int(v) for k, v in (sia or {}).items() if v is not None}
    extra: dict[str, int] = {}
    for g in exigidos:                       # en este plan hay una sola agrupación optativa por componente
        comp = plan.agrupaciones[g]["componente"]
        if f"{comp}_optativa" in sia:
            extra[comp] = extra.get(comp, 0) + max(0, sia[f"{comp}_optativa"] - aprobados[g])
            aprobados[g] = sia[f"{comp}_optativa"]
    pendientes = {g: max(0, exigidos[g] - aprobados[g]) for g in exigidos}
    excedente = sum(max(0, aprobados[g] - exigidos[g]) for g in exigidos) if excedente_a_libre else 0
    libre_aprob = int(libre_externos) + excedente
    if "libre_eleccion" in sia:
        excedente, libre_aprob = 0, sia["libre_eleccion"]
    return EstadoCreditos(exigidos, aprobados, pendientes, plan.libre_eleccion, libre_aprob,
                          max(0, plan.libre_eleccion - libre_aprob), excedente, extra)
