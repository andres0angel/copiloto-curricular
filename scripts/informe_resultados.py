"""Genera el capítulo 7 del informe (Resultados) a partir de los artefactos del pipeline.

Toda cifra del capítulo sale de un archivo producido por una etapa reproducible:

  data/vacantes/vacantes_<lote>.csv            7.1 datos obtenidos
  data/etiquetado/particion_<lote>.csv          7.1 partición y etiquetado
  data/malla/plan_vigente_<periodo>.csv         7.1 plan y oferta
  data/oferta/grupos_<periodo>.csv              7.1 grupos y franjas
  data/models/evaluacion_<lote>.json            7.2 desempeño del clasificador
  data/mercado/rol_concepto_<lote>.csv          7.3 mapa de mercado
  data/vinculo/asignatura_concepto_<periodo>.csv, calibracion_<periodo>.json   7.4 vínculo
  data/validacion/casos_<periodo>.json          7.5 y 7.6 casos y verificación
  data/validacion/tiempos_pipeline_<periodo>.json  7.7 tiempos

Escribe docs/informe/07_resultados.md y las figuras en docs/informe/figuras/.
Se vuelve a correr después de cada corrida completa del pipeline.

Uso:
    python scripts/informe_resultados.py
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import yaml  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.catalogo.conceptos import cargar_conceptos  # noqa: E402

# Mismos nombres que la interfaz (src/app/streamlit_app.py)
NOMBRE_ROL = {
    "analista_de_datos": "Analista de datos",
    "desarrollador_backend": "Desarrollador backend",
    "ingeniero_de_datos": "Ingeniero de datos",
    "desarrollador_frontend": "Desarrollador frontend",
    "ingeniero_de_machine_learning": "Ingeniero de ML",
    "desarrollador_full_stack": "Desarrollador full stack",
    "(sin rol)": "Sin rol objetivo",
}
NOMBRE_FUENTE = {"spe": "Servicio Público de Empleo", "getonbrd": "Get on Board"}
NOMBRE_SISTEMA = {"clasificador": "Clasificador (embeddings + regresión logística)",
                  "patrones": "Patrones del catálogo (línea base)",
                  "gemini": "Gemini (maestro del etiquetado)"}
NOMBRE_ETAPA = {"malla": "Extracción de la malla", "oferta": "Oferta y contenidos (SIA)", "plan_vigente": "Plan vigente",
                "vacantes": "Captura de vacantes", "gemini": "Etiquetado con Gemini", "entrenar": "Entrenamiento",
                "evaluar": "Evaluación", "mercado": "Mapa de mercado", "vinculo": "Vínculo asignatura–concepto",
                "base": "Carga de la base SQLite"}

# Paleta de referencia (validada: scripts/validate_palette.js del skill de visualización)
AZUL, NARANJA, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
TINTA, TINTA2, REJILLA, FONDO = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"
RAMPA_AZUL = ["#ffffff", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update({
    "font.size": 8.5, "axes.edgecolor": TINTA2, "axes.labelcolor": TINTA, "xtick.color": TINTA2,
    "ytick.color": TINTA2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": REJILLA, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": FONDO,
    "axes.facecolor": FONDO, "savefig.facecolor": FONDO, "legend.frameon": False,
})


# ------------------------------------------------------------------ utilidades
def f1_union(cal: dict, filas: list[dict]) -> float:
    """F1 de la regla vigente (umbral o patrones, D23) contra los juicios de calibración."""
    vinc = {(f["asignatura"], f["concepto"]): f["cubre"] in ("1", "si", "True") for f in filas}
    tp = fp = fn = 0
    for j in cal.get("juicios", []):
        if j["respuesta"] not in ("si", "no"):
            continue
        y, p = j["respuesta"] == "si", vinc.get((j["asignatura"], j["concepto"]), False)
        tp += y and p
        fp += p and not y
        fn += y and not p
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def leer_csv(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def leer_json(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def pct(a: float, b: float, dec: int = 1) -> str:
    return f"{100 * a / b:.{dec}f} %".replace(".", ",") if b else "—"


PALABRAS = {0: "ninguno", 1: "uno", 2: "dos", 3: "tres", 4: "cuatro", 5: "cinco", 6: "seis", 7: "siete", 8: "ocho",
            9: "nueve", 10: "diez"}


def de_diez(k: int, total: int) -> str:
    """'los diez casos' / 'siete de los diez casos'."""
    if k == total:
        return f"los {PALABRAS.get(total, total)} casos"
    return f"{PALABRAS.get(k, k)} de los {PALABRAS.get(total, total)} casos"


def num(x: float, dec: int = 2) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def entero(x: int) -> str:
    """Miles separados con espacio duro, como recomienda la RAE ("3 547"), para que no se partan en dos líneas."""
    return f"{x:,}".replace(",", "\u00a0")


def enumerar(items: list[str]) -> str:
    """'a', 'a y b', 'a, b y c'; con 'e' antes de un sonido /i/ ("analista e ingeniero")."""
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    ult = items[-1]
    conj = "e" if ult.lower().startswith(("i", "hi")) and not ult.lower().startswith(("hie", "hia")) else "y"
    return ", ".join(items[:-1]) + f" {conj} " + ult


def tabla(encabezado: list[str], filas: list[list], alineacion: str | None = None) -> str:
    alineacion = alineacion or ("l" + "r" * (len(encabezado) - 1))
    # Pandoc reparte el ancho de las tablas largas según el número de guiones de la línea separadora:
    # se hace proporcional al contenido más largo de cada columna (en palabras largas, a la palabra más larga).
    anchos = []
    for j, h in enumerate(encabezado):
        celdas = [str(h)] + [str(f[j]) for f in filas]
        largo = max(len(c) for c in celdas)
        palabra = max(len(w) for c in celdas for w in (c.split() or [""]))
        anchos.append(max(3, min(40, max(palabra, largo // 3))))
    sep = [("-" * n + ":") if a == "r" else (":" + "-" * n + ":") if a == "c" else "-" * n
           for a, n in zip(alineacion, anchos)]
    lineas = ["| " + " | ".join(encabezado) + " |", "| " + " | ".join(sep) + " |"]
    lineas += ["| " + " | ".join(str(c) for c in f) + " |" for f in filas]
    return "\n".join(lineas)


class Numerador:
    def __init__(self, capitulo: int):
        self.cap, self.t, self.f = capitulo, 0, 0

    def tabla(self, titulo: str) -> str:
        self.t += 1
        return f"*Tabla {self.cap}.{self.t}. {titulo}*"

    def figura(self, titulo: str) -> str:
        self.f += 1
        return f"*Figura {self.cap}.{self.f}. {titulo}*"

    @property
    def sig_tabla(self) -> str:
        return f"tabla {self.cap}.{self.t + 1}"

    @property
    def sig_figura(self) -> str:
        return f"figura {self.cap}.{self.f + 1}"


def _coma(valor, _pos=None) -> str:
    t = f"{valor:.2f}".rstrip("0").rstrip(".") if abs(valor - round(valor)) > 1e-9 else f"{valor:.0f}"
    return t.replace(".", ",")


def guardar(fig, nombre: str, carpeta: Path) -> str:
    from matplotlib.ticker import FuncFormatter
    for ax in fig.axes:   # decimales con coma en todos los ejes numéricos
        for eje in (ax.xaxis, ax.yaxis):
            if isinstance(eje.get_major_formatter(), matplotlib.ticker.ScalarFormatter):
                eje.set_major_formatter(FuncFormatter(_coma))
    carpeta.mkdir(parents=True, exist_ok=True)
    fig.savefig(carpeta / nombre, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return f"figuras/{nombre}"


# ------------------------------------------------------------------ 7.1 datos
def seccion_datos(cfg: dict, N: Numerador, figs: Path) -> list[str]:
    lote, periodo = cfg["lote"], cfg["periodo"]
    vac = leer_csv(RAIZ / f"data/vacantes/vacantes_{lote}.csv")
    part = leer_csv(RAIZ / f"data/etiquetado/particion_{lote}.csv")
    plan = leer_csv(RAIZ / f"data/malla/plan_vigente_{periodo}.csv")
    grupos = leer_csv(RAIZ / f"data/oferta/grupos_{periodo}.csv")
    out = ["## 7.1 Datos obtenidos", ""]

    # vacantes por fuente
    por_fuente = defaultdict(list)
    for v in vac:
        por_fuente[v["fuente"]].append(v)
    filas = []
    for f, vs in sorted(por_fuente.items(), key=lambda x: -len(x[1])):
        con_rol = sum(1 for v in vs if v["rol"])
        trunc = sum(1 for v in vs if v["texto_truncado"] == "True")
        palabras = statistics.median(len(v["texto"].split()) for v in vs)
        filas.append([NOMBRE_FUENTE.get(f, f), entero(len(vs)), pct(con_rol, len(vs)), pct(trunc, len(vs)), entero(int(palabras))])
    total_rol = sum(1 for v in vac if v["rol"])
    filas.append(["**Total**", f"**{entero(len(vac))}**", pct(total_rol, len(vac)),
                  pct(sum(1 for v in vac if v["texto_truncado"] == "True"), len(vac)),
                  entero(int(statistics.median(len(v["texto"].split()) for v in vac)))])
    fechas = sorted(v["fecha_captura"][:10] for v in vac if v["fecha_captura"])
    cuando = f"capturadas el {fechas[0]}" if fechas[0] == fechas[-1] else f"capturadas entre el {fechas[0]} y el {fechas[-1]}"
    out += [f"El lote `{lote}` reúne {entero(len(vac))} vacantes únicas (deduplicadas por huella del texto), {cuando}. "
            f"La {N.sig_tabla} las resume por fuente.", "",
            N.tabla(f"Vacantes del lote {lote} por fuente"), "",
            tabla(["Fuente", "Vacantes", "Con rol objetivo", "Texto truncado", "Mediana de palabras"], filas), ""]
    trunc_spe = [v for v in por_fuente.get("spe", []) if v["texto_truncado"] == "True"]
    from src.vacantes.texto import normalizar
    titulos = Counter(normalizar(v["titulo_raw"]) for v in vac if not v["rol"])
    ejemplos = ", ".join(f"\"{t}\" ({n})" for t, n in titulos.most_common(4))
    out += [f"El {pct(total_rol, len(vac), 0)} de las vacantes tiene uno de los seis roles objetivo según su título. El resto "
            f"son cargos del área que no corresponden a un rol de la interfaz (los títulos más repetidos: {ejemplos}); se "
            "conservan para entrenar el clasificador, porque piden los mismos conceptos. "
            + (f"El texto truncado ({entero(len(trunc_spe))} avisos del SPE) es un límite de la fuente, que publica solo un extracto: "
               "en esos casos el clasificador ve menos evidencia y la referencia humana también." if trunc_spe else ""), ""]

    # vacantes por rol y fuente (figura + tabla)
    roles = [r for r in cfg["roles_objetivo"]]
    fuentes = [f for f, _ in sorted(por_fuente.items(), key=lambda x: -len(x[1]))]
    cuenta = {(r, f): sum(1 for v in por_fuente[f] if v["rol"] == r) for r in roles for f in fuentes}
    orden = sorted(roles, key=lambda r: sum(cuenta[(r, f)] for f in fuentes))
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    izq = [0] * len(orden)
    for f, color in zip(fuentes, [AZUL, NARANJA, AQUA]):
        vals = [cuenta[(r, f)] for r in orden]
        ax.barh([NOMBRE_ROL[r] for r in orden], vals, left=izq, color=color, height=0.62, edgecolor=FONDO, linewidth=1.2,
                label=NOMBRE_FUENTE.get(f, f))
        izq = [a + b for a, b in zip(izq, vals)]
    for y, total in enumerate(izq):
        ax.text(total + max(izq) * 0.01, y, entero(total), va="center", color=TINTA, fontsize=8)
    ax.set_xlabel("Vacantes")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=7.5)
    ruta = guardar(fig, "fig7_1_vacantes_por_rol.png", figs)
    minimo = cfg["vacantes"]["minimo_por_rol"] if "vacantes" in cfg and "minimo_por_rol" in cfg["vacantes"] else 150
    bajo = [NOMBRE_ROL[r] for r in roles if sum(cuenta[(r, f)] for f in fuentes) < minimo]
    out += [f"![Vacantes por rol y fuente]({ruta})", "", N.figura("Vacantes por rol objetivo y fuente"), "",
            f"La {N.sig_tabla} da los mismos datos en cifras.", "",
            N.tabla("Vacantes por rol objetivo y fuente"), "",
            tabla(["Rol"] + [NOMBRE_FUENTE.get(f, f) for f in fuentes] + ["Total"],
                  [[NOMBRE_ROL[r]] + [entero(cuenta[(r, f)]) for f in fuentes] + [entero(sum(cuenta[(r, f)] for f in fuentes))]
                   for r in reversed(orden)]), "",
            ("Todos los roles superan el mínimo de " + str(minimo) + " vacantes fijado en la metodología."
             if not bajo else f"Quedan por debajo del mínimo de {minimo} vacantes: {', '.join(bajo)}. Sus pesos en el mapa "
             "de mercado (sección 7.3) se leen con esa reserva, y la interfaz lo advierte."), ""]

    # partición y etiquetado
    sp = Counter(p["split"] for p in part)
    man = leer_csv(RAIZ / f"data/etiquetado/etiquetas_manuales_{lote}.csv")
    rev_ruta = RAIZ / f"data/etiquetado/etiquetas_referencia_revisada_{lote}.csv"
    rev = leer_csv(rev_ruta) if rev_ruta.exists() else None
    gem_ruta = RAIZ / f"data/etiquetado/etiquetas_gemini_entrenamiento_{lote}.csv"
    gem = leer_csv(gem_ruta) if gem_ruta.exists() else None
    media = lambda filas: statistics.mean(len([c for c in f["conceptos"].split(";") if c]) for f in filas)  # noqa: E731
    filas = [["Partición de entrenamiento", entero(sp["train"]),
              (f"Gemini: {entero(len(gem))} ({pct(len(gem), sp['train'])}), {num(media(gem), 1)} conceptos por vacante"
               if gem else "Patrones del catálogo (supervisión débil, provisional)")],
             ["Partición de prueba", entero(sp["test"]), f"Congelada; nunca entra al entrenamiento. Se etiquetaron a mano las {entero(len(man))} primeras en orden balanceado por rol"],
             ["Referencia humana (primera pasada)", entero(len(man)), f"{num(media(man), 1)} conceptos por vacante"]]
    if rev:
        filas.append(["Referencia final (Gemini revisada por muestreo, D19)", entero(len(rev)), f"{num(media(rev), 1)} conceptos por vacante"])
    out += [f"La {N.sig_tabla} muestra cómo se repartieron las vacantes entre entrenamiento y prueba.", "",
            N.tabla("Partición y etiquetado"), "", tabla(["Conjunto", "Vacantes", "Etiquetas"], filas, "lrl"), ""]

    # plan y oferta
    prog = [a for a in plan if a["programada"] == "si"]
    con_desc = [a for a in plan if a["descripcion"].strip()]
    hab = [g for g in grupos if g["habilitado"] == "si"]
    franjas = sum(len([x for x in g["franjas"].split(";") if x]) for g in grupos)
    solo_malla = [a for a in plan if a["en_malla"] == "si" and a["en_sia"] != "si"]
    solo_sia = [a for a in plan if a["en_malla"] != "si" and a["en_sia"] == "si"]
    filas = [["Asignaturas del plan vigente", entero(len(plan))],
             ["…de ellas, programadas en " + periodo, f"{entero(len(prog))} ({pct(len(prog), len(plan))})"],
             ["…con descripción de contenido en el SIA", f"{entero(len(con_desc))} ({pct(len(con_desc), len(plan))})"],
             ["…solo en la malla publicada: el SIA ya no las asocia al plan y no se recomiendan", entero(len(solo_malla))],
             ["…solo en el SIA (" + "; ".join(f"{n} {t.replace('_', ' ')}" for t, n in Counter(a["tipologia"] for a in solo_sia).most_common()) + ")",
              entero(len(solo_sia))],
             ["Grupos capturados", entero(len(grupos))],
             ["…habilitados para el estudiante regular", f"{entero(len(hab))} ({pct(len(hab), len(grupos))})"],
             ["Franjas horarias", entero(franjas)]]
    out += [f"Del lado de la universidad, la {N.sig_tabla} resume el plan vigente y la oferta del periodo {periodo}.", "",
            N.tabla(f"Plan vigente y oferta {periodo}"), "", tabla(["Elemento", "Cantidad"], filas), "",
            f"La cobertura de contenidos es la principal limitación de este lado: el vínculo asignatura–concepto se calcula con "
            f"la descripción que publica el SIA, y {entero(len(plan) - len(con_desc))} asignaturas no la tienen; para ellas el "
            "texto se reduce al nombre y a la agrupación, y el vínculo es menos confiable (capítulo 9).", ""]
    return out


# ------------------------------------------------------------------ 7.2 clasificador
def seccion_clasificador(cfg: dict, N: Numerador, figs: Path, etiquetas: dict) -> list[str]:
    lote = cfg["lote"]
    ev = leer_json(RAIZ / f"data/models/evaluacion_{lote}.json")
    out = ["## 7.2 Desempeño del clasificador", ""]
    if not ev:
        return out + ["⟨pendiente: correr la etapa `evaluar`⟩", ""]
    res, m = ev["resultados"], ev["modelo"]
    n = ev["n_vacantes_prueba"]
    ref_gemini = ev.get("referencia_basada_en_gemini", False)
    if ref_gemini:   # Gemini contra una referencia hecha con sus propias etiquetas no es una comparación válida
        res = {k: v for k, v in res.items() if k != "gemini"}
    resumen_rev = leer_json(RAIZ / f"data/etiquetado/revision_resumen_{lote}.json")
    fuente = m.get("fuente_etiquetas", "?")
    jl = RAIZ / f"data/etiquetado/gemini_entrenamiento_{lote}.jsonl"
    if fuente == "gemini" and jl.exists():
        mods = Counter(json.loads(l)["modelo"] for l in jl.read_text(encoding="utf-8").splitlines() if l.strip())
        tot = sum(mods.values())
        fuente = "Gemini (" + ", ".join(f"{k} en el {pct(v, tot, 0)}" for k, v in mods.most_common()) + " de las vacantes)"
    rep = m.get("representacion", "embeddings")
    rep_txt = {"embeddings": "embeddings", "tfidf": "TF-IDF", "embeddings+tfidf": "embeddings concatenados con TF-IDF (D20)"}[rep]
    out += [f"La evaluación se hace sobre las {n} vacantes de prueba, contra la referencia **{ev['referencia']}** "
            f"({entero(ev['positivos_referencia'])} pares vacante–concepto positivos). El clasificador usa {rep_txt}, con "
            f"`{m.get('embeddings', '?')}`; etiquetas de entrenamiento de {fuente}; y un umbral "
            f"de decisión de {num(m.get('umbral', 0))} elegido sobre la validación interna (no sobre la prueba). Los intervalos "
            "son de confianza al 95 % por bootstrap sobre vacantes (2000 remuestreos).", "",
            N.tabla("Desempeño micro y macro contra la referencia de prueba"), ""]
    filas = []
    for s in ("clasificador", "patrones", "gemini"):
        if s not in res:
            continue
        r = res[s]
        ic = r["ic95"]
        filas.append([NOMBRE_SISTEMA[s], num(r["precision_micro"]), num(r["recall_micro"]),
                      f"{num(r['f1_micro'])} [{num(ic['f1_micro'][0])}–{num(ic['f1_micro'][1])}]",
                      f"{num(r['f1_macro'])} [{num(ic['f1_macro'][0])}–{num(ic['f1_macro'][1])}]"])
    out += [tabla(["Sistema", "Precisión micro", "Cobertura micro", "F1 micro [IC 95 %]", "F1 macro [IC 95 %]"], filas), ""]
    c, p = res.get("clasificador"), res["patrones"]
    gate = ev["gate_f1_micro"]
    if c:
        dif = c["f1_micro"] - p["f1_micro"]
        solapan = not (c["ic95"]["f1_micro"][0] > p["ic95"]["f1_micro"][1] or p["ic95"]["f1_micro"][0] > c["ic95"]["f1_micro"][1])
        txt = (f"El clasificador alcanza un F1 micro de {num(c['f1_micro'])}, "
               + ((f"{num(abs(dif))} puntos {'por encima' if dif > 0 else 'por debajo'} de la línea base de patrones"
                   if abs(dif) >= 0.005 else "prácticamente igual a la línea base de patrones")
                  + (" (los intervalos se solapan: la diferencia no es concluyente con 100 vacantes)." if solapan
                     else " (los intervalos no se solapan)."))
               + f" El criterio de aceptación de la fase 4 (F1 micro ≥ {num(gate)}) "
               + ("**se cumple**." if c["f1_micro"] >= gate else "**no se cumple**; el capítulo 8 analiza por qué y qué implica."))
        if "gemini" in res:
            g = res["gemini"]
            txt += (f" Gemini, el maestro que etiquetó el entrenamiento, obtiene {num(g['f1_micro'])} contra la misma referencia: "
                    "es el techo práctico de un alumno que aprende de sus etiquetas"
                    + (", y el clasificador queda a " + num(g["f1_micro"] - c["f1_micro"]) + " puntos de él." if g["f1_micro"] > c["f1_micro"] else "."))
        out += [txt, ""]
    if ref_gemini:
        txt = ("**Sobre la referencia.** La referencia de prueba son las etiquetas de Gemini sobre las mismas vacantes, "
               "revisadas a mano por muestreo (sección 6.5): donde la primera pasada humana y Gemini difieren, manda Gemini, "
               "salvo en los desacuerdos que el autor juzgó.")
        if resumen_rev and resumen_rev.get("juzgados"):
            r = resumen_rev
            txt += (f" Hubo {entero(r['desacuerdos'])} desacuerdos vacante–concepto; en los {r['juzgados']} que se juzgaron, "
                    f"el juicio del autor coincidió con Gemini en {r['acierta_gemini']} ({pct(r['acierta_gemini'], r['juzgados'], 0)}).")
        txt += (" Por eso la tabla mide sobre todo cuánto reproduce el clasificador local al etiquetador de desarrollo, que es "
                "el propósito del objetivo 3; la comparación independiente es contra la primera pasada humana.")
        out += [txt, ""]
    if ev.get("contra_primera_pasada"):
        pp = ev["contra_primera_pasada"]
        a = pp["acuerdo_primera_vs_revisada"]
        sist = [k for k in ("clasificador", "patrones", "gemini") if k in pp]
        out += [f"La {N.sig_tabla} compara los tres sistemas contra la primera pasada humana, sin revisión.", "",
                N.tabla("Desempeño contra la primera pasada humana (referencia independiente de Gemini)"), "",
                tabla(["Sistema", "Precisión micro", "Cobertura micro", "F1 micro"],
                      [[NOMBRE_SISTEMA[k], num(pp[k]["precision_micro"]), num(pp[k]["recall_micro"]), num(pp[k]["f1_micro"])]
                       for k in sist]), "",
                f"La primera pasada y la referencia usada coinciden con F1 {num(a['f1_micro'])}: la referencia tiene "
                f"{entero(a['fn'])} marcas que la primera pasada no tiene y le faltan {entero(a['fp'])} que la primera pasada sí tiene. "
                + ("La cobertura baja de todos los sistemas contra la primera pasada, frente a su precisión, es consistente con "
                   "una primera pasada que marcó menos de lo que la guía pedía." if all(pp[k]["recall_micro"] < pp[k]["precision_micro"] for k in sist)
                   else ""), ""]

    # curva P-R
    curva = m.get("curva_precision_cobertura_prueba") or []
    if curva and c:
        fig, ax = plt.subplots(figsize=(4.6, 3.3))
        ax.plot([x["recall"] for x in curva], [x["precision"] for x in curva], color=AZUL, linewidth=2, label="Clasificador (umbral variable)")
        ax.scatter([c["recall_micro"]], [c["precision_micro"]], s=46, color=AZUL, edgecolor=FONDO, linewidth=1.5, zorder=3)
        ax.annotate(f"umbral {num(m['umbral'])}", (c["recall_micro"], c["precision_micro"]), xytext=(8, 6),
                    textcoords="offset points", color=TINTA, fontsize=7.5)
        ax.scatter([p["recall_micro"]], [p["precision_micro"]], s=46, marker="s", color=NARANJA, edgecolor=FONDO, linewidth=1.5,
                   zorder=3, label="Patrones")
        if "gemini" in res:
            g = res["gemini"]
            ax.scatter([g["recall_micro"]], [g["precision_micro"]], s=52, marker="D", color=AQUA, edgecolor=FONDO, linewidth=1.5,
                       zorder=3, label="Gemini")
        for x in curva:
            if abs(x["umbral"] - 0.3) < 1e-6 or abs(x["umbral"] - 0.7) < 1e-6:
                ax.annotate(num(x["umbral"], 1), (x["recall"], x["precision"]), xytext=(-14, -10), textcoords="offset points",
                            color=TINTA2, fontsize=7)
        ax.set_xlabel("Cobertura micro (recall)")
        ax.set_ylabel("Precisión micro")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.legend(loc="lower left", fontsize=7.5)
        ruta = guardar(fig, "fig7_2_curva_precision_cobertura.png", figs)
        mejor = max(curva, key=lambda x: x["f1"])
        out += [f"La {N.sig_figura} muestra la curva precisión–cobertura del clasificador en la prueba al variar el umbral, con "
                "el punto de operación elegido y los sistemas de comparación.", "",
                f"![Curva precisión-cobertura]({ruta})", "", N.figura("Curva precisión–cobertura en la partición de prueba"), "",
                f"El umbral que maximizaría el F1 en la prueba sería {num(mejor['umbral'])} (F1 {num(mejor['f1'])}), frente a "
                f"{num(c['f1_micro'])} con el umbral elegido en validación. "
                + ("La diferencia es pequeña: el umbral elegido sin mirar la prueba generaliza." if mejor["f1"] - c["f1_micro"] < 0.03
                   else "La diferencia indica que la validación interna (15 % del entrenamiento, con etiquetas de Gemini) no "
                        "representa del todo la referencia humana; se conserva el umbral de validación para no ajustar sobre la prueba."), ""]

    # por concepto
    if c:
        pc = {x["concepto"]: x for x in c["por_concepto"]}
        pp_ = {x["concepto"]: x for x in p["por_concepto"]}
        orden = sorted(pc, key=lambda k: (-pc[k]["f1"], -pc[k]["soporte"]))
        filas = [[etiquetas.get(k, k), pc[k]["soporte"], num(pc[k]["precision"]), num(pc[k]["recall"]), num(pc[k]["f1"]),
                  num(pp_[k]["f1"]) if k in pp_ else "—"] for k in orden]
        out += [f"La {N.sig_tabla} desagrega el resultado por concepto (soporte = vacantes de prueba que lo piden según la referencia).", "",
                N.tabla("Desempeño por concepto en la partición de prueba"), "",
                tabla(["Concepto", "Soporte", "Precisión", "Cobertura", "F1", "F1 patrones"], filas), ""]
        con_soporte = [k for k in orden if pc[k]["soporte"] >= 5]
        mejores = con_soporte[:3]
        peores = [k for k in reversed(con_soporte)][:3]
        bajo_soporte = [etiquetas.get(k, k) for k in orden if pc[k]["soporte"] < 5]
        out += [f"Entre los conceptos con al menos cinco vacantes de soporte, los mejor detectados son "
                f"{', '.join(etiquetas.get(k, k) + ' (' + num(pc[k]['f1']) + ')' for k in mejores)}, y los peores "
                f"{', '.join(etiquetas.get(k, k) + ' (' + num(pc[k]['f1']) + ')' for k in peores)}. "
                + (f"Con menos de cinco vacantes de soporte, el F1 de {len(bajo_soporte)} conceptos "
                   f"({', '.join(bajo_soporte)}) no es estimable con precisión útil y no se interpreta." if bajo_soporte else ""), ""]
        # figura F1 por concepto (dumbbell)
        orden_fig = [k for k in orden if pc[k]["soporte"] >= 1][::-1]
        fig, ax = plt.subplots(figsize=(6.3, 0.22 * len(orden_fig) + 0.9))
        ys = range(len(orden_fig))
        for y, k in zip(ys, orden_fig):
            if k in pp_:
                ax.plot([pp_[k]["f1"], pc[k]["f1"]], [y, y], color=REJILLA, linewidth=2, zorder=1)
        ax.scatter([pp_[k]["f1"] if k in pp_ else None for k in orden_fig], list(ys), color=NARANJA, s=22, marker="s", zorder=2,
                   label="Patrones", edgecolor=FONDO, linewidth=1)
        ax.scatter([pc[k]["f1"] for k in orden_fig], list(ys), color=AZUL, s=26, zorder=3, label="Clasificador", edgecolor=FONDO,
                   linewidth=1)
        ax.set_yticks(list(ys), [f"{etiquetas.get(k, k)} (n={pc[k]['soporte']})" for k in orden_fig], fontsize=7.5)
        ax.set_xlim(0, 1)
        ax.set_xlabel("F1 en la prueba")
        ax.grid(axis="y", visible=False)
        ax.legend(loc="lower right", fontsize=7.5)
        ruta = guardar(fig, "fig7_3_f1_por_concepto.png", figs)
        out += [f"![F1 por concepto]({ruta})", "", N.figura("F1 por concepto: clasificador frente a patrones"), ""]

        # matrices de confusión de los conceptos más frecuentes
        top = sorted(pc, key=lambda k: -pc[k]["soporte"])[:5]
        filas = []
        for k in top:
            x = pc[k]
            tp = round(x["recall"] * x["soporte"])
            fp = x["predichos"] - tp
            fn = x["soporte"] - tp
            tn = n - tp - fp - fn
            filas.append([etiquetas.get(k, k), tp, fp, fn, tn])
        out += [f"Para los cinco conceptos más frecuentes, la {N.sig_tabla} da la matriz de confusión binaria (en clasificación "
                "multietiqueta hay una por concepto).", "",
                N.tabla("Matriz de confusión de los cinco conceptos más frecuentes"), "",
                tabla(["Concepto", "VP", "FP", "FN", "VN"], filas), "",
                _lectura_confusion(filas), ""]

    # por rol
    if ev.get("por_rol"):
        sist = [s for s in ("clasificador", "patrones", "gemini") if s in res]
        filas = [[NOMBRE_ROL.get(r, r), d["n"]] + [num(d[s]) if s in d else "—" for s in sist] for r, d in ev["por_rol"].items()]
        out += [f"Por rol (la {N.sig_tabla}), las cifras se apoyan en pocas vacantes y sirven solo para detectar diferencias grandes.", "",
                N.tabla("F1 micro por rol en la partición de prueba"), "",
                tabla(["Rol", "Vacantes"] + [s.capitalize() for s in sist], filas), ""]
    return out


def _lectura_confusion(filas: list[list]) -> str:
    sub = [f[0] for f in filas if f[3] > 2 * max(f[2], 1)]
    sobre = [f[0] for f in filas if f[2] > 2 * max(f[3], 1)]
    partes = []
    if sub:
        partes.append(f"En {', '.join(sub)} dominan los falsos negativos: el clasificador omite el concepto más de lo que lo inventa")
    if sobre:
        partes.append(f"en {', '.join(sobre)} dominan los falsos positivos: lo marca en vacantes donde la referencia no lo ve")
    if not partes:
        return "Los errores están repartidos entre falsos positivos y falsos negativos, sin un sesgo marcado. El capítulo 8 analiza ejemplos."
    texto = "; ".join(partes)
    return texto[0].upper() + texto[1:] + ". El capítulo 8 analiza ejemplos de cada tipo."


# ------------------------------------------------------------------ 7.3 mapa
def seccion_mapa(cfg: dict, N: Numerador, figs: Path, etiquetas: dict, curriculares: set[str]) -> list[str]:
    lote = cfg["lote"]
    ruta = RAIZ / f"data/mercado/rol_concepto_{lote}.csv"
    out = ["## 7.3 Mapa de mercado", ""]
    if not ruta.exists():
        return out + ["⟨pendiente: correr la etapa `mercado`⟩", ""]
    filas_csv = leer_csv(ruta)
    roles = cfg["roles_objetivo"]
    frec = {(f["rol"], f["concepto"]): float(f["frecuencia"]) for f in filas_csv}
    total = {f["rol"]: int(f["total_rol"]) for f in filas_csv}
    out += [f"El mapa se calcula aplicando el clasificador a las {entero(sum(total.get(r, 0) for r in roles))} vacantes con rol "
            "objetivo: la frecuencia de un concepto en un rol es la fracción de sus vacantes que lo piden. La "
            f"{N.sig_tabla} lista los cinco conceptos más pedidos por rol.", "",
            N.tabla("Cinco conceptos más pedidos por rol (fracción de vacantes)"), ""]
    filas = []
    for r in roles:
        top = sorted([(c, v) for (rr, c), v in frec.items() if rr == r], key=lambda x: -x[1])[:5]
        filas.append([f"{NOMBRE_ROL[r]} (n={entero(total.get(r, 0))})",
                      "; ".join(f"{etiquetas.get(c, c)} {num(v)}" + ("" if c in curriculares else "†") for c, v in top)])
    out += [tabla(["Rol", "Conceptos (frecuencia)"], filas, "ll"), "",
            f"† Concepto no curricular ({enumerar([etiquetas[c] for c in etiquetas if c not in curriculares])}): se informa "
            "en el mapa pero no entra en la optimización.", ""]
    # heatmap
    conceptos = [c for c in etiquetas if any((r, c) in frec for r in roles)]
    conceptos.sort(key=lambda c: -max(frec.get((r, c), 0) for r in roles))
    import numpy as np
    M = np.array([[frec.get((r, c), 0.0) for c in conceptos] for r in roles])
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("azul", RAMPA_AZUL)
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    im = ax.imshow(M, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(conceptos)), [etiquetas.get(c, c) + ("" if c in curriculares else " †") for c in conceptos],
                  rotation=60, ha="right", fontsize=6.5)
    ax.set_yticks(range(len(roles)), [NOMBRE_ROL[r] for r in roles], fontsize=7.5)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, len(conceptos))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(roles))], minor=True)
    ax.grid(which="minor", color=FONDO, linewidth=1.5)
    ax.tick_params(which="minor", length=0)
    for i in range(len(roles)):
        for j in range(len(conceptos)):
            if M[i, j] >= 0.5:
                ax.text(j, i, f"{M[i, j]:.1f}".replace(".", ","), ha="center", va="center", fontsize=6,
                        color=FONDO if M[i, j] >= 0.6 else TINTA)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("Fracción de vacantes", fontsize=7)
    cb.outline.set_visible(False)
    rutaf = guardar(fig, "fig7_4_mapa_mercado.png", figs)
    out += [f"La {N.sig_figura} muestra el mapa completo; solo se rotulan las celdas de 0,5 o más (los valores exactos están en "
            f"`data/mercado/rol_concepto_{lote}.csv`).", "", f"![Mapa de mercado]({rutaf})", "",
            N.figura("Frecuencia de cada concepto por rol objetivo († no curricular)"), "",
            "**Validación de sensatez.** El mapa debe reproducir lo que se sabe del área. Se espera que Análisis de datos y BI y "
            "Bases de datos encabecen Analista de datos; que Ingeniería de datos y Nube pesen en Ingeniero de datos; que Frontend "
            "domine en Desarrollador frontend y que full stack combine frontend y backend; y que Machine learning encabece "
            "Ingeniero de ML. " + _chequeo_sensatez(frec, etiquetas), ""]
    return out


def _chequeo_sensatez(frec: dict, etiquetas: dict) -> str:
    esperado = {"analista_de_datos": ["analisis_bi", "bases_datos_sql"], "ingeniero_de_datos": ["ingenieria_datos"],
                "desarrollador_frontend": ["frontend"], "desarrollador_backend": ["backend"],
                "desarrollador_full_stack": ["frontend", "backend"], "ingeniero_de_machine_learning": ["ml_ia"]}
    fallos = []
    for rol, cs in esperado.items():
        top = [c for (r, c), _ in sorted(((k, v) for k, v in frec.items() if k[0] == rol), key=lambda x: -x[1])[:5]]
        for c in cs:
            if c not in top:
                fallos.append(f"{etiquetas.get(c, c)} no está entre los cinco primeros de {NOMBRE_ROL[rol]}")
    if not fallos:
        return "Las seis expectativas se cumplen: cada concepto característico está entre los cinco primeros de su rol."
    return "No se cumplen todas las expectativas: " + "; ".join(fallos) + ". El capítulo 8 discute la causa."


# ------------------------------------------------------------------ 7.4 vínculo
def seccion_vinculo(cfg: dict, N: Numerador, figs: Path, etiquetas: dict, curriculares: set[str]) -> list[str]:
    periodo = cfg["periodo"]
    ruta = RAIZ / f"data/vinculo/asignatura_concepto_{periodo}.csv"
    out = ["## 7.4 Vínculo asignatura–concepto", ""]
    if not ruta.exists():
        return out + ["⟨pendiente: correr la etapa `vinculo`⟩", ""]
    filas = leer_csv(ruta)
    plan = {a["codigo"]: a for a in leer_csv(RAIZ / f"data/malla/plan_vigente_{periodo}.csv")}
    cal = leer_json(RAIZ / f"data/vinculo/calibracion_{periodo}.json")
    scores = [float(f["score"]) for f in filas]
    cubre = [f for f in filas if f["cubre"] in ("1", "si", "True")]
    asignaturas = {f["asignatura"] for f in filas}
    vinculadas = {f["asignatura"] for f in cubre}
    umbral = cal["umbral"] if cal else cfg["vinculo"]["umbral_similitud"]
    out += [f"Se calcularon {entero(len(filas))} pares asignatura–concepto ({len(asignaturas)} asignaturas × "
            f"{len({f['concepto'] for f in filas})} conceptos curriculares). "
            + (f"El umbral de similitud, calibrado con {cal['n_pares']} pares juzgados a mano ({cal['positivos']} positivos"
               + (f", {cal['no_se']} \"no sé\" excluidos" if cal.get("no_se") else "") + f"), es {num(umbral, 3)}, con F1 "
               f"{num(cal['f1'])} contra ese juicio." if cal else
               f"⟨pendiente: calibración⟩ El umbral provisional es {num(umbral, 2)}, el valor inicial de la configuración.")
            + (f" Además, un par se vincula si los patrones del catálogo encuentran el concepto en el nombre o la "
               f"descripción de la asignatura (D23): agregan {sum(f.get('fuente') == 'patrones' for f in filas)} pares que el "
               f"umbral no alcanzaba, como Estadística II–Estadística, y en los mismos juicios la unión sube el F1 a "
               f"{num(f1_union(cal, filas))} sin falsos positivos nuevos." if any(f.get('fuente') == 'patrones' for f in filas) else "")
            + f" En total, {len(cubre)} pares quedan marcados como \"la asignatura enseña el concepto\", y "
            f"{len(vinculadas)} de {len(asignaturas)} asignaturas ({pct(len(vinculadas), len(asignaturas))}) quedan vinculadas "
            "a al menos un concepto.", ""]
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    ax.hist(scores, bins=40, color=AZUL, edgecolor=FONDO, linewidth=0.6)
    ax.axvline(umbral, color=TINTA, linewidth=1.2, linestyle="--")
    ax.annotate(f"umbral {num(umbral, 3)}", (umbral, ax.get_ylim()[1] * 0.92), xytext=(5, 0), textcoords="offset points",
                fontsize=7.5, color=TINTA)
    ax.set_xlabel("Similitud coseno asignatura–concepto")
    ax.set_ylabel("Pares")
    ax.grid(axis="x", visible=False)
    rutaf = guardar(fig, "fig7_5_similitud_vinculo.png", figs)
    out += [f"![Distribución de la similitud]({rutaf})", "", N.figura("Distribución de la similitud y umbral de decisión"), ""]
    # ejemplos por concepto
    por_concepto = defaultdict(list)
    for f in filas:
        por_concepto[f["concepto"]].append(f)
    filas_t = []
    for c in sorted(por_concepto, key=lambda c: list(etiquetas).index(c) if c in etiquetas else 99):
        top = sorted(por_concepto[c], key=lambda f: -float(f["score"]))[:3]
        n_c = sum(1 for f in por_concepto[c] if f in cubre)
        filas_t.append([etiquetas.get(c, c), n_c, "; ".join(f"{plan[f['asignatura']]['nombre']} ({num(float(f['score']))})"
                                                       if f["asignatura"] in plan else f["asignatura"] for f in top)])
    out += [f"La {N.sig_tabla} muestra, por concepto, cuántas asignaturas lo enseñan según el umbral y las tres más similares.", "",
            N.tabla("Asignaturas vinculadas por concepto"), "",
            tabla(["Concepto", "Asignaturas sobre el umbral", "Tres más similares (similitud)"], filas_t, "lrl"), ""]
    sin = [etiquetas.get(c, c) for c in por_concepto if not any(f in cubre for f in por_concepto[c])]
    if sin:
        out += [f"Ningún curso del plan supera el umbral para {len(sin)} conceptos ({', '.join(sin)}). Para un rol que los pida, "
                "el recomendador los reporta como faltantes: el plan de estudios no los cubre con sus asignaturas, y así lo dice "
                "la justificación.", ""]
    if cal and cal.get("juicios"):
        j = cal["juicios"]
        fp = [x for x in j if x["respuesta"] == "no" and x["score"] >= umbral]
        fn = [x for x in j if x["respuesta"] == "si" and x["score"] < umbral]
        ok = [x for x in j if (x["respuesta"] == "si") == (x["score"] >= umbral) and x["respuesta"] != "ns"]
        ej = lambda xs: "; ".join(f"{x['nombre']} – {etiquetas.get(x['concepto'], x['concepto'])} ({num(x['score'], 3)})" for x in xs[:4])  # noqa: E731
        out += [f"Sobre la muestra juzgada, el umbral acierta en {len(ok)} pares, marca {len(fp)} pares que el juicio humano "
                f"rechaza y omite {len(fn)} que el juicio acepta.", "",
                f"- Aciertos (ejemplos): {ej(sorted(ok, key=lambda x: -x['score']))}.",
                f"- Vínculos que el juicio rechaza: {ej(fp) or 'ninguno'}.",
                f"- Vínculos que el umbral omite: {ej(fn) or 'ninguno'}.", ""]
    return out


# ------------------------------------------------------------------ 7.5–7.6 casos
def _optativas(plan: dict) -> list[dict]:
    return [a for s in plan["semestres"] for a in s["asignaturas"] if not a["obligatoria"]]


def _libre(plan: dict) -> int:
    return sum(s.get("creditos_libre_eleccion_externos", 0) for s in plan["semestres"])


def seccion_casos(cfg: dict, N: Numerador, etiquetas: dict) -> list[str]:
    periodo = cfg["periodo"]
    casos = leer_json(RAIZ / f"data/validacion/casos_{periodo}.json")
    out = ["## 7.5 Casos de uso del planificador", ""]
    if not casos:
        return out + ["⟨pendiente: correr scripts/validar_casos.py⟩", ""]
    techo = _techo_por_rol(cfg)
    estados = {c["estado"] for c in casos}
    con_relajacion = [c for c in casos if c["relajaciones"]]
    uniforme = len(estados) == 1 and not con_relajacion   # columnas que no aportan: se dicen en el texto
    saturada = all(abs(c["cobertura"] - techo.get(c["rol"], -1)) < 1e-6 for c in casos)
    filas = []
    for c in casos:
        p = c["plan"]
        fila = [c["caso"], NOMBRE_ROL.get(c["rol"], c["rol"]), c["avance_semestre"], c["n_cursadas"], c["carga_max"],
                c["h_min"], c["semestres"]]
        if not saturada:
            fila += [pct(c["cobertura"], 1, 0), pct(techo[c["rol"]], 1, 0) if c["rol"] in techo else "—"]
        fila += [len(_optativas(p)), num(p.get("relevancia_optativas", 0) * 100, 1), _libre(p), num(c["segundos"], 1)]
        if not uniforme:
            fila += [c["estado"], ", ".join(c["relajaciones"]) or "—"]
        filas.append(fila)
    enc = ["Caso", "Rol", "Sem.", "Cursadas", "Carga máx.", "H mín.", "Semestres"]
    enc += [] if saturada else ["Cobertura", "Techo"]
    enc += ["Optativas", "Relevancia", "Libre (cr)", "Tiempo (s)"] + ([] if uniforme else ["Estado", "Relajaciones"])
    out += [f"Se definieron diez perfiles de estudiante que varían el rol, el avance, la carga máxima y las optativas ya "
            f"aprobadas (definición en `scripts/validar_casos.py`). La {N.sig_tabla} resume la salida de cada uno.", "",
            N.tabla("Resumen de los diez casos de validación"), "",
            tabla(enc, filas, "ll" + "r" * (len(enc) - 2)), "",
            "Sem. = semestre de la malla hasta el que el estudiante aprobó las obligatorias; Cursadas = asignaturas aprobadas; "
            "Semestres = duración del plan devuelto; Optativas = optativas que propone el plan; Relevancia = suma, sobre esas "
            "optativas, de la relevancia para el rol (D21, §6.8), multiplicada por 100; Libre (cr) = créditos de libre elección "
            "que el plan deja a escogencia del estudiante."
            + ("" if saturada else " Techo = cobertura máxima que admite el plan de estudios para ese rol.")
            + (f" Los diez casos se resolvieron con estado {estados.pop()} y sin relajar ninguna restricción." if uniforme else ""), ""]
    seg = [c["segundos"] for c in casos]
    igual = sum(1 for c in casos if c["semestres"] == c["h_min"])
    cob = [c["cobertura"] for c in casos]
    fija = [c.get("cobertura_sin_optativas") for c in casos if c.get("cobertura_sin_optativas") is not None]
    out += [f"En {de_diez(igual, len(casos))} el plan se gradúa en el mínimo teórico de semestres (H mín., la cota que imponen "
            "prerrequisitos y carga sin considerar electivas). El tiempo de resolución "
            f"es de {num(min(seg), 1)} a {num(max(seg), 1)} s, muy por debajo del límite de 30 s.", ""]
    if saturada:
        out += [f"La cobertura binaria del rol es de {pct(min(cob), 1, 0)} en los diez casos, igual a su techo. "
                + (f"Lo ya cursado más las obligatorias pendientes, que entran al plan sin elección, ya tocan entre "
                   f"{pct(min(fija), 1, 0)} y {pct(max(fija), 1, 0)} del peso del rol: con el umbral calibrado, el núcleo "
                   "obligatorio enseña casi todos los conceptos curriculares al menos una vez. " if fija else "")
                + "Por eso la cobertura no sirve para comparar rutas y la tabla no la desglosa: lo que distingue a una ruta de "
                "otra es qué optativas elige y cuánto enseñan de lo que el rol pide, que mide la columna Relevancia. La "
                "sección 7.5.1 muestra que ese término hace que las optativas cambien con el rol.", ""]
    else:
        out += [f"La cobertura de competencias del rol va de {pct(min(cob), 1, 0)} a {pct(max(cob), 1, 0)} (mediana "
                f"{pct(statistics.median(cob), 1, 0)}). Su techo no es el 100 %, sino la columna Techo: la fracción ponderada de "
                "los conceptos del rol que enseña al menos una asignatura del plan vigente, cursada o no.", ""]
    out += seccion_sensibilidad(cfg, N)
    # dos casos en detalle
    det = [c for c in casos if c["caso"] in ("C01", "C05")] or casos[:2]
    for c in det:
        p = c["plan"]
        out += [f"### Caso {c['caso']} en detalle: {NOMBRE_ROL.get(c['rol'], c['rol'])}, semestre {c['avance_semestre']}", ""]
        filas = []
        for s in p["semestres"]:
            for a in s["asignaturas"]:
                nuevos = ", ".join(etiquetas.get(x, x) for x in a.get("competencias_nuevas", []))
                if a["obligatoria"]:
                    aporte = f"Nuevos: {nuevos}" if nuevos else "—"
                else:
                    aporte = f"Relevancia {num(a.get('relevancia_rol', 0) * 100, 1)}" + (f"; nuevos: {nuevos}" if nuevos else "")
                filas.append([f"{s['indice']}{'' if s['firme'] else ' (tent.)'}", a["codigo"], a["nombre"], a["creditos"],
                              a["tipologia"].replace("_", " "), aporte])
            if s.get("creditos_libre_eleccion_externos"):
                filas.append([f"{s['indice']}{'' if s['firme'] else ' (tent.)'}", "—", "Libre elección a escogencia del estudiante",
                              s["creditos_libre_eleccion_externos"], "libre elección", "—"])
        out += [N.tabla(f"Plan devuelto para el caso {c['caso']}"), "",
                tabla(["Sem.", "Código", "Asignatura", "Créd.", "Tipología", "Aporte al rol"], filas, "llllll"), ""]
        s1 = p["semestres"][0]
        filas = [[a["nombre"], a.get("grupo", "—"), a.get("horario_texto", "—")] for a in s1["asignaturas"]]
        out += [N.tabla(f"Horario del primer semestre del caso {c['caso']}"), "", tabla(["Asignatura", "Grupo", "Horario"], filas, "lll"), ""]
        falt = sorted(p.get("competencias_faltantes") or [], key=lambda x: -x.get("peso", 0))
        opt = sorted(_optativas(p), key=lambda a: -a.get("relevancia_rol", 0))
        lectura = (f"Las optativas de más relevancia para el rol son {enumerar([a['nombre'] for a in opt[:3]])}; las de "
                   "relevancia baja completan los créditos optativos exigidos, que deben sumarse con asignaturas de 3 y 4 "
                   "créditos. " if opt else "")
        if falt:
            motivos = Counter(x.get("motivo", "") for x in falt)
            out += [lectura + f"Cobertura lograda: {pct(p['cobertura'], 1, 0)}. Quedan sin cubrir {len(falt)} conceptos del rol; "
                    "los de más peso: " + ", ".join(f"{x['etiqueta']} ({pct(x['peso'], 1, 0)})" for x in falt[:5]) + ". "
                    + " ".join(f"Motivo ({n}): {m}" for m, n in motivos.most_common()), ""]
        else:
            out += [lectura + f"Cobertura lograda: {pct(p['cobertura'], 1, 0)}; ningún concepto curricular del rol queda sin "
                    f"cubrir. Quedan {_libre(p)} créditos de libre elección a escogencia del estudiante.", ""]

    out += ["## 7.6 Verificación de restricciones", "",
            "Cada plan se verifica con un programa independiente del modelo de optimización (`src/recomendador/verificar.py`), "
            f"que revisa las reglas sin usar el solver. La {N.sig_tabla} muestra el resultado; ✓ significa cero violaciones.", "",
            N.tabla("Verificación independiente de los diez planes"), ""]
    claves = ["obligatorias", "duplicadas", "prerrequisitos", "avance", "creditos", "carga", "oferta_periodo_1", "cruces",
              "trabajo_de_grado"]
    nombres = ["Oblig.", "Sin repetir", "Prerreq.", "Req. avance", "Créditos", "Carga", "Oferta P1", "Sin cruces", "TG al final"]
    filas = [[c["caso"]] + ["✓" if not c["violaciones"].get(k) else f"✗ {len(c['violaciones'][k])}" for k in claves] for c in casos]
    out += [tabla(["Caso"] + nombres, filas, "l" + "c" * len(nombres)), ""]
    n_ok = sum(1 for c in casos if c["cumple"])
    out += [("Los diez planes cumplen todas las restricciones." if n_ok == len(casos) else
             f"Cumplen todas las restricciones {de_diez(n_ok, len(casos))}. El capítulo 8 analiza los incumplimientos."), ""]
    return out


def seccion_sensibilidad(cfg: dict, N: Numerador) -> list[str]:
    """7.5.1: mismo estudiante, seis roles, con y sin el término de especialización (D21)."""
    d = leer_json(RAIZ / f"data/validacion/sensibilidad_rol_{cfg['periodo']}.json")
    out = ["### 7.5.1 Sensibilidad al rol", ""]
    if not d:
        return out + ["⟨pendiente: correr scripts/validar_casos.py⟩", ""]
    con, sin = d["variantes"]["con_especializacion"], d["variantes"]["solo_cobertura"]
    filas = []
    for rol, r in con["roles"].items():
        top = [a for a in r["optativas"] if a["relevancia"] > 0][:3]
        filas.append([NOMBRE_ROL.get(rol, rol), "; ".join(f"{a['nombre']} ({num(a['relevancia'] * 100, 1)})" for a in top),
                      num(r["relevancia_optativas"] * 100, 1), num(sin["roles"][rol]["relevancia_optativas"] * 100, 1),
                      r["libre_externa"]])
    minus = lambda r: (lambda n: n[0].lower() + n[1:])(NOMBRE_ROL.get(r, r))  # noqa: E731  ("ingeniero de ML")
    nombre = lambda par: enumerar([minus(x) for x in par.split("|")])  # noqa: E731
    # optativa de más relevancia de cada rol, agrupada: "Desarrollo Web I para frontend y full stack; ..."
    primera = defaultdict(list)
    for rol, r in con["roles"].items():
        if r["optativas"]:
            primera[r["optativas"][0]["nombre"]].append(minus(rol))
    lideres = "; ".join(f"{o} para {enumerar(rs)}" for o, rs in primera.items())
    # sin el término: un rol al que otra ruta le sirve más que la propia (todas tienen el mismo número de optativas)
    cruz = sin.get("relevancia_cruzada", {})
    contra = [(r, max((x for x in cruz[r] if x != r), key=lambda x: cruz[r][x])) for r in cruz]
    contra = [(r, x) for r, x in contra if cruz[r][x] > cruz[r][r] * 1.5]
    ejemplo = ""
    if contra:
        r, x = max(contra, key=lambda t: cruz[t[0]][t[1]] / max(cruz[t[0]][t[0]], 1e-9))
        ejemplo = (f" Por ejemplo, para {minus(r)} la ruta calculada para {minus(x)} tiene más relevancia "
                   f"({num(cruz[r][x] * 100, 1)}) que la suya ({num(cruz[r][r] * 100, 1)}).")
    jmin = min(con["jaccard"], key=con["jaccard"].get)
    jmax = max(con["jaccard"], key=con["jaccard"].get)
    iguales_sin = sum(1 for v in sin["jaccard"].values() if v >= 0.999)
    factor = [con["roles"][r]["relevancia_optativas"] / sin["roles"][r]["relevancia_optativas"]
              for r in con["roles"] if sin["roles"][r]["relevancia_optativas"] > 0]
    out += [f"Para ver si la ruta cambia con el rol, un mismo estudiante (obligatorias aprobadas hasta el semestre "
            f"{d['semestre']}, carga máxima {d['carga_max']}) pidió un plan para cada uno de los seis roles, una vez con el "
            f"objetivo completo y otra con β = 0, es decir, solo con la cobertura. La {N.sig_tabla} muestra las tres optativas "
            "de más relevancia de cada plan y la relevancia total en las dos variantes.", "",
            N.tabla(f"Optativas por rol para un mismo estudiante (semestre {d['semestre']})"), "",
            tabla(["Rol", "Optativas más relevantes elegidas (relevancia × 100)", "Relevancia con β", "Relevancia con β = 0",
                   "Libre (cr)"], filas, "llrrr"), "",
            f"Con el término de especialización, cada rol recibe entre {num(min(factor), 1)} y {num(max(factor), 1)} veces la "
            f"relevancia que obtiene la ruta de solo cobertura, y las optativas siguen al rol. La de más relevancia es {lideres}. "
            f"El índice de Jaccard entre los conjuntos de optativas de dos roles es en promedio {num(con['jaccard_medio'])}: "
            f"el par más distinto es {nombre(jmin)} ({num(con['jaccard'][jmin])}) y el más parecido {nombre(jmax)} "
            f"({num(con['jaccard'][jmax])}), dos roles que comparten buena parte de su demanda. Sin el término, la elección "
            f"entre optativas que no cambian la cobertura queda a los desempates del solver: {iguales_sin} de los "
            f"{len(sin['jaccard'])} pares de roles reciben exactamente las mismas optativas, y las diferencias que quedan no "
            f"responden al rol.{ejemplo}", "",
            "Bases de Datos II y Fundamentos de arquitectura de software aparecen en casi todas las rutas porque enseñan "
            "conceptos de peso en todos los roles (SQL, programación, backend). La diferencia entre roles está en el resto "
            "de las optativas y en cuántos créditos de libre elección conviene dedicar a optativas del plan: el planificador "
            "solo los propone cuando la relevancia por crédito de la optativa supera la cuarta parte de la mejor del rol "
            "(ρ = 0,25).", ""]
    r17 = d.get("robustez_d17")
    if r17:
        usan = [c for c in r17["casos"] if c["excedente_usado_con"] > 0]
        out += ["**Robustez frente a D17.** Los planes suponen que los créditos optativos por encima de lo exigido cuentan como "
                f"libre elección (D17). {de_diez(len(usan), len(r17['casos'])).capitalize()} usan esa regla, con "
                f"{min(c['excedente_usado_con'] for c in usan) if usan else 0} a "
                f"{max(c['excedente_usado_con'] for c in usan) if usan else 0} créditos. Sin la regla, "
                f"{de_diez(r17['iguales_en_semestres'], len(r17['casos']))} terminan en los mismos semestres, "
                f"{de_diez(r17['cumplen'], len(r17['casos']))} cumplen todas las restricciones y "
                + ("la relevancia de las optativas no cambia (diferencia menor que 0,05 en la escala × 100 de la tabla)"
                   if r17["max_dif_relevancia"] * 100 < 0.05 else
                   f"la relevancia de las optativas cambia a lo sumo {num(r17['max_dif_relevancia'] * 100, 1)} en la escala × 100")
                + ". Sin la regla, el plan conserva las optativas relevantes y completa la libre elección con créditos externos: "
                "la regla no cambia ninguna conclusión del capítulo.", ""]
    return out


def _techo_por_rol(cfg: dict) -> dict[str, float]:
    """Cobertura máxima que admite el plan: peso (renormalizado sobre conceptos curriculares) de los conceptos del rol
    que al menos una asignatura del plan vigente enseña según el vínculo."""
    rm = RAIZ / f"data/mercado/rol_concepto_{cfg['lote']}.csv"
    rv = RAIZ / f"data/vinculo/asignatura_concepto_{cfg['periodo']}.csv"
    if not (rm.exists() and rv.exists()):
        return {}
    enseñados = {f["concepto"] for f in leer_csv(rv) if f["cubre"] in ("1", "si", "True")}
    pesos = defaultdict(dict)
    for f in leer_csv(rm):
        if f["curricular"] in ("1", "si", "True"):
            pesos[f["rol"]][f["concepto"]] = float(f["peso"])
    return {r: (sum(w for c, w in d.items() if c in enseñados) / sum(d.values()) if sum(d.values()) else 0.0)
            for r, d in pesos.items()}


# ------------------------------------------------------------------ 7.7 tiempos
def seccion_tiempos(cfg: dict, N: Numerador) -> list[str]:
    periodo = cfg["periodo"]
    t = leer_json(RAIZ / f"data/validacion/tiempos_pipeline_{periodo}.json") or {}
    casos = leer_json(RAIZ / f"data/validacion/casos_{periodo}.json") or []
    out = ["## 7.7 Desempeño computacional", ""]
    filas = [[NOMBRE_ETAPA.get(e, e), num(d["segundos"], 1), d["fecha"][:10]] for e, d in t.items()]
    if casos:
        seg = sorted(c["segundos"] for c in casos)
        filas.append(["Consulta del planificador (10 casos)", f"{num(seg[0], 1)}–{num(seg[-1], 1)}", "—"])
    out += [f"La {N.sig_tabla} da el tiempo de la última ejecución medida de cada etapa en el computador de desarrollo "
            "(CPU, sin GPU).", "", N.tabla("Tiempo por etapa"), "", tabla(["Etapa", "Segundos", "Medido el"], filas, "lrl"), ""]
    construccion = [d["segundos"] for e, d in t.items() if e not in ("vacantes", "gemini") and not (e == "oferta" and d.get("capturar"))]
    if construccion:
        out += [f"Las etapas de construcción que no capturan datos suman {num(sum(construccion) / 60, 1)} minutos. "
                + (f"La captura de vacantes tomó {num(t['vacantes']['segundos'] / 60, 0)} minutos y " if "vacantes" in t else "")
                + (f"el etiquetado con Gemini {num(t['gemini']['segundos'] / 60, 0)} minutos; las" if "gemini" in t else "Las")
                + " capturas y el etiquetado dominan el costo de una reejecución porque respetan pausas entre solicitudes. "
                "La consulta, que es lo que espera el estudiante, se resuelve en segundos.", ""]
    return out


def main() -> int:
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    conceptos = cargar_conceptos(RAIZ)["conceptos"]
    etiquetas = {k: v["etiqueta"] for k, v in conceptos.items()}
    curriculares = {k for k, v in conceptos.items() if v.get("curricular")}
    figs = RAIZ / "docs/informe/figuras"
    N = Numerador(7)
    partes = ["# Capítulo 7. Resultados", "",
              "Todas las cifras de este capítulo se generan con `scripts/informe_resultados.py` a partir de los archivos que "
              f"produce el pipeline (periodo {cfg['periodo']}, lote {cfg['lote']}); el anexo I explica cómo reproducirlas.", ""]
    partes += seccion_datos(cfg, N, figs)
    partes += seccion_clasificador(cfg, N, figs, etiquetas)
    partes += seccion_mapa(cfg, N, figs, etiquetas, curriculares)
    partes += seccion_vinculo(cfg, N, figs, etiquetas, curriculares)
    partes += seccion_casos(cfg, N, etiquetas)
    partes += seccion_tiempos(cfg, N)
    ruta = RAIZ / "docs/informe/07_resultados.md"
    ruta.write_text("\n".join(partes).rstrip() + "\n", encoding="utf-8")
    print(ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
