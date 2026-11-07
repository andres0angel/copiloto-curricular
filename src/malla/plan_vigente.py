"""Plan vigente: une la malla publicada (PDF) con lo que el SIA aplica en el periodo.

Fuentes:
  - data/malla/plan_sistemas.csv: malla oficial publicada por la Facultad (julio de 2024):
    tipología, agrupación, componente, semestre sugerido, requisito de avance, equivalencias.
  - data/oferta/contenidos_<periodo>.csv y el detalle del SIA: asignaturas que el sistema de
    matrícula asocia hoy al plan 3534, cuáles están programadas, su descripción y los
    prerrequisitos que aplica al inscribir.

Reglas de unión (D16, docs/decisiones.md):
  1. Prerrequisitos: si el SIA publica el detalle de la asignatura, mandan los del SIA
     (es lo que se valida al inscribir, e incluye condiciones "una de" que la malla no
     expresa). Si no, los de la malla, todos conjuntivos (D10).
  2. Asignaturas de la malla que el SIA ya no asocia al plan: se conservan (son parte del
     plan publicado) pero quedan marcadas `en_sia=no`; no están ofertadas en el periodo.
  3. Optativas del SIA que no están en la malla: se agregan solo si están programadas en el
     periodo (así se conocen sus prerrequisitos). Su agrupación se deduce de la tipología.
  4. Se excluyen del plan las asignaturas de nivelación (idiomas, matemáticas básicas,
     lecto-escritura): no cuentan para los créditos exigidos.

Uso:
    python -m src.malla.plan_vigente
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import yaml

from src.scrapers.sia import parsear_detalle

RAIZ = Path(__file__).resolve().parents[2]
COLUMNAS = ["codigo", "nombre", "creditos", "tipologia", "agrupacion", "componente", "obligatoria",
            "semestre_sugerido", "requisito_avance", "equivalentes", "prerrequisitos", "fuente_prerrequisitos",
            "en_malla", "en_sia", "programada", "n_grupos", "descripcion"]
AGRUPACION_POR_TIPOLOGIA = {
    "disciplinar_optativa": ("tecnologias_de_aplicacion_y_desarrollo_profesional", "disciplinar"),
    "fundamentacion_optativa": ("ciencias_basicas", "fundamentacion"),
}


def _condiciones_malla(prerrequisitos: str) -> list[dict]:
    cods = [p for p in (prerrequisitos or "").split(";") if p]
    return [{"tipo": "M", "k": len(cods), "asignaturas": cods}] if cods else []


def construir_plan_vigente(raiz: Path, periodo: str, plan: str) -> tuple[list[dict], list[str]]:
    with open(raiz / "data/malla/plan_sistemas.csv", encoding="utf-8") as f:
        malla = {r["codigo"]: r for r in csv.DictReader(f)}
    with open(raiz / f"data/oferta/contenidos_{periodo}.csv", encoding="utf-8") as f:
        sia = {r["codigo"]: r for r in csv.DictReader(f)}
    det = json.loads((raiz / f"data/raw/sia/{periodo}/detalle_asignaturas_{plan}.json").read_text(encoding="utf-8"))
    detalles = {c: parsear_detalle(c, v["texto"]) for c, v in det["detalles"].items() if "texto" in v}
    notas: list[str] = []
    filas: list[dict] = []

    def condiciones(codigo: str) -> tuple[list[dict], str]:
        if codigo in detalles:
            conds = [{"tipo": c["tipo"], "k": c["k"], "asignaturas": [a["codigo"] for a in c["asignaturas"]]}
                     for c in detalles[codigo]["prerrequisitos"]]
            return conds, "sia"
        return _condiciones_malla(malla.get(codigo, {}).get("prerrequisitos", "")), "malla"

    for cod, m in malla.items():
        s = sia.get(cod)
        conds, fuente = condiciones(cod)
        if fuente == "sia" and _norm(conds) != _norm(_condiciones_malla(m["prerrequisitos"])):
            notas.append(f"{cod} {m['nombre']}: prerrequisitos de la malla {m['prerrequisitos'] or '—'} "
                         f"→ se usan los del SIA {_texto_condiciones(conds)}")
        if not s:
            notas.append(f"{cod} {m['nombre']}: está en la malla publicada pero el SIA no la asocia hoy al plan {plan}")
        filas.append({
            **{k: m[k] for k in ("codigo", "nombre", "creditos", "tipologia", "agrupacion", "componente", "obligatoria",
                                 "semestre_sugerido", "requisito_avance", "equivalentes")},
            "prerrequisitos": json.dumps(conds, ensure_ascii=False), "fuente_prerrequisitos": fuente,
            "en_malla": "si", "en_sia": "si" if s else "no",
            "programada": "si" if s and s["programada"] == "si" else "no",
            "n_grupos": s["n_grupos_habilitados"] if s else 0,
            "descripcion": s["descripcion"] if s else "",
        })
    for cod, s in sia.items():
        if cod in malla or s["tipologia"] not in AGRUPACION_POR_TIPOLOGIA:
            continue
        if s["programada"] != "si":
            notas.append(f"{cod} {s['nombre']}: optativa nueva del SIA, sin programar en {periodo}; "
                         "no se incluye (sus prerrequisitos no están publicados)")
            continue
        agrup, comp = AGRUPACION_POR_TIPOLOGIA[s["tipologia"]]
        conds, fuente = condiciones(cod)
        notas.append(f"{cod} {s['nombre']}: optativa nueva del SIA, programada en {periodo}; se agrega a {agrup}")
        filas.append({"codigo": cod, "nombre": s["nombre"], "creditos": s["creditos"], "tipologia": s["tipologia"],
                      "agrupacion": agrup, "componente": comp, "obligatoria": "no", "semestre_sugerido": "",
                      "requisito_avance": "", "equivalentes": "", "prerrequisitos": json.dumps(conds, ensure_ascii=False),
                      "fuente_prerrequisitos": fuente, "en_malla": "no", "en_sia": "si", "programada": "si",
                      "n_grupos": s["n_grupos_habilitados"], "descripcion": s["descripcion"]})
    # Modalidades de trabajo de grado que el SIA publica (equivalentes de 3007868)
    for cod in [e for f in filas for e in (f["equivalentes"] or "").split(";") if e]:
        if cod in sia and cod not in {f["codigo"] for f in filas}:
            s = sia[cod]
            filas.append({"codigo": cod, "nombre": s["nombre"], "creditos": s["creditos"], "tipologia": "trabajo_de_grado",
                          "agrupacion": "trabajo_de_grado", "componente": "disciplinar", "obligatoria": "no",
                          "semestre_sugerido": "", "requisito_avance": "", "equivalentes": "",
                          "prerrequisitos": json.dumps(condiciones(cod)[0], ensure_ascii=False),
                          "fuente_prerrequisitos": condiciones(cod)[1], "en_malla": "no", "en_sia": "si",
                          "programada": s["programada"], "n_grupos": s["n_grupos_habilitados"], "descripcion": s["descripcion"]})
    return filas, notas


def _norm(conds: list[dict]) -> set:
    """Forma comparable de unas condiciones: el orden de las asignaturas no importa."""
    return {(c["tipo"] if c["tipo"] != "Y" else "M", c["k"], frozenset(c["asignaturas"])) for c in conds}


def _texto_condiciones(conds: list[dict]) -> str:
    partes = []
    for c in conds:
        cods = ", ".join(c["asignaturas"])
        partes.append(f"[{cods}]" if c["k"] == len(c["asignaturas"]) else f"[{c['k']} de: {cods}]")
    return " y ".join(partes) or "—"


def main() -> int:
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    periodo, plan = cfg["periodo"], str(cfg["plan_codigo"])
    filas, notas = construir_plan_vigente(RAIZ, periodo, plan)
    salida = RAIZ / f"data/malla/plan_vigente_{periodo}.csv"
    with open(salida, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(filas)
    rep = RAIZ / f"data/malla/reporte_plan_vigente_{periodo}.md"
    rep.write_text(f"# Plan vigente {plan} — {periodo}\n\n{len(filas)} asignaturas "
                   f"({sum(f['programada'] == 'si' for f in filas)} programadas en {periodo}).\n\n"
                   "## Ajustes respecto de la malla publicada\n\n" + "\n".join(f"- {n}" for n in notas) + "\n",
                   encoding="utf-8")
    print(f"{len(filas)} asignaturas -> {salida}\n{len(notas)} ajustes -> {rep}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
