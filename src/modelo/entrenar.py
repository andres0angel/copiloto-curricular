"""Entrenamiento del clasificador multietiqueta vacante → conceptos (RF-08, §9.10).

Representación (clasificador.representacion):
  - "embeddings": embeddings de la vacante (título + texto), ver embeddings.py;
  - "tfidf": TF-IDF de palabras y bigramas sobre el texto normalizado;
  - "embeddings+tfidf" (por defecto): ambas, concatenadas. Se eligió en validación (07-11-2026): los
    embeddings solos llegaron a F1 0,65 y con TF-IDF a 0,78. La guía define los conceptos por menciones
    explícitas, y esa señal léxica es la que los embeddings de oración diluyen. Cada entrenamiento vuelve a
    medir las tres variantes en validación y las deja en el resumen (ablación).
Modelo: uno contra el resto con regresión logística balanceada, un clasificador
binario por concepto. Es deliberadamente sencillo: entrena en segundos en CPU
(RNF-02) y sus probabilidades son interpretables.

Umbral de decisión (D7): se elige en un conjunto de validación separado del
entrenamiento (15 %), maximizando el F1 micro. La muestra de prueba humana no
se toca aquí: solo se usa en evaluar.py.

Salida: data/models/clasificador_<lote>.joblib y su resumen .json.

Uso:
    python -m src.modelo.entrenar
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import yaml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer

from src.catalogo.conceptos import cargar_conceptos
from src.modelo.datos import cargar_vacantes, etiquetas_entrenamiento, texto_vacante
from src.modelo.embeddings import EmbedderTFIDF, codificar_con_cache, crear_embedder
from src.vacantes.texto import normalizar

RAIZ = Path(__file__).resolve().parents[2]


def elegir_umbral(y: np.ndarray, p: np.ndarray, rejilla=np.round(np.arange(0.10, 0.91, 0.025), 3)) -> tuple[float, list]:
    curva = []
    for u in rejilla:
        curva.append((float(u), float(f1_score(y, (p >= u).astype(int), average="micro", zero_division=0))))
    mejor = max(curva, key=lambda x: (x[1], -abs(x[0] - 0.5)))
    return mejor[0], curva


def vectorizador_tfidf(ccfg: dict):
    from sklearn.feature_extraction.text import TfidfVectorizer
    return TfidfVectorizer(ngram_range=(1, 2), min_df=int(ccfg.get("tfidf_min_df", 3)),
                           max_features=int(ccfg.get("tfidf_max_features", 40000)), sublinear_tf=True,
                           token_pattern=r"(?u)[a-z0-9+#.]{2,}")


def representar(representacion: str, X_emb, normalizados: list[str], tfidf):
    """Matriz de características según la representación elegida (densa o dispersa)."""
    from scipy import sparse
    if representacion == "embeddings":
        return X_emb
    T = tfidf.transform(normalizados)
    if representacion == "tfidf":
        return T
    return sparse.hstack([sparse.csr_matrix(X_emb), T]).tocsr()


def entrenar(raiz: Path, cfg: dict, lote: str) -> dict:
    inicio = time.time()
    ccfg, ecfg = cfg["clasificador"], cfg["embeddings"]
    vacantes = cargar_vacantes(raiz, lote)
    etiquetas, fuente = etiquetas_entrenamiento(raiz, lote, ccfg.get("fuente_etiquetas", "auto"), vacantes)
    por_vid = {v["vid"]: v for v in vacantes}
    vids = sorted(etiquetas)
    textos = [texto_vacante(por_vid[v]) for v in vids]
    embedder = crear_embedder(raiz, ecfg, corpus_respaldo=[texto_vacante(v) for v in vacantes])
    X = codificar_con_cache(embedder, textos, raiz / "data/cache", f"vacantes_{lote}")

    conceptos = list(cargar_conceptos(raiz)["conceptos"])
    mlb = MultiLabelBinarizer(classes=conceptos)
    Y = mlb.fit_transform([etiquetas[v] for v in vids])
    rng = np.random.default_rng(int(ccfg.get("random_state", 42)))
    idx = rng.permutation(len(vids))
    n_val = int(round(len(vids) * float(ccfg.get("fraccion_validacion", 0.15))))
    val, tr = idx[:n_val], idx[n_val:]
    minimo = int(ccfg.get("min_positivos_por_clase", 5))
    positivos = Y[tr].sum(0)
    activos = [k for k, c in enumerate(conceptos) if positivos[k] >= minimo]
    descartados = {conceptos[k]: int(positivos[k]) for k in range(len(conceptos)) if k not in activos}

    def modelo(C: float):
        return OneVsRestClassifier(LogisticRegression(max_iter=3000, class_weight="balanced", C=C, solver="liblinear"))

    normalizados = [normalizar(t) for t in textos]
    representacion = ccfg.get("representacion", "embeddings+tfidf")
    C_por_rep = {"embeddings": float(ccfg.get("C_embeddings", 1.0)), "tfidf": float(ccfg.get("C", 16.0)),
                 "embeddings+tfidf": float(ccfg.get("C", 16.0))}
    # TF-IDF ajustado solo con la partición de entrenamiento para medir en validación sin fuga
    tfidf_tr = vectorizador_tfidf(ccfg).fit([normalizados[i] for i in tr])
    ablacion, elegido = {}, None
    for rep in ("embeddings", "tfidf", "embeddings+tfidf"):
        F = representar(rep, X, normalizados, tfidf_tr)
        clf = modelo(C_por_rep[rep]).fit(F[tr], Y[tr][:, activos])
        p_val = clf.predict_proba(F[val])
        u, curva_rep = elegir_umbral(Y[val][:, activos], p_val)
        pred_val = (p_val >= u).astype(int)
        ablacion[rep] = {"C": C_por_rep[rep], "umbral": u,
                         "f1_micro": round(float(f1_score(Y[val][:, activos], pred_val, average="micro", zero_division=0)), 4),
                         "f1_macro": round(float(f1_score(Y[val][:, activos], pred_val, average="macro", zero_division=0)), 4)}
        if rep == representacion:
            elegido = (u, curva_rep, ablacion[rep])
    umbral, curva, r_val = elegido
    f1v, f1v_macro = r_val["f1_micro"], r_val["f1_macro"]
    tfidf = vectorizador_tfidf(ccfg).fit(normalizados) if representacion != "embeddings" else None
    final = modelo(C_por_rep[representacion]).fit(representar(representacion, X, normalizados, tfidf), Y[:, activos])
    version = cargar_conceptos(raiz)["version"]
    salida = {
        "modelo": final, "conceptos": [conceptos[k] for k in activos], "umbral": umbral,
        "embeddings": embedder.nombre, "fuente_etiquetas": fuente, "version_conceptos": version, "lote": lote,
        "representacion": representacion, "tfidf": tfidf,
    }
    if isinstance(embedder, EmbedderTFIDF):      # el respaldo de desarrollo se guarda ajustado
        salida["embedder_tfidf"] = embedder
    carpeta = raiz / "data/models"
    carpeta.mkdir(parents=True, exist_ok=True)
    joblib.dump(salida, carpeta / f"clasificador_{lote}.joblib")
    resumen = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "lote": lote, "fuente_etiquetas": fuente, "embeddings": embedder.nombre, "version_conceptos": version,
        "n_entrenamiento": int(len(tr)), "n_validacion": int(len(val)), "n_total": len(vids),
        "conceptos_activos": len(activos), "conceptos_descartados_por_pocos_positivos": descartados,
        "representacion": representacion, "ablacion_validacion": ablacion,
        "umbral_decision": umbral, "f1_micro_validacion": round(f1v, 4), "f1_macro_validacion": round(f1v_macro, 4),
        "curva_umbral_validacion": curva, "segundos": round(time.time() - inicio, 1),
        "positivos_por_concepto": {conceptos[k]: int(Y[:, k].sum()) for k in range(len(conceptos))},
    }
    (carpeta / f"clasificador_{lote}.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    return resumen


def main() -> int:
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    r = entrenar(RAIZ, cfg, cfg["lote"])
    print(f"Etiquetas: {r['fuente_etiquetas']} · {r['n_total']} vacantes · {r['conceptos_activos']} conceptos")
    print(f"Embeddings: {r['embeddings']}")
    print(f"Umbral elegido en validación: {r['umbral_decision']} (F1 micro {r['f1_micro_validacion']}, "
          f"macro {r['f1_macro_validacion']}) · {r['segundos']} s")
    if r["conceptos_descartados_por_pocos_positivos"]:
        print(f"Descartados por < {cfg['clasificador']['min_positivos_por_clase']} positivos: "
              f"{r['conceptos_descartados_por_pocos_positivos']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
