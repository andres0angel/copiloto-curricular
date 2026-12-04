"""Vínculo asignatura–concepto por similitud de embeddings (RF-11, §9.12, objetivo 4).

Para cada asignatura del plan vigente (obligatorias incluidas: se necesitan para
saber qué cubre lo ya cursado) y cada concepto curricular:
    score = coseno(embedding de la asignatura, embedding del concepto)
    cubre = score ≥ umbral_similitud   (score = similitud coseno centrada por concepto, vinculo.escala)

Textos:
  - asignatura: nombre + descripción publicada en el SIA. Si la descripción tiene
    menos de 200 caracteres (o no existe), se agrega el nombre de su agrupación (§9.5).
  - concepto: nombre + `descripcion` de conceptos.yaml (escrita con vocabulario de
    programa de curso) + herramientas de ejemplo.

Patrones (D23): además del umbral, un par cuenta como vínculo si los patrones del catálogo (los mismos que
detectan herramientas en las vacantes, línea base con F1 0,87) encuentran el concepto en el nombre o la
descripción de la asignatura. Corrige asignaturas de descripción corta o con vocabulario distinto al del
concepto, como Estadística II. En los 35 juicios de calibración la unión sube el F1 de 0,84 a 0,87 sin
falsos positivos nuevos. Se desactiva con vinculo.usar_patrones: false.

Umbral (D8): se calibra con una muestra de 20 pares asignatura–concepto de la zona
de decisión (ver muestra_calibracion), que Andrés juzga a ciegas (sin ver el
score, en orden aleatorio): ¿la asignatura enseña ese concepto? Se elige el
umbral que maximiza el F1 en esa muestra. Mientras no exista la calibración se
usa vinculo.umbral_similitud de config.yaml y la salida lo declara.

Uso:
    python -m src.vinculo.vincular                 # calcula el vínculo
    python -m src.vinculo.vincular --muestra       # genera la muestra de calibración
    python -m src.vinculo.vincular --calibrar DIR  # lee los juicios (JSON) y fija el umbral
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.malla.rutas import cargar_plan
from src.modelo.embeddings import codificar_con_cache, crear_embedder

RAIZ = Path(__file__).resolve().parents[2]


def texto_asignatura(a, agrupaciones: dict) -> str:
    t = f"{a.nombre}. {a.descripcion}".strip()
    if len(a.descripcion or "") < 200:
        nombre_agr = agrupaciones.get(a.agrupacion, {}).get("nombre", a.agrupacion.replace("_", " "))
        t += f" Asignatura de la agrupación {nombre_agr} del plan de Ingeniería de Sistemas e Informática."
    return t


def texto_concepto(c: dict) -> str:
    return f"{c['etiqueta']}. {' '.join(c['descripcion'].split())} Incluye: {c['muestra']}."


def ruta_calibracion(raiz: Path, periodo: str) -> Path:
    return Path(raiz) / f"data/vinculo/calibracion_{periodo}.json"


def umbral_vigente(raiz: Path, cfg: dict, periodo: str) -> tuple[float, str]:
    ruta = ruta_calibracion(raiz, periodo)
    if ruta.exists():
        c = json.loads(ruta.read_text(encoding="utf-8"))
        nombre = c.get("embeddings", "")
        # válida solo si se calibró con el mismo modelo de embeddings y la misma escala (cruda o z por concepto)
        if nombre.startswith(_nombre_embedder_esperado(cfg)) and nombre.endswith(_sufijo_escala(cfg)) \
                and not (not _sufijo_escala(cfg) and "-por-concepto" in nombre):
            return float(c["umbral"]), f"calibrado con {c['n_pares']} pares juzgados (F1 {c['f1']:.2f})"
    return float(cfg["vinculo"]["umbral_similitud"]), "valor inicial de config.yaml (sin calibrar)"


def _nombre_embedder_esperado(cfg: dict) -> str:
    return f"{cfg['embeddings']['repo']}@"


def _escala(cfg: dict) -> str:
    v = cfg["vinculo"]
    return v.get("escala") or ("z" if v.get("estandarizar_por_concepto") else "cruda")


def _sufijo_escala(cfg: dict) -> str:
    return {"cruda": "", "centrada": "+centrada-por-concepto", "z": "+z-por-concepto"}[_escala(cfg)]


def centrar_por_concepto(S):
    """Resta a cada columna (concepto) su media sobre las asignaturas.

    La similitud coseno cruda tiene un nivel distinto por concepto: con el modelo multilingüe, la media de
    "Ingeniería de requisitos" contra todas las asignaturas es 0,52 y la de "Desarrollo web frontend" 0,20. Con
    un umbral único, el primero vincularía casi todo y el segundo casi nada. Centrar deja una escala común,
    "cuánto más parecida que lo típico para ese concepto", y conserva la dispersión: un concepto que ninguna
    asignatura enseña no tiene ninguna que sobresalga, y queda sin vínculo. (Estandarizar además por la
    desviación, z-score, borra esa información y obliga a vincular cada concepto con alguna asignatura.)
    """
    return S - S.mean(axis=0, keepdims=True)


def estandarizar_por_concepto(S):
    """z-score por concepto (alternativa descartada, ver centrar_por_concepto)."""
    import numpy as np
    return (S - S.mean(axis=0, keepdims=True)) / np.maximum(S.std(axis=0, keepdims=True), 1e-9)


def matriz_similitud(raiz: Path, cfg: dict, periodo: str):
    plan = cargar_plan(raiz, periodo)
    conceptos = cargar_conceptos(raiz)
    curric = {k: v for k, v in conceptos["conceptos"].items() if v["curricular"]}
    codigos = sorted(plan.asignaturas)
    t_asig = [texto_asignatura(plan.asignaturas[c], plan.agrupaciones) for c in codigos]
    t_conc = [texto_concepto(v) for v in curric.values()]
    emb = crear_embedder(raiz, cfg["embeddings"], corpus_respaldo=t_asig + t_conc)
    A = codificar_con_cache(emb, t_asig, raiz / "data/cache", f"asignaturas_{periodo}")
    C = codificar_con_cache(emb, t_conc, raiz / "data/cache", "conceptos")
    S = A @ C.T
    escala = _escala(cfg)
    if escala == "centrada":
        S = centrar_por_concepto(S)
    elif escala == "z":
        S = estandarizar_por_concepto(S)
    return plan, codigos, list(curric), S, emb.nombre + _sufijo_escala(cfg)


def vincular(raiz: Path, cfg: dict, periodo: str) -> dict:
    plan, codigos, conceptos, S, nombre_emb = matriz_similitud(raiz, cfg, periodo)
    umbral, origen = umbral_vigente(raiz, cfg, periodo)
    if origen.startswith("calibrado") and not nombre_emb.startswith(_nombre_embedder_esperado(cfg)):
        umbral, origen = float(cfg["vinculo"]["umbral_similitud"]), "valor inicial (embeddings distintos a los calibrados)"
    carpeta = raiz / "data/vinculo"
    carpeta.mkdir(parents=True, exist_ok=True)
    pat: dict[str, set[str]] = {}
    if cfg["vinculo"].get("usar_patrones", True):
        from src.modelo.datos import DetectorPatrones
        det = DetectorPatrones(raiz)
        pat = {cod: det(f"{plan.asignaturas[cod].nombre}. {plan.asignaturas[cod].descripcion or ''}") for cod in codigos}
    filas = []
    for i, cod in enumerate(codigos):
        for j, c in enumerate(conceptos):
            por_emb, por_pat = bool(S[i, j] >= umbral), c in pat.get(cod, set())
            filas.append({"asignatura": cod, "concepto": c, "score": round(float(S[i, j]), 4),
                          "cubre": int(por_emb or por_pat),
                          "fuente": "ambos" if por_emb and por_pat else "embeddings" if por_emb else
                          "patrones" if por_pat else "", "periodo": periodo})
    with open(carpeta / f"asignatura_concepto_{periodo}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    vinculadas = {f["asignatura"] for f in filas if f["cubre"]}
    resumen = {"umbral": umbral, "origen_umbral": origen, "embeddings": nombre_emb,
               "asignaturas": len(codigos), "vinculadas": len(vinculadas),
               "pares_que_cubren": sum(f["cubre"] for f in filas),
               "pares_solo_patrones": sum(f["fuente"] == "patrones" for f in filas)}
    (raiz / "docs/vinculo_asignaturas.md").write_text(_informe(plan, codigos, conceptos, S, umbral,
                                                               resumen | {"_pat": {k: sorted(v) for k, v in pat.items()}}, raiz),
                                                       encoding="utf-8")
    return resumen


def _informe(plan, codigos, conceptos, S, umbral, r, raiz) -> str:
    etiq = {k: v["etiqueta"] for k, v in cargar_conceptos(raiz)["conceptos"].items()}
    lin = ["# Vínculo asignatura–concepto", "",
           f"Embeddings `{r['embeddings']}` · umbral {umbral:.3f} ({r['origen_umbral']}).", "",
           f"{r['vinculadas']} de {r['asignaturas']} asignaturas quedan vinculadas a al menos un concepto "
           f"({r['pares_que_cubren']} pares; {r['pares_solo_patrones']} de ellos solo por los patrones del catálogo, D23).", "", "| Asignatura | Conceptos que cubre (score) |", "|---|---|"]
    for i, cod in enumerate(codigos):
        orden = np.argsort(-S[i])
        cub = [f"{etiq[conceptos[j]]} ({S[i, j]:.2f})" for j in orden if S[i, j] >= umbral][:4]
        cub += [f"{etiq[c]} (patrones)" for c in r.get("_pat", {}).get(cod, []) if c in conceptos
                and S[i, conceptos.index(c)] < umbral]
        lin.append(f"| {plan.asignaturas[cod].nombre} | {', '.join(cub) or '—'} |")
    return "\n".join(lin) + "\n"


def muestra_calibracion(raiz: Path, cfg: dict, periodo: str, n: int = 20, semilla: int = 42) -> Path:
    """Pares para juzgar a mano, concentrados donde se decide el umbral; barajados y sin score visible.

    La mayoría de los 1 848 pares asignatura–concepto son negativos evidentes (Cálculo no enseña Frontend).
    Juzgarlos no informa el umbral. Por eso la muestra se toma del 15 % superior de similitud, en cuatro
    estratos iguales, más una quinta parte de la franja inmediatamente inferior (percentiles 70–85) para
    comprobar el supuesto de que por debajo casi no hay positivos.
    """
    plan, codigos, conceptos, S, nombre_emb = matriz_similitud(raiz, cfg, periodo)
    pares = [(codigos[i], conceptos[j], float(S[i, j])) for i in range(len(codigos)) for j in range(len(conceptos))]
    pares.sort(key=lambda p: -p[2])
    N = len(pares)
    alto = pares[: max(4, int(0.15 * N))]
    control = pares[int(0.15 * N): int(0.30 * N)]
    n_control = max(1, n // 5)
    n_alto = n - n_control
    rng = random.Random(semilla)
    elegidos = []
    k = 4
    tam = len(alto) // k
    for e in range(k):
        estrato = alto[e * tam: (e + 1) * tam] if e < k - 1 else alto[e * tam:]
        cuota = n_alto // k + (1 if e < n_alto % k else 0)
        elegidos += rng.sample(estrato, min(cuota, len(estrato)))
    elegidos += rng.sample(control, min(n_control, len(control)))
    rng.shuffle(elegidos)
    conc = cargar_conceptos(raiz)["conceptos"]
    muestra = [{"id": f"p{k:02d}", "asignatura": a, "nombre": plan.asignaturas[a].nombre,
                "descripcion": plan.asignaturas[a].descripcion, "concepto": c, "etiqueta": conc[c]["etiqueta"],
                "criterio": " ".join(conc[c]["descripcion"].split()), "score": round(s, 4)}
               for k, (a, c, s) in enumerate(elegidos)]
    carpeta = raiz / "data/vinculo"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"muestra_calibracion_{periodo}.json"
    ruta.write_text(json.dumps({"embeddings": nombre_emb, "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "pares": muestra}, indent=1, ensure_ascii=False), encoding="utf-8")
    return ruta


def ampliar_muestra_calibracion(raiz: Path, cfg: dict, periodo: str, n: int = 20, desde: float = 0.04,
                                hasta: float = 0.30, semilla: int = 43) -> Path:
    """Segunda tanda de pares para juzgar, alrededor del umbral de la primera calibración.

    Con la escala centrada, la primera tanda dejó el umbral cerca de 0,11 con solo 15 juicios útiles. Esta
    tanda toma n pares nuevos con puntaje entre `desde` y `hasta`, en cuatro estratos iguales, sin repetir
    pares ya juzgados. Se agregan a la muestra con ids que continúan la numeración.
    """
    import numpy as np
    ruta = raiz / f"data/vinculo/muestra_calibracion_{periodo}.json"
    muestra = json.loads(ruta.read_text(encoding="utf-8"))
    vistos = {(p["asignatura"], p["concepto"]) for p in muestra["pares"]}
    plan, codigos, conceptos, S, nombre_emb = matriz_similitud(raiz, cfg, periodo)
    candidatos = [(codigos[i], conceptos[j], float(S[i, j])) for i in range(len(codigos)) for j in range(len(conceptos))
                  if desde <= S[i, j] < hasta and (codigos[i], conceptos[j]) not in vistos]
    cortes = np.linspace(desde, hasta, 5)
    rng = random.Random(semilla)
    elegidos = []
    for k in range(4):
        estrato = [c for c in candidatos if cortes[k] <= c[2] < cortes[k + 1]]
        cuota = n // 4 + (1 if k < n % 4 else 0)
        elegidos += rng.sample(estrato, min(cuota, len(estrato)))
    rng.shuffle(elegidos)
    conc = cargar_conceptos(raiz)["conceptos"]
    base = len(muestra["pares"])
    for k, (a, c, sc) in enumerate(elegidos):
        muestra["pares"].append({"id": f"p{base + k:02d}", "asignatura": a, "nombre": plan.asignaturas[a].nombre,
                                 "descripcion": plan.asignaturas[a].descripcion, "concepto": c, "etiqueta": conc[c]["etiqueta"],
                                 "criterio": " ".join(conc[c]["descripcion"].split()), "score": round(sc, 4), "tanda": 2})
    muestra.setdefault("tandas", []).append({"tanda": 2, "n": len(elegidos), "rango": [desde, hasta], "escala": nombre_emb,
                                             "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    ruta.write_text(json.dumps(muestra, indent=1, ensure_ascii=False), encoding="utf-8")
    return ruta


def elegir_umbral(juicios: list[tuple[float, int]]) -> dict:
    """Umbral que maximiza el F1 de 'cubre' contra el juicio humano (1 = la asignatura enseña el concepto)."""
    scores = sorted({s for s, _ in juicios})
    candidatos = [(a + b) / 2 for a, b in zip(scores, scores[1:])] or scores
    mejor, curva = None, []
    positivos = sum(y for _, y in juicios)
    for u in candidatos:
        tp = sum(1 for s, y in juicios if s >= u and y)
        fp = sum(1 for s, y in juicios if s >= u and not y)
        fn = positivos - tp
        f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
        curva.append({"umbral": round(u, 4), "f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn})
        if mejor is None or f1 > mejor["f1"] or (f1 == mejor["f1"] and u > mejor["umbral"]):
            mejor = curva[-1]
    return {"umbral": mejor["umbral"], "f1": mejor["f1"], "curva": curva, "n_pares": len(juicios),
            "positivos": positivos}


def calibrar(raiz: Path, periodo: str, dir_juicios: Path, cfg: dict | None = None) -> dict:
    """Umbral a partir de los juicios. Con cfg, los puntajes se recalculan con la escala vigente (los juicios son
    sobre pares asignatura–concepto y valen para cualquier escala); sin cfg, se usan los de la muestra."""
    muestra = json.loads((raiz / f"data/vinculo/muestra_calibracion_{periodo}.json").read_text(encoding="utf-8"))
    nombre_escala = muestra["embeddings"]
    if cfg is not None:
        _, codigos, conceptos, S, nombre_escala = matriz_similitud(raiz, cfg, periodo)
        pos_a = {c: i for i, c in enumerate(codigos)}
        pos_c = {c: j for j, c in enumerate(conceptos)}
        for p in muestra["pares"]:
            p["score"] = round(float(S[pos_a[p["asignatura"]], pos_c[p["concepto"]]]), 4)
    score = {p["id"]: p["score"] for p in muestra["pares"]}
    por_id = {p["id"]: p for p in muestra["pares"]}
    juicios, detalle = [], []
    for ruta in sorted(Path(dir_juicios).rglob("*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        d = d["data"] if isinstance(d.get("data"), dict) else d
        pid = d.get("id") or ruta.stem
        if pid in score and d.get("respuesta") in ("si", "no", "ns"):
            p = por_id[pid]
            detalle.append({"id": pid, "asignatura": p["asignatura"], "nombre": p["nombre"], "concepto": p["concepto"],
                            "score": p["score"], "respuesta": d["respuesta"]})
            if d["respuesta"] != "ns":   # "no sé" no entra en la elección del umbral
                juicios.append((score[pid], 1 if d["respuesta"] == "si" else 0))
    if len(juicios) < 12:
        raise ValueError(f"Solo hay {len(juicios)} juicios válidos (sí/no); se necesitan al menos 12")
    r = elegir_umbral(juicios) | {"embeddings": nombre_escala, "no_se": sum(x["respuesta"] == "ns" for x in detalle),
                                  "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "juicios": detalle}
    ruta_calibracion(raiz, periodo).write_text(json.dumps(r, indent=1), encoding="utf-8")
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--muestra", action="store_true")
    ap.add_argument("--calibrar", metavar="DIR_JUICIOS")
    ap.add_argument("--ampliar", type=int, metavar="N", help="agrega N pares a la muestra, alrededor del umbral")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    periodo = cfg["periodo"]
    if args.ampliar:
        print(ampliar_muestra_calibracion(RAIZ, cfg, periodo, args.ampliar))
        return 0
    if args.muestra:
        print(muestra_calibracion(RAIZ, cfg, periodo, int(cfg["vinculo"]["n_muestra_calibracion"])))
        return 0
    if args.calibrar:
        r = calibrar(RAIZ, periodo, Path(args.calibrar), cfg)
        print(f"Umbral calibrado: {r['umbral']} (F1 {r['f1']:.2f} sobre {r['n_pares']} pares, {r['positivos']} positivos)")
    r = vincular(RAIZ, cfg, periodo)
    print(f"Umbral {r['umbral']:.3f} ({r['origen_umbral']}); {r['vinculadas']}/{r['asignaturas']} asignaturas vinculadas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
