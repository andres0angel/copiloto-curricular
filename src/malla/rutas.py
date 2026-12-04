"""Grafo de prerrequisitos, asignaturas compuerta y ruta mínima de graduación (RF-01, RF-02).

Trabaja sobre el plan vigente (data/malla/plan_vigente_<periodo>.csv), cuyos
prerrequisitos son condiciones "k de estas asignaturas" (D16):
  - tipo M: deben estar aprobadas antes de inscribir;
  - tipos E, O, Y: basta con cursarlas antes o en el mismo periodo.

H_min (§9.2): mínimo práctico de periodos para graduarse. Se calcula con una
programación por niveles: en cada periodo se inscriben las obligatorias
disponibles, primero las que más asignaturas desbloquean (compuertas), y la
capacidad sobrante se llena con créditos optativos y de libre elección, que
también cuentan para los requisitos de avance. Es una cota práctica, no un
óptimo garantizado; el planificador busca el óptimo dentro de H_min + holgura.
"""
from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import networkx as nx
import yaml

from src.malla.validar import parsear_requisito_avance


@dataclass
class Asignatura:
    codigo: str
    nombre: str
    creditos: int
    tipologia: str
    agrupacion: str
    componente: str
    obligatoria: bool
    condiciones: list[dict]
    requisito_avance: dict[str, float]
    equivalentes: list[str]
    semestre_sugerido: int | None
    en_sia: bool
    programada: bool
    n_grupos: int
    descripcion: str = ""


@dataclass
class Plan:
    asignaturas: dict[str, Asignatura]
    agrupaciones: dict[str, dict]
    libre_eleccion: int
    exigidos_componente: dict[str, int] = field(default_factory=dict)

    @property
    def obligatorias(self) -> list[str]:
        return [c for c, a in self.asignaturas.items() if a.obligatoria]


def cargar_plan(raiz: Path, periodo: str) -> Plan:
    raiz = Path(raiz)
    topes = yaml.safe_load((raiz / "data/malla/topes.yaml").read_text(encoding="utf-8"))
    asign = {}
    with open(raiz / f"data/malla/plan_vigente_{periodo}.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            asign[r["codigo"]] = Asignatura(
                codigo=r["codigo"], nombre=r["nombre"], creditos=int(r["creditos"]), tipologia=r["tipologia"],
                agrupacion=r["agrupacion"], componente=r["componente"], obligatoria=r["obligatoria"] == "si",
                condiciones=json.loads(r["prerrequisitos"] or "[]"),
                requisito_avance=parsear_requisito_avance(r["requisito_avance"]),
                equivalentes=[e for e in (r["equivalentes"] or "").split(";") if e],
                semestre_sugerido=int(r["semestre_sugerido"]) if r["semestre_sugerido"] else None,
                en_sia=r["en_sia"] == "si", programada=r["programada"] == "si", n_grupos=int(r["n_grupos"] or 0),
                descripcion=r.get("descripcion", ""))
    agr = topes["agrupaciones"]
    exig: dict[str, int] = {}
    for g in agr.values():
        exig[g["componente"]] = exig.get(g["componente"], 0) + int(g["exigidos"])
    return Plan(asign, agr, int(topes["topes_reglamento"]["libre_eleccion"]), exig)


def construir_grafo(plan: Plan) -> nx.DiGraph:
    """Arista prerrequisito -> asignatura por cada asignatura del plan citada en una condición."""
    g = nx.DiGraph()
    for c, a in plan.asignaturas.items():
        g.add_node(c, nombre=a.nombre, creditos=a.creditos, tipologia=a.tipologia, agrupacion=a.agrupacion)
    for c, a in plan.asignaturas.items():
        for cond in a.condiciones:
            for p in cond["asignaturas"]:
                if p in plan.asignaturas:
                    g.add_edge(p, c, tipo=cond["tipo"])
    if not nx.is_directed_acyclic_graph(g):
        raise ValueError(f"Los prerrequisitos forman un ciclo: {nx.find_cycle(g)}")
    return g


def condiciones_cumplidas(a: Asignatura, aprobadas: set[str], simultaneas: set[str] = frozenset()) -> bool:
    for cond in a.condiciones:
        base = aprobadas if cond["tipo"] == "M" else aprobadas | simultaneas
        if sum(p in base for p in cond["asignaturas"]) < cond["k"]:
            return False
    return True


def elegibles(plan: Plan, cursadas: set[str]) -> set[str]:
    return {c for c, a in plan.asignaturas.items() if c not in cursadas and condiciones_cumplidas(a, cursadas)}


def compuertas(plan: Plan, top_n: int = 10) -> list[tuple[str, int]]:
    g = construir_grafo(plan)
    ranking = sorted(((c, len(nx.descendants(g, c))) for c in g.nodes), key=lambda x: (-x[1], x[0]))
    return ranking[:top_n]


def creditos_por_componente(plan: Plan, cursadas: set[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in cursadas:
        a = plan.asignaturas.get(c)
        if a:
            out[a.componente] = out.get(a.componente, 0) + a.creditos
    return out


def trabajo_de_grado_cumplido(plan: Plan, cursadas: set[str]) -> bool:
    tg = [a for a in plan.asignaturas.values() if a.agrupacion == "trabajo_de_grado" and a.obligatoria]
    return any(a.codigo in cursadas or set(a.equivalentes) & cursadas for a in tg)


def obligatorias_pendientes(plan: Plan, cursadas: set[str]) -> list[str]:
    pend = []
    for c in plan.obligatorias:
        a = plan.asignaturas[c]
        if c in cursadas:
            continue
        if a.agrupacion == "trabajo_de_grado" and trabajo_de_grado_cumplido(plan, cursadas):
            continue
        pend.append(c)
    return pend


def avance_cumplido(a: Asignatura, plan: Plan, creditos_comp: dict[str, float]) -> bool:
    return all(creditos_comp.get(comp, 0) >= frac * plan.exigidos_componente.get(comp, 0) - 1e-9
               for comp, frac in a.requisito_avance.items())


def h_min(plan: Plan, cursadas: set[str], carga_max: int, optativos_pendientes: dict[str, int],
          libre_pendiente: int, max_periodos: int = 20, extra_componente: dict[str, int] | None = None) -> int:
    """Mínimo práctico de periodos (ver docstring del módulo). Lanza ValueError si hay un bloqueo."""
    g = construir_grafo(plan)
    descend = {c: len(nx.descendants(g, c)) for c in g.nodes}
    pendientes = set(obligatorias_pendientes(plan, cursadas))
    aprobadas = set(cursadas)
    comp = {k: float(v) for k, v in creditos_por_componente(plan, cursadas).items()}
    for k, v in (extra_componente or {}).items():      # créditos optativos aprobados según el SIA
        comp[k] = comp.get(k, 0.0) + v
    relleno = {"fundamentacion": optativos_pendientes.get("fundamentacion", 0),
               "disciplinar": optativos_pendientes.get("disciplinar", 0), "libre": libre_pendiente}
    total_restante = sum(plan.asignaturas[c].creditos for c in pendientes) + sum(relleno.values())
    cota = math.ceil(total_restante / carga_max) if total_restante else 0
    h = 0
    while pendientes or any(relleno.values()):
        h += 1
        if h > max_periodos:
            raise ValueError("No se puede completar el plan: revisar prerrequisitos o requisitos de avance")
        carga, elegidas = 0, []
        cambio = True
        while cambio:  # segunda pasada: las de tipo E/O/Y pueden ir con su prerrequisito en el mismo periodo
            cambio = False
            disp = [c for c in pendientes - set(elegidas)
                    if condiciones_cumplidas(plan.asignaturas[c], aprobadas, set(elegidas))
                    and avance_cumplido(plan.asignaturas[c], plan, comp)]
            disp.sort(key=lambda c: (-descend.get(c, 0), plan.asignaturas[c].semestre_sugerido or 99, c))
            for c in disp:
                cr = plan.asignaturas[c].creditos
                if carga + cr <= carga_max:
                    elegidas.append(c)
                    carga += cr
                    cambio = True
        for k in ("fundamentacion", "disciplinar", "libre"):  # el sobrante se llena con optativos y libre elección
            usar = min(relleno[k], carga_max - carga)
            relleno[k] -= usar
            carga += usar
            if k != "libre":
                comp[k] = comp.get(k, 0) + usar
        if not elegidas and carga == 0:
            raise ValueError(f"Bloqueo de prerrequisitos: ninguna de {sorted(pendientes)} es inscribible")
        for c in elegidas:
            a = plan.asignaturas[c]
            comp[a.componente] = comp.get(a.componente, 0) + a.creditos
        aprobadas |= set(elegidas)
        pendientes -= set(elegidas)
    return max(h, cota)
