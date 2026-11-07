"""Pruebas del extractor y de las validaciones de la malla.

Tres niveles:
  1. Unitarias sobre funciones puras y reglas de validación (datos sintéticos).
  2. Descarga con red simulada: orden de URL de respaldo y crudo guardado.
  3. Integración contra el PDF real: casos difíciles revisados a mano y
     comparación completa contra el CSV verificado fila por fila
     (tests/fixtures/plan_sistemas_verificado.csv).
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from src.malla.validar import parsear_requisito_avance, validar_csv, validar_plan
from src.scrapers.malla_scraper import RE_AVANCE, MallaScraper, codigo_base, slug

RAIZ = Path(__file__).resolve().parent.parent
PDF = RAIZ / "data/raw/malla/fc7a91aa4291_Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf"
SHA_VERIFICADO = "fc7a91aa42914258058db98b4c69861646a29810d2056fcfce1d6fe158b64957"
ESPERADO = RAIZ / "tests/fixtures/plan_sistemas_verificado.csv"


# --------------------------------------------------------------------------
# 1. Unitarias
# --------------------------------------------------------------------------
def test_slug_quita_tildes_y_signos():
    assert slug("Tecnologías de Aplicación y Desarrollo Profesional") == \
        "tecnologias_de_aplicacion_y_desarrollo_profesional"


def test_codigo_base_quita_sufijo_de_sede():
    assert codigo_base("1000004-M") == "1000004"
    assert codigo_base("3010651") == "3010651"


@pytest.mark.parametrize("texto, esperado", [
    ("40% de Avance en el Componente de Fundamentación", [("40", "Fundamentación")]),
    ("70% de Avance en el Componente de Formación Disciplinar o Profesional", [("70", "Disciplinar")]),
    ("80% del total de créditos exigidos en el componente de Formación Disciplinar o Profesional "
     "El 100 % del componente de Fundamentación", [("80", "Disciplinar"), ("100", "Fundamentación")]),
])
def test_regex_requisito_avance(texto, esperado):
    assert RE_AVANCE.findall(texto) == esperado


def test_parsear_requisito_avance():
    assert parsear_requisito_avance("disciplinar:0.70;fundamentacion:1.00") == \
        {"disciplinar": 0.7, "fundamentacion": 1.0}
    assert parsear_requisito_avance("") == {}


def _fila(codigo, creditos=3, obligatoria="si", pre="", ag="a", tip="disciplinar_obligatoria", **kw):
    base = {"codigo": codigo, "nombre": f"Asignatura {codigo}", "creditos": creditos, "tipologia": tip,
            "agrupacion": ag, "obligatoria": obligatoria, "prerrequisitos": pre,
            "prerrequisitos_externos": "", "requisito_avance": ""}
    base.update(kw)
    return base


def test_validar_detecta_ciclo():
    filas = [_fila("A", pre="B"), _fila("B", pre="A")]
    reglas = {h.regla for h in validar_plan(filas, {"a": {"exigidos": 6, "obligatorios": 6, "optativos": 0}})}
    assert "grafo_aciclico" in reglas


def test_validar_detecta_totales_que_no_cuadran():
    filas = [_fila("A"), _fila("B")]
    hall = validar_plan(filas, {"a": {"exigidos": 9, "obligatorios": 9, "optativos": 0}})
    assert any(h.regla == "totales_agrupacion" and h.nivel == "error" for h in hall)


def test_validar_prerrequisito_inexistente_es_error_y_externo_es_aviso():
    filas = [_fila("A", pre="Z"), _fila("B", prerrequisitos_externos="X")]
    hall = validar_plan(filas, {"a": {"exigidos": 6, "obligatorios": 6, "optativos": 0}})
    assert any(h.regla == "prerrequisitos_existentes" and h.nivel == "error" for h in hall)
    assert any(h.regla == "prerrequisito_externo" and h.nivel == "aviso" for h in hall)


def test_validar_total_del_plan():
    filas = [_fila("A")]
    hall = validar_plan(filas, {"a": {"exigidos": 3, "obligatorios": 3, "optativos": 0}},
                        creditos_totales=10, libre_eleccion=5)
    assert any(h.regla == "total_plan" for h in hall)


def test_validar_plan_correcto_no_produce_errores():
    filas = [_fila("A"), _fila("B", pre="A"),
             _fila("C", obligatoria="no", tip="disciplinar_optativa", pre="B")]
    hall = validar_plan(filas, {"a": {"exigidos": 9, "obligatorios": 6, "optativos": 3}},
                        creditos_totales=12, libre_eleccion=3)
    assert [h for h in hall if h.nivel == "error"] == []


# --------------------------------------------------------------------------
# 2. Descarga con red simulada
# --------------------------------------------------------------------------
class _Respuesta:
    def __init__(self, status, content=b"", tipo="application/pdf"):
        self.status_code, self.content, self.headers = status, content, {"content-type": tipo}


def test_descarga_prueba_urls_en_orden_y_guarda_crudo(tmp_path, monkeypatch):
    import requests

    llamadas = []
    pdf = b"%PDF-1.5 contenido de prueba"

    def falso_get(url, headers, timeout):
        llamadas.append((url, headers["User-Agent"]))
        if "primera" in url:
            return _Respuesta(404, b"<html>404</html>", "text/html")
        return _Respuesta(200, pdf)

    monkeypatch.setattr(requests, "get", falso_get)
    s = MallaScraper({"urls": ["https://primera/x.pdf", "https://segunda/malla.pdf"], "pausa_segundos": 0},
                     raiz=tmp_path)
    ruta, procedencia = s.descargar()

    assert [u for u, _ in llamadas] == ["https://primera/x.pdf", "https://segunda/malla.pdf"]
    assert all("PAE-UNAL" in ua for _, ua in llamadas)
    assert ruta.read_bytes() == pdf
    assert procedencia["url"] == "https://segunda/malla.pdf"
    assert procedencia["sha256"] == hashlib.sha256(pdf).hexdigest()
    assert json.loads(ruta.with_suffix(".fuente.json").read_text())["url"] == "https://segunda/malla.pdf"


def test_descarga_falla_con_mensaje_claro_si_ninguna_url_sirve(tmp_path, monkeypatch):
    import requests

    monkeypatch.setattr(requests, "get", lambda url, headers, timeout: _Respuesta(404, b"", "text/html"))
    s = MallaScraper({"urls": ["https://a/x.pdf"], "pausa_segundos": 0}, raiz=tmp_path)
    with pytest.raises(RuntimeError, match="HTTP 404"):
        s.descargar()


# --------------------------------------------------------------------------
# 3. Integración contra el PDF real
# --------------------------------------------------------------------------
requiere_pdf = pytest.mark.skipif(not PDF.exists(), reason="falta el PDF crudo en data/raw/malla")


@pytest.fixture(scope="module")
def salida():
    return MallaScraper(raiz=RAIZ).procesar(PDF)


@pytest.fixture(scope="module")
def por_codigo(salida):
    return {r["codigo"]: r for r in salida["filas"]}


@requiere_pdf
def test_sin_errores_de_extraccion(salida):
    assert [str(h) for h in salida["hallazgos"] if h.nivel == "error"] == []


@requiere_pdf
def test_agrupaciones_y_topes(salida):
    ag = salida["topes"]["agrupaciones"]
    assert {k: (v["exigidos"], v["obligatorios"], v["optativos"]) for k, v in ag.items()} == {
        "ciencias_basicas": (43, 27, 16),
        "ciencias_de_la_computacion": (27, 27, 0),
        "ingenieria_de_software": (9, 9, 0),
        "sistemas": (11, 11, 0),
        "proyectos_en_ingenieria": (10, 10, 0),
        "tecnologias_de_aplicacion_y_desarrollo_profesional": (22, 0, 22),
        "trabajo_de_grado": (6, 6, 0),
    }
    assert salida["topes"]["topes_reglamento"] == {
        "libre_eleccion": 32, "fundamentacion_optativa": 16, "disciplinar_optativa": 22}
    # Contraste independiente: la página 1 ubica 32 créditos de libre elección
    assert salida["topes"]["contraste_pagina_1"]["libre_eleccion_pagina_1"] == 32


@requiere_pdf
def test_conteos(salida):
    filas = salida["filas"]
    assert len(filas) == 84
    assert sum(r["obligatoria"] == "si" for r in filas) == 27


# Casos difíciles, leídos a mano sobre el PDF renderizado.
@requiere_pdf
@pytest.mark.parametrize("codigo, prerrequisitos", [
    ("3007331", "3010651;3007324"),    # Simulación: el primer requisito está 7 pt arriba de la fila
    ("3009151", "3010476"),            # Robótica: columna de requisitos desplazada hacia arriba
    ("1000005-M", "1000004-M"),        # Cálculo Integral: banda sin regla, compartida con 2 filas más
    ("3010651", "1000003-M;1000005-M"),  # Estadística I: dos requisitos apilados
    ("3010426", "3010435;3006906"),    # TLP: celda "Sí" duplicada en la columna OBLIGATORIA
    ("3011167", "3007865"),            # Ciberseguridad: nombre del requisito centrado sobre el código
    ("3007323", "3006915;3010524"),    # Investigación de Mercados: varias filas sin regla al final
    ("3011174", "3011034"),            # Integración y Despliegue (agregada en la versión 2024)
])
def test_prerrequisitos_de_filas_dificiles(por_codigo, codigo, prerrequisitos):
    assert por_codigo[codigo]["prerrequisitos"] == prerrequisitos


@requiere_pdf
def test_creditos_que_caen_entre_filas(por_codigo):
    # El "4" de Física Mecánica está impreso más cerca de la fila de Estadística I
    assert por_codigo["1000019-M"]["creditos"] == 4
    assert por_codigo["3010651"]["creditos"] == 3
    assert por_codigo["3011170"]["creditos"] == 2  # Cátedra Lovelace – Turing


@requiere_pdf
def test_requisitos_por_avance_y_modalidades(por_codigo):
    assert por_codigo["3010408"]["requisito_avance"] == "fundamentacion:0.40"
    assert por_codigo["3010408"]["prerrequisitos_externos"] == "3010414"
    assert por_codigo["3010407"]["requisito_avance"] == "disciplinar:0.20"
    assert por_codigo["3010439"]["requisito_avance"] == "disciplinar:0.70;fundamentacion:1.00"
    tg = por_codigo["3007868"]
    assert (tg["creditos"], tg["requisito_avance"], tg["equivalentes"]) == \
        (6, "disciplinar:0.80;fundamentacion:1.00", "3010684;3007869")


@requiere_pdf
def test_inconsistencias_del_documento_quedan_reportadas(salida):
    reglas = {h.regla for h in salida["hallazgos"]}
    assert {"orden_malla_sugerida", "nombre_requisito", "prerrequisito_externo"} <= reglas


@requiere_pdf
def test_coincide_con_el_csv_verificado_a_mano(salida):
    """Regresión completa: 84 filas revisadas una a una contra el PDF."""
    if hashlib.sha256(PDF.read_bytes()).hexdigest() != SHA_VERIFICADO:
        pytest.skip("el PDF cambió: hay que volver a verificar el CSV de referencia")
    with open(ESPERADO, encoding="utf-8", newline="") as f:
        esperado = list(csv.DictReader(f))
    obtenido = [{k: str(v) for k, v in r.items()} for r in salida["filas"]]
    assert obtenido == esperado


@requiere_pdf
def test_validar_csv_sobre_la_salida_exportada(tmp_path, salida):
    s = MallaScraper({"dir_salida": str(tmp_path)}, raiz=Path("/"))
    s.dir_salida = tmp_path
    rutas = s.exportar(salida)
    assert [h for h in validar_csv(rutas["csv"], rutas["topes"]) if h.nivel == "error"] == []


@requiere_pdf
def test_correcciones_manuales_se_aplican_y_quedan_registradas(tmp_path):
    (tmp_path / "data/malla").mkdir(parents=True)
    (tmp_path / "data/malla/correcciones.yaml").write_text(
        "correcciones:\n"
        "  - codigo: '1000019-M'\n"
        "    campo: prerrequisitos\n"
        "    valor: '1000004-M'\n"
        "    justificacion: 'prueba'\n"
        "    verificado_en: 'prueba'\n", encoding="utf-8")
    sal = MallaScraper(raiz=tmp_path).procesar(PDF)
    fila = next(r for r in sal["filas"] if r["codigo"] == "1000019-M")
    assert fila["prerrequisitos"] == "1000004-M"
    assert any(h.regla == "correccion_aplicada" for h in sal["hallazgos"])
    # Con la corrección, desaparece la contradicción con la malla por semestres
    assert not any(h.regla == "orden_malla_sugerida" and "1000019-M" in h.detalle for h in sal["hallazgos"])


def test_correccion_incompleta_es_error(tmp_path):
    (tmp_path / "data/malla").mkdir(parents=True)
    (tmp_path / "data/malla/correcciones.yaml").write_text(
        "correcciones:\n  - codigo: 'X'\n    campo: creditos\n    valor: 3\n", encoding="utf-8")
    hall = MallaScraper(raiz=tmp_path).aplicar_correcciones([{"codigo": "X", "creditos": 4}])
    assert hall and hall[0].nivel == "error"
