"""Extractor de la malla curricular de Ingeniería de Sistemas e Informática.

Fuente: PDF "Programa Curricular — Ingeniería de Sistemas e Informática
(Agrupaciones)" de la Vicedecanatura Académica, Facultad de Minas, UNAL
Medellín. Las URL y la procedencia están en `docs/fuentes_de_datos.md`.

Flujo:  descargar (guarda el crudo)  ->  parsear por coordenadas  ->  validar
        ->  exportar plan_sistemas.csv, topes.yaml y reporte_extraccion.md

Por qué por coordenadas y no por texto plano: el PDF está diseñado en
Illustrator. Al extraerlo como texto, las columnas salen intercaladas y, en
varias tablas, la columna de requisitos está desplazada verticalmente respecto
de la fila de la asignatura. El parser reconstruye cada fila así:

  1. La fila la define el código de la asignatura (columna izquierda).
  2. Del lado de requisitos, las reglas horizontales del PDF delimitan bandas;
     cada banda contiene una celda OBLIGATORIA. Si falta una regla, la banda
     se parte entre las celdas OBLIGATORIA que contenga.
  3. Las bandas se emparejan por orden con los códigos de la izquierda.
  4. Todo se contrasta con los totales "CRÉDITOS: EXIGIDOS" del propio PDF y
     con la malla por semestres de la página 1.

Uso:
    python -m src.scrapers.malla_scraper            # descarga y procesa
    python -m src.scrapers.malla_scraper --pdf RUTA # reprocesa un crudo
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

import pdfplumber
import yaml

from src.malla.validar import Hallazgo, validar_plan
from src.scrapers.base import ScraperBase, usar_certificados_del_sistema

# --------------------------------------------------------------------------
# Configuración por defecto (se sobrescribe con la sección `malla` de config.yaml)
# --------------------------------------------------------------------------
CONFIG_POR_DEFECTO = {
    "urls": [
        "https://old-minas.medellin.unal.edu.co/images/Mallas-Actualizadas/"
        "Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf",
        "https://minas.medellin.unal.edu.co/images/Mallas-Actualizadas/"
        "Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf",
        "https://scda.medellin.unal.edu.co/images/Mallas-Actualizadas/"
        "Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf",
    ],
    "pagina_programa": "https://minas.medellin.unal.edu.co/ingenieria-de-sistemas",
    "creditos_totales_plan": 160,
    "dir_crudos": "data/raw/malla",
    "dir_salida": "data/malla",
}
USER_AGENT = "PAE-UNAL-investigacion-academica (adieza@unal.edu.co)"

# --------------------------------------------------------------------------
# Patrones y tolerancias (en puntos PDF; 1 pt = 1/72 in)
# --------------------------------------------------------------------------
RE_CODIGO = re.compile(r"^\d{7}(?:-[A-Z])?$")
RE_OBLIG = re.compile(r"^(s[ií]|no)$", re.IGNORECASE)
RE_NUMERO = re.compile(r"^\d{1,2}$")
RE_TIPO = re.compile(r"^(pre|co)rrequisitos?$", re.IGNORECASE)
RE_TOTALES = re.compile(
    r"EXIGIDOS:\s*(\d+).*?OBLIGATORIOS:\s*(\d+).*?OPTATIVOS:\s*(\d+)", re.IGNORECASE)
RE_AVANCE = re.compile(r"(\d{1,3})\s*%[^%]*?(fundamentaci[oó]n|disciplinar)", re.IGNORECASE)
RE_COMPONENTE = re.compile(r"^[ab]\)\s*Componente de (.+?):?$", re.IGNORECASE)
RE_SEMESTRE = re.compile(r"^Semestre\s+([IVX]+)$")
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}

TOL_LINEA = 2.0          # misma línea si la diferencia vertical es menor
# Las filas de requisitos están a 7 pt con letra de 8 pt: con la tolerancia por
# defecto de pdfplumber (3 pt) dos líneas vecinas se fusionan y sus letras se
# intercalan ("3 3 0 0 0 0 7 7 ..."). Los caracteres de una misma línea comparten
# `top` con diferencias < 0.3 pt, así que 1.5 pt separa sin partir líneas.
OPCIONES_PALABRAS = {"x_tolerance": 1.5, "y_tolerance": 1.5}
SEP_PALABRAS = 12.0      # separación horizontal máxima dentro de una línea
GAP_DUPLICADO = 10.0     # dos "Sí" más cerca que esto son la misma fila
TOL_NOMBRE = 5.0         # el nombre puede empezar hasta 5 pt arriba de su código
VENTANA_TITULO = 25.0    # el título de la agrupación está justo encima de REQUISITOS
LIMITE_INFERIOR = 548.0  # por debajo empieza el pie de página institucional


# --------------------------------------------------------------------------
# Estructuras
# --------------------------------------------------------------------------
@dataclass
class Linea:
    top: float
    x0: float
    x1: float
    palabras: list[dict]

    @property
    def texto(self) -> str:
        return " ".join(p["text"] for p in sorted(self.palabras, key=lambda p: p["x0"]))


@dataclass
class Columnas:
    """Posiciones de las columnas, tomadas del encabezado de cada tabla."""

    y: float
    y_fondo: float
    codigo: tuple[float, float]
    nombre_x0: float
    cred_c: float
    oblig_c: float
    req_codigo_x0: float
    req_nombre_x0: float
    tipo_x0: float


@dataclass
class Fila:
    codigo: str
    y: float
    pagina: int
    nombre_lineas: list[tuple[float, str]] = field(default_factory=list)
    creditos: int | None = None
    obligatoria: str | None = None
    requisitos: list[str] = field(default_factory=list)
    nombres_requisitos: dict[str, str] = field(default_factory=dict)
    avance: dict[str, float] = field(default_factory=dict)

    @property
    def nombre(self) -> str:
        return " ".join(t for _, t in sorted(self.nombre_lineas)).strip()


@dataclass
class Agrupacion:
    nombre: str
    componente: str
    filas: list[Fila] = field(default_factory=list)
    exigidos: int | None = None
    obligatorios: int | None = None
    optativos: int | None = None

    @property
    def slug(self) -> str:
        return slug(self.nombre)


@dataclass
class ResultadoMalla:
    agrupaciones: list[Agrupacion]
    malla_sugerida: dict
    hallazgos: list[Hallazgo]
    pdf_meta: dict


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def slug(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes.lower()).strip("_")


def normalizar(texto: str) -> str:
    return " ".join(slug(texto).split("_"))


def codigo_base(codigo: str) -> str:
    """'1000004-M' -> '1000004'. La página 1 imprime los códigos sin sufijo."""
    return codigo.split("-")[0]


def centro_x(p: dict) -> float:
    return (p["x0"] + p["x1"]) / 2


def centro_y(p: dict) -> float:
    return (p["top"] + p["bottom"]) / 2


def agrupar_lineas(palabras: list[dict]) -> list[Linea]:
    """Agrupa palabras en líneas: misma altura y separación horizontal corta."""
    lineas: list[Linea] = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        for L in lineas:
            if abs(L.top - p["top"]) <= TOL_LINEA and -1 <= p["x0"] - L.x1 <= SEP_PALABRAS:
                L.palabras.append(p)
                L.x1 = max(L.x1, p["x1"])
                break
        else:
            lineas.append(Linea(p["top"], p["x0"], p["x1"], [p]))
    return sorted(lineas, key=lambda L: (L.top, L.x0))


def reglas_horizontales(pagina) -> list[tuple[float, float, float]]:
    """(x0, x1, y) de las líneas y rectángulos delgados horizontales."""
    reglas = [(l["x0"], l["x1"], l["top"]) for l in pagina.lines if abs(l["top"] - l["bottom"]) < 1]
    reglas += [(r["x0"], r["x1"], r["top"]) for r in pagina.rects if r["height"] < 1.5]
    return reglas


def emparejar_por_cercania(ys_a: list[float], ys_b: list[float]) -> dict[int, int]:
    """Empareja índices de `a` con índices de `b` por distancia vertical, sin repetir."""
    pares = sorted((abs(ya - yb), i, j) for i, ya in enumerate(ys_a) for j, yb in enumerate(ys_b))
    usados_a, usados_b, salida = set(), set(), {}
    for _, i, j in pares:
        if i not in usados_a and j not in usados_b:
            salida[i] = j
            usados_a.add(i)
            usados_b.add(j)
    return salida


# --------------------------------------------------------------------------
# Parser de las tablas de agrupaciones (páginas 2 en adelante)
# --------------------------------------------------------------------------
class ParserAgrupaciones:
    def __init__(self) -> None:
        self.hallazgos: list[Hallazgo] = []
        self.agrupaciones: list[Agrupacion] = []
        self.componente_actual: str | None = None
        self.actual: Agrupacion | None = None

    def aviso(self, regla: str, detalle: str) -> None:
        self.hallazgos.append(Hallazgo("aviso", regla, detalle))

    def error(self, regla: str, detalle: str) -> None:
        self.hallazgos.append(Hallazgo("error", regla, detalle))

    # ---- encabezados de tabla ------------------------------------------------
    @staticmethod
    def _encabezados(palabras: list[dict]) -> list[Columnas]:
        candidatos = [p for p in palabras if p["text"] == "OBLIGATORIA"]
        salida = []
        for ob in candidatos:
            fila = sorted((p for p in palabras if abs(p["top"] - ob["top"]) < 3), key=lambda p: p["x0"])
            cods = [p for p in fila if p["text"] in ("CÓDIGO", "CODIGO")]
            noms = [p for p in fila if p["text"] == "NOMBRE"]
            cred = next((p for p in fila if p["text"].startswith("CRÉD")), None)
            tipo = next((p for p in fila if p["text"] == "TIPO"), None)
            if len(cods) < 2 or len(noms) < 2 or not cred or not tipo:
                continue
            salida.append(Columnas(
                y=ob["top"], y_fondo=max(p["bottom"] for p in fila),
                codigo=(cods[0]["x0"], cods[0]["x1"]), nombre_x0=noms[0]["x0"],
                cred_c=centro_x(cred), oblig_c=centro_x(ob),
                req_codigo_x0=cods[1]["x0"], req_nombre_x0=noms[1]["x0"], tipo_x0=tipo["x0"],
            ))
        return sorted(salida, key=lambda c: c.y)

    # ---- recorrido de una mitad de página ---------------------------------------
    def procesar_mitad(self, n_pagina: int, palabras: list[dict], reglas: list, x_rango: tuple) -> None:
        lineas = agrupar_lineas(palabras)
        tablas = self._encabezados(palabras)
        requisitos_lineas = [L for L in lineas if L.texto == "REQUISITOS"]

        eventos: list[tuple[float, str, object]] = []
        for L in lineas:
            m = RE_COMPONENTE.match(L.texto)
            if m:
                comp = "fundamentacion" if "fundament" in slug(m.group(1)) else "disciplinar"
                eventos.append((L.top, "componente", comp))
            if "EXIGIDOS" in L.texto:
                m2 = RE_TOTALES.search(L.texto)
                if m2:
                    eventos.append((L.top, "totales", tuple(int(g) for g in m2.groups())))
                else:
                    self.error("totales_ilegibles", f"pág. {n_pagina}: '{L.texto}'")
        for col in tablas:
            req = [L for L in requisitos_lineas if 0 < col.y - L.top < 20]
            tope_titulo = req[0].top if req else col.y - 12
            titulos = [
                L for L in lineas
                if 0 < tope_titulo - L.top <= VENTANA_TITULO
                and not RE_COMPONENTE.match(L.texto)
                and L.texto not in ("REQUISITOS", "AGRUPACIONES")
            ]
            titulo = titulos[-1].texto if titulos else None
            eventos.append((titulos[-1].top if titulos else tope_titulo, "tabla", (col, titulo)))
        eventos.sort(key=lambda e: e[0])

        # Límites verticales de cada tabla: hasta su fila de totales o la siguiente tabla
        inicios = [e[0] for e in eventos if e[1] in ("tabla", "totales")]
        for i, (y, tipo, dato) in enumerate(eventos):
            if tipo == "componente":
                self.componente_actual = dato
            elif tipo == "tabla":
                col, titulo = dato
                if titulo:
                    if self.componente_actual is None:
                        self.error("componente", f"la agrupación '{titulo}' no tiene componente")
                    self.actual = Agrupacion(titulo, self.componente_actual or "")
                    self.agrupaciones.append(self.actual)
                elif self.actual is None:
                    self.error("estructura", f"pág. {n_pagina}: tabla sin título y sin agrupación previa")
                    continue
                siguientes = [s for s in inicios if s > col.y_fondo]
                y_fin = min(siguientes + [LIMITE_INFERIOR])
                self._procesar_tabla(n_pagina, palabras, reglas, x_rango, col, y_fin)
            elif tipo == "totales":
                if self.actual is None:
                    self.error("estructura", f"pág. {n_pagina}: totales sin agrupación")
                    continue
                if self.actual.exigidos is not None:
                    self.error("estructura", f"'{self.actual.nombre}' tiene dos filas de totales")
                self.actual.exigidos, self.actual.obligatorios, self.actual.optativos = dato

    # ---- una tabla ---------------------------------------------------------------
    def _procesar_tabla(self, n_pagina, palabras, reglas, x_rango, col: Columnas, y_fin: float) -> None:
        zona = [p for p in palabras if col.y_fondo < p["top"] < y_fin - 0.5]
        nombre_tabla = f"pág. {n_pagina}, '{self.actual.nombre}'"

        anclas = sorted((p for p in zona if RE_CODIGO.match(p["text"]) and p["x0"] < col.codigo[1] + 8),
                        key=lambda p: p["top"])
        if not anclas:
            self.error("estructura", f"{nombre_tabla}: tabla sin asignaturas")
            return
        filas = [Fila(p["text"], p["top"], n_pagina) for p in anclas]
        ys = [f.y for f in filas]

        # Créditos: por orden si hay uno por fila; si no, por cercanía
        creditos = sorted((p for p in zona if RE_NUMERO.match(p["text"]) and abs(centro_x(p) - col.cred_c) <= 12),
                          key=lambda p: p["top"])
        if len(creditos) == len(filas):
            for f, p in zip(filas, creditos):
                f.creditos = int(p["text"])
        else:
            for i, j in emparejar_por_cercania([p["top"] for p in creditos], ys).items():
                filas[j].creditos = int(creditos[i]["text"])

        # Nombres: cada línea va a la última fila que empieza antes (con tolerancia)
        nombres = [p for p in zona if p["x0"] >= col.codigo[0] - 2 and p["x1"] <= col.cred_c - 8
                   and not (RE_CODIGO.match(p["text"]) and p["x0"] < col.codigo[1] + 8)]
        for L in agrupar_lineas(nombres):
            if L.texto == "Optativas":  # subtítulo dentro de la tabla de Ciencias Básicas
                continue
            previas = [i for i, y in enumerate(ys) if y <= L.top + TOL_NOMBRE]
            if not previas:
                self.error("nombre_huerfano", f"{nombre_tabla}: '{L.texto}' no cae en ninguna fila")
                continue
            filas[previas[-1]].nombre_lineas.append((L.top, L.texto))

        # Lado derecho: celdas OBLIGATORIA y requisitos, por bandas entre reglas
        obligs = sorted((p for p in zona if RE_OBLIG.match(p["text"]) and abs(centro_x(p) - col.oblig_c) <= 25),
                        key=lambda p: p["top"])
        req_palabras = [p for p in zona if p["x0"] >= col.req_codigo_x0 - 15 and not RE_TIPO.match(p["text"])]
        tipos = {p["text"].lower() for p in zona if RE_TIPO.match(p["text"])}
        if tipos - {"prerrequisito", "prerrequisitos"}:
            self.aviso("tipo_requisito", f"{nombre_tabla}: aparecen tipos {sorted(tipos)}")

        cortes = sorted({y for (x0, x1, y) in reglas
                         if x0 < col.req_codigo_x0 and x1 > col.tipo_x0 - 20 and col.y_fondo + 1 < y < y_fin - 1})
        limites = [col.y_fondo + 1] + cortes + [y_fin]
        der: list[dict] = []  # cada elemento: valor, y, y0, y1
        for a, b in zip(limites, limites[1:]):
            celdas = [p for p in obligs if a <= p["top"] + 2 < b]
            grupos: list[list[dict]] = []
            for c in celdas:
                if grupos and c["top"] - grupos[-1][-1]["top"] < GAP_DUPLICADO:
                    grupos[-1].append(c)  # "Sí" repetido en filas con dos requisitos
                else:
                    grupos.append([c])
            if not grupos:
                continue
            divisiones = [a] + [(g1[-1]["top"] + g2[0]["top"]) / 2 for g1, g2 in zip(grupos, grupos[1:])] + [b]
            for g, y0, y1 in zip(grupos, divisiones, divisiones[1:]):
                der.append({"valor": g[0]["text"], "y": g[0]["top"], "y0": y0, "y1": y1})

        if len(der) == len(filas):
            asignacion = {k: k for k in range(len(der))}
        else:
            asignacion = emparejar_por_cercania([d["y"] for d in der], ys)
            self.aviso("emparejamiento_cercania",
                       f"{nombre_tabla}: {len(der)} celdas OBLIGATORIA para {len(filas)} filas; "
                       "se emparejó por cercanía vertical")

        sin_ubicar = list(req_palabras)
        for k, d in enumerate(der):
            if k not in asignacion:
                self.error("obligatoria_huerfana", f"{nombre_tabla}: celda en y={d['y']:.1f} sin fila")
                continue
            fila = filas[asignacion[k]]
            fila.obligatoria = "si" if d["valor"].lower().startswith("s") else "no"
            # Por el borde superior: una línea de continuación puede cruzar la regla
            # siguiente (el PDF la dibuja encima del texto), pero empieza dentro.
            propias = [p for p in req_palabras if d["y0"] <= p["top"] + 2 < d["y1"]]
            sin_ubicar = [p for p in sin_ubicar if p not in propias]
            self._leer_requisitos(fila, propias, col, nombre_tabla)

        for p in sin_ubicar:
            self.error("requisito_huerfano", f"{nombre_tabla}: '{p['text']}' (y={p['top']:.1f}) no cae en ninguna fila")

        self.actual.filas.extend(filas)

    def _leer_requisitos(self, fila: Fila, palabras: list[dict], col: Columnas, nombre_tabla: str) -> None:
        """Convierte las palabras de requisitos de una fila en códigos y avances."""
        codigos = sorted((p for p in palabras if RE_CODIGO.match(p["text"]) and p["x0"] < col.req_nombre_x0 - 2),
                         key=lambda p: p["top"])
        texto = [p for p in palabras if p not in codigos]
        items: list[dict] = [{"tipo": "codigo", "codigo": c["text"], "top": c["top"], "texto": []} for c in codigos]
        lineas = agrupar_lineas(texto)
        # Primero: líneas en la misma altura que un código (su nombre) y líneas con '%'
        resto = []
        for L in lineas:
            mismo = [it for it in items if it["tipo"] == "codigo" and abs(it["top"] - L.top) <= 2.5]
            if mismo:
                mismo[0]["texto"].append((L.top, L.texto))
            elif "%" in L.texto:
                items.append({"tipo": "avance", "top": L.top, "texto": [(L.top, L.texto)]})
            else:
                resto.append(L)
        # Después: continuaciones. Un requisito por avance fluye hacia abajo (la línea
        # siguiente lo continúa); el nombre de un prerrequisito puede estar centrado
        # en dos líneas alrededor de su código, así que va al código más cercano.
        for L in resto:
            arriba = [it for it in items if it["top"] <= L.top]
            previo = max(arriba, key=lambda it: it["top"]) if arriba else None
            if previo and previo["tipo"] == "avance" and L.top - max(t for t, _ in previo["texto"]) <= 12:
                previo["texto"].append((L.top, L.texto))
                continue
            cods = [it for it in items if it["tipo"] == "codigo"]
            if not cods:
                self.error("requisito_huerfano", f"{nombre_tabla}: '{L.texto}' sin código ni porcentaje")
                continue
            min(cods, key=lambda it: abs(it["top"] - L.top))["texto"].append((L.top, L.texto))
        items.sort(key=lambda it: it["top"])
        for it in items:
            it["texto"] = [t for _, t in sorted(it["texto"])]

        for it in items:
            if it["tipo"] == "codigo":
                fila.requisitos.append(it["codigo"])
                fila.nombres_requisitos[it["codigo"]] = " ".join(it["texto"])
            else:
                frase = " ".join(it["texto"])
                hallados = RE_AVANCE.findall(frase)
                if len(hallados) != 1:
                    self.error("requisito_avance", f"{fila.codigo}: no se pudo interpretar '{frase}'")
                    continue
                pct, comp = hallados[0]
                clave = "fundamentacion" if comp.lower().startswith("fundament") else "disciplinar"
                fila.avance[clave] = int(pct) / 100


# --------------------------------------------------------------------------
# Parser de la malla por semestres (página 1) — solo para contraste
# --------------------------------------------------------------------------
def parsear_malla_sugerida(pagina) -> dict:
    """Lee la malla por semestres de la página 1.

    Esta página usa letra grande en los encabezados y letra de 5–7 pt con
    espaciado entre caracteres en las casillas, así que no se agrupa en líneas:
    cada casilla se identifica por su número de créditos (a la derecha) y se
    clasifica leyendo los caracteres que tiene a su izquierda.
    """
    palabras = pagina.extract_words(**OPCIONES_PALABRAS)
    semestres = []
    for p in palabras:
        if p["text"] == "Semestre":
            num = [q for q in palabras if abs(q["top"] - p["top"]) < 1 and 0 < q["x0"] - p["x1"] < 30
                   and q["text"] in ROMANOS]
            if num:
                semestres.append({"n": ROMANOS[num[0]["text"]], "xc": (p["x0"] + num[0]["x1"]) / 2, "top": p["top"]})
    semestres.sort(key=lambda s: s["n"])
    if len(semestres) != 10:
        raise ValueError(f"página 1: se esperaban 10 semestres y se encontraron {len(semestres)}")

    def semestre_de(x: float) -> int:
        return min(semestres, key=lambda s: abs(s["xc"] - x))["n"]

    creditos_semestre = {}
    for p in palabras:
        if p["text"] == "Créditos":
            num = [q for q in palabras if abs(q["top"] - p["top"]) < 1 and 0 < q["x0"] - p["x1"] < 30
                   and RE_NUMERO.match(q["text"])]
            if num:
                creditos_semestre[semestre_de(centro_x(p))] = int(num[0]["text"])

    cuerpo_top = max(s["top"] for s in semestres) + 25
    cuerpo_fondo = 410.0  # debajo están las convenciones

    codigos = {}
    for p in palabras:
        if RE_CODIGO.match(p["text"]) and cuerpo_top < p["top"] < cuerpo_fondo:
            codigos[codigo_base(p["text"])] = {"semestre": semestre_de(centro_x(p)), "top": p["top"]}

    # Cada casilla tiene su número de créditos a la derecha, centrado en altura,
    # y su código (si es una asignatura) unos 12 pt más abajo.
    caracteres = [c for c in pagina.chars if cuerpo_top < c["top"] < cuerpo_fondo]
    digitos = [p for p in palabras if RE_NUMERO.match(p["text"]) and cuerpo_top < p["top"] < cuerpo_fondo]
    # Los créditos de las casillas comparten tamaño de letra. El PDF trae al menos
    # un número suelto invisible con otro tamaño (semestre VII); se descarta.
    alturas = [round(p["bottom"] - p["top"], 1) for p in digitos]
    altura_casilla = max(set(alturas), key=alturas.count)
    descartados = [p for p in digitos if abs((p["bottom"] - p["top"]) - altura_casilla) > 0.5]
    digitos = [p for p in digitos if p not in descartados]
    casillas = []
    for d in digitos:
        sem = semestre_de(centro_x(d))
        en_casilla = [c for c in caracteres
                      if d["x0"] - 75 <= c["x0"] < d["x0"] - 1 and d["top"] - 14 <= c["top"] <= d["top"] + 8]
        texto = "".join(c["text"] for c in sorted(en_casilla, key=lambda c: (round(c["top"]), c["x0"])))
        texto = texto.replace(" ", "")
        cod = next((c for c, v in codigos.items()
                    if v["semestre"] == sem and 5 <= v["top"] - d["top"] <= 18), None)
        if "LibreElec" in texto:
            clase = "libre_eleccion"
        elif "CienciasB" in texto:
            clase = "optativa_ciencias_basicas"
        elif "Tecnolog" in texto or "Profesional" in texto:
            clase = "optativa_tecnologias"
        elif cod:
            clase = "asignatura"
        else:
            clase = "desconocida"
        casillas.append({"semestre": sem, "creditos": int(d["text"]), "clase": clase,
                         "codigo": cod if clase == "asignatura" else None})
    return {"creditos_semestre": creditos_semestre, "codigos": codigos, "casillas": casillas,
            "numeros_descartados": [{"texto": p["text"], "x": round(p["x0"], 1), "y": round(p["top"], 1)}
                                    for p in descartados]}


# --------------------------------------------------------------------------
# Scraper
# --------------------------------------------------------------------------
class MallaScraper(ScraperBase):
    def __init__(self, config: dict | None = None, raiz: Path = Path(".")) -> None:
        self.cfg = {**CONFIG_POR_DEFECTO, **(config or {})}
        super().__init__(self.cfg.get("user_agent", USER_AGENT), self.cfg.get("pausa_segundos", 2.0))
        self.raiz = raiz
        self.dir_crudos = raiz / self.cfg["dir_crudos"]
        self.dir_salida = raiz / self.cfg["dir_salida"]

    # ---- descarga --------------------------------------------------------------
    def descargar(self) -> tuple[Path, dict]:
        """Prueba las URL en orden; guarda el PDF crudo y su procedencia."""
        import requests

        errores = []
        for url in self.cfg["urls"]:
            try:
                r = requests.get(url, headers={"User-Agent": self.user_agent}, timeout=60)
            except requests.RequestException as exc:
                errores.append(f"{url}: {exc}")
                time.sleep(self.pausa_segundos)
                continue
            if r.status_code == 200 and r.content[:5] == b"%PDF-":
                sha = hashlib.sha256(r.content).hexdigest()
                ruta = self.dir_crudos / f"{sha[:12]}_{Path(url).name}"
                if not ruta.exists():
                    self.guardar_crudo(r.content, ruta)
                procedencia = {"url": url, "fecha_captura": date.today().isoformat(), "sha256": sha}
                self.guardar_crudo(json.dumps(procedencia, indent=2, ensure_ascii=False),
                                   ruta.with_suffix(".fuente.json"))
                return ruta, procedencia
            errores.append(f"{url}: HTTP {r.status_code}, tipo {r.headers.get('content-type')}")
            time.sleep(self.pausa_segundos)
        raise RuntimeError("No se pudo descargar la malla de ninguna URL:\n  " + "\n  ".join(errores))

    # ---- parseo ------------------------------------------------------------------
    def parsear(self, ruta_pdf: Path) -> ResultadoMalla:
        parser = ParserAgrupaciones()
        with pdfplumber.open(ruta_pdf) as pdf:
            meta = dict(pdf.metadata)
            malla = parsear_malla_sugerida(pdf.pages[0])
            for n, pagina in enumerate(pdf.pages[1:], start=2):
                palabras = pagina.extract_words(**OPCIONES_PALABRAS)
                reglas = reglas_horizontales(pagina)
                medio = pagina.width / 2
                for x_rango in ((0, medio), (medio, pagina.width)):
                    mitad = [p for p in palabras if x_rango[0] <= p["x0"] < x_rango[1]]
                    reglas_mitad = [r for r in reglas if x_rango[0] <= r[0] < x_rango[1]]
                    parser.procesar_mitad(n, mitad, reglas_mitad, x_rango)
        sha = hashlib.sha256(Path(ruta_pdf).read_bytes()).hexdigest()
        pdf_meta = {"titulo": meta.get("Title"), "fecha_modificacion": _fecha_pdf(meta.get("ModDate")),
                    "fecha_creacion": _fecha_pdf(meta.get("CreationDate")), "sha256": sha,
                    "paginas": 4}
        return ResultadoMalla(parser.agrupaciones, malla, parser.hallazgos, pdf_meta)

    # ---- conversión a filas del CSV -----------------------------------------------
    def filas_csv(self, res: ResultadoMalla) -> tuple[list[dict], list[Hallazgo]]:
        h: list[Hallazgo] = []
        codigos_plan = {f.codigo for ag in res.agrupaciones for f in ag.filas if f.creditos}
        semestre = {c: v["semestre"] for c, v in res.malla_sugerida["codigos"].items()}
        filas: list[dict] = []
        for ag in res.agrupaciones:
            sin_creditos = [f for f in ag.filas if f.creditos is None]
            con_creditos = [f for f in ag.filas if f.creditos is not None]
            for f in con_creditos:
                internos = [r for r in f.requisitos if r in codigos_plan]
                externos = [r for r in f.requisitos if r not in codigos_plan]
                equivalentes = []
                if sin_creditos:
                    obligatorias = [x for x in con_creditos if x.obligatoria == "si"]
                    if len(obligatorias) == 1 and f is obligatorias[0]:
                        equivalentes = [x.codigo for x in sin_creditos]
                filas.append({
                    "codigo": f.codigo,
                    "nombre": f.nombre,
                    "creditos": f.creditos,
                    "tipologia": f"{ag.componente}_{'obligatoria' if f.obligatoria == 'si' else 'optativa'}",
                    "facultad_dicta": "",
                    "agrupacion": ag.slug,
                    "prerrequisitos": ";".join(internos),
                    "componente": ag.componente,
                    "obligatoria": f.obligatoria or "",
                    "prerrequisitos_externos": ";".join(externos),
                    "requisito_avance": ";".join(f"{k}:{v:.2f}" for k, v in sorted(f.avance.items())),
                    "equivalentes": ";".join(equivalentes),
                    "semestre_sugerido": semestre.get(codigo_base(f.codigo), ""),
                })
                if f.obligatoria is None:
                    h.append(Hallazgo("error", "obligatoria_presente", f"{f.codigo} sin valor OBLIGATORIA"))
            for f in sin_creditos:
                if not any(r["equivalentes"] and f.codigo in r["equivalentes"] for r in filas):
                    h.append(Hallazgo("error", "creditos_presentes", f"{f.codigo} ({f.nombre}) no tiene créditos"))
                else:
                    h.append(Hallazgo("aviso", "modalidad",
                                      f"{f.codigo} ({f.nombre}) se registra como modalidad equivalente, "
                                      "no como asignatura del plan"))
        return filas, h

    # ---- contrastes adicionales ------------------------------------------------------
    @staticmethod
    def contrastar(res: ResultadoMalla, filas: list[dict], creditos_totales: int) -> tuple[list[Hallazgo], dict]:
        h: list[Hallazgo] = []
        por_codigo = {r["codigo"]: r for r in filas}
        por_base = {codigo_base(c): r for c, r in por_codigo.items()}

        # (a) El nombre impreso junto a cada prerrequisito debe coincidir con la asignatura
        for ag in res.agrupaciones:
            for f in ag.filas:
                for cod, nom in f.nombres_requisitos.items():
                    if cod in por_codigo and nom:
                        a, b = normalizar(nom), normalizar(por_codigo[cod]["nombre"])
                        if a != b and SequenceMatcher(None, a, b).ratio() < 0.9 and sorted(a.split()) != sorted(b.split()):
                            h.append(Hallazgo("aviso", "nombre_requisito",
                                              f"{f.codigo} cita {cod} como '{nom}'; en su tabla se llama "
                                              f"'{por_codigo[cod]['nombre']}'"))

        # (b) Malla por semestres (página 1)
        ms = res.malla_sugerida
        suma_semestres = sum(ms["creditos_semestre"].values())
        for c in ms["casillas"]:
            if c["clase"] == "asignatura":
                r = por_base.get(c["codigo"])
                if r and int(r["creditos"]) != c["creditos"]:
                    h.append(Hallazgo("aviso", "creditos_pagina_1",
                                      f"{c['codigo']}: {c['creditos']} créditos en la página 1, "
                                      f"{r['creditos']} en su agrupación"))
            elif c["clase"] == "desconocida":
                h.append(Hallazgo("aviso", "pagina_1", f"casilla sin clasificar en semestre {c['semestre']}"))
        for s in sorted({c["semestre"] for c in ms["casillas"]}):
            suma = sum(c["creditos"] for c in ms["casillas"] if c["semestre"] == s)
            if suma != ms["creditos_semestre"].get(s):
                h.append(Hallazgo("aviso", "pagina_1",
                                  f"semestre {s}: las casillas suman {suma}, el encabezado dice "
                                  f"{ms['creditos_semestre'].get(s)}"))
        obligatorias = {codigo_base(r["codigo"]) for r in filas if r["obligatoria"] == "si"}
        en_malla = set(ms["codigos"])
        for c in sorted(obligatorias - en_malla):
            h.append(Hallazgo("aviso", "pagina_1", f"la obligatoria {c} no aparece en la malla por semestres"))
        for c in sorted(en_malla - set(por_base)):
            h.append(Hallazgo("aviso", "pagina_1", f"el código {c} de la página 1 no está en ninguna agrupación"))

        # (c) Coherencia entre prerrequisitos y malla sugerida: un prerrequisito no
        #     puede estar ubicado en el mismo semestre o en uno posterior.
        sem = {r["codigo"]: int(r["semestre_sugerido"]) for r in filas if r["semestre_sugerido"] != ""}
        for r in filas:
            for p in [x for x in r["prerrequisitos"].split(";") if x]:
                if r["codigo"] in sem and p in sem and sem[p] >= sem[r["codigo"]]:
                    h.append(Hallazgo("aviso", "orden_malla_sugerida",
                                      f"{r['codigo']} ({r['nombre']}) exige {p} ({por_codigo[p]['nombre']}), "
                                      f"pero la página 1 ubica la primera en el semestre {sem[r['codigo']]} "
                                      f"y la segunda en el {sem[p]}; una de las dos fuentes está mal"))

        libre = sum(c["creditos"] for c in ms["casillas"] if c["clase"] == "libre_eleccion")
        opt_cb = sum(c["creditos"] for c in ms["casillas"] if c["clase"] == "optativa_ciencias_basicas")
        opt_ta = sum(c["creditos"] for c in ms["casillas"] if c["clase"] == "optativa_tecnologias")
        resumen = {"suma_encabezados_semestre": suma_semestres, "libre_eleccion_pagina_1": libre,
                   "optativas_ciencias_basicas_pagina_1": opt_cb, "optativas_tecnologias_pagina_1": opt_ta}
        if suma_semestres != creditos_totales:
            h.append(Hallazgo("aviso", "pagina_1",
                              f"los encabezados de semestre suman {suma_semestres}; el plan tiene "
                              f"{creditos_totales} créditos"))
        for ag in res.agrupaciones:
            if ag.slug == "ciencias_basicas" and ag.optativos != opt_cb:
                h.append(Hallazgo("aviso", "pagina_1",
                                  f"la página 1 ubica {opt_cb} créditos de optativas de ciencias básicas; "
                                  f"la agrupación exige {ag.optativos}"))
            if "tecnologias" in ag.slug and ag.optativos != opt_ta:
                h.append(Hallazgo("aviso", "pagina_1",
                                  f"la página 1 ubica {opt_ta} créditos de optativas de tecnologías; "
                                  f"la agrupación exige {ag.optativos}"))
        return h, resumen

    # ---- orquestación --------------------------------------------------------------
    def aplicar_correcciones(self, filas: list[dict]) -> list[Hallazgo]:
        """Aplica `correcciones.yaml`: cambios verificados a mano sobre lo que dice el PDF.

        El extractor se mantiene fiel al documento; si una fila está mal en la
        fuente y se confirma el valor correcto (p. ej. en el SIA), la corrección
        se declara aquí con su justificación, en vez de editar el CSV generado.
        """
        ruta = self.raiz / self.cfg.get("correcciones", "data/malla/correcciones.yaml")
        if not ruta.exists():
            return []
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        h: list[Hallazgo] = []
        por_codigo = {r["codigo"]: r for r in filas}
        for c in datos.get("correcciones") or []:
            faltan = {"codigo", "campo", "valor", "justificacion", "verificado_en"} - set(c)
            if faltan:
                h.append(Hallazgo("error", "correccion", f"corrección incompleta, faltan {sorted(faltan)}: {c}"))
                continue
            fila = por_codigo.get(c["codigo"])
            if fila is None or c["campo"] not in fila:
                h.append(Hallazgo("error", "correccion", f"no existe {c['codigo']}.{c['campo']}"))
                continue
            anterior = fila[c["campo"]]
            fila[c["campo"]] = c["valor"]
            h.append(Hallazgo("aviso", "correccion_aplicada",
                              f"{c['codigo']}.{c['campo']}: '{anterior}' → '{c['valor']}' "
                              f"({c['justificacion']}; verificado en {c['verificado_en']})"))
        return h

    def procesar(self, ruta_pdf: Path, procedencia: dict | None = None) -> dict:
        res = self.parsear(ruta_pdf)
        filas, h_filas = self.filas_csv(res)
        h_filas += self.aplicar_correcciones(filas)
        total = int(self.cfg["creditos_totales_plan"])
        exigidos = sum(ag.exigidos or 0 for ag in res.agrupaciones)
        libre = total - exigidos
        agrupaciones = {
            ag.slug: {"nombre": ag.nombre, "componente": ag.componente, "exigidos": ag.exigidos,
                      "obligatorios": ag.obligatorios, "optativos": ag.optativos}
            for ag in res.agrupaciones
        }
        h_contraste, resumen = self.contrastar(res, filas, total)
        if resumen["libre_eleccion_pagina_1"] != libre:
            h_contraste.append(Hallazgo("aviso", "libre_eleccion",
                                        f"total − agrupaciones = {libre}, pero la página 1 ubica "
                                        f"{resumen['libre_eleccion_pagina_1']} créditos de libre elección"))
        hallazgos = res.hallazgos + h_filas + validar_plan(filas, agrupaciones, total, libre) + h_contraste

        topes = {
            "fuente": {
                "documento": "Programa Curricular - Ingeniería de Sistemas e Informática (Agrupaciones)",
                "editor": "Vicedecanatura Académica, Facultad de Minas, Universidad Nacional de Colombia, "
                          "Sede Medellín",
                "url": (procedencia or {}).get("url", self.cfg["urls"][0]),
                "pagina_programa": self.cfg["pagina_programa"],
                "fecha_captura": (procedencia or {}).get("fecha_captura", date.today().isoformat()),
                "fecha_modificacion_pdf": res.pdf_meta["fecha_modificacion"],
                "sha256": res.pdf_meta["sha256"],
            },
            "creditos_totales_plan": total,
            "agrupaciones": agrupaciones,
            "topes_reglamento": {
                "libre_eleccion": libre,
                "fundamentacion_optativa": sum(a["optativos"] or 0 for a in agrupaciones.values()
                                               if a["componente"] == "fundamentacion"),
                "disciplinar_optativa": sum(a["optativos"] or 0 for a in agrupaciones.values()
                                            if a["componente"] == "disciplinar"),
            },
            "contraste_pagina_1": resumen,
        }
        return {"filas": filas, "topes": topes, "hallazgos": hallazgos}

    def exportar(self, salida: dict) -> dict[str, Path]:
        self.dir_salida.mkdir(parents=True, exist_ok=True)
        rutas = {"csv": self.dir_salida / "plan_sistemas.csv",
                 "topes": self.dir_salida / "topes.yaml",
                 "reporte": self.dir_salida / "reporte_extraccion.md"}
        columnas = list(salida["filas"][0].keys())
        with open(rutas["csv"], "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=columnas)
            w.writeheader()
            w.writerows(salida["filas"])
        encabezado = ("# Topes de créditos extraídos del plan de estudios publicado.\n"
                      "# Generado por src/scrapers/malla_scraper.py — no editar a mano.\n")
        rutas["topes"].write_text(encabezado + yaml.safe_dump(salida["topes"], allow_unicode=True,
                                                             sort_keys=False), encoding="utf-8")
        rutas["reporte"].write_text(_reporte(salida), encoding="utf-8")
        return rutas

    def raspar(self) -> list[dict]:
        ruta, procedencia = self.descargar()
        salida = self.procesar(ruta, procedencia)
        self.exportar(salida)
        return salida["filas"]


def _fecha_pdf(valor: str | None) -> str | None:
    m = re.match(r"D:(\d{4})(\d{2})(\d{2})", valor or "")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def _reporte(salida: dict) -> str:
    f, t, h = salida["filas"], salida["topes"], salida["hallazgos"]
    errores = [x for x in h if x.nivel == "error"]
    avisos = [x for x in h if x.nivel == "aviso"]
    lineas = [
        "# Reporte de extracción de la malla",
        "",
        f"- **Fuente:** {t['fuente']['documento']} — {t['fuente']['editor']}",
        f"- **URL:** {t['fuente']['url']}",
        f"- **Página del programa:** {t['fuente']['pagina_programa']}",
        f"- **Fecha de captura:** {t['fuente']['fecha_captura']} · "
        f"**PDF modificado:** {t['fuente']['fecha_modificacion_pdf']}",
        f"- **SHA-256 del PDF:** `{t['fuente']['sha256']}`",
        "",
        "## Resumen",
        "",
        f"- Asignaturas extraídas: {len(f)} "
        f"({sum(1 for r in f if r['obligatoria'] == 'si')} obligatorias, "
        f"{sum(1 for r in f if r['obligatoria'] == 'no')} optativas)",
        f"- Errores: {len(errores)} · Avisos: {len(avisos)}",
        "",
        "| Agrupación | Componente | Exigidos | Obligatorios | Optativos |",
        "|---|---|---|---|---|",
    ]
    for slug_, a in t["agrupaciones"].items():
        lineas.append(f"| {a['nombre']} | {a['componente']} | {a['exigidos']} | {a['obligatorios']} | {a['optativos']} |")
    lineas += ["", "Topes por tipología (para `config.yaml`):", ""]
    lineas += [f"- `{k}`: {v}" for k, v in t["topes_reglamento"].items()]
    lineas += ["", f"Total del plan: {t['creditos_totales_plan']} créditos.", ""]
    lineas += ["## Errores", ""] + ([f"- {x.regla}: {x.detalle}" for x in errores] or ["Ninguno."])
    lineas += ["", "## Avisos (requieren revisión humana)", ""]
    lineas += [f"- {x.regla}: {x.detalle}" for x in avisos] or ["Ninguno."]
    return "\n".join(lineas) + "\n"


def cargar_config(ruta: Path) -> dict:
    if ruta.exists():
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        cfg = dict(datos.get("malla", {}))
        if "scraping" in datos:
            cfg.setdefault("user_agent", datos["scraping"].get("user_agent", USER_AGENT))
            cfg.setdefault("pausa_segundos", datos["scraping"].get("pausa_segundos", 2.0))
        return cfg
    return {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Extrae la malla curricular del PDF oficial.")
    ap.add_argument("--pdf", type=Path, help="Procesa un PDF ya descargado en vez de descargarlo.")
    ap.add_argument("--config", type=Path, default=Path("config.yaml"))
    args = ap.parse_args(argv)

    scraper = MallaScraper(cargar_config(args.config))
    if args.pdf:
        ruta, procedencia = args.pdf, None
        sidecar = args.pdf.with_suffix(".fuente.json")
        if sidecar.exists():
            procedencia = json.loads(sidecar.read_text(encoding="utf-8"))
    else:
        usar_certificados_del_sistema()
        ruta, procedencia = scraper.descargar()
        print(f"PDF descargado de {procedencia['url']}")
    salida = scraper.procesar(ruta, procedencia)
    rutas = scraper.exportar(salida)

    errores = [x for x in salida["hallazgos"] if x.nivel == "error"]
    avisos = [x for x in salida["hallazgos"] if x.nivel == "aviso"]
    print(f"{len(salida['filas'])} asignaturas · {len(errores)} errores · {len(avisos)} avisos")
    for x in errores:
        print(f"  {x}")
    for nombre, r in rutas.items():
        print(f"{nombre}: {r}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
