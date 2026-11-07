"""Revisión por muestreo (D19): mapa de normalización, tramos de evidencia, muestra de desacuerdos y calibración."""
import csv
import json
from pathlib import Path

import pytest

from src.etiquetado import revision
from src.vacantes.texto import normalizar

RAIZ = Path(__file__).resolve().parents[1]
LOTE = "2026-2"


@pytest.mark.parametrize("texto", ["Ingeniería  de Datos — Python/SQL\n\t(AWS)", "", "   ", "C# y .NET; Node.js", "ﬁnanzas Ñandú"])
def test_normalizar_con_mapa_igual_a_normalizar(texto):
    norm, idx = revision.normalizar_con_mapa(texto)
    assert norm == normalizar(texto)
    assert len(idx) == len(norm)
    assert idx == sorted(idx)


def test_tramos_apuntan_al_texto_original():
    from src.catalogo.conceptos import cargar_conceptos
    from src.modelo.datos import DetectorPatrones
    ev = revision.Evidencia(DetectorPatrones(RAIZ), cargar_conceptos(RAIZ)["conceptos"])
    texto = "Buscamos desarrollador con PYTHON y experiencia en Bases de Datos PostgreSQL."
    trozos = [texto[a:b] for a, b in ev.tramos(texto, "programacion")]
    assert "PYTHON" in trozos
    assert any("PostgreSQL" in t for t in (texto[a:b] for a, b in ev.tramos(texto, "bases_datos_sql")))


def _gemini_sintetico(raiz, lote):
    """Gemini de prueba: igual a la primera pasada, más 'ingles' en las vacantes pares y menos un concepto en las impares."""
    from src.modelo.datos import etiquetas_primera_pasada
    out = {}
    for k, (vid, cs) in enumerate(sorted(etiquetas_primera_pasada(raiz, lote).items())):
        g = set(cs)
        if k % 2 == 0:
            g.add("ingles")
        elif g:
            g.discard(sorted(g)[0])
        out[vid] = g
    return out


hay_manuales = pytest.mark.skipif(not (RAIZ / f"data/etiquetado/etiquetas_manuales_{LOTE}.csv").exists(),
                                  reason="sin etiquetas manuales")


@hay_manuales
def test_sin_gemini_no_hay_preguntas(monkeypatch):
    monkeypatch.setattr(revision, "etiquetas_gemini_prueba", lambda raiz, lote: None)
    preguntas, stats = revision.preguntas_revision(RAIZ, LOTE)
    assert preguntas == [] and stats["con_gemini"] is False


@hay_manuales
def test_muestra_revision_equilibrada_y_determinista(monkeypatch):
    monkeypatch.setattr(revision, "etiquetas_gemini_prueba", _gemini_sintetico)
    m1 = revision.muestra_revision(RAIZ, LOTE, 10)
    m2 = revision.muestra_revision(RAIZ, LOTE, 10)
    assert m1 == m2 and len(m1) == 10 and len(set(m1)) == 10
    direcciones = [d for _, _, d in m1]
    assert direcciones.count("gemini") == 5 and direcciones.count("humano") == 5
    preguntas, stats = revision.preguntas_revision(RAIZ, LOTE, 10)
    assert stats["preguntas"] == 10 and sum(len(v["preguntas"]) for v in preguntas) == 10
    assert all("tipo" not in q for v in preguntas for q in v["preguntas"])   # la página no dice quién lo marcó


@hay_manuales
def test_aplicar_revision_manda_gemini_salvo_lo_juzgado(tmp_path, monkeypatch):
    monkeypatch.setattr(revision, "etiquetas_gemini_prueba", _gemini_sintetico)
    gem = _gemini_sintetico(RAIZ, LOTE)
    muestra = revision.muestra_revision(RAIZ, LOTE, 10)
    docs = tmp_path / "rev"
    docs.mkdir()
    # el autor le da la razón a la primera pasada en todos los juzgados
    por_vid = {}
    for vid, c, direccion in muestra:
        por_vid.setdefault(vid, {})[c] = "no" if direccion == "gemini" else "si"
    for vid, dec in por_vid.items():
        (docs / f"{vid}.json").write_text(json.dumps({"vid": vid, "decisiones": dec}))
    r = revision.aplicar_revision(RAIZ, LOTE, docs, 10, salida=tmp_path)
    assert r["juzgados"] == 10 and r["acierta_gemini"] == 0
    with open(tmp_path / f"etiquetas_referencia_revisada_{LOTE}.csv", encoding="utf-8") as f:
        ref = {x["vid"]: set(filter(None, x["conceptos"].split(";"))) for x in csv.DictReader(f)}
    assert len(ref) == 100
    juzgados = {(v, c) for v, c, _ in muestra}
    for vid, cs in ref.items():
        for c in cs ^ gem[vid]:
            assert (vid, c) in juzgados   # solo cambia lo que se juzgó; lo demás queda como Gemini


def test_muestra_calibracion_en_zona_de_decision(tmp_path, monkeypatch):
    import numpy as np
    import yaml
    from src.malla.rutas import cargar_plan
    from src.vinculo import vincular as V
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    plan = cargar_plan(RAIZ, cfg["periodo"])
    codigos = sorted(plan.asignaturas)[:40]
    conceptos = ["programacion", "frontend", "backend", "bases_datos_sql", "nube"]
    S = np.random.default_rng(0).random((len(codigos), len(conceptos)))
    monkeypatch.setattr(V, "matriz_similitud", lambda raiz, cfg, periodo: (plan, codigos, conceptos, S, "prueba"))
    raiz = tmp_path
    (raiz / "data/catalogo").mkdir(parents=True)
    for f in ("conceptos.yaml",):
        (raiz / "data/catalogo" / f).write_bytes((RAIZ / "data/catalogo" / f).read_bytes())
    ruta = V.muestra_calibracion(raiz, cfg, cfg["periodo"], 20)
    pares = json.loads(ruta.read_text(encoding="utf-8"))["pares"]
    assert len(pares) == 20 and len({p["id"] for p in pares}) == 20
    corte_30 = np.quantile(S, 0.70)
    assert sum(p["score"] >= corte_30 - 1e-4 for p in pares) == 20     # todo en el 30 % superior
    assert sum(p["score"] < np.quantile(S, 0.85) for p in pares) == 4   # una quinta parte de control
    # calibrar: positivos por encima de 0,9
    juicios = tmp_path / "juicios"
    juicios.mkdir()
    for p in pares:
        (juicios / f"{p['id']}.json").write_text(json.dumps({"id": p["id"], "respuesta": "si" if p["score"] > 0.9 else "no"}))
    r = V.calibrar(raiz, cfg["periodo"], juicios)
    assert r["f1"] == 1.0 and 0.85 < r["umbral"] <= 0.95 and len(r["juicios"]) == 20


def test_estandarizar_por_concepto_y_calibracion_por_escala(tmp_path):
    import numpy as np
    from src.vinculo import vincular as V
    S = np.array([[0.5, 0.2], [0.6, 0.3], [0.7, 0.1]])
    Z = V.estandarizar_por_concepto(S)
    assert np.allclose(Z.mean(0), 0) and np.allclose(Z.std(0), 1)
    assert (np.argsort(Z[:, 0]) == np.argsort(S[:, 0])).all()       # mismo orden dentro de cada concepto
    C = V.centrar_por_concepto(S)
    assert np.allclose(C.mean(0), 0) and np.allclose(C.std(0), S.std(0))   # centrar conserva la dispersión
    cfg = {"embeddings": {"repo": "repo/x"}, "vinculo": {"umbral_similitud": 1.5, "escala": "z"}}
    (tmp_path / "data/vinculo").mkdir(parents=True)
    ruta = V.ruta_calibracion(tmp_path, "2026-2")
    ruta.write_text(json.dumps({"embeddings": "repo/x@m.onnx", "umbral": 0.5, "n_pares": 20, "f1": 0.8}))
    assert V.umbral_vigente(tmp_path, cfg, "2026-2")[0] == 1.5        # calibrada en escala cruda: no vale para z
    ruta.write_text(json.dumps({"embeddings": "repo/x@m.onnx+z-por-concepto", "umbral": 1.2, "n_pares": 20, "f1": 0.8}))
    assert V.umbral_vigente(tmp_path, cfg, "2026-2")[0] == 1.2
    cfg["vinculo"]["escala"] = "centrada"
    assert V.umbral_vigente(tmp_path, cfg, "2026-2")[0] == 1.5        # calibrada en z: no vale para la centrada
    ruta.write_text(json.dumps({"embeddings": "repo/x@m.onnx+centrada-por-concepto", "umbral": 0.21, "n_pares": 20, "f1": 0.8}))
    assert V.umbral_vigente(tmp_path, cfg, "2026-2")[0] == 0.21
