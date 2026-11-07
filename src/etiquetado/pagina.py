"""Genera la página de etiquetado manual de la muestra de prueba.

Toma las 200 vacantes de data/etiquetado/prueba_<lote>.json y los conceptos
del catálogo (data/catalogo/conceptos.yaml, D14) y produce un HTML
autocontenido que se publica como página privada. Se etiqueta por concepto;
bajo cada concepto la página muestra las herramientas que agrupa, y el buscador
encuentra un concepto por cualquiera de ellas. Las marcas se guardan en el
almacenamiento de la página (colección "etiquetas", un documento por `vid`).

Uso:
    python -m src.etiquetado.pagina [lote]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos, validar
from src.etiquetado.particion import orden_balanceado

_RUIDO = {"lenguaje", "lenguajes", "programacion", "desarrollo", "experiencia", "con", "los", "las", "del",
          "para", "por", "una", "uno", "the", "and", "solo", "sql", "python", "java", "rust", "node", "kotlin"}


def palabras_busqueda(slug: str, patrones: list[str]) -> str:
    """Términos legibles de los patrones, para que el buscador encuentre 'jenkins' en DevOps y CI/CD."""
    vistos: list[str] = []
    for p in patrones:
        limpio = re.sub(r"\(\?<?[!=][^)]*\)", " ", p)
        limpio = limpio.replace("\\b", " ").replace("\\s", " ").replace("\\.", ".").replace("\\+", "+")
        for t in re.findall(r"[a-z][a-z0-9+#.]{2,}", limpio):
            t = t.strip(".")
            if t not in _RUIDO and t not in vistos:
                vistos.append(t)
    return " ".join(vistos + [slug.replace("_", " ")])


def terminos_concepto(concepto: dict, catalogo: dict) -> str:
    """Palabras con que el buscador encuentra un concepto: su nombre, su muestra y sus herramientas."""
    partes = [concepto["etiqueta"], concepto["muestra"]]
    for h in concepto["herramientas"]:
        partes += [catalogo[h]["etiqueta"], palabras_busqueda(h, catalogo[h]["patrones"])]
    return " ".join(partes)


_FIN_FRASE = re.compile(r"(?<=[.!?;])[ \t]+(?=[¡¿\"“(A-ZÁÉÍÓÚÑ•▪●])")
_FRASE_PEGADA = re.compile(r"(?<=[a-záéíóúñ)][.!?])(?=[¡¿]|[A-ZÁÉÍÓÚÑ][a-záéíóúñ])")  # "equipo.Elaborar", no "ASP.NET"
_VIÑETA = re.compile(r"[ \t]+(?=[•▪●][ \t]|\*[¡¿A-ZÁÉÍÓÚÑ])")


def texto_legible(texto: str) -> str:
    """Parte en líneas los avisos de un solo párrafo (típicos del SPE) para leerlos de un vistazo.

    Solo pone saltos de línea al final de cada frase (también cuando la fuente pegó
    dos frases sin espacio, "equipo.Elaborar") y antes de viñetas en línea: no quita,
    resume ni reescribe ninguna palabra.
    """
    t = _VIÑETA.sub("\n", _FRASE_PEGADA.sub("\n", _FIN_FRASE.sub("\n", texto)))
    return re.sub(r"\n{3,}", "\n\n", t)


META_MINIMA = 100  # D6: el prefijo balanceado de 100 es la muestra mínima; 200 si hay tiempo


def construir(raiz: Path, lote: str) -> Path:
    catalogo = yaml.safe_load((raiz / "data/catalogo/catalogo.yaml").read_text(encoding="utf-8"))
    conceptos = cargar_conceptos(raiz)
    errores = validar(conceptos, catalogo)
    if errores:
        raise ValueError("conceptos.yaml no es válido: " + "; ".join(errores))
    version = conceptos["version"]
    vacantes = orden_balanceado(json.loads((raiz / f"data/etiquetado/prueba_{lote}.json").read_text(encoding="utf-8")))
    datos = {
        "lote": lote,
        "version_conceptos": version,
        "categorias": [{"id": a["id"], "nombre": a["nombre"]} for a in conceptos["areas"]],
        "catalogo": [{"slug": s, "etiqueta": c["etiqueta"], "categoria": c["area"], "muestra": c["muestra"],
                      "se_marca": " ".join(c["se_marca"].split()), "curricular": c["curricular"],
                      "incluye": terminos_concepto(c, catalogo)}
                     for s, c in conceptos["conceptos"].items()],
        "meta": min(META_MINIMA, len(vacantes)),
        "vacantes": [{**{k: v[k] for k in ("vid", "titulo", "fuente", "url", "texto_truncado")},
                      "texto": texto_legible(v["texto"])} for v in vacantes],
    }
    catalogo = conceptos["conceptos"]
    json_seguro = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    plantilla = (raiz / "src/etiquetado/plantilla_etiquetado.html").read_text(encoding="utf-8")
    html = (plantilla.replace("__LOTE__", lote).replace("__VERSION_CONCEPTOS__", version)
            .replace("__N_COMPETENCIAS__", str(len(catalogo))).replace("__N_VACANTES__", str(len(vacantes)))
            .replace("__DATOS__", json_seguro))
    salida = raiz / f"data/etiquetado/herramienta_etiquetado_{lote}.html"
    salida.write_text(html, encoding="utf-8")
    return salida


if __name__ == "__main__":
    lote = (sys.argv[1:] or ["2026-2"])[0]
    print(construir(Path("."), lote))
