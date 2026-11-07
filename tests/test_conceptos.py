"""Pruebas del nivel de conceptos del catálogo (D14)."""
from __future__ import annotations

from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos, conceptos_de, validar

RAIZ = Path(__file__).resolve().parents[1]


def _catalogo():
    return yaml.safe_load((RAIZ / "data/catalogo/catalogo.yaml").read_text(encoding="utf-8"))


def test_cada_herramienta_esta_en_exactamente_un_concepto():
    datos = cargar_conceptos(RAIZ)
    assert validar(datos, _catalogo()) == []
    assert len(datos["conceptos"]) == 23
    assert len(datos["version"]) == 12


def test_validar_detecta_huecos_y_duplicados():
    catalogo = {"sql": {}, "python": {}, "aws": {}}
    datos = {"areas": [{"id": "a"}], "conceptos": {
        "x": {"etiqueta": "X", "area": "a", "curricular": True, "descripcion": "", "se_marca": "", "muestra": "",
              "herramientas": ["sql", "python"]},
        "y": {"etiqueta": "Y", "area": "b", "curricular": True, "descripcion": "", "se_marca": "", "muestra": "",
              "herramientas": ["python", "inventada"]},
    }}
    errores = " | ".join(validar(datos, catalogo))
    assert "área desconocida" in errores
    assert "'python' está en 'x' y en 'y'" in errores
    assert "'inventada' no está en catalogo.yaml" in errores
    assert "herramientas sin concepto: ['aws']" in errores


def test_herramientas_se_suben_a_su_concepto():
    datos = cargar_conceptos(RAIZ)
    assert conceptos_de({"power_bi", "postgresql", "nlp", "excel"}, datos) == {
        "analisis_bi", "bases_datos_sql", "ml_ia", "ofimatica"}
    no_curriculares = {s for s, c in datos["conceptos"].items() if not c["curricular"]}
    assert no_curriculares == {"ingles", "ofimatica"}
