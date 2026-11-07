"""Uso del clasificador entrenado: textos → probabilidades y conceptos."""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np

from src.modelo.embeddings import codificar_con_cache, crear_embedder


class Clasificador:
    def __init__(self, raiz: Path, cfg: dict, lote: str, corpus_respaldo: list[str] | None = None):
        raiz = Path(raiz)
        datos = joblib.load(raiz / f"data/models/clasificador_{lote}.joblib")
        self.modelo = datos["modelo"]
        self.conceptos: list[str] = datos["conceptos"]
        self.umbral: float = datos["umbral"]
        self.meta = {k: v for k, v in datos.items() if k not in ("modelo", "embedder_tfidf", "tfidf")}
        self.representacion = datos.get("representacion", "embeddings")
        self.tfidf = datos.get("tfidf")
        self.embedder = datos.get("embedder_tfidf") or crear_embedder(raiz, cfg["embeddings"], corpus_respaldo=corpus_respaldo)
        if self.embedder.nombre != datos["embeddings"]:
            raise ValueError(f"El modelo se entrenó con {datos['embeddings']} y hay {self.embedder.nombre}")
        self.cache = raiz / "data/cache"

    def probabilidades(self, textos: list[str], etiqueta_cache: str = "consulta") -> np.ndarray:
        from src.modelo.entrenar import representar
        from src.vacantes.texto import normalizar
        X = codificar_con_cache(self.embedder, textos, self.cache, etiqueta_cache)
        F = representar(self.representacion, X, [normalizar(t) for t in textos], self.tfidf)
        return self.modelo.predict_proba(F)

    def predecir(self, textos: list[str], etiqueta_cache: str = "consulta", umbral: float | None = None) -> list[set[str]]:
        p = self.probabilidades(textos, etiqueta_cache)
        u = self.umbral if umbral is None else umbral
        return [{self.conceptos[k] for k in np.flatnonzero(fila >= u)} for fila in p]
