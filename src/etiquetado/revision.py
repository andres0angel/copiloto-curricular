"""Revisión humana por muestreo de la referencia de prueba y juicio de pares para calibrar el vínculo.

Decisión de Andrés (07-11-2026): cuando su primera pasada y Gemini no coinciden, manda Gemini, porque al
revisar encontró sus etiquetas más alineadas con los avisos. La referencia de prueba es entonces la de
Gemini, revisada a mano por muestreo, como pide el objetivo específico 3 ("etiquetas generadas por Gemini
y una muestra revisada a mano"). La página tiene a lo sumo 30 preguntas:

1. Revisión (`vinculo.n_muestra_revision`, 10). Desacuerdos humano–Gemini tomados al azar, la mitad en cada
   dirección (Gemini marca y la primera pasada no, y al revés). Se pregunta lo mismo en todos los casos,
   "¿la vacante pide este concepto?", sin decir quién lo marcó. La respuesta reemplaza a Gemini en ese par
   y, además, mide con qué frecuencia Gemini acierta cuando los dos difieren.
2. Calibración (`vinculo.n_muestra_calibracion`, 20). Pares asignatura–concepto de la zona de decisión
   (ver src/vinculo/vincular.py, muestra_calibracion): ¿la asignatura enseña el concepto?

Las respuestas se guardan en el almacenamiento de la página (colecciones "revision" y "calibracion").
`aplicar_revision` produce data/etiquetado/etiquetas_referencia_revisada_<lote>.csv y un resumen JSON.

Uso:
    python -m src.etiquetado.revision                                   # construye la página
    python -m src.etiquetado.revision --aplicar data/etiquetado/revision_respuestas   # aplica las respuestas
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.etiquetado.pagina import texto_legible
from src.modelo.datos import DetectorPatrones, cargar_vacantes, etiquetas_gemini_prueba, etiquetas_primera_pasada
from src.vacantes.texto import normalizar

RAIZ = Path(__file__).resolve().parents[2]
_PERMITIDO = re.compile(r"[a-z0-9+#./ ]")


def normalizar_con_mapa(texto: str) -> tuple[str, list[int]]:
    """Igual que `normalizar`, pero devuelve además, para cada carácter, su posición en el texto original.

    Sirve para resaltar en el texto que se muestra lo que los patrones encuentran en el normalizado.
    """
    out: list[str] = []
    idx: list[int] = []
    for i, ch in enumerate(texto or ""):
        for c in unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode().lower():
            c = c if _PERMITIDO.match(c) else " "
            if c == " " and (not out or out[-1] == " "):
                continue
            out.append(c)
            idx.append(i)
    while out and out[-1] == " ":
        out.pop()
        idx.pop()
    return "".join(out), idx


def _unir(tramos: list[list[int]]) -> list[list[int]]:
    tramos = sorted(tramos)
    salida: list[list[int]] = []
    for a, b in tramos:
        if salida and a <= salida[-1][1]:
            salida[-1][1] = max(salida[-1][1], b)
        else:
            salida.append([a, b])
    return salida


class Evidencia:
    """Tramos del texto que corresponden a un concepto: patrones de sus herramientas y términos de su muestra."""

    def __init__(self, det: DetectorPatrones, conceptos: dict):
        self.regex: dict[str, list[re.Pattern]] = {}
        for slug, c in conceptos.items():
            rs = [r for h in c["herramientas"] for r in det.catalogo[h]["_re"]]
            for t in c["muestra"].split(","):
                t = normalizar(t)
                if len(t) >= 3:
                    rs.append(re.compile(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])"))
            self.regex[slug] = rs

    def tramos(self, texto: str, slug: str) -> list[list[int]]:
        norm, idx = normalizar_con_mapa(texto)
        tramos = []
        for r in self.regex[slug]:
            for m in r.finditer(norm):
                a, b = m.span()
                if b > a:
                    tramos.append([idx[a], idx[b - 1] + 1])
        return _unir(tramos)


def desacuerdos(raiz: Path, lote: str) -> list[tuple[str, str, str]]:
    """(vid, concepto, dirección) donde la primera pasada y Gemini difieren. dirección: 'gemini' si solo Gemini lo marca."""
    humano = etiquetas_primera_pasada(raiz, lote)
    gemini = etiquetas_gemini_prueba(raiz, lote) or {}
    salida = []
    for vid in sorted(humano):
        if vid not in gemini:
            continue
        h, g = humano[vid], gemini[vid]
        salida += [(vid, c, "gemini") for c in sorted(g - h)] + [(vid, c, "humano") for c in sorted(h - g)]
    return salida


def muestra_revision(raiz: Path, lote: str, n: int = 10, semilla: int = 42) -> list[tuple[str, str, str]]:
    """n desacuerdos al azar, la mitad de cada dirección si alcanza, repartidos entre conceptos."""
    todos = desacuerdos(raiz, lote)
    rng = random.Random(semilla)
    elegidos: list[tuple[str, str, str]] = []
    for direccion, cuota in (("gemini", n - n // 2), ("humano", n // 2)):
        grupo = [d for d in todos if d[2] == direccion]
        rng.shuffle(grupo)
        vistos: set[str] = set()
        primero = [d for d in grupo if not (d[1] in vistos or vistos.add(d[1]))]   # un concepto distinto cada vez
        resto = [d for d in grupo if d not in primero]
        elegidos += (primero + resto)[:cuota]
    faltan = n - len(elegidos)
    if faltan > 0:   # si una dirección no alcanza, se completa con la otra
        resto = [d for d in todos if d not in elegidos]
        rng.shuffle(resto)
        elegidos += resto[:faltan]
    rng.shuffle(elegidos)
    return elegidos


def preguntas_revision(raiz: Path, lote: str, n: int = 10) -> tuple[list[dict], dict]:
    conceptos = cargar_conceptos(raiz)["conceptos"]
    gemini = etiquetas_gemini_prueba(raiz, lote)
    stats = {"con_gemini": gemini is not None, "desacuerdos": 0, "preguntas": 0}
    if gemini is None:
        return [], stats
    det = DetectorPatrones(raiz)
    evid = Evidencia(det, conceptos)
    vac = {v["vid"]: v for v in cargar_vacantes(raiz, lote)}
    muestra = muestra_revision(raiz, lote, n)
    por_vid: dict[str, list] = {}
    for vid, c, direccion in muestra:
        por_vid.setdefault(vid, []).append((c, direccion))
    salida = []
    for vid, cs in por_vid.items():
        v = vac[vid]
        cuerpo = texto_legible(v["texto"])
        preg = [{"slug": c, "etiqueta": conceptos[c]["etiqueta"], "criterio": " ".join(conceptos[c]["se_marca"].split()),
                 "en_titulo": evid.tramos(v["titulo_raw"], c), "en_texto": evid.tramos(cuerpo, c)} for c, _ in cs]
        salida.append({"vid": vid, "titulo": v["titulo_raw"], "texto": cuerpo,
                       "truncado": v.get("texto_truncado") == "True", "preguntas": preg})
    stats["desacuerdos"] = len(desacuerdos(raiz, lote))
    stats["preguntas"] = len(muestra)
    return salida, stats


def construir(raiz: Path, cfg: dict) -> Path:
    lote, periodo = cfg["lote"], cfg["periodo"]
    vacantes, stats = preguntas_revision(raiz, lote, int(cfg["vinculo"].get("n_muestra_revision", 10)))
    conceptos = cargar_conceptos(raiz)["conceptos"]
    muestra = raiz / f"data/vinculo/muestra_calibracion_{periodo}.json"
    pares = []
    if muestra.exists():
        for p in json.loads(muestra.read_text(encoding="utf-8"))["pares"]:
            pares.append({k: p[k] for k in ("id", "asignatura", "nombre", "descripcion", "concepto", "etiqueta", "criterio")})
    datos = {"lote": lote, "periodo": periodo, "vacantes": vacantes, "pares": pares,
             "etiquetas": {k: v["etiqueta"] for k, v in conceptos.items()}, "stats": stats}
    plantilla = (raiz / "src/etiquetado/plantilla_revision.html").read_text(encoding="utf-8")
    html = plantilla.replace("__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/"))
    salida = raiz / f"data/etiquetado/revision_{lote}.html"
    salida.write_text(html, encoding="utf-8")
    return salida


def leer_documentos(directorio: Path) -> dict[str, dict]:
    out = {}
    for ruta in sorted(Path(directorio).rglob("*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        cuerpo = d["data"] if isinstance(d.get("data"), dict) else d
        out[cuerpo.get("vid") or cuerpo.get("id") or ruta.stem] = cuerpo
    return out


def aplicar_revision(raiz: Path, lote: str, dir_revision: Path, n: int = 10, salida: Path | None = None) -> dict:
    """Referencia de prueba = Gemini, salvo en los desacuerdos que Andrés juzgó, donde manda su respuesta.

    Escribe etiquetas_referencia_revisada_<lote>.csv (solo las vacantes etiquetadas a mano) y
    revision_resumen_<lote>.json, con la tasa de acierto de Gemini en los desacuerdos juzgados.
    """
    humano = etiquetas_primera_pasada(raiz, lote)
    gemini = etiquetas_gemini_prueba(raiz, lote)
    if gemini is None:
        raise FileNotFoundError("Faltan las etiquetas de Gemini de la prueba")
    docs = leer_documentos(dir_revision)
    muestra = muestra_revision(raiz, lote, n)
    juicios = []
    referencia = {vid: set(gemini.get(vid, set())) for vid in humano}
    for vid, c, direccion in muestra:
        r = (docs.get(vid) or {}).get("decisiones", {}).get(c)
        if r not in ("si", "no"):
            continue
        (referencia[vid].add if r == "si" else referencia[vid].discard)(c)
        acierta_gemini = (r == "si") == (direccion == "gemini")
        juicios.append({"vid": vid, "concepto": c, "marcado_por": direccion, "respuesta": r, "acierta_gemini": acierta_gemini})
    salida = Path(salida) if salida else raiz / "data/etiquetado"
    with open(salida / f"etiquetas_referencia_revisada_{lote}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["vid", "conceptos", "ninguna"])
        w.writeheader()
        for vid in sorted(referencia):
            w.writerow({"vid": vid, "conceptos": ";".join(sorted(referencia[vid])), "ninguna": "no" if referencia[vid] else "si"})
    resumen = {"desacuerdos": len(desacuerdos(raiz, lote)), "muestra": len(muestra), "juzgados": len(juicios),
               "acierta_gemini": sum(j["acierta_gemini"] for j in juicios), "juicios": juicios}
    (salida / f"revision_resumen_{lote}.json").write_text(json.dumps(resumen, indent=1, ensure_ascii=False),
                                                                        encoding="utf-8")
    return resumen


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Página de revisión (sin argumentos) o aplicación de las respuestas.")
    ap.add_argument("--aplicar", metavar="DIR", help="carpeta con los documentos JSON de la colección 'revision'")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    if args.aplicar:
        r = aplicar_revision(RAIZ, cfg["lote"], Path(args.aplicar), int(cfg["vinculo"].get("n_muestra_revision", 10)))
        print(f"{r['juzgados']} de {r['muestra']} desacuerdos juzgados ({r['desacuerdos']} en total); "
              f"Gemini acertó en {r['acierta_gemini']}. Referencia: data/etiquetado/etiquetas_referencia_revisada_{cfg['lote']}.csv")
        return 0
    print(construir(RAIZ, cfg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
