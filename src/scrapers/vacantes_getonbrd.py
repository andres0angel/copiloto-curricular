"""Vacantes de Get on Board (fuente complementaria).

Get on Board publica una API pública y sin autenticación ("Open to anyone",
https://www.getonbrd.com/api-doc.html). Complementa al Servicio Público de
Empleo en tres frentes: descripciones completas, foco en tecnología y más
volumen en datos y aprendizaje automático. Su cobertura es latinoamericana
(sobre todo Chile y remoto), no solo colombiana; se registra el país.

    GET /api/v0/categories/<categoria>/jobs?per_page=120&page=N&expand[]=tags&expand[]=seniority
"""
from __future__ import annotations

import json
import time
from datetime import date, datetime, timezone
from pathlib import Path

from src.scrapers.base import ScraperBase, crear_sesion
from src.vacantes.texto import html_a_texto, limpiar

URL_BASE = "https://www.getonbrd.com/api/v0"


def parsear_pagina_getonbrd(datos: dict, categoria: str, fecha_captura: str) -> list[dict]:
    salida = []
    for job in datos.get("data", []):
        a = job.get("attributes", {})
        # Solo requisitos, funciones y deseables: "projects" describe a la empresa
        # y "benefits" las condiciones; incluirlos agregaría competencias falsas.
        partes = [html_a_texto(a.get(c)) for c in ("description", "functions", "desirable")]
        texto = limpiar("\n".join(p for p in partes if p))
        tags = [t.get("attributes", {}).get("name") or t.get("id")
                for t in (a.get("tags") or {}).get("data", [])]
        sen = ((a.get("seniority") or {}).get("data") or {}).get("attributes", {}).get("name", "")
        publicado = a.get("published_at")
        salida.append({
            "fuente": "getonbrd",
            "id_fuente": job.get("id"),
            "titulo_raw": limpiar(a.get("title")),
            "texto": texto,
            "texto_truncado": False,
            "url": (job.get("links") or {}).get("public_url", ""),
            "fecha_publicacion": (datetime.fromtimestamp(publicado, tz=timezone.utc).date().isoformat()
                                  if isinstance(publicado, (int, float)) else ""),
            "fecha_captura": fecha_captura,
            "pais": "|".join(a.get("countries") or []),
            "ubicacion": "",
            "remoto": bool(a.get("remote")),
            "nivel_estudios": "",
            "seniority": sen,
            "meses_experiencia": "",
            "sector": a.get("category_name", ""),
            "prestador": "Get on Board",
            "etiquetas_fuente": ";".join(t for t in tags if t),
            "busqueda": categoria,
        })
    return salida


class VacantesGetOnBoardScraper(ScraperBase):
    def __init__(self, categorias: list[str], dir_crudos: Path, user_agent: str,
                 pausa_segundos: float = 2.0, max_paginas: int = 20, sesion=None) -> None:
        super().__init__(user_agent, pausa_segundos)
        self.categorias = categorias
        self.dir_crudos = Path(dir_crudos)
        self.max_paginas = max_paginas
        self.sesion = sesion if sesion is not None else crear_sesion(user_agent)
        self.sesion.headers.update({"User-Agent": user_agent})

    def raspar(self, solo_primero: bool = False) -> list[dict]:
        hoy = date.today().isoformat()
        destino = self.dir_crudos / hoy / "getonbrd"
        registros: list[dict] = []
        for categoria in self.categorias[:1] if solo_primero else self.categorias:
            pagina, total = 1, 1
            while pagina <= min(total, self.max_paginas):
                ruta = destino / f"{categoria}_p{pagina:02d}.json"
                if ruta.exists():
                    datos = json.loads(ruta.read_text(encoding="utf-8"))
                else:
                    r = self.sesion.get(f"{URL_BASE}/categories/{categoria}/jobs",
                                        params={"per_page": 120, "page": pagina,
                                                "expand[]": ["tags", "seniority"]}, timeout=60)
                    r.raise_for_status()
                    datos = r.json()
                    self.guardar_crudo(json.dumps(datos, ensure_ascii=False), ruta)
                    time.sleep(self.pausa_segundos)
                total = (datos.get("meta") or {}).get("total_pages", 1)
                registros += parsear_pagina_getonbrd(datos, categoria, hoy)
                pagina += 1
                if solo_primero:
                    break
        return registros


def leer_crudos_getonbrd(dir_crudos: Path) -> list[dict]:
    registros = []
    for ruta in sorted(Path(dir_crudos).glob("*/getonbrd/*_p*.json")):
        categoria = ruta.stem.rsplit("_p", 1)[0]
        fecha = ruta.parent.parent.name
        registros += parsear_pagina_getonbrd(json.loads(ruta.read_text(encoding="utf-8")), categoria, fecha)
    return registros
