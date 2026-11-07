"""Parser de horarios del SIA (§9.4 de la especificación).

El buscador de cursos publica cada franja en una línea como
    "MARTES de 12:00 a 14:00."
y la convierte aquí en un bloque (día 1–7, inicio y fin en minutos desde las 00:00).
Las líneas que no tienen esa forma devuelven None: quien llama decide si las
registra en el log de formatos no reconocidos; nunca se aborta.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

DIAS = {"LUNES": 1, "MARTES": 2, "MIERCOLES": 3, "JUEVES": 4, "VIERNES": 5, "SABADO": 6, "DOMINGO": 7}
NOMBRE_DIA = {v: k.capitalize() for k, v in DIAS.items()} | {3: "Miércoles", 6: "Sábado"}
_LINEA = re.compile(r"^\s*([A-ZÁÉÍÓÚÑa-záéíóúñ]+)\s+de\s+(\d{1,2}):(\d{2})\s+a\s+(\d{1,2}):(\d{2})\.?\s*$")


@dataclass(frozen=True)
class Bloque:
    dia: int
    inicio: int
    fin: int

    def texto(self) -> str:
        return f"{NOMBRE_DIA[self.dia]} {self.inicio // 60:02d}:{self.inicio % 60:02d}–{self.fin // 60:02d}:{self.fin % 60:02d}"


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").upper()


def a_minutos(hh: str | int, mm: str | int) -> int:
    return int(hh) * 60 + int(mm)


def parsear_linea(linea: str) -> Bloque | None:
    m = _LINEA.match(linea)
    if not m:
        return None
    dia = DIAS.get(_sin_tildes(m.group(1)))
    if dia is None:
        return None
    ini, fin = a_minutos(m.group(2), m.group(3)), a_minutos(m.group(4), m.group(5))
    if fin <= ini:
        return None
    return Bloque(dia, ini, fin)


def se_cruzan(a: Bloque, b: Bloque) -> bool:
    """Dos bloques se cruzan si comparten día y se solapan. 10:00–12:00 y 12:00–14:00 NO se cruzan."""
    return a.dia == b.dia and a.inicio < b.fin and b.inicio < a.fin


def grupos_se_cruzan(bloques_a: list[Bloque], bloques_b: list[Bloque]) -> bool:
    return any(se_cruzan(x, y) for x in bloques_a for y in bloques_b)
