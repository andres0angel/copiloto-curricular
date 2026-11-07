"""Carga de vacantes y etiquetas para entrenar y evaluar el clasificador.

Fuentes de etiquetas de entrenamiento (clasificador.fuente_etiquetas):
  gemini    data/etiquetado/etiquetas_gemini_entrenamiento_<lote>.csv (lo previsto, RF-07)
  patrones  conceptos detectados por los patrones del catálogo (supervisión débil). Sirve
            como línea base y para probar la tubería mientras no hay etiquetas de Gemini.
  auto      gemini si cubre al menos el 80 % del entrenamiento; si no, patrones.

Las vacantes de prueba nunca entran al entrenamiento, venga de donde venga la etiqueta.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos, conceptos_de
from src.catalogo.frecuencias import detectar
from src.etiquetado.particion import leer_particion
from src.vacantes.texto import normalizar


def texto_vacante(v: dict) -> str:
    return f"{v.get('titulo_raw') or v.get('titulo', '')}\n{v['texto']}"


def cargar_vacantes(raiz: Path, lote: str) -> list[dict]:
    with open(Path(raiz) / f"data/vacantes/vacantes_{lote}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _leer_etiquetas(ruta: Path, campo: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    with open(ruta, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[r["vid"]] = {c for c in r[campo].split(";") if c}
    return out


class DetectorPatrones:
    """Conceptos que detectan los patrones del catálogo (línea base y supervisión débil)."""

    def __init__(self, raiz: Path):
        raiz = Path(raiz)
        self.catalogo = yaml.safe_load((raiz / "data/catalogo/catalogo.yaml").read_text(encoding="utf-8"))
        for c in self.catalogo.values():
            c["_re"] = [re.compile(p) for p in c["patrones"]]
        self.conceptos = cargar_conceptos(raiz)

    def herramientas(self, texto: str) -> set[str]:
        return set(detectar(normalizar(texto), self.catalogo))

    def __call__(self, texto: str) -> set[str]:
        return conceptos_de(self.herramientas(texto), self.conceptos)


def etiquetas_entrenamiento(raiz: Path, lote: str, fuente: str, vacantes: list[dict]) -> tuple[dict[str, set[str]], str]:
    """Etiquetas para las vacantes de entrenamiento y la fuente efectivamente usada."""
    raiz = Path(raiz)
    particion = leer_particion(raiz / f"data/etiquetado/particion_{lote}.csv")
    train = [v for v in vacantes if particion.get(v["vid"], "train") == "train"]
    ruta_g = raiz / f"data/etiquetado/etiquetas_gemini_entrenamiento_{lote}.csv"
    if fuente in ("gemini", "auto") and ruta_g.exists():
        g = _leer_etiquetas(ruta_g, "conceptos")
        cubiertas = {v["vid"] for v in train} & set(g)
        if fuente == "gemini" or len(cubiertas) >= 0.8 * len(train):
            return {vid: g[vid] for vid in cubiertas}, "gemini"
    if fuente == "gemini":
        raise FileNotFoundError(f"No hay etiquetas de Gemini en {ruta_g}")
    det = DetectorPatrones(raiz)
    return {v["vid"]: det(texto_vacante(v)) for v in train}, "patrones"


REF_GEMINI_REVISADA = "Gemini revisada a mano por muestreo"


def etiquetas_prueba(raiz: Path, lote: str) -> tuple[dict[str, set[str]], str]:
    """Referencia de prueba. Si existe la de Gemini revisada por muestreo (decisión del 07-11-2026), se usa esa;
    si no, la primera pasada humana."""
    raiz = Path(raiz)
    revisada = raiz / f"data/etiquetado/etiquetas_referencia_revisada_{lote}.csv"
    if revisada.exists():
        return _leer_etiquetas(revisada, "conceptos"), REF_GEMINI_REVISADA
    return _leer_etiquetas(raiz / f"data/etiquetado/etiquetas_manuales_{lote}.csv", "conceptos"), "humana (primera pasada)"


def etiquetas_primera_pasada(raiz: Path, lote: str) -> dict[str, set[str]]:
    return _leer_etiquetas(Path(raiz) / f"data/etiquetado/etiquetas_manuales_{lote}.csv", "conceptos")


def etiquetas_gemini_prueba(raiz: Path, lote: str) -> dict[str, set[str]] | None:
    ruta = Path(raiz) / f"data/etiquetado/etiquetas_gemini_prueba_{lote}.csv"
    return _leer_etiquetas(ruta, "conceptos") if ruta.exists() else None
