"""Planificador multiperiodo por programación entera (RF-13 a RF-16, §9.14).

Decide qué asignatura cursar en qué periodo hasta graduarse, maximizando la
cobertura ponderada de los conceptos que el mercado pide para el rol objetivo,
con una leve penalización por cada periodo usado (D-2). Ningún modelo de
lenguaje interviene: cada recomendación se explica por pesos y restricciones (D-3).

Se resuelve con OR-Tools CP-SAT (un solo hilo y semilla fija: resultados reproducibles).

Conjuntos y variables
    P      asignaturas pendientes del plan vigente
    T      periodos 1..H, con H = H_min + horizonte_extra
    x[i,t] 1 si la asignatura i se cursa en el periodo t
    le[t]  créditos de libre elección fuera del plan en el periodo t (entero)
    u[t]   1 si el periodo t se usa
    y[c]   1 si el concepto c queda cubierto (lo enseña alguna asignatura del plan)
    g[i,k] 1 si se elige el grupo k de i en el periodo 1

Restricciones (numeración de la especificación)
    R1  obligatorias pendientes: exactamente una vez
    R2  optativas: a lo sumo una vez
    R3  carga ≤ Lmax·u[t]
    R4  carga ≥ Lmin si el periodo se usa y no es el último (Acuerdo 008 de 2008, art. 10)
    R5  periodos en orden, sin huecos
    R6  prerrequisitos: condiciones "k de estas" (tipo M: antes; E/O/Y: antes o a la vez)
    R7  créditos optativos por agrupación ≥ lo pendiente; libre elección ≥ lo pendiente
        (el excedente optativo cuenta como libre elección, D17), con una holgura máxima
    R7b requisito de avance (créditos aprobados por componente antes de inscribir)
    R8  y[c] ≤ ya cubierto + Σ asignaturas elegidas que lo enseñan;
        Objetivo: Σ w_c y_c + β Σ_{optativas} relevancia_i·z_i − β μ Σ_g excedente_g, con
        relevancia_i = Σ_c w_c (s_ic − umbral)⁺ y μ = ρ · max_i(relevancia_i / créditos_i) (D21)
    R9  periodo 1: solo asignaturas ofertadas con al menos un grupo habilitado
    R10 periodo 1: un grupo por asignatura inscrita
    R11 periodo 1: sin cruces de horario
    R12 periodo 1: grupos con cupo (solo si planificador.exigir_cupos; D15)
    Convención: el trabajo de grado va en el último periodo usado.

Si el modelo es infactible se relaja en cascada (§9.14): sin Lmin, luego H+1 (hasta +3),
luego sin la restricción de oferta del periodo 1. La salida informa qué se relajó.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import networkx as nx
from ortools.sat.python import cp_model

from src.malla.rutas import (Plan, condiciones_cumplidas, construir_grafo, creditos_por_componente, h_min,
                             obligatorias_pendientes, trabajo_de_grado_cumplido)
from src.recomendador.creditos import estado_creditos
from src.scrapers.horario import Bloque, grupos_se_cruzan

ESCALA = 10_000


@dataclass
class Grupo:
    codigo: str
    numero: str
    profesor: str
    bloques: list[Bloque]
    cupos: int | None = None
    etiqueta: str = ""
    aulas: str = ""


@dataclass
class Entrada:
    rol: str
    cursadas: set[str]
    pesos: dict[str, float]                       # concepto -> peso del rol (suman 1)
    cubre: dict[str, set[str]]                    # asignatura -> conceptos que cubre
    grupos: dict[str, list[Grupo]]                # oferta del periodo 1
    libre_externos: int = 0                       # créditos de libre elección aprobados fuera del plan
    etiquetas: dict[str, str] = field(default_factory=dict)  # concepto -> nombre legible
    relevancia: dict[str, float] = field(default_factory=dict)  # asignatura -> Σ_c peso_c·(puntaje−umbral)⁺ (D21)
    creditos_sia: dict[str, int] | None = None    # aprobados por tipología según el SIA (opcional)


def _pendientes(plan: Plan, e: Entrada, cfg: dict) -> tuple[list[str], list[str]]:
    obl = obligatorias_pendientes(plan, e.cursadas)
    tg_ok = trabajo_de_grado_cumplido(plan, e.cursadas)
    ele = []
    for c, a in plan.asignaturas.items():
        if c in e.cursadas or a.obligatoria:
            continue
        if a.agrupacion == "trabajo_de_grado":   # modalidades alternativas: informativas
            continue
        if cfg.get("excluir_fuera_de_sia", True) and not a.en_sia:
            continue
        if not tg_ok and a.agrupacion == "trabajo_de_grado":
            continue
        ele.append(c)
    return obl, ele


def _grupos_validos(e: Entrada, codigo: str, exigir_cupos: bool) -> list[Grupo]:
    gs = e.grupos.get(codigo, [])
    return [g for g in gs if not exigir_cupos or g.cupos is None or g.cupos > 0]


def _resolver(plan: Plan, e: Entrada, cfg: dict, H: int, con_lmin: bool, con_oferta: bool) -> dict | None:
    obl, ele = _pendientes(plan, e, cfg)
    P = obl + ele
    T = range(1, H + 1)
    A = plan.asignaturas
    cr = {i: A[i].creditos for i in P}
    Lmax, Lmin = int(cfg["carga_max_creditos"]), int(cfg["carga_min_creditos"])
    exigir_cupos = bool(cfg.get("exigir_cupos", False))
    est = estado_creditos(plan, e.cursadas, e.libre_externos, cfg.get("excedente_optativo_a_libre", True), e.creditos_sia)
    m = cp_model.CpModel()
    x = {(i, t): m.NewBoolVar(f"x[{i},{t}]") for i in P for t in T}
    u = {t: m.NewBoolVar(f"u[{t}]") for t in T}
    le = {t: m.NewIntVar(0, Lmax, f"le[{t}]") for t in T}
    for t in T:      # no hay materias de 1 crédito: la libre elección va en materias reales de 2 a 4 créditos
        m.Add(le[t] != 1)
    tomada = {i: sum(x[i, t] for t in T) for i in P}

    for i in obl:                                                      # R1
        m.Add(tomada[i] == 1)
    for i in ele:                                                      # R2
        m.Add(tomada[i] <= 1)
    carga = {t: sum(cr[i] * x[i, t] for i in P) + le[t] for t in T}
    for t in T:
        m.Add(carga[t] <= Lmax * u[t])                                 # R3
        for i in P:
            m.AddImplication(x[i, t], u[t])
        if t < H:
            m.Add(u[t] >= u[t + 1])                                    # R5
            if con_lmin:
                m.Add(carga[t] >= Lmin).OnlyEnforceIf(u[t + 1])        # R4 (el último periodo queda libre)
    for i in obl:                                                      # convención: el trabajo de grado cierra la carrera
        if A[i].agrupacion == "trabajo_de_grado":
            for t in T:
                if t < H:
                    m.AddImplication(x[i, t], u[t + 1].Not())
    for i in P:                                                        # R6
        for cond in A[i].condiciones:
            ya = sum(p in e.cursadas for p in cond["asignaturas"])
            faltan = cond["k"] - ya
            if faltan <= 0:
                continue
            disponibles = [p for p in cond["asignaturas"] if p in A and p in tomada]
            if len(disponibles) < faltan:
                for t in T:
                    m.Add(x[i, t] == 0)
                continue
            for t in T:
                antes = [x[p, s] for p in disponibles for s in T if (s < t if cond["tipo"] == "M" else s <= t)]
                m.Add(sum(antes) >= faltan * x[i, t])
    # R7: créditos optativos por agrupación y libre elección
    excedentes = []
    for g, pend in est.optativos_pendientes.items():
        ops = [i for i in ele if A[i].agrupacion == g]
        suma = sum(cr[i] * tomada[i] for i in ops)
        m.Add(suma >= pend)
        exc = m.NewIntVar(0, 200, f"exc[{g}]")
        m.Add(exc == suma - pend)
        excedentes.append(exc)
    total_exc = sum(excedentes) if cfg.get("excedente_optativo_a_libre", True) else 0
    m.Add(sum(le.values()) + total_exc >= est.libre_pendientes)
    holgura = int(cfg.get("holgura_creditos", 2))
    m.Add(sum(le.values()) + total_exc <= est.libre_pendientes + holgura)
    # R7b: requisito de avance por componente
    base = creditos_por_componente(plan, e.cursadas)
    for k, v in (est.extra_componente or {}).items():
        base[k] = base.get(k, 0) + v
    for i in P:
        for comp, frac in A[i].requisito_avance.items():
            exigido = int(round(frac * plan.exigidos_componente.get(comp, 0)))
            for t in T:
                previos = sum(cr[j] * x[j, s] for j in P if A[j].componente == comp for s in T if s < t)
                m.Add(base.get(comp, 0) + previos >= exigido * x[i, t])
    # R9–R12: oferta y horario del periodo 1
    g_vars: dict[tuple[str, int], cp_model.IntVar] = {}
    grupos_1: dict[str, list[Grupo]] = {}
    for i in P:
        validos = _grupos_validos(e, i, exigir_cupos)
        ofertada = A[i].programada and bool(validos)
        if con_oferta and not ofertada:
            m.Add(x[i, 1] == 0)
            continue
        if not validos or not condiciones_cumplidas(A[i], e.cursadas, set(P)):
            continue
        grupos_1[i] = validos
        for k, _ in enumerate(validos):
            g_vars[i, k] = m.NewBoolVar(f"g[{i},{k}]")
        m.Add(sum(g_vars[i, k] for k in range(len(validos))) == x[i, 1])            # R10
    claves = list(g_vars)
    for a_i in range(len(claves)):                                                  # R11
        i, k = claves[a_i]
        for b_i in range(a_i + 1, len(claves)):
            j, l = claves[b_i]
            if i != j and grupos_se_cruzan(grupos_1[i][k].bloques, grupos_1[j][l].bloques):
                m.Add(g_vars[i, k] + g_vars[j, l] <= 1)
    # R8: cobertura de conceptos (lo enseña al menos una asignatura del plan, obligatoria u optativa)
    conceptos = [c for c, w in e.pesos.items() if w > 0]
    cov0 = {c for i in e.cursadas for c in e.cubre.get(i, set()) if c in conceptos}
    y = {}
    for c in conceptos:
        if c in cov0:
            continue
        y[c] = m.NewBoolVar(f"y[{c}]")
        quienes = [tomada[i] for i in P if c in e.cubre.get(i, set())]
        m.Add(y[c] <= sum(quienes)) if quienes else m.Add(y[c] == 0)
    # Especialización (D21): con el umbral calibrado, el núcleo obligatorio ya toca casi todos los conceptos y la
    # cobertura sola dejaría de distinguir entre optativas. Cada optativa suma su relevancia para el rol,
    # Σ_c peso_c · (puntaje_ic − umbral)⁺: cuánto y con qué fuerza enseña lo que el rol pide.
    beta = float(cfg.get("peso_especializacion", 1.0))
    # Se omiten los coeficientes 0: en OR-Tools 9.14, 0·(suma de variables) da una constante que no se puede
    # sumar con una suma de variables de coeficiente 1 (error de __radd__).
    coef_rel = {i: int(round(beta * e.relevancia.get(i, 0.0) * ESCALA)) for i in ele}
    especializacion = sum(coef_rel[i] * tomada[i] for i in ele if coef_rel[i])
    # Los créditos de libre elección son del estudiante: una optativa por encima de lo exigido se propone solo si
    # su relevancia por crédito supera una fracción ρ de la mejor del rol. Cada crédito excedente cuesta
    # μ = ρ · max_i(relevancia_i / créditos_i); sin eso, el plan llenaría la libre elección con cualquier optativa
    # de aporte marginal y todas las rutas se parecerían.
    rho = float(cfg.get("relevancia_minima_libre", 0.25))
    por_credito = [e.relevancia.get(i, 0.0) / cr[i] for i in ele if cr[i] > 0]
    mu = int(round(beta * rho * max(por_credito, default=0.0) * ESCALA))
    costo_libre = mu * sum(excedentes) if excedentes else 0
    lam = int(round(float(cfg.get("penalizacion_tiempo", 0.05)) * ESCALA))
    pen_no_ofertada = int(round(float(cfg.get("penalizacion_no_ofertada", 0.002)) * ESCALA))
    # Objetivo en dos etapas (lexicográfico), para que los desempates nunca le resten cobertura:
    #   1) cobertura ponderada − λ·periodos − penalización por optativas no ofertadas en el periodo capturado;
    #   2) con (1) fijo en su óptimo: menos créditos optativos sin aporte (los de libre elección quedan libres
    #      para el estudiante), cursar antes lo que más desbloquea y preferir franjas diurnas entre semana.
    principal = (sum(int(round(e.pesos[c] * ESCALA)) * v for c, v in y.items())
                 + especializacion
                 - costo_libre
                 - lam * sum(u.values())
                 - pen_no_ofertada * sum(tomada[i] for i in ele if not A[i].programada))
    grafo = construir_grafo(plan)
    desbloquea = {i: len(nx.descendants(grafo, i)) if i in grafo else 0 for i in P}
    secundario = (sum(10 * cr[i] * tomada[i] for i in ele)
                  + sum(2 * (t - 1) * cr[i] * (1 + desbloquea[i]) * x[i, t] for i in P for t in T)
                  + sum((t - 1) * le[t] for t in T)          # las del plan primero; libre elección en lo que sobre
                  + sum(_incomodidad(grupos_1[k[0]][k[1]]) * v for k, v in g_vars.items()))
    # Límites en tiempo determinista (no de reloj): con un hilo y semilla fija, el mismo caso da el mismo
    # plan en cualquier equipo. La etapa 2 solo desempata: si no prueba optimalidad, se usa lo mejor hallado.
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 42
    solver.parameters.max_deterministic_time = float(cfg.get("tiempo_determinista_etapa1", 20))
    solver.parameters.max_time_in_seconds = float(cfg.get("tiempo_limite_s", 30))
    inicio = time.time()
    m.Maximize(principal)
    estado = solver.Solve(m)
    if estado in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        mejor = int(round(solver.ObjectiveValue()))
        todas = list(x.values()) + list(u.values()) + list(le.values()) + list(y.values()) + list(g_vars.values())
        for var in todas:
            m.AddHint(var, solver.Value(var))
        m.Add(principal >= mejor)
        m.Minimize(secundario)
        solver.parameters.max_deterministic_time = float(cfg.get("tiempo_determinista_etapa2", 5))
        estado2 = solver.Solve(m)
        if estado2 not in (cp_model.OPTIMAL, cp_model.FEASIBLE):  # no debería pasar: la solución 1 es factible
            raise RuntimeError("La segunda etapa del planificador no encontró solución")
        etapa2_optima = estado2 == cp_model.OPTIMAL
    if estado not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return {
        "estado": ("óptimo" if estado == cp_model.OPTIMAL else "factible (límite de tiempo)")
                  + ("" if etapa2_optima else "; desempate no probado óptimo"),
        "segundos": round(time.time() - inicio, 2),
        "H": H, "obl": obl, "ele": ele,
        "x": {(i, t): solver.Value(v) for (i, t), v in x.items()},
        "le": {t: solver.Value(v) for t, v in le.items()},
        "u": {t: solver.Value(v) for t, v in u.items()},
        "y": {c: solver.Value(v) for c, v in y.items()},
        "cov0": cov0, "conceptos": conceptos, "est": est,
        "grupos": {i: grupos_1[i][k] for (i, k), v in g_vars.items() if solver.Value(v)},
    }


def bloques_libre(n: int) -> list[int]:
    """Reparte n créditos de libre elección en materias de 3 créditos (la talla más común), con una de 2 o 4."""
    if n <= 1:
        return [n] if n > 0 else []
    if n in (2, 4):
        return [n]
    k, r = divmod(n, 3)
    return [3] * k + ([2] if r == 2 else []) if r != 1 else [3] * (k - 1) + [4]


def _incomodidad(g: Grupo) -> int:
    """Penalización pequeña para franjas de fin de semana o muy temprano/tarde."""
    p = 0
    for b in g.bloques:
        if b.dia >= 6:
            p += 6
        if b.inicio < 7 * 60 or b.fin > 20 * 60:
            p += 2
    return p


def planificar(plan: Plan, e: Entrada, cfg: dict) -> dict:
    """Resuelve el plan y arma la salida del contrato §8 de la especificación."""
    est = estado_creditos(plan, e.cursadas, e.libre_externos, cfg.get("excedente_optativo_a_libre", True), e.creditos_sia)
    hmin = h_min(plan, e.cursadas, int(cfg["carga_max_creditos"]), est.por_componente(plan), est.libre_pendientes,
                 extra_componente=est.extra_componente)
    H0 = max(1, hmin + int(cfg.get("horizonte_extra", 1)))
    relajado: list[str] = []
    intentos = [(H0, True, True, [])]
    intentos += [(H0, False, True, ["sin carga mínima por periodo (R4)"])]
    intentos += [(H0 + d, False, True, ["sin carga mínima por periodo (R4)", f"horizonte ampliado a {H0 + d} periodos"])
                 for d in (1, 2, 3)]
    intentos += [(H0 + 3, False, False, ["sin carga mínima por periodo (R4)", f"horizonte ampliado a {H0 + 3} periodos",
                                          "sin exigir oferta en el periodo 1 (R9)"])]
    sol = None
    for H, lmin, oferta, rel in intentos:
        sol = _resolver(plan, e, cfg, H, lmin, oferta)
        if sol:
            relajado = rel
            break
    if not sol:
        raise RuntimeError("El plan es infactible incluso con todas las relajaciones: revisar los datos de la malla")
    return _salida(plan, e, cfg, sol, hmin, relajado)


def _salida(plan: Plan, e: Entrada, cfg: dict, s: dict, hmin: int, relajado: list[str]) -> dict:
    A = plan.asignaturas
    usados = [t for t in sorted(s["u"]) if s["u"][t]]
    cubierto_por: dict[str, str] = {}
    semestres = []
    for t in usados:
        cursos = sorted([i for (i, tt), v in s["x"].items() if v and tt == t],
                        key=lambda i: (not A[i].obligatoria, A[i].semestre_sugerido or 99, i))
        items = []
        for i in cursos:
            a = A[i]
            conc = sorted((c for c in e.cubre.get(i, set()) if e.pesos.get(c, 0) > 0),
                          key=lambda c: -e.pesos.get(c, 0))
            nuevos = [c for c in conc if c not in s["cov0"] and c not in cubierto_por]
            for c in nuevos:
                cubierto_por[c] = i
            especializa = conc if not a.obligatoria else []
            item = {"codigo": i, "nombre": a.nombre, "creditos": a.creditos, "tipologia": a.tipologia,
                    "agrupacion": a.agrupacion, "obligatoria": a.obligatoria,
                    "competencias_cubiertas": conc, "competencias_nuevas": nuevos, "competencias_especializa": especializa,
                    "relevancia_rol": round(e.relevancia.get(i, 0.0), 4),
                    "ofertada_en_periodo_capturado": a.programada}
            if t == 1 and i in s["grupos"]:
                g = s["grupos"][i]
                item |= {"grupo": g.numero, "docente": g.profesor,
                         "bloques": [{"dia": b.dia, "inicio": b.inicio, "fin": b.fin} for b in g.bloques],
                         "horario_texto": ", ".join(b.texto() for b in g.bloques), "aulas": g.aulas,
                         "cupos_al_capturar": g.cupos}
            item["justificacion"] = _justificar(item, e)
            items.append(item)
        creditos = sum(x["creditos"] for x in items) + s["le"][t]
        semestres.append({"indice": t, "firme": t == 1, "creditos": creditos,
                          "creditos_libre_eleccion_externos": s["le"][t],
                          "bloques_libre_eleccion": bloques_libre(s["le"][t]), "asignaturas": items})
    w_total = sum(e.pesos.get(c, 0) for c in s["conceptos"])
    cubiertos = [c for c in s["conceptos"] if c in s["cov0"] or s["y"].get(c)]
    opt_plan = [i for (i, t), v in s["x"].items() if v and not A[i].obligatoria]
    rel_plan = sum(e.relevancia.get(i, 0.0) for i in opt_plan)
    faltantes = sorted((c for c in s["conceptos"] if c not in cubiertos), key=lambda c: -e.pesos[c])
    est = s["est"]
    tomadas_opt = {g: sum(A[i].creditos for (i, t), v in s["x"].items() if v and A[i].agrupacion == g and not A[i].obligatoria)
                   for g in est.optativos_pendientes}
    exc = sum(max(0, tomadas_opt[g] - est.optativos_pendientes[g]) for g in tomadas_opt) \
        if cfg.get("excedente_optativo_a_libre", True) else 0
    creditos_tip = {g: {"exigidos": est.optativos_exigidos[g], "aprobados": est.optativos_aprobados[g],
                        "planeados": tomadas_opt[g]} for g in est.optativos_pendientes}
    creditos_tip["libre_eleccion"] = {"exigidos": est.libre_exigidos, "aprobados": est.libre_aprobados,
                                      "planeados_con_optativas_extra": exc,
                                      "planeados_externos": sum(s["le"].values())}
    supuestos = [
        "El periodo 1 usa la oferta, los grupos y los horarios capturados en el SIA para 2026-2: es firme solo "
        "si la oferta del periodo siguiente se parece a la capturada.",
        "Los periodos 2 en adelante son tentativos: asumen oferta estable (D-1) y no validan horarios.",
        "Los créditos optativos por encima de lo exigido cuentan como libre elección (D17).",
    ]
    if not cfg.get("exigir_cupos", False):
        supuestos.append("No se exigen cupos: los de la captura son de mitad del periodo (D15).")
    return {
        "rol": e.rol,
        "h_min": hmin,
        "horizonte_usado": len(usados),
        "estado_solver": s["estado"],
        "segundos_solver": s["segundos"],
        "cobertura": round(sum(e.pesos[c] for c in cubiertos) / w_total, 4) if w_total else 0.0,
        "relevancia_optativas": round(rel_plan, 4),
        "semestres": semestres,
        "competencias_cubiertas": cubiertos,
        "competencias_faltantes": [{"nombre": c, "etiqueta": e.etiquetas.get(c, c), "peso": round(e.pesos[c], 4),
                                    "motivo": _motivo_faltante(c, plan, e, s)} for c in faltantes],
        "creditos_por_tipologia": creditos_tip,
        "relajaciones": relajado,
        "supuestos": supuestos,
        "justificacion": _resumen(e, cubiertos, faltantes, w_total),
    }


def _pct(w: float) -> str:
    """Peso como porcentaje legible: los pesos menores a 1 % no se redondean a 0 %."""
    return "<1%" if 0 < w < 0.005 else f"{w:.0%}"


def _justificar(item: dict, e: Entrada) -> str:
    if item["obligatoria"]:
        base = "Obligatoria del plan."
    else:
        base = "Optativa elegida por el optimizador."
    if item["competencias_nuevas"]:
        partes = [f"{e.etiquetas.get(c, c)} ({_pct(e.pesos[c])} del peso del rol)" for c in item["competencias_nuevas"]]
        base += " Aporta por primera vez: " + ", ".join(partes) + "."
    prof = [c for c in item.get("competencias_especializa", []) if c not in item["competencias_nuevas"] and e.pesos.get(c, 0) > 0]
    if prof and not item["obligatoria"]:
        partes = [f"{e.etiquetas.get(c, c)} ({_pct(e.pesos[c])})" for c in sorted(prof, key=lambda c: -e.pesos[c])]
        base += " Especializa en: " + ", ".join(partes) + "."
    if not item["obligatoria"] and not item["competencias_nuevas"] and not prof:
        base += " Completa créditos optativos exigidos sin restar cobertura."
    if not item["ofertada_en_periodo_capturado"]:
        base += " No se ofreció en el periodo capturado: confirmar que se abra."
    return base


def _motivo_faltante(c: str, plan: Plan, e: Entrada, s: dict) -> str:
    cand = [i for i in s["obl"] + s["ele"] if c in e.cubre.get(i, set())]
    if not cand:
        return "Ninguna asignatura pendiente del plan lo enseña: se aprende por fuera (cursos libres, proyectos)."
    nombres = ", ".join(plan.asignaturas[i].nombre for i in cand[:3])
    return (f"Lo cubren {nombres}, pero no entraron: los créditos optativos alcanzan para conceptos de mayor peso "
            "o sus prerrequisitos no se completan a tiempo.")


def _resumen(e: Entrada, cubiertos: list[str], faltantes: list[str], w_total: float) -> str:
    top = sorted(e.pesos, key=lambda c: -e.pesos[c])[:5]
    t = ", ".join(f"{e.etiquetas.get(c, c)} ({e.pesos[c]:.0%})" for c in top)
    return (f"Para el rol {e.rol.replace('_', ' ')} los conceptos con más peso en las vacantes son: {t}. "
            f"El plan cubre {len(cubiertos)} de {len(cubiertos) + len(faltantes)} conceptos del rol. "
            "Las optativas se eligieron para maximizar esa cobertura ponderada y, entre las que cubren lo mismo, "
            "las que más enseñan de lo que el rol pide (relevancia), sin alargar la carrera. Los créditos de libre "
            "elección solo se proponen en optativas del plan muy relevantes para el rol; el resto queda a tu escogencia.")
