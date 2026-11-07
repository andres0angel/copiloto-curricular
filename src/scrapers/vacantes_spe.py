"""Vacantes del Servicio Público de Empleo (fuente principal).

El Buscador de Empleo (buscadordeempleo.gov.co) consolida las vacantes que los
empleadores están obligados a reportar (Ley 1636 de 2013, art. 31). El portal
ofrece a cualquier usuario exportar los resultados de una búsqueda a CSV; este
raspador usa esa misma exportación oficial:

    POST /backbue/v1/vacantes/export/csv/async?page=1&BUSQUEDA=<término>  -> jobId
    GET  /backbue/v1/vacantes/export/csv/async/<jobId>/status            -> completed
    GET  /backbue/v1/vacantes/export/csv/async/<jobId>/download          -> CSV

Limitación conocida: DESCRIPCION_VACANTE llega recortada a ~1 000 caracteres.
Se marca con `texto_truncado` y se declara en el informe.
"""
from __future__ import annotations

import csv
import io
import json
import time
from datetime import date
from pathlib import Path

from src.scrapers.base import ScraperBase, crear_sesion
from src.vacantes.texto import limpiar, normalizar

URL_BASE = "https://www.buscadordeempleo.gov.co/backbue/v1"
LARGO_TRUNCADO = 990  # el portal corta en 997–998 caracteres


def parsear_csv_spe(contenido: str, termino: str, fecha_captura: str) -> list[dict]:
    """CSV exportado -> registros normalizados, una fila por código de vacante.

    El CSV repite la misma vacante una vez por prestador que la publica; se
    conserva la primera aparición de cada CODIGO_VACANTE.
    """
    lector = csv.DictReader(io.StringIO(contenido.lstrip("﻿")))
    vistos: set[str] = set()
    salida = []
    for f in lector:
        codigo = (f.get("CODIGO_VACANTE") or "").strip()
        if not codigo or codigo in vistos:
            continue
        vistos.add(codigo)
        descripcion = limpiar(f.get("DESCRIPCION_VACANTE"))
        salida.append({
            "fuente": "spe",
            "id_fuente": codigo,
            "titulo_raw": limpiar(f.get("TITULO_VACANTE")),
            "texto": descripcion,
            "texto_truncado": len(f.get("DESCRIPCION_VACANTE") or "") >= LARGO_TRUNCADO,
            "url": (f.get("URL_DETALLE_VACANTE") or "").split(",")[0].strip(),
            "fecha_publicacion": (f.get("FECHA_PUBLICACION") or "")[:10],
            "fecha_captura": fecha_captura,
            "pais": "Colombia",
            "ubicacion": limpiar(f"{f.get('MUNICIPIO', '')}, {f.get('DEPARTAMENTO', '')}").strip(", "),
            "remoto": (f.get("TELETRABAJO") or "0").strip() not in ("0", ""),
            "nivel_estudios": limpiar(f.get("NIVEL_ESTUDIOS")),
            "seniority": "",
            "meses_experiencia": (f.get("MESES_EXPERIENCIA_CARGO") or "").strip(),
            "sector": limpiar(f.get("SECTOR_ECONOMICO")),
            "prestador": limpiar(f.get("NOMBRE_PRESTADOR")),
            "etiquetas_fuente": "",
            "busqueda": termino,
        })
    return salida


class VacantesSPEScraper(ScraperBase):
    """Exporta, por término de búsqueda, las vacantes del Buscador de Empleo."""

    def __init__(self, terminos: list[str], dir_crudos: Path, user_agent: str,
                 pausa_segundos: float = 2.0, espera_max_segundos: int = 180, sesion=None) -> None:
        super().__init__(user_agent, pausa_segundos)
        self.terminos = terminos
        self.dir_crudos = Path(dir_crudos)
        self.espera_max = espera_max_segundos
        self.sesion = sesion if sesion is not None else crear_sesion(user_agent)
        # El User-Agent identifica el proyecto; Referer y Accept son los que envía el
        # propio buscador al exportar (sin ellos algunos servidores rechazan la petición).
        self.sesion.headers.update({"User-Agent": user_agent, "Accept": "application/json, text/csv, */*",
                                    "Referer": "https://www.buscadordeempleo.gov.co/"})

    def _exportar(self, termino: str) -> str:
        r = self.sesion.post(f"{URL_BASE}/vacantes/export/csv/async",
                             params={"page": 1, "BUSQUEDA": termino}, timeout=60)
        r.raise_for_status()
        job = r.json().get("jobId")
        if not job:
            raise RuntimeError(f"'{termino}': el portal no devolvió jobId ({r.text[:200]})")
        inicio = time.monotonic()
        while True:
            time.sleep(self.pausa_segundos)
            estado = self.sesion.get(f"{URL_BASE}/vacantes/export/csv/async/{job}/status", timeout=60).json()
            if estado.get("status") == "completed":
                break
            if estado.get("status") == "failed":
                raise RuntimeError(f"'{termino}': la exportación falló ({estado})")
            if time.monotonic() - inicio > self.espera_max:
                raise TimeoutError(f"'{termino}': la exportación no terminó en {self.espera_max} s")
        d = self.sesion.get(f"{URL_BASE}/vacantes/export/csv/async/{job}/download", timeout=120)
        d.raise_for_status()
        d.encoding = "utf-8"
        return d.text

    def raspar(self, solo_primero: bool = False) -> list[dict]:
        hoy = date.today().isoformat()
        destino = self.dir_crudos / hoy / "spe"
        registros: list[dict] = []
        for termino in self.terminos[:1] if solo_primero else self.terminos:
            ruta = destino / f"{normalizar(termino).replace(' ', '_').replace('.', '')}.csv"
            if ruta.exists():  # idempotente: no se vuelve a pedir lo ya capturado hoy
                contenido = ruta.read_text(encoding="utf-8")
            else:
                contenido = self._exportar(termino)
                self.guardar_crudo(contenido, ruta)
                self.guardar_crudo(json.dumps({"fuente": "spe", "termino": termino, "fecha_captura": hoy,
                                               "url": f"{URL_BASE}/vacantes/export/csv/async?BUSQUEDA={termino}"},
                                              ensure_ascii=False, indent=2), ruta.with_suffix(".fuente.json"))
                time.sleep(self.pausa_segundos)
            registros += parsear_csv_spe(contenido, termino, hoy)
        return registros


def leer_crudos_spe(dir_crudos: Path) -> list[dict]:
    """Reconstruye los registros desde los CSV guardados, sin red."""
    registros = []
    for ruta in sorted(Path(dir_crudos).glob("*/spe/*.csv")):
        meta = json.loads(ruta.with_suffix(".fuente.json").read_text(encoding="utf-8"))
        registros += parsear_csv_spe(ruta.read_text(encoding="utf-8"), meta["termino"], meta["fecha_captura"])
    return registros
