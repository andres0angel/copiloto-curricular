"""Validación del sistema con 10 casos de estudiante (§11.2, tarea 7.2).

Cada caso combina un rol y un avance distinto. Para cada uno se resuelve el plan
y se verifica de forma independiente (src/recomendador/verificar.py) que respeta
prerrequisitos, requisitos de avance, créditos por tipología, carga por periodo,
oferta y ausencia de cruces en el periodo 1, y que el trabajo de grado cierra.

Además mide la sensibilidad al rol (D21): un mismo estudiante (obligatorias hasta el semestre 5, carga 18)
pide un plan para cada uno de los seis roles, con el término de especialización (β de la configuración) y
sin él (β = 0, solo cobertura). Se compara qué optativas elige cada rol con el índice de Jaccard.

Salidas: data/validacion/casos_<periodo>.json, data/validacion/sensibilidad_rol_<periodo>.json
y docs/validacion_casos.md

Uso:
    python scripts/validar_casos.py
"""
from __future__ import annotations

import json
from itertools import combinations
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.recomendador.servicio import (cargar_contexto, cursadas_hasta_semestre, pesos_curriculares,  # noqa: E402
                                      recomendar, relevancia_rol)
from src.recomendador.verificar import verificar  # noqa: E402

CASOS = [
    # (id, rol, obligatorias hasta el semestre, optativas ya aprobadas, libre elección aprobada, carga máxima)
    ("C01", "analista_de_datos", 4, [], 0, 18),
    ("C02", "analista_de_datos", 7, ["3006915", "3007311"], 9, 18),
    ("C03", "desarrollador_backend", 5, [], 3, 18),
    ("C04", "desarrollador_backend", 8, ["3011019", "3007848"], 12, 15),
    ("C05", "ingeniero_de_datos", 6, ["3006927"], 6, 18),
    ("C06", "desarrollador_frontend", 5, [], 0, 18),
    ("C07", "ingeniero_de_machine_learning", 6, ["3009137"], 6, 18),
    ("C08", "ingeniero_de_machine_learning", 3, [], 0, 20),
    ("C09", "desarrollador_full_stack", 7, ["3011034"], 15, 18),
    ("C10", "desarrollador_full_stack", 0, [], 0, 18),
]


def main() -> int:
    ctx = cargar_contexto(RAIZ)
    resultados = []
    for cid, rol, sem, optativas, libre, carga in CASOS:
        cursadas = cursadas_hasta_semestre(ctx.plan, sem) | set(optativas)
        t = time.time()
        out = recomendar(ctx, rol, cursadas, libre, carga_max_creditos=carga)
        seg = time.time() - t
        cfg = {**ctx.cfg["planificador"], "carga_max_creditos": carga}
        viol = verificar(ctx.plan, out, cursadas, cfg, libre)
        # cobertura que dan, sin elegir nada, lo ya cursado y las obligatorias pendientes (todas entran al plan)
        pesos = pesos_curriculares(ctx, rol)
        fijas = cursadas | {i for i, a in ctx.plan.asignaturas.items() if a.obligatoria}
        tocados = {c for i in fijas for c in ctx.cubre.get(i, set())}
        cob_fija = sum(w for c, w in pesos.items() if c in tocados) / (sum(pesos.values()) or 1.0)
        resultados.append({"caso": cid, "rol": rol, "avance_semestre": sem, "optativas_aprobadas": optativas,
                           "cobertura_sin_optativas": round(cob_fija, 4),
                           "libre_aprobada": libre, "carga_max": carga, "n_cursadas": len(cursadas),
                           "h_min": out["h_min"], "semestres": out["horizonte_usado"], "cobertura": out["cobertura"],
                           "segundos": round(seg, 1), "estado": out["estado_solver"], "relajaciones": out["relajaciones"],
                           "violaciones": viol, "cumple": not any(viol.values()), "plan": out})
        print(f"{cid} {rol:30s} sem≤{sem:2d}  H={out['horizonte_usado']}  cobertura={out['cobertura']:.0%}  "
              f"{seg:4.1f} s  {'OK' if resultados[-1]['cumple'] else 'VIOLA: ' + str({k: x for k, x in viol.items() if x})}")
    carpeta = RAIZ / "data/validacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    periodo = ctx.cfg["periodo"]
    (carpeta / f"casos_{periodo}.json").write_text(json.dumps(resultados, indent=1, ensure_ascii=False), encoding="utf-8")
    sens = sensibilidad_rol(ctx)
    sens["robustez_d17"] = robustez_d17(ctx, resultados)
    (carpeta / f"sensibilidad_rol_{periodo}.json").write_text(json.dumps(sens, indent=1, ensure_ascii=False), encoding="utf-8")
    r17 = sens["robustez_d17"]
    print(f"Sin la regla D17: {r17['iguales_en_semestres']} de {len(r17['casos'])} casos con los mismos semestres, "
          f"{r17['cumplen']} cumplen todo; diferencia máxima de relevancia {r17['max_dif_relevancia']:.4f}")
    for nombre, d in sens["variantes"].items():
        print(f"Sensibilidad al rol ({nombre}): Jaccard medio entre roles {d['jaccard_medio']:.2f} "
              f"(mín. {d['jaccard_min']:.2f}, máx. {d['jaccard_max']:.2f})")
    (RAIZ / "docs/validacion_casos.md").write_text(informe(resultados, ctx), encoding="utf-8")
    return 0 if all(r["cumple"] for r in resultados) else 1


SEMESTRE_SENSIBILIDAD = 5


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def sensibilidad_rol(ctx) -> dict:
    """Mismo avance, los seis roles; con el término de especialización (β de la configuración) y sin él (β = 0)."""
    cursadas = cursadas_hasta_semestre(ctx.plan, SEMESTRE_SENSIBILIDAD)
    beta = float(ctx.cfg["planificador"].get("peso_especializacion", 1.0))
    rel = {r: relevancia_rol(ctx, r) for r in ctx.cfg["roles_objetivo"]}
    variantes = {}
    for nombre, b in (("con_especializacion", beta), ("solo_cobertura", 0.0)):
        roles = {}
        for rol in ctx.cfg["roles_objetivo"]:
            out = recomendar(ctx, rol, cursadas, 0, peso_especializacion=b)
            opts = [a for s in out["semestres"] for a in s["asignaturas"] if not a["obligatoria"]]
            roles[rol] = {"cobertura": out["cobertura"], "relevancia_optativas": out["relevancia_optativas"],
                          "semestres": out["horizonte_usado"], "segundos": out["segundos_solver"],
                          "libre_externa": sum(s["creditos_libre_eleccion_externos"] for s in out["semestres"]),
                          "optativas": sorted(({"codigo": a["codigo"], "nombre": a["nombre"], "creditos": a["creditos"],
                                                "tipologia": a["tipologia"], "relevancia": a["relevancia_rol"]} for a in opts),
                                              key=lambda a: -a["relevancia"])}
        conj = {r: {a["codigo"] for a in d["optativas"]} for r, d in roles.items()}
        pares = {f"{a}|{b}": round(_jaccard(conj[a], conj[b]), 3) for a, b in combinations(conj, 2)}
        # cruzada[r][s]: relevancia para el rol r de las optativas que se eligieron para el rol s
        cruzada = {r: {s: round(sum(rel[r].get(i, 0.0) for i in conj[s]), 4) for s in conj} for r in conj}
        variantes[nombre] = {"beta": b, "roles": roles, "jaccard": pares, "relevancia_cruzada": cruzada,
                             "jaccard_medio": round(sum(pares.values()) / len(pares), 3),
                             "jaccard_min": min(pares.values()), "jaccard_max": max(pares.values())}
    return {"semestre": SEMESTRE_SENSIBILIDAD, "carga_max": ctx.cfg["planificador"]["carga_max_creditos"],
            "variantes": variantes}


def robustez_d17(ctx, resultados: list[dict]) -> dict:
    """Repite los diez casos sin la regla D17 (el excedente optativo no cuenta como libre elección)."""
    casos = []
    for (cid, rol, sem, optativas, libre, carga), r in zip(CASOS, resultados):
        cursadas = cursadas_hasta_semestre(ctx.plan, sem) | set(optativas)
        out = recomendar(ctx, rol, cursadas, libre, carga_max_creditos=carga, excedente_optativo_a_libre=False)
        cfg = {**ctx.cfg["planificador"], "carga_max_creditos": carga, "excedente_optativo_a_libre": False}
        viol = verificar(ctx.plan, out, cursadas, cfg, libre)
        casos.append({"caso": cid, "semestres_con": r["semestres"], "semestres_sin": out["horizonte_usado"],
                      "excedente_usado_con": r["plan"]["creditos_por_tipologia"]["libre_eleccion"]["planeados_con_optativas_extra"],
                      "relevancia_con": r["plan"]["relevancia_optativas"], "relevancia_sin": out["relevancia_optativas"],
                      "cumple_sin": not any(viol.values())})
    return {"casos": casos,
            "iguales_en_semestres": sum(c["semestres_con"] == c["semestres_sin"] for c in casos),
            "cumplen": sum(c["cumple_sin"] for c in casos),
            "max_dif_relevancia": round(max(abs(c["relevancia_con"] - c["relevancia_sin"]) for c in casos), 4)}


def informe(res: list[dict], ctx) -> str:
    reglas = list(res[0]["violaciones"])
    lin = ["# Validación del sistema: 10 casos de estudiante", "",
           "Generado por `scripts/validar_casos.py`. Cada plan se verifica con reglas escritas aparte del "
           "modelo de optimización (`src/recomendador/verificar.py`).", "",
           "| Caso | Rol | Avance | H_min | Semestres | Cobertura | Relevancia ×100 | Tiempo (s) | " + " | ".join(reglas) + " |",
           "|---|---|---|---|---|---|---|---|" + "---|" * len(reglas)]
    for r in res:
        marcas = " | ".join("✔" if not r["violaciones"][k] else f"✘ ({len(r['violaciones'][k])})" for k in reglas)
        lin.append(f"| {r['caso']} | {r['rol'].replace('_', ' ')} | sem. ≤ {r['avance_semestre']}"
                   f"{' + ' + str(len(r['optativas_aprobadas'])) + ' opt.' if r['optativas_aprobadas'] else ''} | "
                   f"{r['h_min']} | {r['semestres']} | {r['cobertura']:.0%} | {r['plan']['relevancia_optativas'] * 100:.1f} | "
                   f"{r['segundos']} | {marcas} |")
    for r in res[:2]:
        lin += ["", f"## Caso {r['caso']} en detalle — {r['rol'].replace('_', ' ')}", "",
                r["plan"]["justificacion"], ""]
        for s in r["plan"]["semestres"]:
            lin.append(f"**Semestre {s['indice']}** ({'firme' if s['firme'] else 'tentativo'}, {s['creditos']} créditos)")
            for a in s["asignaturas"]:
                hor = f" — grupo {a['grupo']}: {a['horario_texto']}" if a.get("grupo") else ""
                lin.append(f"- {a['nombre']} ({a['codigo']}, {a['creditos']} cr){hor}. {a['justificacion']}")
            if s["creditos_libre_eleccion_externos"]:
                lin.append(f"- Libre elección a escoger: {s['creditos_libre_eleccion_externos']} créditos")
            lin.append("")
        if r["plan"]["competencias_faltantes"]:
            lin.append("Conceptos sin cubrir: " + "; ".join(
                f"{f['etiqueta']} ({f['peso']:.1%})" for f in r["plan"]["competencias_faltantes"]))
    return "\n".join(lin) + "\n"


if __name__ == "__main__":
    sys.exit(main())
