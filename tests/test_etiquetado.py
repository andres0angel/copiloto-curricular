"""Pruebas de la partición entrenamiento / prueba."""
from __future__ import annotations

from collections import Counter

from src.etiquetado.particion import _repartir, crear_particion, split_de


def _vacantes():
    v = []
    for rol, n_spe, n_gob in [("analista_de_datos", 450, 15), ("desarrollador_frontend", 80, 30), ("", 1800, 300)]:
        for i in range(n_spe):
            v.append({"vid": f"{rol}-s{i:04d}", "rol": rol, "fuente": "spe"})
        for i in range(n_gob):
            v.append({"vid": f"{rol}-g{i:04d}", "rol": rol, "fuente": "getonbrd"})
    return v


def test_tamanos_por_rol_y_proporcion_por_fuente():
    vac = _vacantes()
    p = crear_particion(vac)
    prueba = [v for v in vac if p[v["vid"]] == "test"]
    por_rol = Counter(v["rol"] or "(sin rol)" for v in prueba)
    assert por_rol == {"analista_de_datos": 25, "desarrollador_frontend": 25, "(sin rol)": 50}
    fuentes_front = Counter(v["fuente"] for v in prueba if v["rol"] == "desarrollador_frontend")
    assert fuentes_front == {"spe": 18, "getonbrd": 7}  # 80/110 y 30/110 de 25


def test_es_determinista_e_independiente_del_orden():
    vac = _vacantes()
    assert crear_particion(vac) == crear_particion(list(reversed(vac)))


def test_vacantes_nuevas_van_a_entrenamiento():
    p = crear_particion(_vacantes())
    assert split_de("vacante-capturada-despues", p) == "train"


def test_reparto_por_mayor_residuo_suma_exacta():
    assert sum(_repartir(25, {"a": 457, "b": 15}).values()) == 25
    assert _repartir(3, {"a": 1, "b": 100}) == {"a": 0, "b": 3}
    assert _repartir(5, {"a": 2, "b": 2}) == {"a": 2, "b": 2}  # no excede el tamaño del estrato


def test_orden_balanceado_cualquier_prefijo_es_estratificado():
    from src.etiquetado.particion import orden_balanceado
    muestra = []
    for rol, n_spe, n_gob in [("a", 20, 5), ("b", 18, 7), ("c", 25, 0), ("", 38, 12)]:
        muestra += [{"vid": f"{rol}s{i}", "rol": rol, "fuente": "spe"} for i in range(n_spe)]
        muestra += [{"vid": f"{rol}g{i}", "rol": rol, "fuente": "getonbrd"} for i in range(n_gob)]
    orden = orden_balanceado(muestra)
    assert sorted(v["vid"] for v in orden) == sorted(v["vid"] for v in muestra)
    assert orden == orden_balanceado(list(reversed(muestra)))
    total = Counter(v["rol"] for v in muestra)
    for k in range(1, len(orden) + 1):
        prefijo = Counter(v["rol"] for v in orden[:k])
        for rol, n in total.items():
            assert abs(prefijo[rol] - n * k / len(orden)) <= 1, (k, rol)
    for rol in total:  # dentro de cada rol, también por fuente
        sub = [v["fuente"] for v in orden if v["rol"] == rol]
        n_spe = sub.count("spe")
        for k in range(1, len(sub) + 1):
            assert abs(sub[:k].count("spe") - n_spe * k / len(sub)) <= 1, (rol, k)


def test_texto_legible_solo_cambia_espacios():
    from src.etiquetado.pagina import texto_legible
    t = ("Buscamos analista. Requisitos: SQL, Power BI; deseable Python. • AWS • GCP. versión 3.5 estable"
         " Requisitos: *Profesional en sistemas. *Uso de Excel 2*3")
    r = texto_legible(t)
    assert r.split() == t.split()                      # mismas palabras, mismo orden
    pegado = texto_legible("Únete al equipo!Construimos software.Elaborar APIs en ASP.NET y C#.NET.¿Qué harás?")
    assert pegado.splitlines() == ["Únete al equipo!", "Construimos software.", "Elaborar APIs en ASP.NET y C#.NET.¿Qué harás?"]
    assert r.splitlines() == ["Buscamos analista.", "Requisitos: SQL, Power BI; deseable Python.", "• AWS",
                              "• GCP. versión 3.5 estable Requisitos:", "*Profesional en sistemas.", "*Uso de Excel 2*3"]


def test_exportar_valida_contra_particion_y_catalogo(tmp_path):
    import json as _json
    from src.etiquetado.exportar import exportar, leer_documentos
    (tmp_path / "etiquetas").mkdir()
    docs = {
        "a1": {"id": "a1", "data": {"vid": "a1", "competencias": ["sql", "inventada"], "ninguna": False, "nota": "ok"}},
        "a2": {"vid": "a2", "competencias": [], "ninguna": True},
        "a3": {"vid": "a3", "competencias": [], "ninguna": False},
        "b1": {"vid": "b1", "competencias": ["sql"], "ninguna": False},
    }
    for k, d in docs.items():
        (tmp_path / "etiquetas" / f"{k}.json").write_text(_json.dumps(d), encoding="utf-8")
    particion = {"a1": "test", "a2": "test", "a3": "test", "a4": "test", "b1": "train"}
    filas, avisos = exportar(leer_documentos(tmp_path), particion, {"sql", "python"})
    assert [(f["vid"], f["conceptos"], f["ninguna"]) for f in filas] == [("a1", "sql", "no"), ("a2", "", "si")]
    assert avisos["fuera_de_prueba"] == ["b1"]
    assert avisos["vacias"] == ["a3"]
    assert avisos["competencias_desconocidas"] == {"a1": ["inventada"]}
    assert avisos["faltantes"] == ["a3", "a4"]


def test_pagina_se_construye_con_conceptos(tmp_path):
    import json as _json
    import re as _re
    import shutil
    from pathlib import Path
    from src.etiquetado.pagina import construir
    raiz = Path(__file__).resolve().parents[1]
    for rel in ("data/catalogo/catalogo.yaml", "data/catalogo/conceptos.yaml", "src/etiquetado/plantilla_etiquetado.html"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(raiz / rel, tmp_path / rel)
    vac = [{"vid": f"v{i}", "titulo": "t", "texto": "x", "fuente": "spe", "rol": "", "url": "", "texto_truncado": False}
           for i in range(3)]
    (tmp_path / "data/etiquetado").mkdir(parents=True)
    (tmp_path / "data/etiquetado/prueba_2026-2.json").write_text(_json.dumps(vac), encoding="utf-8")
    html = construir(tmp_path, "2026-2").read_text(encoding="utf-8")
    assert "__" not in _re.sub(r"<script.*?</script>", "", html, flags=_re.S).replace("__proto__", "")
    datos = _json.loads(_re.search(r'id="datos">(.*?)</script>', html, _re.S).group(1).replace("<\\/", "</"))
    slugs = {c["slug"] for c in datos["catalogo"]}
    assert len(slugs) == 23 and "ml_ia" in slugs and "nlp" not in slugs
    analisis = next(c for c in datos["catalogo"] if c["slug"] == "analisis_bi")
    assert "power bi" in analisis["incluye"].lower()       # el doble clic en "Power BI" encuentra el concepto
