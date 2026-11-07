"""Descarga el modelo de embeddings en formato ONNX a data/models/embeddings/<carpeta>/.

Se ejecuta una sola vez, en un equipo con acceso a huggingface.co. Descarga el
tokenizador y una variante ONNX del modelo. Si el repositorio trae variantes
cuantizadas a 8 bits (unas 4 veces más livianas y casi sin pérdida para
similitud semántica), prefiere esas; si no, la de 32 bits. Escribe un
manifiesto con la revisión exacta y los hashes, para que la corrida sea
reproducible (RNF-05).

Uso:
    python -m src.modelo.descargar_embeddings
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]

PREFERENCIA_ONNX = [
    "onnx/model_quint8_avx2.onnx",
    "onnx/model_qint8_avx512_vnni.onnx",
    "onnx/model_qint8_avx512.onnx",
    "onnx/model.onnx",
]


def elegir_archivo(archivos: list[str], preferencia: list[str] = PREFERENCIA_ONNX) -> str:
    for p in preferencia:
        if p in archivos:
            return p
    onnx = sorted(a for a in archivos if a.endswith(".onnx"))
    if not onnx:
        raise RuntimeError("El repositorio no tiene ninguna exportación ONNX")
    return onnx[0]


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def main() -> int:
    from huggingface_hub import HfApi, hf_hub_download

    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))["embeddings"]
    repo, carpeta = cfg["repo"], RAIZ / "data/models/embeddings" / cfg["carpeta"]
    carpeta.mkdir(parents=True, exist_ok=True)
    api = HfApi()
    info = api.model_info(repo)
    archivos = [s.rfilename for s in info.siblings]
    onnx = elegir_archivo(archivos, cfg.get("preferencia_onnx", PREFERENCIA_ONNX))
    print(f"Modelo {repo} (revisión {info.sha[:10]}): se descarga {onnx}")
    destino_onnx = Path(onnx).name
    for remoto, local in [("tokenizer.json", "tokenizer.json"), (onnx, destino_onnx)]:
        p = hf_hub_download(repo, remoto, revision=info.sha)
        shutil.copyfile(p, carpeta / local)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
    manifiesto = {
        "repo": repo,
        "revision": info.sha,
        "archivo_onnx": destino_onnx,
        "origen_onnx": onnx,
        "tokens_especiales": {"inicio": tok.token_to_id("<s>"), "fin": tok.token_to_id("</s>"),
                              "relleno": tok.token_to_id("<pad>")},
        "sha256": {n: sha256(carpeta / n) for n in ("tokenizer.json", destino_onnx)},
        "bytes": {n: (carpeta / n).stat().st_size for n in ("tokenizer.json", destino_onnx)},
    }
    (carpeta / "manifiesto.json").write_text(json.dumps(manifiesto, indent=2), encoding="utf-8")
    from src.modelo.embeddings import EmbedderONNX
    e = EmbedderONNX(carpeta)
    v = e.codificar(["Desarrollador backend con Java y Spring", "Analista de datos con Power BI y SQL",
                     "Programador Java para APIs REST"])
    print(f"Prueba: dimensión {v.shape[1]}; similitud backend–java {float(v[0] @ v[2]):.2f}, "
          f"backend–analista {float(v[0] @ v[1]):.2f}")
    print(f"Listo: {carpeta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
