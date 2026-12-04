"""Pruebas del planificador con datos sintéticos de óptimo conocido (§11.1, test_planner)."""
from __future__ import annotations

from src.malla.rutas import Asignatura, Plan
from src.recomendador.creditos import estado_creditos
from src.recomendador.planificador import Entrada, Grupo, planificar
from src.recomendador.verificar import verificar
from src.scrapers.horario import Bloque

CFG = {"carga_max_creditos": 9, "carga_min_creditos": 3, "horizonte_extra": 1, "penalizacion_tiempo": 0.05,
       "exigir_cupos": False, "excedente_optativo_a_libre": True, "holgura_creditos": 2,
       "tiempo_limite_s": 20, "tiempo_determinista_etapa1": 10, "tiempo_determinista_etapa2": 5}


def _a(c, cr, obl, conds=(), agr="base", prog=True, avance=None, comp="disciplinar"):
    return Asignatura(c, f"Asignatura {c}", cr, "t", agr, comp, obl, list(conds), avance or {}, [], None, True, prog, 1)


def _plan() -> Plan:
    m = lambda *p: {"tipo": "M", "k": len(p), "asignaturas": list(p)}  # noqa: E731
    asig = {
        "O1": _a("O1", 3, True), "O2": _a("O2", 3, True, [m("O1")]), "O3": _a("O3", 3, True, [m("O2")]),
        "E1": _a("E1", 3, False, [m("O1")], agr="opt"),          # cubre sql (peso alto)
        "E2": _a("E2", 3, False, [m("O3")], agr="opt"),          # cubre nube, pero exige O3 antes
        "E3": _a("E3", 3, False, agr="opt"),                     # no cubre nada
        "E4": _a("E4", 3, False, agr="opt", prog=False),         # cubre redes, no ofertada en el periodo 1
        "TG": _a("TG", 3, True, agr="trabajo_de_grado", avance={"disciplinar": 0.5}),
    }
    agr = {"base": {"componente": "disciplinar", "exigidos": 9, "optativos": 0},
           "opt": {"componente": "disciplinar", "exigidos": 6, "optativos": 6},
           "trabajo_de_grado": {"componente": "disciplinar", "exigidos": 3, "optativos": 0}}
    return Plan(asig, agr, 0, {"disciplinar": 18})


def _grupos():
    return {
        "O1": [Grupo("O1", "1", "P", [Bloque(1, 480, 600)])],
        "E1": [Grupo("E1", "1", "P", [Bloque(1, 540, 660)]), Grupo("E1", "2", "P", [Bloque(2, 480, 600)])],
        "E3": [Grupo("E3", "1", "P", [Bloque(3, 480, 600)])],
    }


def _entrada(cursadas=frozenset(), pesos=None):
    return Entrada(rol="r", cursadas=set(cursadas), pesos=pesos or {"sql": 0.5, "nube": 0.3, "redes": 0.2},
                   cubre={"E1": {"sql"}, "E2": {"nube"}, "E4": {"redes"}}, grupos=_grupos())


def test_elige_las_optativas_de_mayor_peso_y_respeta_todo():
    plan, e = _plan(), _entrada()
    out = planificar(plan, e, CFG)
    tomadas = {a["codigo"] for s in out["semestres"] for a in s["asignaturas"]}
    # 6 créditos optativos: E1 (sql 0.5) y E2 (nube 0.3) ganan a E4 (redes 0.2); E3 no aporta nada
    assert {"E1", "E2"} <= tomadas and "E3" not in tomadas and "E4" not in tomadas
    assert out["cobertura"] == 0.8
    assert [f["nombre"] for f in out["competencias_faltantes"]] == ["redes"]
    assert not any(verificar(plan, out, set(), CFG).values())
    primero = out["semestres"][0]["asignaturas"]
    e1 = next((a for a in primero if a["codigo"] == "E1"), None)
    if e1:  # si E1 va en el periodo 1, debe tomar el grupo que no se cruza con O1
        assert e1["grupo"] == "2"
    assert out["semestres"][-1]["asignaturas"][-1]["codigo"] == "TG" or any(
        a["codigo"] == "TG" for a in out["semestres"][-1]["asignaturas"])


def test_no_ofertada_no_entra_al_periodo_1_y_cursadas_no_se_repiten():
    plan, e = _plan(), _entrada(cursadas={"O1", "O2", "O3"}, pesos={"redes": 1.0})
    out = planificar(plan, e, CFG)
    periodo = {a["codigo"]: s["indice"] for s in out["semestres"] for a in s["asignaturas"]}
    assert "E4" in periodo and periodo["E4"] >= 2   # aporta, pero no estaba ofertada: solo desde el periodo 2
    assert not {"O1", "O2", "O3"} & set(periodo)
    assert not any(verificar(plan, out, {"O1", "O2", "O3"}, CFG).values())


def test_estado_creditos_cuenta_excedente_como_libre():
    plan = _plan()
    plan.libre_eleccion = 3
    est = estado_creditos(plan, {"E1", "E2", "E3"}, libre_externos=0)
    assert est.optativos_pendientes == {"opt": 0} and est.excedente_optativo == 3 and est.libre_pendientes == 0
    est2 = estado_creditos(plan, {"E1", "E2", "E3"}, libre_externos=0, excedente_a_libre=False)
    assert est2.libre_pendientes == 3


def test_verificar_detecta_violaciones():
    plan = _plan()
    salida = {"semestres": [
        {"indice": 1, "firme": True, "creditos": 12, "creditos_libre_eleccion_externos": 0, "asignaturas": [
            {"codigo": "O2"}, {"codigo": "O1", "grupo": "1", "bloques": [{"dia": 1, "inicio": 480, "fin": 600}]},
            {"codigo": "E1", "grupo": "1", "bloques": [{"dia": 1, "inicio": 540, "fin": 660}]}, {"codigo": "TG"}]},
    ], "relajaciones": []}
    v = verificar(plan, salida, set(), CFG)
    assert v["prerrequisitos"] and v["cruces"] == ["O1 y E1"] and v["carga"] and v["obligatorias"]
    assert any("O2" in x for x in v["oferta_periodo_1"]) and v["avance"]


def _entrada_saturada(rel_e3: float):
    """Las obligatorias ya cubren el único concepto: solo la relevancia (D21) distingue entre optativas."""
    return Entrada(rol="r", cursadas=set(), pesos={"sql": 1.0},
                   cubre={"O1": {"sql"}, "E1": {"sql"}, "E2": {"sql"}, "E3": {"sql"}}, grupos=_grupos(),
                   relevancia={"E1": 0.30, "E2": 0.25, "E3": rel_e3})


def test_con_cobertura_saturada_elige_por_relevancia_y_respeta_la_libre_eleccion():
    plan = _plan()
    plan.libre_eleccion = 3
    cfg = CFG | {"peso_especializacion": 1.0, "relevancia_minima_libre": 0.25}
    out = planificar(plan, _entrada_saturada(0.01), cfg)
    tomadas = {a["codigo"]: a for s in out["semestres"] for a in s["asignaturas"]}
    # los 6 créditos optativos van a las dos de más relevancia; E3 (0,01) no supera ρ·máx y la libre elección queda libre
    assert {"E1", "E2"} <= set(tomadas) and "E3" not in tomadas
    assert sum(s["creditos_libre_eleccion_externos"] for s in out["semestres"]) == 3
    assert out["relevancia_optativas"] == 0.55 and tomadas["E1"]["relevancia_rol"] == 0.30
    assert "Especializa en" in tomadas["E1"]["justificacion"]
    # con relevancia suficiente, E3 sí se propone para los créditos de libre elección
    out2 = planificar(plan, _entrada_saturada(0.20), cfg)
    tomadas2 = {a["codigo"] for s in out2["semestres"] for a in s["asignaturas"]}
    assert {"E1", "E2", "E3"} <= tomadas2
    assert sum(s["creditos_libre_eleccion_externos"] for s in out2["semestres"]) == 0
    assert not any(verificar(plan, out2, set(), cfg).values())


def test_libre_eleccion_en_materias_reales_y_resumen_sia():
    from src.recomendador.planificador import bloques_libre
    assert bloques_libre(0) == [] and bloques_libre(5) == [3, 2] and bloques_libre(7) == [3, 4] and bloques_libre(12) == [3] * 4
    plan = _plan()
    plan.libre_eleccion = 5
    out = planificar(plan, _entrada(), CFG)
    assert all(s["creditos_libre_eleccion_externos"] != 1 for s in out["semestres"])
    assert not any(verificar(plan, out, set(), CFG).values())
    est = estado_creditos(plan, set(), sia={"disciplinar_optativa": 6, "libre_eleccion": 2})
    assert est.optativos_pendientes == {"opt": 0} and est.libre_pendientes == 3 and est.extra_componente == {"disciplinar": 6}
