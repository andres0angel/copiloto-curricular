"""Tiempo de consulta (§4.1): lee los artefactos ya construidos y resuelve el plan.

No raspa, no llama a Gemini ni entrena (RF-17, D-3). Lo usan la interfaz, el
notebook y la validación de casos.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.malla.rutas import Plan, cargar_plan, compuertas
from src.recomendador.planificador import Entrada, Grupo, planificar
from src.scrapers.horario import Bloque


@dataclass
class Contexto:
    cfg: dict
    plan: Plan
    grupos: dict[str, list[Grupo]]
    pesos_rol: dict[str, dict[str, float]]          # rol -> concepto -> peso (todos los conceptos)
    frecuencia_rol: dict[str, dict[str, float]]
    total_rol: dict[str, int]
    herramientas_rol: dict[str, list[tuple[str, float]]]
    cubre: dict[str, set[str]]
    conceptos: dict
    umbral_vinculo: str
    fuentes: dict[str, str]
    margen: dict[str, dict[str, float]] = field(default_factory=dict)


def _leer(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cargar_contexto(raiz: Path, cfg: dict | None = None) -> Contexto:
    raiz = Path(raiz)
    cfg = cfg or yaml.safe_load((raiz / "config.yaml").read_text(encoding="utf-8"))
    periodo, lote = cfg["periodo"], cfg["lote"]
    plan = cargar_plan(raiz, periodo)
    grupos: dict[str, list[Grupo]] = {}
    for r in _leer(raiz / f"data/oferta/grupos_{periodo}.csv"):
        if r["habilitado"] != "si":
            continue
        bloques = [Bloque(*map(int, f.split("|"))) for f in r["franjas"].split(";") if f]
        cupos = int(r["cupos_disponibles"]) if r["cupos_disponibles"] not in ("", "None") else None
        grupos.setdefault(r["codigo"], []).append(
            Grupo(r["codigo"], r["numero"], r["profesor"], bloques, cupos, r["etiqueta"], r["aulas"]))
    pesos, frec, total = {}, {}, {}
    for r in _leer(raiz / f"data/mercado/rol_concepto_{lote}.csv"):
        pesos.setdefault(r["rol"], {})[r["concepto"]] = float(r["peso"])
        frec.setdefault(r["rol"], {})[r["concepto"]] = float(r["frecuencia"])
        total[r["rol"]] = int(r["total_rol"])
    herr: dict[str, list[tuple[str, float]]] = {}
    ruta_h = raiz / f"data/mercado/rol_herramienta_{lote}.csv"
    if ruta_h.exists():
        for r in _leer(ruta_h):
            herr.setdefault(r["rol"], []).append((r["herramienta"], float(r["frecuencia"])))
    cubre: dict[str, set[str]] = {}
    margen: dict[str, dict[str, float]] = {}      # asignatura -> concepto -> puntaje por encima del umbral
    from src.vinculo.vincular import umbral_vigente
    u, origen = umbral_vigente(raiz, cfg, periodo)
    filas_v = [r for r in _leer(raiz / f"data/vinculo/asignatura_concepto_{periodo}.csv") if r["cubre"] == "1"]
    # Un par vinculado solo por los patrones (D23) no tiene margen sobre el umbral: recibe el margen típico,
    # la mediana de los pares vinculados por similitud.
    por_sim = sorted(float(r["score"]) - u for r in filas_v if float(r["score"]) >= u)
    tipico = por_sim[len(por_sim) // 2] if por_sim else 0.0
    for r in filas_v:
        cubre.setdefault(r["asignatura"], set()).add(r["concepto"])
        mg = float(r["score"]) - u
        margen.setdefault(r["asignatura"], {})[r["concepto"]] = mg if mg >= 0 else tipico
    oferta = _leer(raiz / f"data/oferta/contenidos_{periodo}.csv")
    fuentes = {"periodo": periodo, "lote": lote,
               "fecha_captura_oferta": oferta[0]["fecha_captura"] if oferta else "",
               "fecha_captura_vacantes": _fecha_vacantes(raiz, lote)}
    return Contexto(cfg, plan, grupos, pesos, frec, total, herr, cubre, cargar_conceptos(raiz),
                    f"{u:.3f} ({origen})", fuentes, margen)


def _fecha_vacantes(raiz: Path, lote: str) -> str:
    try:
        filas = _leer(raiz / f"data/vacantes/vacantes_{lote}.csv")
        return max(r["fecha_captura"] for r in filas)[:10]
    except (FileNotFoundError, KeyError, ValueError):
        return ""


def pesos_curriculares(ctx: Contexto, rol: str) -> dict[str, float]:
    """Pesos del rol renormalizados sobre los conceptos que un curso puede enseñar (los curriculares)."""
    curric = {c for c, v in ctx.conceptos["conceptos"].items() if v["curricular"]}
    p = {c: w for c, w in ctx.pesos_rol[rol].items() if c in curric and w > 0}
    s = sum(p.values()) or 1.0
    return {c: w / s for c, w in p.items()}


def relevancia_rol(ctx: Contexto, rol: str) -> dict[str, float]:
    """Relevancia de cada asignatura para el rol (D21): Σ_c peso_c · (puntaje_ic − umbral)⁺."""
    pesos = pesos_curriculares(ctx, rol)
    return {i: sum(pesos.get(c, 0.0) * m for c, m in ms.items()) for i, ms in ctx.margen.items()}


def afinidad_rol(ctx: Contexto, rol: str) -> dict[str, tuple[float, list[str]]]:
    """Afinidad de cada asignatura del plan con el rol, obligatorias incluidas: (0–100, conceptos que la explican).

    Es la relevancia D21 reescalada: 100 = la asignatura del plan que más enseña de lo que pide el rol. Los
    conceptos son los del rol que la asignatura enseña según el vínculo calibrado, ordenados por su aporte.
    0 significa que ningún concepto del rol supera el umbral del vínculo en esa asignatura.
    """
    pesos = pesos_curriculares(ctx, rol)
    etiq = {c: v["etiqueta"] for c, v in ctx.conceptos["conceptos"].items()}
    excluir = ctx.cfg["planificador"].get("excluir_fuera_de_sia", True)
    A = ctx.plan.asignaturas
    aporte = {i: {c: pesos.get(c, 0.0) * mg for c, mg in ctx.margen.get(i, {}).items() if pesos.get(c, 0.0) > 0}
              for i in A if A[i].en_sia or not excluir}
    tope = max((sum(v.values()) for v in aporte.values()), default=0.0) or 1.0
    return {i: (100 * sum(v.values()) / tope, [etiq[c] for c, _ in sorted(v.items(), key=lambda x: -x[1])])
            for i, v in aporte.items()}


def recomendar(ctx: Contexto, rol: str, cursadas: set[str], libre_externos: int = 0,
               creditos_sia: dict[str, int] | None = None, **ajustes) -> dict:
    """Plan para un rol y un avance. `ajustes` sobrescribe claves de planificador (carga_max_creditos, …)."""
    cfg = {**ctx.cfg["planificador"], **{k: v for k, v in ajustes.items() if v is not None}}
    pesos = pesos_curriculares(ctx, rol)
    etiquetas = {c: v["etiqueta"] for c, v in ctx.conceptos["conceptos"].items()}
    relevancia = relevancia_rol(ctx, rol)
    e = Entrada(rol=rol, cursadas=set(cursadas), pesos=pesos, cubre=ctx.cubre, grupos=ctx.grupos,
                libre_externos=int(libre_externos), etiquetas=etiquetas, relevancia=relevancia,
                creditos_sia=creditos_sia)
    out = planificar(ctx.plan, e, cfg)
    out["no_curriculares"] = [{"nombre": c, "etiqueta": etiquetas[c], "frecuencia": ctx.frecuencia_rol[rol].get(c, 0)}
                              for c, v in ctx.conceptos["conceptos"].items() if not v["curricular"]]
    out["compuertas_pendientes"] = [(c, ctx.plan.asignaturas[c].nombre, n) for c, n in compuertas(ctx.plan, 30)
                                    if c not in cursadas][:10]
    out["fuentes"] = ctx.fuentes | {"umbral_vinculo": ctx.umbral_vinculo, "vacantes_del_rol": ctx.total_rol.get(rol, 0)}
    return out


def cursadas_hasta_semestre(plan: Plan, semestre: int) -> set[str]:
    """Avance típico: todas las obligatorias de la malla sugerida hasta el semestre dado."""
    return {c for c, a in plan.asignaturas.items() if a.semestre_sugerido and a.semestre_sugerido <= semestre}
