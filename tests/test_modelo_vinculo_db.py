"""Pruebas de métricas, umbrales, vínculo y base de datos."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np

from src.modelo.entrenar import elegir_umbral as umbral_clasificador
from src.modelo.evaluar import bootstrap, matriz, prf
from src.vinculo.vincular import elegir_umbral as umbral_vinculo

RAIZ = Path(__file__).resolve().parents[1]


def test_prf_micro_y_macro_a_mano():
    y = matriz([{"a", "b"}, {"a"}, set()], ["a", "b", "c"])
    p = matriz([{"a"}, {"a", "c"}, {"b"}], ["a", "b", "c"])
    r = prf(y, p)
    # tp=2 (a,a) fp=2 (c,b) fn=1 (b) → P=0.5 R=2/3 F1=4/7
    assert (r["tp"], r["fp"], r["fn"]) == (2, 2, 1)
    assert abs(r["f1_micro"] - 4 / 7) < 1e-9
    # macro: a → F1 1.0; b → 0; c → 0  (c no está en la referencia pero se predijo)
    assert abs(r["f1_macro"] - 1 / 3) < 1e-9
    ic = bootstrap(y, p, n=200)
    assert ic["f1_micro"][0] <= r["f1_micro"] <= ic["f1_micro"][1]


def test_umbral_del_clasificador_maximiza_f1_en_validacion():
    y = np.array([[1, 0], [1, 1], [0, 1], [0, 0]])
    p = np.array([[0.9, 0.2], [0.6, 0.7], [0.3, 0.65], [0.2, 0.1]])
    u, curva = umbral_clasificador(y, p)
    assert 0.3 < u <= 0.6 and max(f for _, f in curva) == 1.0


def test_umbral_del_vinculo():
    juicios = [(0.8, 1), (0.7, 1), (0.55, 1), (0.5, 0), (0.45, 0), (0.3, 0), (0.6, 0)]
    r = umbral_vinculo(juicios)
    assert r["f1"] == round(2 * 3 / (2 * 3 + 1), 4) and 0.5 < r["umbral"] <= 0.55
    assert r["n_pares"] == 7 and r["positivos"] == 3


def test_base_de_datos_carga_y_es_acumulativa(tmp_path, monkeypatch):
    import shutil

    import yaml

    from src.db.cargar import cargar_todo, registrar_corrida
    for rel in ["data/malla/plan_vigente_2026-2.csv", "data/oferta/contenidos_2026-2.csv", "data/oferta/grupos_2026-2.csv",
                "data/catalogo/conceptos.yaml", "data/catalogo/catalogo.yaml", "data/etiquetado/particion_2026-2.csv",
                "data/etiquetado/etiquetas_manuales_2026-2.csv", "config.yaml"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / rel, tmp_path / rel)
    (tmp_path / "data/vacantes").mkdir(parents=True)
    (tmp_path / "data/vacantes/vacantes_2026-2.csv").write_text(
        "vid,lote,fuente,url,titulo_raw,rol,texto,hash_texto,fecha_captura\n"
        "v1,2026-2,spe,,Analista,analista_de_datos,SQL y Power BI,h1,2026-10-17\n", encoding="utf-8")
    cfg = yaml.safe_load((tmp_path / "config.yaml").read_text(encoding="utf-8"))
    n = cargar_todo(tmp_path, cfg)
    assert n["asignatura"] == 88 and n["vacante"] == 1 and n["grupo"] > 300
    cargar_todo(tmp_path, cfg)          # idempotente: no duplica
    con = sqlite3.connect(tmp_path / cfg["db_path"])
    assert con.execute("SELECT COUNT(*) FROM asignatura").fetchone()[0] == 88
    assert con.execute("SELECT COUNT(*) FROM bloque_horario").fetchone()[0] > 1000
    # otro periodo convive con el anterior (D-5)
    cfg2 = {**cfg, "periodo": "2027-1"}
    for rel in ["data/malla/plan_vigente_2027-1.csv", "data/oferta/contenidos_2027-1.csv", "data/oferta/grupos_2027-1.csv"]:
        shutil.copy(tmp_path / rel.replace("2027-1", "2026-2"), tmp_path / rel)
    cargar_todo(tmp_path, cfg2)
    assert con.execute("SELECT COUNT(DISTINCT periodo) FROM asignatura").fetchone()[0] == 2
    cid = registrar_corrida(tmp_path, cfg, ["base"], "2026-11-07T00:00:00", "2026-11-07T00:01:00")
    assert con.execute("SELECT etapas FROM corrida WHERE id=?", (cid,)).fetchone()[0] == "base"
