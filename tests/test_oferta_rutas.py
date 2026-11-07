"""Pruebas de horarios, captura del SIA, plan vigente y rutas (fase 2)."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.malla.rutas import Asignatura, Plan, compuertas, condiciones_cumplidas, construir_grafo, h_min
from src.scrapers.horario import Bloque, grupos_se_cruzan, parsear_linea, se_cruzan
from src.scrapers.sia import grupo_habilitado, normalizar_tipologia, parsear_catalogo, parsear_detalle

RAIZ = Path(__file__).resolve().parents[1]

DETALLE = """Información de la asignatura
Volver
BASE DE DATOS I (3007847)
Tipología: DISCIPLINAR OBLIGATORIA
Créditos:3
Contenido de la asignatura
CLASE TEORICA (3007847)
(1) Grupo 1
Profesor: Ana Pérez.
Facultad:
Horarios/Aula: No informado
Fecha:27/08/2026 - 17/12/2026
MARTES de 12:00 a 14:00.
AULA ESPECIAL. M8-201. BLOQUE M8. SALON.
JUEVES de 12:00 a 14:00.
AULA ESPECIAL. M8-201. BLOQUE M8. SALON.
Duración: Semestral
Jornada: DIURNO
Cupos disponibles: 12
(2) Grupo 2 (REPITENTES)
Profesor: Juan Gómez.
Facultad:
Fecha:27/08/2026 - 17/12/2026
SÁBADO de 07:00 a 11:00.
SALA. M7-504.
Cupos disponibles: 0
(3) Grupo 3
Profesor: Luis Díaz.
Facultad: SEDE ORINOQUIA
MIÉRCOLES de 18:00 a 20:00.
Cupos disponibles: 5
Prerrequisitos
Condición 1Tipo M¿Todas? [S]Número asignaturas []
3007741ESTRUCTURA DE DATOS
Condición 2Tipo M¿Todas? [N]Número asignaturas [1]
3006914ESTADÍSTICA I
3010651Estadística I
Tipo de prerrequisito implica. M - no se puede matricular la asignatura sin superar el prerrequisito.
Volver"""


def test_parser_de_horario_y_cruces():
    assert parsear_linea("MARTES de 12:00 a 14:00.") == Bloque(2, 720, 840)
    assert parsear_linea("MIÉRCOLES de 08:00 a 12:00.") == Bloque(3, 480, 720)
    assert parsear_linea("SÁBADO de 7:00 a 11:00") == Bloque(6, 420, 660)
    assert parsear_linea("FERIADO de 8:00 a 9:00.") is None
    assert parsear_linea("LUNES de 10:00 a 08:00.") is None
    # bordes exactos no se cruzan (§11.1)
    assert not se_cruzan(Bloque(1, 600, 720), Bloque(1, 720, 840))
    assert se_cruzan(Bloque(1, 600, 721), Bloque(1, 720, 840))
    assert not se_cruzan(Bloque(1, 600, 720), Bloque(2, 600, 720))
    assert grupos_se_cruzan([Bloque(1, 480, 600), Bloque(3, 480, 600)], [Bloque(3, 540, 660)])


def test_parsear_detalle_del_sia():
    d = parsear_detalle("3007847", DETALLE)
    assert d["nombre"] == "BASE DE DATOS I"
    g1, g2, g3 = d["grupos"]
    assert (g1["numero"], g1["profesor"], g1["cupos_disponibles"]) == ("1", "Ana Pérez", 12)
    assert g1["bloques"] == [Bloque(2, 720, 840), Bloque(4, 720, 840)]
    assert g1["fecha_inicio"] == "27/08/2026" and len(g1["aulas"]) == 2
    assert g1["habilitado"] and not g2["habilitado"] and not g3["habilitado"]
    assert g2["motivo_no_habilitado"] == "solo repitentes" and g3["motivo_no_habilitado"].startswith("reservado")
    c1, c2 = d["prerrequisitos"]
    assert (c1["tipo"], c1["k"], [a["codigo"] for a in c1["asignaturas"]]) == ("M", 1, ["3007741"])
    assert (c2["k"], [a["codigo"] for a in c2["asignaturas"]]) == (1, ["3006914", "3010651"])
    assert grupo_habilitado({"etiqueta": "", "facultad": "FACULTAD DE MINAS", "cupos_disponibles": 0}) == (True, "")


def test_parsear_catalogo_y_tipologias():
    filas = parsear_catalogo({"filas": [["3011018", "Creación multimedia\nASIGNATURA SIN PROGRAMAR", "3",
                                         "DISCIPLINAR OPTATIVA (T)", "  En  esta asignatura "]]})
    assert filas[0] == {"codigo": "3011018", "nombre": "Creación multimedia", "programada": False, "creditos": 3,
                        "tipologia_sia": "DISCIPLINAR OPTATIVA (T)", "tipologia": "disciplinar_optativa",
                        "descripcion": "En esta asignatura"}
    assert normalizar_tipologia("FUND. OBLIGATORIA (B)") == "fundamentacion_obligatoria"


def _plan_juguete() -> Plan:
    def a(c, cr, obl, conds=(), agr="x", comp="disciplinar", avance=None):
        return Asignatura(c, c, cr, "t", agr, comp, obl, list(conds), avance or {}, [], None, True, True, 1)
    asig = {
        "A": a("A", 4, True),
        "B": a("B", 4, True, [{"tipo": "M", "k": 1, "asignaturas": ["A"]}]),
        "C": a("C", 4, True, [{"tipo": "M", "k": 1, "asignaturas": ["B"]}]),
        "D": a("D", 4, True, [{"tipo": "E", "k": 1, "asignaturas": ["C"]}]),
        "O1": a("O1", 3, False, [{"tipo": "M", "k": 1, "asignaturas": ["A", "Z"]}], agr="opt"),
    }
    return Plan(asig, {"x": {"componente": "disciplinar", "exigidos": 16, "optativos": 0},
                       "opt": {"componente": "disciplinar", "exigidos": 3, "optativos": 3}}, 0, {"disciplinar": 19})


def test_rutas_hmin_compuertas_y_condiciones():
    p = _plan_juguete()
    g = construir_grafo(p)
    assert set(g.edges) == {("A", "B"), ("B", "C"), ("C", "D"), ("A", "O1")}
    assert compuertas(p, 2) == [("A", 4), ("B", 2)]
    # cadena A→B→C y D simultánea con C (tipo E): 3 periodos aunque la carga permita más
    assert h_min(p, set(), carga_max=8, optativos_pendientes={}, libre_pendiente=0) == 3
    assert h_min(p, {"A", "B"}, carga_max=8, optativos_pendientes={}, libre_pendiente=0) == 1
    assert condiciones_cumplidas(p.asignaturas["D"], {"A", "B"}, simultaneas={"C"})
    assert not condiciones_cumplidas(p.asignaturas["C"], {"A"}, simultaneas={"B"})


def test_plan_vigente_real_es_aciclico_y_coherente():
    pytest.importorskip("yaml")
    from src.malla.rutas import cargar_plan
    p = cargar_plan(RAIZ, "2026-2")
    construir_grafo(p)  # lanza si hay ciclo
    assert p.exigidos_componente == {"fundamentacion": 43, "disciplinar": 85}
    # Física Mecánica: el SIA corrige el prerrequisito mal extraído de la malla (D16)
    fm = p.asignaturas["1000019-M"]
    assert fm.condiciones[0]["asignaturas"] == ["1000004-M", "1000008-M"]
    assert p.asignaturas["3011418"].agrupacion == "tecnologias_de_aplicacion_y_desarrollo_profesional"
