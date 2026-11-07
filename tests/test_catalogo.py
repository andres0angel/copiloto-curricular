"""Pruebas de los patrones de las competencias candidatas.

Cubren los falsos positivos encontrados al revisar el lote 2026-2 y el error
del notebook original, donde el sinónimo de R coincidía con cualquier palabra
que tuviera esa letra.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from src.catalogo.frecuencias import cargar_candidatas, detectar, medir
from src.vacantes.texto import normalizar

CANDIDATAS = cargar_candidatas(Path(__file__).resolve().parent.parent / "data/catalogo/candidatos.yaml")


def comps(texto: str) -> set[str]:
    return detectar(normalizar(texto), CANDIDATAS)


@pytest.mark.parametrize("texto, debe, no_debe", [
    # R solo como lenguaje, nunca como letra suelta
    ("Experiencia en Python y R para análisis", {"python", "lenguaje_r"}, set()),
    ("Buscamos desarrollador con experiencia en APIs", {"apis"}, {"lenguaje_r"}),
    ("Manejo de RStudio y ggplot2", {"lenguaje_r"}, set()),
    # Java no es JavaScript
    ("Desarrollador JavaScript y TypeScript", {"javascript", "typescript"}, {"java"}),
    ("Java 17 con Spring Boot", {"java", "spring"}, {"javascript"}),
    # SQL Server es base de datos, no infraestructura de servidores
    ("Experiencia en SQL Server y consultas", {"sql_server", "sql"}, {"infraestructura"}),
    ("Administración de Windows Server y servidores", {"infraestructura"}, set()),
    # Pruebas de regresión son QA, no estadística
    ("Ejecutar pruebas de regresión y pruebas funcionales", {"qa_funcional"}, {"estadistica"}),
    ("Modelos de regresión y estadística inferencial", {"estadistica"}, set()),
    # Power BI no cuenta además como BI genérico
    ("Manejo de Power BI y DAX", {"power_bi"}, {"inteligencia_negocios"}),
    ("Proyectos de inteligencia de negocios", {"inteligencia_negocios"}, set()),
    # "qa" como ambiente no es la competencia de QA
    ("Promoción de cambios entre ambientes dev qa prod", set(), {"qa_funcional"}),
    ("Analista QA con casos de prueba", {"qa_funcional"}, set()),
    # React Native es móvil, no React web
    ("Desarrollo en React Native", {"movil_multiplataforma"}, {"react"}),
    ("Frontend en React.js con Redux", {"react"}, {"movil_multiplataforma"}),
    # .NET y C# con normalización de signos
    ("Desarrollador .NET Core / C#", {"dotnet", "csharp"}, set()),
    ("Desarrollo en ASP.NET MVC", {"dotnet"}, set()),
    # Go solo como lenguaje
    ("Backend en Golang y Python", {"golang", "python"}, set()),
    ("Ready to go live with the team", set(), {"golang"}),
    # CI/CD con distintas escrituras
    ("Pipelines CI/CD con Jenkins", {"devops_cicd"}, set()),
    ("Experiencia en CI-CD", {"devops_cicd"}, set()),
    # Redes neuronales no son redes de computadores
    ("Redes neuronales con PyTorch", {"deep_learning"}, {"redes"}),
])
def test_patrones(texto, debe, no_debe):
    encontradas = comps(texto)
    assert debe <= encontradas, f"faltan {debe - encontradas}"
    assert not (no_debe & encontradas), f"sobran {no_debe & encontradas}"


def test_todas_las_candidatas_tienen_campos_y_patrones_validos():
    for slug, c in CANDIDATAS.items():
        assert c["etiqueta"] and c["categoria"] and c["patrones"], slug
        assert slug == slug.lower() and " " not in slug


def test_medir_propone_por_umbral_total_y_por_rol():
    base = {"fuente": "spe", "titulo_raw": ""}
    vacantes = ([{**base, "rol": "ingeniero_de_datos", "texto": "Airflow y Spark"}] * 12
                + [{**base, "rol": "analista_de_datos", "texto": "Excel"}] * 100
                + [{**base, "rol": "analista_de_datos", "texto": "Kotlin"}] * 1)
    med = medir(vacantes, CANDIDATAS)
    filas = {f["slug"]: f for f in med["filas"]}
    assert filas["excel"]["propuesta"] == "incluir"               # ≥ 3 % del total
    assert filas["kotlin"]["propuesta"] == "excluir"              # < 1 %
    assert filas["orquestacion_datos"]["pct_ingeniero_de_datos"] == 1.0
    assert filas["ingles"]["propuesta"] == "decidir"              # marcada con nota


# --- Aprobación del catálogo --------------------------------------------------------
def _repo_temporal(tmp_path, decisiones: str):
    import shutil
    d = tmp_path / "data/catalogo"
    d.mkdir(parents=True)
    origen = Path(__file__).resolve().parent.parent / "data/catalogo"
    for f in ("candidatos.yaml", "evidencia_candidatas.csv"):
        shutil.copy(origen / f, d / f)
    (d / "decisiones_catalogo.yaml").write_text(decisiones, encoding="utf-8")
    return tmp_path


def test_aprobar_aplica_decisiones(tmp_path):
    import yaml
    from src.catalogo.frecuencias import aprobar
    raiz = _repo_temporal(tmp_path, "incluir: [bases_de_datos, nube_generico, ingles]\nexcluir: [ia_generico]\n"
                                    "rescatar: {nlp: 'PLN'}\nno_curricular: [ingles]\n")
    cat = yaml.safe_load(aprobar(raiz).read_text(encoding="utf-8"))
    assert "ia_generico" not in cat and "nlp" in cat and "kotlin" not in cat
    assert cat["ingles"]["curricular"] is False and cat["sql"]["curricular"] is True
    assert cat["nlp"]["origen"].startswith("rescatada")


def test_aprobar_exige_decidir_todas_las_pendientes(tmp_path):
    from src.catalogo.frecuencias import aprobar
    raiz = _repo_temporal(tmp_path, "incluir: [bases_de_datos]\nexcluir: []\n")
    with pytest.raises(ValueError, match="Faltan decisiones"):
        aprobar(raiz)


def test_aprobar_rechaza_candidatas_inexistentes(tmp_path):
    from src.catalogo.frecuencias import aprobar
    raiz = _repo_temporal(tmp_path, "incluir: [bases_de_datos, nube_generico, ingles, cobolito]\nexcluir: [ia_generico]\n")
    with pytest.raises(ValueError, match="inexistentes"):
        aprobar(raiz)
