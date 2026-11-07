"""Evaluación contra la referencia humana (RF-09, fase 4: gate F1 micro ≥ 0.70).

Compara, sobre las vacantes de prueba etiquetadas a mano:
  - el clasificador entrenado (umbral elegido en validación, no aquí);
  - línea base de patrones del catálogo (reglas sin aprendizaje);
  - Gemini, el "maestro" que etiquetó el entrenamiento, si ya se corrió sobre la prueba.

Reporta P/R/F1 micro y macro con intervalos de confianza bootstrap al 95 %
(remuestreo de vacantes, 2 000 réplicas, semilla 42), el desempeño por concepto
y por rol, y la curva precisión–cobertura del clasificador.

Si existe la referencia revisada (etiquetas_referencia_revisada_<lote>.csv: Gemini revisada
por muestreo, D19), es la principal y también se informa el resultado contra la primera pasada.

Salidas: data/models/evaluacion_<lote>.json y docs/evaluacion_modelo.md

Uso:
    python -m src.modelo.evaluar
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.modelo.datos import (DetectorPatrones, cargar_vacantes, etiquetas_gemini_prueba, etiquetas_primera_pasada,
                              etiquetas_prueba, texto_vacante)

RAIZ = Path(__file__).resolve().parents[2]


def matriz(etiquetas: list[set[str]], conceptos: list[str]) -> np.ndarray:
    idx = {c: k for k, c in enumerate(conceptos)}
    m = np.zeros((len(etiquetas), len(conceptos)), dtype=np.int8)
    for i, s in enumerate(etiquetas):
        for c in s:
            if c in idx:
                m[i, idx[c]] = 1
    return m


def prf(y: np.ndarray, p: np.ndarray) -> dict:
    tp = int((y & p).sum())
    fp = int(((1 - y) & p).sum())
    fn = int((y & (1 - p)).sum())
    P = tp / (tp + fp) if tp + fp else 0.0
    R = tp / (tp + fn) if tp + fn else 0.0
    F = 2 * P * R / (P + R) if P + R else 0.0
    soporte = y.sum(0)
    f1c = []
    for k in range(y.shape[1]):
        if soporte[k] == 0 and p[:, k].sum() == 0:
            continue
        t = int((y[:, k] & p[:, k]).sum())
        pk = t / p[:, k].sum() if p[:, k].sum() else 0.0
        rk = t / soporte[k] if soporte[k] else 0.0
        f1c.append(2 * pk * rk / (pk + rk) if pk + rk else 0.0)
    return {"precision_micro": P, "recall_micro": R, "f1_micro": F,
            "f1_macro": float(np.mean(f1c)) if f1c else 0.0, "tp": tp, "fp": fp, "fn": fn}


def bootstrap(y: np.ndarray, p: np.ndarray, n: int = 2000, semilla: int = 42) -> dict:
    rng = np.random.default_rng(semilla)
    valores = {"f1_micro": [], "f1_macro": [], "precision_micro": [], "recall_micro": []}
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        r = prf(y[idx], p[idx])
        for k in valores:
            valores[k].append(r[k])
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in valores.items()}


def por_concepto(y: np.ndarray, p: np.ndarray, conceptos: list[str]) -> list[dict]:
    filas = []
    for k, c in enumerate(conceptos):
        r = prf(y[:, [k]], p[:, [k]])
        filas.append({"concepto": c, "soporte": int(y[:, k].sum()), "predichos": int(p[:, k].sum()),
                      "precision": r["precision_micro"], "recall": r["recall_micro"], "f1": r["f1_micro"]})
    return filas


def evaluar(raiz: Path, cfg: dict, lote: str) -> dict:
    from src.modelo.predecir import Clasificador

    conceptos_cfg = cargar_conceptos(raiz)
    conceptos = list(conceptos_cfg["conceptos"])
    ref, nombre_ref = etiquetas_prueba(raiz, lote)
    vids = sorted(ref)
    vac = {v["vid"]: v for v in cargar_vacantes(raiz, lote)}
    textos = [texto_vacante(vac[v]) for v in vids]
    Y = matriz([ref[v] for v in vids], conceptos)
    sistemas: dict[str, np.ndarray] = {}
    resumen_modelo: dict = {}
    clf = None
    ruta_modelo = raiz / f"data/models/clasificador_{lote}.joblib"
    if ruta_modelo.exists():
        clf = Clasificador(raiz, cfg, lote, corpus_respaldo=[texto_vacante(v) for v in vac.values()])
        proba = clf.probabilidades(textos, f"prueba_{lote}")
        P_full = np.zeros((len(vids), len(conceptos)))
        for j, c in enumerate(clf.conceptos):
            P_full[:, conceptos.index(c)] = proba[:, j]
        sistemas["clasificador"] = (P_full >= clf.umbral).astype(np.int8)
        resumen_modelo = {**clf.meta, "umbral": clf.umbral}
        curva = []
        for u in np.round(np.arange(0.1, 0.91, 0.05), 2):
            r = prf(Y, (P_full >= u).astype(np.int8))
            curva.append({"umbral": float(u), "precision": r["precision_micro"], "recall": r["recall_micro"],
                          "f1": r["f1_micro"]})
        resumen_modelo["curva_precision_cobertura_prueba"] = curva
    det = DetectorPatrones(raiz)
    sistemas["patrones"] = matriz([det(t) for t in textos], conceptos)
    gem = etiquetas_gemini_prueba(raiz, lote)
    if gem:
        comunes = [v for v in vids if v in gem]
        if len(comunes) == len(vids):
            sistemas["gemini"] = matriz([gem[v] for v in vids], conceptos)
    resultados = {}
    for nombre, Pm in sistemas.items():
        r = prf(Y, Pm)
        resultados[nombre] = {**r, "ic95": bootstrap(Y, Pm), "por_concepto": por_concepto(Y, Pm, conceptos)}
    # Contra la primera pasada, si la referencia principal es la revisada
    primera = None
    if nombre_ref != "humana (primera pasada)":
        p1 = etiquetas_primera_pasada(raiz, lote)
        Y1 = matriz([p1.get(v, set()) for v in vids], conceptos)
        primera = {n: prf(Y1, Pm) for n, Pm in sistemas.items()}
        primera["acuerdo_primera_vs_revisada"] = prf(Y, Y1)
    # Por rol
    roles = sorted({vac[v]["rol"] or "(sin rol)" for v in vids})
    por_rol = {}
    for rol in roles:
        idx = [i for i, v in enumerate(vids) if (vac[v]["rol"] or "(sin rol)") == rol]
        por_rol[rol] = {"n": len(idx), **{n: round(prf(Y[idx], Pm[idx])["f1_micro"], 3) for n, Pm in sistemas.items()}}
    salida = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lote": lote,
        "referencia": nombre_ref, "n_vacantes_prueba": len(vids), "positivos_referencia": int(Y.sum()),
        "modelo": resumen_modelo, "resultados": resultados, "contra_primera_pasada": primera, "por_rol": por_rol,
        "gate_f1_micro": 0.70, "referencia_basada_en_gemini": nombre_ref.startswith("Gemini"),
    }
    carpeta = raiz / "data/models"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"evaluacion_{lote}.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False), encoding="utf-8")
    (raiz / "docs/evaluacion_modelo.md").write_text(informe(salida, conceptos_cfg), encoding="utf-8")
    return salida


def _f(x: float) -> str:
    return f"{x:.2f}"


def informe(s: dict, conceptos_cfg: dict) -> str:
    etiq = {k: v["etiqueta"] for k, v in conceptos_cfg["conceptos"].items()}
    nombres = {"clasificador": "Clasificador (embeddings + regresión logística)", "patrones": "Línea base: patrones del catálogo",
               "gemini": "Gemini (maestro que etiquetó el entrenamiento)"}
    m = s["modelo"]
    lin = [f"# Evaluación del modelo — lote {s['lote']}", "",
           f"Generado por `src/modelo/evaluar.py` el {s['fecha'][:10]}. No editar a mano.", "",
           f"- Referencia: etiquetas {s['referencia']} de {s['n_vacantes_prueba']} vacantes de prueba "
           f"({s['positivos_referencia']} marcas). Muestra estratificada por rol (D6): las cifras globales "
           "sobrerrepresentan los roles pequeños.",
           "- Intervalos: bootstrap al 95 % sobre vacantes (2 000 réplicas)."]
    if m:
        lin += [f"- Clasificador entrenado con etiquetas de **{m.get('fuente_etiquetas')}**, embeddings "
                f"`{m.get('embeddings')}`, umbral {m.get('umbral')} elegido en validación."]
        if m.get("fuente_etiquetas") == "patrones":
            lin += ["- **Provisional:** sin etiquetas de Gemini, el clasificador aprendió de los patrones "
                    "(supervisión débil). Se reemplaza al correr el etiquetado con Gemini."]
    lin += ["", "## Resultado global", "",
            "| Sistema | Precisión | Cobertura (recall) | F1 micro (IC 95 %) | F1 macro |", "|---|---|---|---|---|"]
    for n, r in s["resultados"].items():
        ic = r["ic95"]["f1_micro"]
        lin.append(f"| {nombres.get(n, n)} | {_f(r['precision_micro'])} | {_f(r['recall_micro'])} | "
                   f"**{_f(r['f1_micro'])}** ({_f(ic[0])}–{_f(ic[1])}) | {_f(r['f1_macro'])} |")
    if "clasificador" in s["resultados"]:
        f1 = s["resultados"]["clasificador"]["f1_micro"]
        lin += ["", f"Gate de la fase 4 (F1 micro ≥ {s['gate_f1_micro']:.2f}): "
                + ("**cumplido**." if f1 >= s["gate_f1_micro"] else "**no cumplido**; ver diagnóstico en el informe.")]
    if s.get("contra_primera_pasada"):
        p = s["contra_primera_pasada"]
        lin += ["", "## Contra la primera pasada (sin revisión)", "",
                "| Sistema | F1 micro |", "|---|---|"]
        lin += [f"| {nombres.get(n, n)} | {_f(r['f1_micro'])} |" for n, r in p.items() if n != "acuerdo_primera_vs_revisada"]
        a = p["acuerdo_primera_vs_revisada"]
        lin += ["", f"Acuerdo entre la primera pasada y la revisada: F1 {_f(a['f1_micro'])} "
                f"(la revisión agregó {a['fn']} marcas y quitó {a['fp']})."]
    lin += ["", "## Por rol (F1 micro)", "", "| Rol | n | " + " | ".join(s["resultados"]) + " |",
            "|---|---|" + "---|" * len(s["resultados"])]
    for rol, r in s["por_rol"].items():
        lin.append(f"| {rol} | {r['n']} | " + " | ".join(_f(r[n]) for n in s["resultados"]) + " |")
    principal = "clasificador" if "clasificador" in s["resultados"] else "patrones"
    lin += ["", f"## Por concepto ({nombres[principal].split(' (')[0].lower()})", "",
            "| Concepto | Soporte | Predichos | Precisión | Cobertura | F1 |", "|---|---|---|---|---|---|"]
    for f in sorted(s["resultados"][principal]["por_concepto"], key=lambda f: -f["soporte"]):
        lin.append(f"| {etiq.get(f['concepto'], f['concepto'])} | {f['soporte']} | {f['predichos']} | "
                   f"{_f(f['precision'])} | {_f(f['recall'])} | {_f(f['f1'])} |")
    if m.get("curva_precision_cobertura_prueba"):
        lin += ["", "## Curva precisión–cobertura del clasificador en la prueba (solo informativa)", "",
                "El umbral se eligió en validación; esta curva muestra cómo cambiaría en la prueba.", "",
                "| Umbral | Precisión | Cobertura | F1 |", "|---|---|---|---|"]
        lin += [f"| {c['umbral']:.2f} | {_f(c['precision'])} | {_f(c['recall'])} | {_f(c['f1'])} |"
                for c in m["curva_precision_cobertura_prueba"]]
    return "\n".join(lin) + "\n"


def main() -> int:
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    s = evaluar(RAIZ, cfg, cfg["lote"])
    for n, r in s["resultados"].items():
        print(f"{n:12s} P={r['precision_micro']:.2f} R={r['recall_micro']:.2f} F1 micro={r['f1_micro']:.2f} "
              f"[{r['ic95']['f1_micro'][0]:.2f}–{r['ic95']['f1_micro'][1]:.2f}] macro={r['f1_macro']:.2f}")
    print("Informe: docs/evaluacion_modelo.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
