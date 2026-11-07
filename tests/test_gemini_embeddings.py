"""Pruebas del etiquetado con Gemini (sin llamar a la API) y de los embeddings ONNX."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from src.catalogo.conceptos import cargar_conceptos
from src.etiquetado import gemini
from src.etiquetado.prompt import (esquema_respuesta, instruccion_sistema, mensaje_lote, reglas_de_la_guia,
                                   validar_respuesta)
from src.modelo.descargar_embeddings import elegir_archivo
from src.modelo.embeddings import EmbedderONNX, EmbedderTFIDF, codificar_con_cache

RAIZ = Path(__file__).resolve().parents[1]
MINI = RAIZ / "tests/fixtures/onnx_mini"


def test_prompt_usa_la_guia_y_los_criterios_de_cada_concepto():
    conceptos = cargar_conceptos(RAIZ)
    sistema = instruccion_sistema(RAIZ, conceptos)
    assert "No infieras" in reglas_de_la_guia(RAIZ)
    assert "No infieras" in sistema and "**" not in sistema
    for slug, c in conceptos["conceptos"].items():
        assert f"- {slug} — {c['etiqueta']}." in sistema
    esquema = esquema_respuesta(list(conceptos["conceptos"]))
    assert esquema["properties"]["resultados"]["items"]["properties"]["conceptos"]["items"]["enum"] == list(conceptos["conceptos"])
    msj = mensaje_lote([{"vid": "a1", "titulo": "T", "texto": "x", "texto_truncado": True}])
    assert "### Aviso a1 (el texto viene recortado" in msj


def test_validar_respuesta_descarta_lo_que_no_se_pidio():
    datos = {"resultados": [
        {"vid": "a", "conceptos": ["nube", "inventado", "nube"], "ninguno": True},
        {"vid": "zzz", "conceptos": ["nube"], "ninguno": False},
    ]}
    por_vid, problemas = validar_respuesta(datos, ["a", "b"], {"nube", "redes"})
    assert por_vid == {"a": {"conceptos": ["nube"], "ninguno": False}}  # ninguno contradictorio se corrige
    assert any("inventado" in p for p in problemas)
    assert any("zzz" in p for p in problemas) and any("sin resultado: ['b']" in p for p in problemas)


def test_corrida_reanuda_desde_el_punto_de_control(tmp_path, monkeypatch):
    """Simula Gemini: la segunda corrida no vuelve a pedir lo ya etiquetado."""
    vacs = [{"vid": f"v{i}", "titulo": "t", "texto": "x", "texto_truncado": False} for i in range(5)]
    llamadas = []

    class Falso:
        modelo = "falso"

        def __init__(self, *a, **k):
            pass

        def etiquetar(self, mensaje):
            vids = [linea.split()[2] for linea in mensaje.splitlines() if linea.startswith("### Aviso")]
            llamadas.append(vids)
            return {"resultados": [{"vid": v, "conceptos": ["nube"], "ninguno": False} for v in vids]}

    monkeypatch.setattr(gemini, "RAIZ", tmp_path)
    monkeypatch.setattr(gemini, "EtiquetadorGemini", Falso)
    monkeypatch.setattr(gemini, "seleccionar", lambda raiz, conjunto, lote: vacs)
    monkeypatch.setattr(gemini, "cargar_conceptos", lambda raiz: {"version": "x", "conceptos": {"nube": {}}})
    monkeypatch.setattr(gemini, "instruccion_sistema", lambda raiz, c: "s")
    (tmp_path / "data/etiquetado").mkdir(parents=True)
    (tmp_path / "config.yaml").write_text(
        "lote: '2026-2'\ngemini: {modelo: falso, vacantes_por_peticion: 2, pausa_segundos: 0}\n", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert gemini.main(["--conjunto", "entrenamiento", "--limite", "3"]) == 0
    assert llamadas == [["v0", "v1"], ["v2"]]
    assert gemini.main(["--conjunto", "entrenamiento"]) == 0
    assert llamadas[-1] == ["v3", "v4"]
    filas = (tmp_path / "data/etiquetado/etiquetas_gemini_entrenamiento_2026-2.csv").read_text(encoding="utf-8").splitlines()
    assert len(filas) == 6 and filas[1].startswith("v0,nube,no,falso")


def test_elegir_archivo_onnx_prefiere_cuantizado():
    assert elegir_archivo(["onnx/model.onnx", "onnx/model_quint8_avx2.onnx"]) == "onnx/model_quint8_avx2.onnx"
    assert elegir_archivo(["onnx/model.onnx", "tokenizer.json"]) == "onnx/model.onnx"
    with pytest.raises(RuntimeError):
        elegir_archivo(["pytorch_model.bin"])


def test_embedder_onnx_ventanas_promedio_y_normalizacion(tmp_path):
    e = EmbedderONNX(MINI, max_tokens=4)  # 2 tokens útiles por ventana: obliga a partir el texto
    texto = "desarrollador backend java spring"
    v = e.codificar([texto, "", texto])
    assert v.shape == (3, 8)
    assert np.allclose(np.linalg.norm(v[[0, 2]], axis=1), 1.0, atol=1e-5)
    assert np.allclose(v[0], v[2])
    # promedio de ventanas = promedio de los tokens (mismo peso por token)
    ids = e.tok.encode(texto, add_special_tokens=False).ids
    ventanas = e._ventanas(texto)
    assert [w[1:-1] for w in ventanas] == [ids[0:2], ids[2:4]]
    cache = codificar_con_cache(e, [texto], tmp_path, "prueba")
    assert np.allclose(cache[0], v[0]) and len(list(tmp_path.glob("emb_prueba_*.npy"))) == 1


def test_embedder_tfidf_respaldo():
    corpus = ["analista de datos power bi", "desarrollador java spring", "analista bi tableros", "java backend apis"] * 3
    e = EmbedderTFIDF(corpus, dim=3)
    x = e.codificar(["analista de datos con power bi", "desarrollador java"])
    assert x.shape == (2, 3)
    assert float(x[0] @ e.codificar(["analista bi tableros"])[0]) > float(x[0] @ e.codificar(["java backend apis"])[0])


def _etiquetador_falso(gemini, monkeypatch, sdk_error):
    """EtiquetadorGemini con un SDK que siempre responde sdk_error y requests simulado."""
    errors = pytest.importorskip("google.genai.errors")

    class Modelos:
        def generate_content(self, **kw):
            raise errors.APIError(sdk_error[0], sdk_error[1])

        def list(self):
            raise errors.APIError(sdk_error[0], sdk_error[1])

    class Cliente:
        models = Modelos()

    monkeypatch.setenv("GEMINI_API_KEY", "AQ.clave-de-prueba")
    import google.genai as g
    monkeypatch.setattr(g, "Client", lambda api_key: Cliente())
    return gemini.EtiquetadorGemini({"modelo": "gemini-2.5-flash", "modelos_alternativos": ["gemini-2.5-flash-lite"],
                                     "temperature": 0, "thinking_budget": 0, "reintentos": 3}, "sistema", {"type": "OBJECT"})


def test_clave_aq_rechazada_por_el_sdk_pasa_a_rest(monkeypatch):
    from src.etiquetado import gemini
    import requests
    llamadas = []

    class Resp:
        def __init__(self, status, datos):
            self.status_code, self._d = status, datos
            self.text = json.dumps(datos)

        def json(self):
            return self._d

    def get(url, headers, params, timeout):
        llamadas.append(("GET", url, headers))
        return Resp(200, {"models": [{"name": "models/gemini-2.5-flash"}]})

    def post(url, headers, json, timeout):
        llamadas.append(("POST", url, headers, json))
        return Resp(200, {"candidates": [{"content": {"parts": [{"text": '{"vacantes": []}'}]}}]})

    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(requests, "post", post)
    err = {"error": {"code": 401, "message": "Request had invalid authentication credentials.", "status": "UNAUTHENTICATED",
                     "details": [{"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}]}}
    e = _etiquetador_falso(gemini, monkeypatch, (401, err))
    assert e.modelo == "gemini-2.5-flash"            # listado por REST tras fallar el SDK
    assert e.etiquetar("hola") == {"vacantes": []}
    assert e.rest is True
    post_ = [c for c in llamadas if c[0] == "POST"][0]
    assert post_[2]["x-goog-api-key"] == "AQ.clave-de-prueba" and "Authorization" not in post_[2]
    assert post_[3]["generationConfig"]["thinkingConfig"] == {"thinkingBudget": 0}
    assert post_[3]["systemInstruction"]["parts"][0]["text"] == "sistema"


def test_clave_rechazada_tambien_por_rest(monkeypatch, tmp_path):
    from src.etiquetado import gemini
    import requests

    class Resp:
        status_code = 400
        text = '{"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}'

    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp())
    monkeypatch.setattr(requests, "post", lambda *a, **k: Resp())
    err = {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}
    e = _etiquetador_falso(gemini, monkeypatch, (400, err))
    with pytest.raises(gemini.ClaveRechazada):
        e.etiquetar("hola")
    # ejecutar() registra el error sin la clave y devuelve 4
    monkeypatch.setattr(gemini, "RAIZ", tmp_path)

    def main_falso(argv=None):
        raise gemini.ClaveRechazada("400: API key not valid AQ.clave-de-prueba")

    monkeypatch.setattr(gemini, "main", main_falso)
    assert gemini.ejecutar(["--conjunto", "prueba"]) == 4
    log = (tmp_path / "data/etiquetado/gemini_error.log").read_text(encoding="utf-8")
    assert "API key not valid" in log and "AQ.clave-de-prueba" not in log and "<CLAVE>" in log


def test_modelo_cerrado_y_cuota_pasan_al_siguiente(monkeypatch):
    """404 'no longer available to new users' y 429 diario: se sigue con el siguiente modelo, no se aborta."""
    from src.etiquetado import gemini
    import requests

    respuestas = {"gemini-3.8-flash": (404, '{"error": {"code": 404, "message": "This model models/gemini-3.8-flash is no longer available to new users.", "status": "NOT_FOUND"}}'),
                  "gemini-3.6-flash": (429, '{"error": {"code": 429, "message": "Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier", "status": "RESOURCE_EXHAUSTED"}}')}
    usados = []

    class Resp:
        def __init__(self, status, text):
            self.status_code, self.text = status, text

        def json(self):
            return json.loads(self.text)

    def post(url, headers, json, timeout):
        modelo = url.split("/models/")[1].split(":")[0]
        usados.append((modelo, json["generationConfig"].get("thinkingConfig")))
        if modelo in respuestas:
            return Resp(*respuestas[modelo])
        return Resp(200, '{"candidates": [{"content": {"parts": [{"text": "{\\"vacantes\\": []}"}]}}]}')

    lista = {"models": [{"name": f"models/{m}"} for m in
                        ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-3.6-flash-image"]]}
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, json.dumps(lista)))
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setenv("GEMINI_API_KEY", "AQ.x")
    monkeypatch.setattr(gemini.EtiquetadorGemini, "__init__", lambda self, *a, **k: None)
    e = gemini.EtiquetadorGemini()
    e.cfg = {"modelo": "gemini-3.8-flash", "modelos_alternativos": ["gemini-3.6-flash", "gemini-flash-latest", "gemini-3.5-flash-lite"],
             "temperature": 0, "thinking_budget": 0, "thinking_level": "low", "reintentos": 6}
    e.sistema, e.esquema, e.clave, e.rest, e.cliente = "s", {"type": "OBJECT"}, "AQ.x", True, None
    e.candidatos = [e.cfg["modelo"], *e.cfg["modelos_alternativos"]]
    e.modelo = e._elegir_modelo()
    assert e.candidatos == ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]   # sin imagen ni 2.5
    assert e.etiquetar("hola") == {"vacantes": []}
    assert [m for m, _ in usados] == ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]
    assert usados[-1][1] == {"thinkingLevel": "low"}


def test_peticion_colgada_se_reintenta(monkeypatch):
    """Si una petición no responde a tiempo, se reintenta en vez de quedarse esperando para siempre."""
    from src.etiquetado import gemini
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)

    class ReadTimeout(Exception):   # mismo nombre que la excepción de httpx/requests
        pass
    intentos = []

    class Respuesta:
        text = '{"vacantes": []}'

    class Modelos:
        def generate_content(self, **kw):
            intentos.append(1)
            if len(intentos) == 1:
                raise ReadTimeout("timed out")
            return Respuesta()

    monkeypatch.setattr(gemini.EtiquetadorGemini, "__init__", lambda self, *a, **k: None)
    e = gemini.EtiquetadorGemini()
    e.cfg = {"temperature": 0, "reintentos": 3}
    e.sistema, e.esquema, e.rest, e.modelo, e.candidatos = "s", {"type": "OBJECT"}, False, "gemini-3.8-flash", ["gemini-3.8-flash"]
    e.cliente = type("C", (), {"models": Modelos()})()
    e.types = pytest.importorskip("google.genai.types")
    assert e.etiquetar("hola") == {"vacantes": []} and len(intentos) == 2


def test_saturacion_persistente_cambia_de_modelo(monkeypatch):
    from src.etiquetado import gemini
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)
    usados = []

    def llamar(self, mensaje, con_thinking):
        usados.append(self.modelo)
        if self.modelo == "gemini-3.8-flash":
            raise gemini._ErrorAPI(503, "UNAVAILABLE: The model is overloaded")
        return '{"vacantes": []}'

    monkeypatch.setattr(gemini.EtiquetadorGemini, "__init__", lambda self, *a, **k: None)
    monkeypatch.setattr(gemini.EtiquetadorGemini, "_llamar", llamar)
    e = gemini.EtiquetadorGemini()
    e.cfg = {"reintentos": 6}
    e.modelo, e.candidatos = "gemini-3.8-flash", ["gemini-3.8-flash", "gemini-3.6-flash"]
    assert e.etiquetar("hola") == {"vacantes": []}
    assert usados == ["gemini-3.8-flash"] * 3 + ["gemini-3.6-flash"]
