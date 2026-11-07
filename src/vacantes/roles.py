"""Relevancia (¿es una vacante de TI?) y normalización título → rol (ESPEC. §9.7).

Las reglas trabajan sobre el título normalizado (sin tildes, en minúsculas) y
con las marcas de género y plural unificadas: "Desarrollador/a", "Desarrollador(a)",
"Desarrolladora" y "Desarrolladores" quedan como "desarrollador".

El rol se asigna solo por el título, nunca por la descripción: el mapa de
mercado mide qué competencias pide cada rol a partir de la descripción, y
asignar el rol con esas mismas palabras haría circular la medición. Una
vacante sin rol (p. ej. el título genérico "Desarrollador") sigue sirviendo
para entrenar el clasificador, pero no entra al mapa de mercado.
"""
from __future__ import annotations

import re

from src.vacantes.texto import normalizar

# Orden importa: se asigna el primer rol cuyo patrón coincide. Full stack va
# primero ("Desarrollador Java Full Stack" es full stack, no backend); luego los
# roles más específicos (ML, ingeniería de datos) antes que los generales.
#
# Full stack es rol propio desde el 2026-10-17 (decisión registrada en
# docs/decisiones.md): contarlo a la vez en backend y frontend mezclaría los
# perfiles en el mapa de mercado de ambos.
PATRONES_ROL: dict[str, list[str]] = {
    "desarrollador_full_stack": [r"full ?-?stack"],
    "ingeniero_de_machine_learning": [
        r"machine learning", r"\bml\b", r"\bmlops\b", r"cientific[oa] de datos", r"data scien",
        r"inteligencia artificial", r"ingenier[oa] (de )?ia\b", r"\bai engineer", r"\bnlp\b", r"deep learning",
        r"vision (por|artificial)", r"computer vision", r"desarrollador (de )?(ia|inteligencia artificial)\b",
    ],
    "ingeniero_de_datos": [
        r"ingenier[oa] de datos", r"data engineer", r"\betl\b", r"big data", r"arquitect[oa] de datos",
        r"desarrollador(a)? etl", r"data architect", r"ingenier[oa] de big data",
    ],
    "analista_de_datos": [
        r"analista (de )?(datos|informacion|bi\b|business intelligence|inteligencia de negocios)",
        r"data analyst", r"\bbi\b analyst", r"analista bi\b", r"power bi", r"business intelligence",
        r"inteligencia de negocios", r"analytics", r"analitica de datos",
        r"desarrollador (de )?(bi|power bi|business intelligence|inteligencia de negocios)\b",
    ],
    "desarrollador_frontend": [
        r"front ?-?end", r"desarrollador(a)? (web )?(react|angular|vue|javascript|typescript)\b", r"\breact\b", r"\bangular\b",
        r"\bvue\b", r"ui developer", r"maquetador",
    ],
    "desarrollador_backend": [
        r"back ?-?end", r"desarrollador(a)? (java|python|\.net|net|node|php|golang|go|c#|ruby)\b",
        r"\b(java|python|\.net|node(\.?js)?|php|golang|c#) (developer|desarrollador)",
        r"ingenier[oa] backend", r"api developer", r"desarrollador(a)? de (apis|servicios)",
    ],
}

PATRON_FULLSTACK = r"full ?-?stack"

# ¿Es una vacante de TI? Título con vocabulario del área...
PATRONES_TI = [
    r"desarrollador", r"developer", r"programador", r"\bdev\b", r"software", r"ingenier[oa] de (sistemas|software|desarrollo|datos|computacion|telematica|ti\b|cloud|devops|qa|pruebas|redes|seguridad|soporte|infraestructura)",
    r"\bingeniero (devops|qa|cloud|sre)\b", r"\bengineer\b", r"devops", r"\bsre\b", r"\bqa\b", r"tester", r"automatizador de pruebas",
    r"analista (de )?(datos|sistemas|desarrollo|pruebas|qa|bi\b|business intelligence|inteligencia de negocios|software|ti\b|informacion|soporte)",
    r"data (analyst|engineer|scientist)", r"cientific[oa] de datos", r"arquitect[oa] (de )?(software|soluciones|datos|cloud|ti\b|empresarial)",
    r"full ?-?stack", r"front ?-?end", r"back ?-?end", r"tech lead", r"lider tecnico", r"\bdba\b", r"administrador de bases? de datos",
    r"ciberseguridad", r"seguridad (informatica|de la informacion)", r"machine learning", r"inteligencia artificial", r"\betl\b",
    r"power bi", r"business intelligence", r"scrum master", r"product owner", r"mobile", r"android", r"\bios\b",
    r"\b(de|en) ti\b", r"\btic\b", r"soporte tecnico", r"infraestructura (ti|tecnologica)",
    r"(auxiliar|tecnico|tecnologo) (de |en )?(sistemas|soporte)\b",
]

# ...salvo usos de "desarrollador" que no son de software. En el Servicio Público
# de Empleo son frecuentes: desarrollador de marca, de zona, de cuenta, de negocios
# (ventas) y desarrollador de producto (textil, alimentos, industria).
EXCLUSIONES = [
    r"desarrollador (de )?(comercial|comerciales|negocios?|nuevos negocios|mercados?|marcas?|zona|cuentas?"
    r"|ventas|talento|proveedores|clientes|canal|materias|materiales|diseno|premium|tat)\b",
    r"desarrollador (de )?productos?\b(?! (de )?(software|digital(es)?|tecnologicos?))",
    r"desarrollo (comercial|de negocios|humano|organizacional)", r"ejecutivo comercial", r"asesor comercial",
    r"\bvendedor", r"\bpreventista", r"\bmercaderista", r"\bmercaimpulsador", r"\bformulador",
    r"representante de ventas", r"diseno (industrial|de modas|textil)",
    # "Programador" de máquinas o de agenda, no de software
    r"programador (de )?(cnc|torno|mantenimiento|produccion|citas|rutas|turnos|agenda|eventos|obra)\b", r"\bcnc\b",
]

_PALABRAS_CON_GENERO = {
    r"\bdesarrollador(?:a|es|as)?\b": "desarrollador", r"\bprogramador(?:a|es|as)?\b": "programador",
    r"\bvendedor(?:a|es|as)?\b": "vendedor", r"\basesor(?:a|es|as)?\b": "asesor",
    r"\bingenier[oa]s?\b": "ingeniero", r"\bcientific[oa]s?\b": "cientifico",
    r"\barquitect[oa]s?\b": "arquitecto", r"\bejecutiv[oa]s?\b": "ejecutivo", r"\banalistas\b": "analista",
}
_MARCA_GENERO = re.compile(r"\b(desarrollador|programador|vendedor|asesor|ingeniero|cientifico|arquitecto|ejecutivo|analista)"
                           r"(?:/| )(?:a|as|o|os|ra|ras)\b")


def _preparar(titulo: str) -> str:
    """Normaliza y unifica género y plural: "Desarrollador(a)" -> "desarrollador"."""
    t = normalizar(titulo)
    # El SPE pega códigos de referencia al título ("1626514275-9VENDEDOR", "TOCANCIPÁ1626325924")
    t = re.sub(r"(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)", " ", t)
    for patron, base in _PALABRAS_CON_GENERO.items():
        t = re.sub(patron, base, t)
    return _MARCA_GENERO.sub(r"\1", t)


def _coincide(titulo_norm: str, patrones: list[str]) -> bool:
    return any(re.search(p, titulo_norm) for p in patrones)


def es_ti(titulo: str) -> bool:
    """TI si el título tiene vocabulario del área o corresponde a un rol objetivo."""
    t = _preparar(titulo)
    if _coincide(t, EXCLUSIONES):
        return False
    return _coincide(t, PATRONES_TI) or any(_coincide(t, p) for p in PATRONES_ROL.values())


def es_fullstack(titulo: str) -> bool:
    return bool(re.search(PATRON_FULLSTACK, _preparar(titulo)))


def detectar_rol(titulo: str) -> str | None:
    """Primer rol cuyo patrón coincide con el título; None si ninguno coincide."""
    t = _preparar(titulo)
    if _coincide(t, EXCLUSIONES):
        return None
    for rol, patrones in PATRONES_ROL.items():
        if _coincide(t, patrones):
            return rol
    return None
