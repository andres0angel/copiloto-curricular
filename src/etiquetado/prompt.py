"""Prompt de etiquetado con Gemini (anexo C del informe).

Una sola fuente de verdad para los criterios:
  - las reglas se leen de la sección "## Reglas" de docs/guia_etiquetado.md,
    que es la misma guía que siguió el etiquetado manual;
  - el criterio de cada concepto es el campo `se_marca` de
    data/catalogo/conceptos.yaml, el mismo que muestra la página de etiquetado.
Así, si cambia un criterio, cambia en los dos lados a la vez.
"""
from __future__ import annotations

import re
from pathlib import Path

INSTRUCCION_BASE = """Eres un anotador experto en el mercado laboral de tecnología en Colombia.
Recibes avisos de empleo y un catálogo cerrado de conceptos. Para cada aviso,
marca qué conceptos del catálogo PIDE la vacante, siguiendo al pie de la letra
las reglas y los criterios de abajo. Es la misma guía que siguió un anotador humano.

Responde solo con el JSON pedido: un resultado por cada aviso, con su identificador
exacto, la lista de conceptos (slugs del catálogo) y `ninguno` = true solo si la
vacante no pide ningún concepto del catálogo. No expliques nada."""


def reglas_de_la_guia(raiz: Path) -> str:
    """Devuelve el texto de la sección "## Reglas" de la guía de etiquetado."""
    guia = (Path(raiz) / "docs/guia_etiquetado.md").read_text(encoding="utf-8")
    m = re.search(r"^## Reglas\s*\n(.*?)(?=^## )", guia, re.S | re.M)
    if not m:
        raise ValueError("docs/guia_etiquetado.md no tiene la sección '## Reglas'")
    texto = m.group(1).strip()
    return re.sub(r"\*\*(.+?)\*\*", r"\1", texto)  # sin negritas de Markdown


def catalogo_para_prompt(conceptos: dict) -> str:
    lineas = []
    for slug, c in conceptos["conceptos"].items():
        criterio = " ".join(c["se_marca"].split())
        lineas.append(f"- {slug} — {c['etiqueta']}. Se marca si: {criterio}")
    return "\n".join(lineas)


def instruccion_sistema(raiz: Path, conceptos: dict) -> str:
    return (f"{INSTRUCCION_BASE}\n\n# Reglas\n{reglas_de_la_guia(raiz)}\n\n"
            f"# Catálogo de conceptos (slug — nombre. Criterio)\n{catalogo_para_prompt(conceptos)}")


def mensaje_lote(vacantes: list[dict]) -> str:
    partes = [f"Etiqueta estos {len(vacantes)} avisos."]
    for v in vacantes:
        recorte = " (el texto viene recortado por la fuente: etiqueta solo lo que se ve)" if v.get("texto_truncado") else ""
        partes.append(f"\n### Aviso {v['vid']}{recorte}\nTítulo: {v['titulo']}\nTexto:\n{v['texto']}")
    return "\n".join(partes)


def esquema_respuesta(slugs: list[str]) -> dict:
    """Esquema de salida estructurada: los conceptos se restringen a los slugs del catálogo."""
    return {
        "type": "OBJECT",
        "properties": {
            "resultados": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "vid": {"type": "STRING"},
                        "conceptos": {"type": "ARRAY", "items": {"type": "STRING", "enum": list(slugs)}},
                        "ninguno": {"type": "BOOLEAN"},
                    },
                    "required": ["vid", "conceptos", "ninguno"],
                },
            }
        },
        "required": ["resultados"],
    }


def validar_respuesta(datos: dict, vids_esperados: list[str], slugs: set[str]) -> tuple[dict[str, dict], list[str]]:
    """Filtra la respuesta: solo avisos pedidos y slugs del catálogo. Devuelve (por_vid, problemas)."""
    problemas: list[str] = []
    por_vid: dict[str, dict] = {}
    for r in (datos or {}).get("resultados", []):
        vid = str(r.get("vid", "")).strip()
        if vid not in vids_esperados:
            problemas.append(f"vid no pedido: {vid!r}")
            continue
        conceptos = [c for c in dict.fromkeys(r.get("conceptos") or []) if c in slugs]
        fuera = [c for c in (r.get("conceptos") or []) if c not in slugs]
        if fuera:
            problemas.append(f"{vid}: conceptos fuera del catálogo descartados {fuera}")
        ninguno = bool(r.get("ninguno")) and not conceptos
        por_vid[vid] = {"conceptos": conceptos, "ninguno": ninguno}
    faltan = [v for v in vids_esperados if v not in por_vid]
    if faltan:
        problemas.append(f"sin resultado: {faltan}")
    return por_vid, problemas
