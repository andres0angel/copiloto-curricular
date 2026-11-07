"""Limpieza y normalización del texto de las vacantes."""
from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from html.parser import HTMLParser

import ftfy

# Bloques HTML que equivalen a un salto de línea en el texto plano
_BLOQUES = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr"}


class _ExtractorTexto(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.partes.append("\n- ")
        elif tag in _BLOQUES:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in _BLOQUES:
            self.partes.append("\n")

    def handle_data(self, data):
        self.partes.append(data)


def html_a_texto(fragmento: str | None) -> str:
    """Convierte HTML en texto plano conservando listas y párrafos."""
    if not fragmento:
        return ""
    p = _ExtractorTexto()
    p.feed(fragmento)
    return "".join(p.partes)


def limpiar(texto: str | None) -> str:
    """Repara la codificación, quita entidades y colapsa espacios.

    El Servicio Público de Empleo entrega parte de las descripciones con UTF-8
    decodificado como Latin-1 ("tecnologÃ­a", "â€“"); ftfy lo revierte.
    """
    if not texto:
        return ""
    t = ftfy.fix_text(html.unescape(texto))
    t = t.replace(" ", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t)
    return t.strip()


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos: para comparar y para patrones."""
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9+#./ ]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Celulares (3xx xxx xxxx) y fijos (60x xxx xxxx) de Colombia, con o sin +57 y separadores.
_TELEFONO = re.compile(r"(?<!\d)(?:\+?57[\s.-]?)?(?:3\d{2}[\s.-]?\d{3}[\s.-]?\d{4}|\(?60\d\)?[\s.-]?\d{3}[\s.-]?\d{4})(?!\d)")


def ocultar_contactos(texto: str) -> str:
    """Reemplaza correos y teléfonos por marcadores ("[correo]", "[teléfono]").

    Algunos avisos traen el contacto de quien recluta. No aporta nada al modelo y no debe quedar en un
    repositorio público. Se aplica al consolidar, después de deduplicar (la huella usa el texto original).
    """
    return _TELEFONO.sub("[teléfono]", _CORREO.sub("[correo]", texto or ""))


def hash_texto(texto: str) -> str:
    """Huella para deduplicar: el mismo aviso publicado por varios prestadores."""
    return hashlib.sha256(normalizar(texto).encode()).hexdigest()
