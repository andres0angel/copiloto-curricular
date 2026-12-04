"""Verificación independiente de un plan (§11.2): no reutiliza el modelo del solver.

Recorre la salida del planificador y comprueba, con reglas escritas aparte, que se
cumplen las restricciones del plan de estudios. Lo usan las pruebas y la validación
de los 10 casos.
"""
from __future__ import annotations

from src.malla.rutas import Plan, creditos_por_componente, obligatorias_pendientes
from src.recomendador.creditos import estado_creditos
from src.scrapers.horario import Bloque, grupos_se_cruzan


def verificar(plan: Plan, salida: dict, cursadas: set[str], cfg: dict, libre_externos: int = 0,
              sia: dict[str, int] | None = None) -> dict[str, list[str]]:
    """Devuelve {regla: [violaciones]}; listas vacías = cumple."""
    A = plan.asignaturas
    v: dict[str, list[str]] = {k: [] for k in ("obligatorias", "duplicadas", "prerrequisitos", "avance", "creditos",
                                               "carga", "oferta_periodo_1", "cruces", "trabajo_de_grado")}
    periodo_de: dict[str, int] = {}
    for s in salida["semestres"]:
        for a in s["asignaturas"]:
            if a["codigo"] in periodo_de or a["codigo"] in cursadas:
                v["duplicadas"].append(a["codigo"])
            periodo_de[a["codigo"]] = s["indice"]
    for c in obligatorias_pendientes(plan, cursadas):
        if c not in periodo_de:
            v["obligatorias"].append(f"{c} {A[c].nombre} no está en el plan")
    for c, t in periodo_de.items():
        for cond in A[c].condiciones:
            ok = 0
            for p in cond["asignaturas"]:
                if p in cursadas:
                    ok += 1
                elif p in periodo_de and (periodo_de[p] < t or (cond["tipo"] != "M" and periodo_de[p] <= t)):
                    ok += 1
            if ok < cond["k"]:
                v["prerrequisitos"].append(f"{c} en el periodo {t}: faltan {cond['k'] - ok} de {cond['asignaturas']}")
    base = creditos_por_componente(plan, cursadas)
    for k, x in (estado_creditos(plan, cursadas, libre_externos, cfg.get("excedente_optativo_a_libre", True), sia)
                 .extra_componente or {}).items():
        base[k] = base.get(k, 0) + x
    for c, t in periodo_de.items():
        for comp, frac in A[c].requisito_avance.items():
            antes = base.get(comp, 0) + sum(A[j].creditos for j, tj in periodo_de.items()
                                            if tj < t and A[j].componente == comp)
            exigido = round(frac * plan.exigidos_componente.get(comp, 0))
            if antes < exigido:
                v["avance"].append(f"{c} en el periodo {t}: {antes} créditos de {comp}, exige {exigido}")
    est = estado_creditos(plan, cursadas, libre_externos, cfg.get("excedente_optativo_a_libre", True), sia)
    exceso = 0
    for g, pend in est.optativos_pendientes.items():
        hecho = sum(A[c].creditos for c in periodo_de if A[c].agrupacion == g and not A[c].obligatoria)
        if hecho < pend:
            v["creditos"].append(f"{g}: {hecho} de {pend} créditos optativos")
        exceso += max(0, hecho - pend)
    libre = sum(s["creditos_libre_eleccion_externos"] for s in salida["semestres"])
    libre += exceso if cfg.get("excedente_optativo_a_libre", True) else 0
    if libre < est.libre_pendientes:
        v["creditos"].append(f"libre elección: {libre} de {est.libre_pendientes}")
    for s_ in salida["semestres"]:
        if s_["creditos_libre_eleccion_externos"] == 1:
            v["creditos"].append(f"periodo {s_['indice']}: 1 crédito suelto de libre elección")
    usados = salida["semestres"]
    for k, s in enumerate(usados):
        if s["creditos"] > int(cfg["carga_max_creditos"]):
            v["carga"].append(f"periodo {s['indice']}: {s['creditos']} > máximo")
        if k < len(usados) - 1 and s["creditos"] < int(cfg["carga_min_creditos"]) and not salida.get("relajaciones"):
            v["carga"].append(f"periodo {s['indice']}: {s['creditos']} < mínimo")
    if usados:
        primero = usados[0]["asignaturas"]
        relajada_oferta = any("oferta" in r for r in salida.get("relajaciones", []))
        for a in primero:
            if not relajada_oferta and (not A[a["codigo"]].programada or "grupo" not in a):
                v["oferta_periodo_1"].append(f"{a['codigo']} sin oferta o sin grupo")
        con_bloques = [(a["codigo"], [Bloque(b["dia"], b["inicio"], b["fin"]) for b in a.get("bloques", [])])
                       for a in primero]
        for i in range(len(con_bloques)):
            for j in range(i + 1, len(con_bloques)):
                if grupos_se_cruzan(con_bloques[i][1], con_bloques[j][1]):
                    v["cruces"].append(f"{con_bloques[i][0]} y {con_bloques[j][0]}")
    ultimo = usados[-1]["indice"] if usados else 0
    for c, t in periodo_de.items():
        if A[c].agrupacion == "trabajo_de_grado" and A[c].obligatoria and t != ultimo:
            v["trabajo_de_grado"].append(f"{c} en el periodo {t}, el último es {ultimo}")
    return v
