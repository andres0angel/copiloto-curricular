"""Representación vectorial de textos (embeddings) con caché.

Backend principal: `onnx`. Ejecuta el modelo multilingüe
sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 (D4) exportado a ONNX,
con onnxruntime y el tokenizador de Hugging Face, sin PyTorch: corre en CPU, en
Windows o Linux, y es lo que usa el sistema entregado (RNF-01). Reproduce lo que
hace sentence-transformers: promedio de los vectores de los tokens (mean pooling)
seguido de normalización L2.

Textos largos: el modelo admite 128 tokens. En vez de truncar (se perdería la
mayor parte de una vacante), el texto se parte en ventanas de 128 tokens, se
calcula el embedding de cada ventana y se promedian, ponderando por número de
tokens.

Backend `tfidf`: TF-IDF de caracteres reducido con SVD. Solo para pruebas
automáticas y desarrollo sin el modelo descargado; no se usa en el sistema final.

El modelo se descarga una vez con `python -m src.modelo.descargar_embeddings`.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np

DIR_MODELOS = Path("data/models/embeddings")


def _hash(textos: list[str], nombre: str) -> str:
    h = hashlib.sha256(nombre.encode())
    for t in textos:
        h.update(hashlib.sha256(t.encode("utf-8")).digest())
    return h.hexdigest()[:16]


class EmbedderONNX:
    """Embeddings de oraciones con un modelo de sentence-transformers exportado a ONNX."""

    def __init__(self, carpeta: Path, max_tokens: int = 128, lote: int = 32):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        carpeta = Path(carpeta)
        manifiesto = json.loads((carpeta / "manifiesto.json").read_text(encoding="utf-8"))
        self.nombre = manifiesto["repo"] + "@" + manifiesto.get("archivo_onnx", "")
        self.dim = None
        self.tok = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        opciones = ort.SessionOptions()
        opciones.intra_op_num_threads = 0
        self.sesion = ort.InferenceSession(str(carpeta / manifiesto["archivo_onnx"]), opciones,
                                           providers=["CPUExecutionProvider"])
        self.entradas = {i.name for i in self.sesion.get_inputs()}
        self.max_tokens = max_tokens
        self.lote = lote
        especiales = manifiesto.get("tokens_especiales", {})
        self.id_ini = especiales.get("inicio", self.tok.token_to_id("<s>"))
        self.id_fin = especiales.get("fin", self.tok.token_to_id("</s>"))
        self.id_pad = especiales.get("relleno", self.tok.token_to_id("<pad>") or 1)

    def _ventanas(self, texto: str) -> list[list[int]]:
        ids = self.tok.encode(texto, add_special_tokens=False).ids or []
        util = self.max_tokens - 2
        trozos = [ids[i:i + util] for i in range(0, max(len(ids), 1), util)] or [[]]
        return [[self.id_ini, *t, self.id_fin] for t in trozos]

    def _codificar_ventanas(self, ventanas: list[list[int]]) -> np.ndarray:
        salida = []
        for i in range(0, len(ventanas), self.lote):
            grupo = ventanas[i:i + self.lote]
            largo = max(len(v) for v in grupo)
            ids = np.full((len(grupo), largo), self.id_pad, dtype=np.int64)
            mask = np.zeros((len(grupo), largo), dtype=np.int64)
            for j, v in enumerate(grupo):
                ids[j, :len(v)] = v
                mask[j, :len(v)] = 1
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.entradas:
                feed["token_type_ids"] = np.zeros_like(ids)
            ultima = self.sesion.run(None, feed)[0]  # [lote, tokens, dim]
            m = mask[..., None].astype(np.float32)
            salida.append((ultima * m).sum(1) / np.clip(m.sum(1), 1e-9, None))
        return np.vstack(salida)

    def codificar(self, textos: list[str]) -> np.ndarray:
        ventanas, dueno, pesos = [], [], []
        for k, t in enumerate(textos):
            for v in self._ventanas(t or ""):
                ventanas.append(v)
                dueno.append(k)
                pesos.append(len(v) - 2 or 1)
        vec = self._codificar_ventanas(ventanas)
        out = np.zeros((len(textos), vec.shape[1]), dtype=np.float32)
        acum = np.zeros(len(textos), dtype=np.float32)
        for fila, k, p in zip(vec, dueno, pesos):
            out[k] += p * fila
            acum[k] += p
        out /= np.clip(acum[:, None], 1e-9, None)
        return out / np.clip(np.linalg.norm(out, axis=1, keepdims=True), 1e-9, None)


class EmbedderTFIDF:
    """Respaldo para pruebas: TF-IDF de n-gramas de caracteres + SVD, ajustado al corpus dado."""

    def __init__(self, corpus: list[str], dim: int = 256, semilla: int = 42):
        self.nombre = f"tfidf-char-svd-{_hash(corpus, str(dim))[:8]}"  # depende del corpus de ajuste
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000,
                                   sublinear_tf=True, strip_accents="unicode", lowercase=True)
        x = self.vec.fit_transform(corpus)
        self.svd = TruncatedSVD(n_components=min(dim, x.shape[1] - 1), random_state=semilla).fit(x)

    def codificar(self, textos: list[str]) -> np.ndarray:
        z = self.svd.transform(self.vec.transform(textos)).astype(np.float32)
        return z / np.clip(np.linalg.norm(z, axis=1, keepdims=True), 1e-9, None)


def modelo_disponible(raiz: Path, carpeta: str) -> Path | None:
    c = Path(raiz) / DIR_MODELOS / carpeta
    return c if (c / "manifiesto.json").exists() else None


def crear_embedder(raiz: Path, cfg: dict, corpus_respaldo: list[str] | None = None):
    """Devuelve el embedder configurado. Si el modelo ONNX no está descargado y se permite, usa TF-IDF."""
    backend = cfg.get("backend", "onnx")
    if backend == "onnx":
        carpeta = modelo_disponible(raiz, cfg["carpeta"])
        if carpeta:
            return EmbedderONNX(carpeta, max_tokens=int(cfg.get("max_tokens", 128)))
        if not (cfg.get("permitir_respaldo_tfidf", False) or os.environ.get("COPILOTO_PERMITIR_TFIDF") == "1"):
            raise FileNotFoundError(
                f"No está descargado el modelo de embeddings en {DIR_MODELOS / cfg['carpeta']}. "
                "Ejecuta: python -m src.modelo.descargar_embeddings")
        print("  aviso: modelo ONNX no descargado; se usa el respaldo TF-IDF (solo desarrollo)")
    if corpus_respaldo is None:
        raise ValueError("El respaldo TF-IDF necesita un corpus para ajustarse")
    return EmbedderTFIDF(corpus_respaldo)


def codificar_con_cache(embedder, textos: list[str], carpeta_cache: Path, etiqueta: str) -> np.ndarray:
    """Calcula (o recupera) los embeddings de una lista de textos. La clave incluye el modelo y los textos."""
    carpeta_cache = Path(carpeta_cache)
    carpeta_cache.mkdir(parents=True, exist_ok=True)
    clave = _hash(textos, embedder.nombre)
    ruta = carpeta_cache / f"emb_{etiqueta}_{clave}.npy"
    if ruta.exists():
        return np.load(ruta)
    x = embedder.codificar(textos)
    np.save(ruta, x)
    return x
