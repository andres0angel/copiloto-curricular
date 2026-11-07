"""Pruebas del módulo de vacantes.

Los datos de prueba son respuestas reales capturadas el 2026-10-16:
  - spe_desarrollador_java.csv: exportación del Buscador de Empleo (6 filas, 5 vacantes)
  - getonbrd_data_science_p1.json: página de la API pública de Get on Board
"""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest

from src.scrapers import vacantes as cli
from src.scrapers.vacantes_getonbrd import VacantesGetOnBoardScraper, parsear_pagina_getonbrd
from src.scrapers.vacantes_spe import VacantesSPEScraper, parsear_csv_spe
from src.vacantes.consolidar import consolidar, vid
from src.vacantes.roles import detectar_rol, es_ti
from src.vacantes.texto import hash_texto, html_a_texto, limpiar, ocultar_contactos

FIX = Path(__file__).resolve().parent / "fixtures" / "vacantes"
CSV_SPE = (FIX / "spe_desarrollador_java.csv").read_text(encoding="utf-8")
JSON_GOB = json.loads((FIX / "getonbrd_data_science_p1.json").read_text(encoding="utf-8"))


@pytest.fixture
def spe():
    return {r["id_fuente"]: r for r in parsear_csv_spe(CSV_SPE, "desarrollador java", "2026-10-16")}


@pytest.fixture
def gob():
    return parsear_pagina_getonbrd(JSON_GOB, "data-science-analytics", "2026-10-16")


# --- Texto -------------------------------------------------------------------
def test_limpiar_repara_utf8_leido_como_latin1():
    assert limpiar("a travÃ©s de la tecnologÃ­a") == "a través de la tecnología"
    assert limpiar("Full Stack â€“ Senior") == "Full Stack – Senior"


def test_html_a_texto_conserva_listas():
    assert limpiar(html_a_texto("<ul><li>Java</li><li>SQL</li></ul>")) == "- Java\n- SQL"


def test_hash_ignora_mayusculas_tildes_y_espacios():
    assert hash_texto("Experiencia en  Python") == hash_texto("experiencia en python")


# --- Servicio Público de Empleo ----------------------------------------------
def test_spe_deduplica_filas_repetidas_por_prestador(spe):
    assert len(spe) == 5  # el CSV trae 6 filas; una vacante aparece dos veces


def test_spe_repara_codificacion_y_marca_recorte(spe):
    assert "través de la tecnología" in spe["1626497470-2452"]["texto"]
    assert "Ã" not in spe["1626497470-2452"]["texto"]
    assert spe["301363-1053"]["titulo_raw"] == "Desarrollador Java Full Stack – Senior"
    assert spe["1886779765"]["texto_truncado"] is False   # aviso corto, completo
    assert spe["66492454"]["texto_truncado"] is True      # recortado en 998


def test_spe_toma_la_primera_url_y_metadatos(spe):
    r = spe["1886779879"]
    assert r["url"].startswith("https://www.elempleo.com/co/sitio-empresarial/fundacion")
    assert (r["fecha_publicacion"], r["pais"], r["meses_experiencia"]) == ("2026-10-13", "Colombia", "12")


# --- Get on Board --------------------------------------------------------------
def test_getonbrd_usa_requisitos_funciones_y_deseables_no_la_empresa(gob):
    r = gob[0]
    assert "Python" in r["texto"]            # viene de "desirable"
    assert "Equifax" not in r["texto"]       # viene de "projects": se excluye
    assert "Seguro complementario" not in r["texto"]  # "benefits": se excluye
    assert r["etiquetas_fuente"] == "Java;SQL;ETL;Google Cloud Platform"
    assert (r["remoto"], r["pais"], r["seniority"]) == (True, "Remote", "Semi Senior")
    assert r["fecha_publicacion"].startswith("2026-")


# --- Relevancia y roles ---------------------------------------------------------
@pytest.mark.parametrize("titulo, ti, rol", [
    ("Desarrollador comercial TAT Viajero Barranquilla", False, None),
    ("Ejecutivo/a Comercial", False, None),
    ("Conductor", False, None),
    ("Analista Senior de Tesoreria (Liquidez y ALM)", False, None),
    ("Analista de Datos - SQL / Power BI / Python", True, "analista_de_datos"),
    ("Desarrollador(a) Power BI - Bogotá", True, "analista_de_datos"),
    ("Ingeniero de Datos - Bogotá D.C.", True, "ingeniero_de_datos"),
    ("Semi Senior Java Developer / ETL", True, "ingeniero_de_datos"),
    ("Científico de Datos", True, "ingeniero_de_machine_learning"),
    ("Manager de Transformación Digital, Ingeniero IA", True, "ingeniero_de_machine_learning"),
    ("Desarrollador Javascript Junior", True, "desarrollador_frontend"),
    ("Desarrollador Frontend React", True, "desarrollador_frontend"),
    ("Desarrollador Java Senior - Tech Lead Backend", True, "desarrollador_backend"),
    ("Desarrollador .NET Senior", True, "desarrollador_backend"),
    ("Desarrollador Java Full Stack – Senior", True, "desarrollador_full_stack"),
    ("Ingeniero de Sistemas - Desarrollador Web Full Stack", True, "desarrollador_full_stack"),
    ("Fullstack Developer (React + Node)", True, "desarrollador_full_stack"),
    ("Ingeniero de Sistemas - Tiempo completo", True, None),
    ("Auxiliar de TI y desarrollo - Medellín", True, None),
    ("Este cargo es para ti", False, None),
    # Casos reales del lote 2026-2 que se colaban como TI (género, plural, ventas, producto físico)
    ("Desarrollador/a comercial 1626053532-60", False, None),
    ("Desarrollador(a) de Cuenta - Consumo Masivo", False, None),
    ("Desarrollador de Marca (Canal TAT y Mayorista)", False, None),
    ("Desarrollador zona Santander", False, None),
    ("Desarrollador Premium", False, None),
    ("Desarrolladores Comerciales / Representante de ventas / Vendedor TaT", False, None),
    ("Vendedor/a desarrollador con moto para el norte", False, None),
    ("1626514275-9VENDEDOR DE SERVICIOS EN CIBERSEGURIDAD (TECNOLOGIA)", False, None),
    ("Desarrollador/a de productos para Itagüí", False, None),
    ("Ingeniero/a Sr. Desarrollador Productos Bilingüe - Palmira", False, None),
    ("Formulador/Desarrollador de productos farmacéuticos I+D", False, None),
    ("DESARROLLADOR DE DISEÑO - TOCANCIPÁ", False, None),
    ("Desarrollador, con experiencia en diseno industrial, lunes a viernes", False, None),
    ("Desarrollador/a de negocios Salesforce", False, None),
    # ...y casos reales que sí son de software
    ("Desarrollador/a de Software con o sin discapacidad", True, None),
    ("Desarrollador TV Senior", True, None),
    ("DESARROLLADOR ASO.APX", True, None),
    ("Desarrollador/a IBM ODM | Reglas de Negocio (Remoto)", True, None),
    ("Desarrollador de producto digital", True, None),
    ("Desarrolladora Python", True, "desarrollador_backend"),
    ("Desarrollador(a) BI", True, "analista_de_datos"),
    ("Desarrollador IA", True, "ingeniero_de_machine_learning"),
    ("Científica de Datos", True, "ingeniero_de_machine_learning"),
    ("Ingeniera de Datos", True, "ingeniero_de_datos"),
    ("Programador CNC - Torno", False, None),
    ("Programador de mantenimiento", False, None),
    ("Auxiliar de sistemas", True, None),
    ("Técnico en sistemas", True, None),
])
def test_relevancia_y_rol(titulo, ti, rol):
    assert es_ti(titulo) is ti
    assert detectar_rol(titulo) == rol


# --- Consolidación -------------------------------------------------------------
def _registro(fuente, id_, titulo, texto, busqueda="t", trunc=False, fecha="2026-10-16"):
    return {"fuente": fuente, "id_fuente": id_, "titulo_raw": titulo, "texto": texto, "texto_truncado": trunc,
            "url": "", "fecha_publicacion": "", "fecha_captura": fecha, "pais": "Colombia", "ubicacion": "",
            "remoto": False, "nivel_estudios": "", "seniority": "", "meses_experiencia": "", "sector": "",
            "prestador": "", "etiquetas_fuente": "", "busqueda": busqueda}


LARGO = "Requisitos: experiencia en Python, SQL y desarrollo de APIs REST con buenas prácticas. " * 4


def test_consolidar_identificador_estable_y_busquedas_acumuladas():
    regs = [_registro("spe", "1", "Desarrollador Python", LARGO, "python", fecha="2026-10-20"),
            _registro("spe", "1", "Desarrollador Python", LARGO, "backend", fecha="2026-10-16")]
    v, _ = consolidar(regs, "2026-2")
    assert len(v) == 1
    assert v[0]["vid"] == vid("spe", "1")
    assert v[0]["busquedas"] == "python;backend"
    assert v[0]["fecha_captura"] == "2026-10-16"


def test_consolidar_entre_fuentes_conserva_el_texto_completo():
    regs = [_registro("spe", "9", "Data Engineer", LARGO, trunc=True),
            _registro("getonbrd", "x", "Data Engineer", LARGO, trunc=False)]
    v, s = consolidar(regs, "2026-2")
    assert len(v) == 1 and v[0]["fuente"] == "getonbrd" and s["duplicado_entre_fuentes"] == 1


def test_consolidar_descarta_no_ti_y_textos_cortos():
    regs = [_registro("spe", "1", "Ejecutivo/a Comercial", LARGO),
            _registro("spe", "2", "Desarrollador Java", "Java."),
            _registro("spe", "3", "Desarrollador Java", LARGO)]
    v, s = consolidar(regs, "2026-2")
    assert [r["id_fuente"] for r in v] == ["3"]
    assert s["no_ti"]["spe"] == 1 and s["cortas"]["spe"] == 1


# --- Descarga con red simulada -----------------------------------------------
class _Resp:
    def __init__(self, datos=None, texto="", status=200):
        self._datos, self.text, self.status_code, self.encoding = datos, texto, status, None

    def json(self):
        return self._datos

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _SesionSPE:
    def __init__(self):
        self.headers, self.llamadas, self._estados = {}, [], iter(["processing", "completed"])

    def post(self, url, params, timeout):
        self.llamadas.append(("POST", url, params))
        return _Resp({"jobId": "abc"})

    def get(self, url, timeout, params=None):
        self.llamadas.append(("GET", url, params))
        if url.endswith("/status"):
            return _Resp({"status": next(self._estados)})
        return _Resp(texto=CSV_SPE)


def test_spe_flujo_de_exportacion_guarda_crudo_y_es_idempotente(tmp_path):
    sesion = _SesionSPE()
    s = VacantesSPEScraper(["desarrollador java"], tmp_path, "PAE-UNAL-prueba", pausa_segundos=0, sesion=sesion)
    regs = s.raspar()
    assert len(regs) == 5
    assert sesion.llamadas[0][2] == {"page": 1, "BUSQUEDA": "desarrollador java"}
    assert sesion.headers["User-Agent"] == "PAE-UNAL-prueba"
    crudos = list(tmp_path.glob("*/spe/*.csv"))
    assert len(crudos) == 1 and crudos[0].with_suffix(".fuente.json").exists()
    n = len(sesion.llamadas)
    s.raspar()                       # segunda corrida el mismo día: no vuelve a la red
    assert len(sesion.llamadas) == n


class _SesionGoB:
    def __init__(self):
        self.headers, self.paginas = {}, []

    def get(self, url, params, timeout):
        self.paginas.append(params["page"])
        datos = json.loads(json.dumps(JSON_GOB))
        datos["meta"] = {"page": params["page"], "per_page": 120, "total_pages": 2}
        return _Resp(datos)


def test_getonbrd_pagina_hasta_el_total(tmp_path):
    sesion = _SesionGoB()
    g = VacantesGetOnBoardScraper(["data-science-analytics"], tmp_path, "PAE-UNAL-prueba", pausa_segundos=0, sesion=sesion)
    regs = g.raspar()
    assert sesion.paginas == [1, 2] and len(regs) == 4
    assert len(list(tmp_path.glob("*/getonbrd/*_p*.json"))) == 2


# --- De punta a punta sin red ----------------------------------------------------
def test_cli_consolida_desde_crudos(tmp_path, monkeypatch):
    raiz = tmp_path / "data/raw/vacantes/2026-2/2026-10-16"
    (raiz / "spe").mkdir(parents=True)
    (raiz / "getonbrd").mkdir(parents=True)
    shutil.copy(FIX / "spe_desarrollador_java.csv", raiz / "spe" / "desarrollador_java.csv")
    (raiz / "spe" / "desarrollador_java.fuente.json").write_text(
        json.dumps({"termino": "desarrollador java", "fecha_captura": "2026-10-16"}), encoding="utf-8")
    shutil.copy(FIX / "getonbrd_data_science_p1.json", raiz / "getonbrd" / "data-science-analytics_p01.json")
    (tmp_path / "config.yaml").write_text("lote: '2026-2'\nroles_objetivo: [desarrollador_backend]\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["--solo-consolidar"]) == 0
    with open(tmp_path / "data/vacantes/vacantes_2026-2.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 7 and {f["fuente"] for f in filas} == {"spe", "getonbrd"}
    assert "desarrollador_backend" in (tmp_path / "data/vacantes/reporte_2026-2.md").read_text(encoding="utf-8")


# --- Robustez ante una fuente caída ----------------------------------------------
def test_una_fuente_caida_no_detiene_la_otra(tmp_path, monkeypatch):
    def spe_falla(self, solo_primero=False):
        raise RuntimeError("certificado no válido")

    def gob_ok(self, solo_primero=False):
        destino = self.dir_crudos / "2026-10-17" / "getonbrd"
        destino.mkdir(parents=True)
        shutil.copy(FIX / "getonbrd_data_science_p1.json", destino / "data-science-analytics_p01.json")
        return [1, 2]

    monkeypatch.setattr(VacantesSPEScraper, "raspar", spe_falla)
    monkeypatch.setattr(VacantesGetOnBoardScraper, "raspar", gob_ok)
    monkeypatch.setattr(cli, "usar_certificados_del_sistema", lambda: True)
    (tmp_path / "config.yaml").write_text("lote: '2026-2'\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert cli.main([]) == 1  # termina con error, pero...
    with open(tmp_path / "data/vacantes/vacantes_2026-2.csv", encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 2  # ...consolida lo que sí se capturó


def test_ocultar_contactos_quita_correos_y_telefonos_sin_tocar_el_resto():
    t = ("Envía tu CV a ana.perez@empresa.com.co o al 321 425 3239. WhatsApp: +57 311 860 4933, WP3015289266, "
         "fijo (604) 444 5566. Requisitos: 3 años con Python 3.11 y SQL; salario 4.500.000.")
    o = ocultar_contactos(t)
    assert "@" not in o and "3239" not in o and "4933" not in o and "3015289266" not in o and "5566" not in o
    assert o.count("[teléfono]") == 4 and o.count("[correo]") == 1
    assert "3 años con Python 3.11 y SQL; salario 4.500.000." in o
