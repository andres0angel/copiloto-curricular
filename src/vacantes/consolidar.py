"""Consolida las vacantes crudas de todas las fuentes en un conjunto único por lote.

Reglas:
  - Identificador estable `vid` = sha256("fuente:id_fuente")[:16]. Las etiquetas
    manuales y la partición train/test se guardan contra `vid`, nunca contra un
    autoincremental de la base, para que reprocesar no las desordene.
  - Primero se deduplica por (fuente, id). Después, por huella del texto: el
    mismo aviso republicado con otro código o presente en ambas fuentes se
    cuenta una vez (se conserva la versión no recortada).
  - Se descartan textos de menos de 200 caracteres (ESPEC. §9.6) y vacantes
    del Servicio Público de Empleo cuyo título no es de TI.
"""
from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path

from src.vacantes.roles import detectar_rol, es_fullstack, es_ti
from src.vacantes.texto import hash_texto, ocultar_contactos

LARGO_MINIMO = 200
COLUMNAS = ["vid", "lote", "fuente", "id_fuente", "titulo_raw", "rol", "fullstack", "texto",
            "texto_truncado", "url", "fecha_publicacion", "fecha_captura", "pais", "ubicacion",
            "remoto", "nivel_estudios", "seniority", "meses_experiencia", "sector", "prestador",
            "etiquetas_fuente", "busquedas", "hash_texto"]


def vid(fuente: str, id_fuente: str) -> str:
    return hashlib.sha256(f"{fuente}:{id_fuente}".encode()).hexdigest()[:16]


def consolidar(registros: list[dict], lote: str) -> tuple[list[dict], dict]:
    stats: dict = {"bruto": Counter(), "unicos": Counter(), "no_ti": Counter(), "cortas": Counter(),
                   "duplicado_entre_fuentes": 0, "titulos_no_ti": Counter()}

    # 1. Únicos por fuente e id; se acumulan los términos que encontraron cada vacante
    por_id: dict[tuple, dict] = {}
    for r in registros:
        stats["bruto"][r["fuente"]] += 1
        clave = (r["fuente"], r["id_fuente"])
        if clave in por_id:
            previo = por_id[clave]
            if r["busqueda"] not in previo["_busquedas"]:
                previo["_busquedas"].append(r["busqueda"])
            previo["fecha_captura"] = min(previo["fecha_captura"], r["fecha_captura"])
            continue
        por_id[clave] = {**r, "_busquedas": [r["busqueda"]]}
    for (fuente, _), r in por_id.items():
        stats["unicos"][fuente] += 1

    # 2. Relevancia y largo
    candidatas = []
    for r in por_id.values():
        if r["fuente"] == "spe" and not es_ti(r["titulo_raw"]):
            stats["no_ti"][r["fuente"]] += 1
            stats["titulos_no_ti"][r["titulo_raw"].lower()] += 1
            continue
        if len(r["texto"]) < LARGO_MINIMO:
            stats["cortas"][r["fuente"]] += 1
            continue
        candidatas.append(r)

    # 3. Duplicados entre fuentes por huella del texto (se prefiere el no recortado)
    por_huella: dict[str, dict] = {}
    for r in sorted(candidatas, key=lambda r: (r["texto_truncado"], r["fuente"], r["id_fuente"])):
        h = hash_texto(r["texto"])
        if h in por_huella:
            stats["duplicado_entre_fuentes"] += 1
            continue
        por_huella[h] = {**r, "hash_texto": h}

    salida = []
    for h, r in por_huella.items():
        salida.append({
            "vid": vid(r["fuente"], r["id_fuente"]), "lote": lote,
            **{k: r[k] for k in COLUMNAS if k in r and k not in ("vid", "lote")},
            "texto": ocultar_contactos(r["texto"]),   # sin correos ni teléfonos de quien recluta
            "rol": detectar_rol(r["titulo_raw"]) or "",
            "fullstack": es_fullstack(r["titulo_raw"]),
            "busquedas": ";".join(r["_busquedas"]),
            "hash_texto": h,
        })
    salida.sort(key=lambda r: (r["fuente"], r["id_fuente"]))
    stats["final"] = Counter(r["fuente"] for r in salida)
    stats["roles"] = Counter(r["rol"] or "(sin rol)" for r in salida)
    stats["truncadas"] = sum(1 for r in salida if r["texto_truncado"])
    stats["pais"] = Counter("Colombia" if "Colombia" in r["pais"] else ("Remoto" if r["pais"] == "Remote" else "Otro")
                            for r in salida)
    return salida, stats


def exportar(vacantes: list[dict], stats: dict, lote: str, dir_salida: Path, meta_roles: dict) -> dict:
    dir_salida = Path(dir_salida)
    dir_salida.mkdir(parents=True, exist_ok=True)
    ruta_csv = dir_salida / f"vacantes_{lote}.csv"
    try:
        with open(ruta_csv, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS)
            w.writeheader()
            w.writerows(vacantes)
    except PermissionError as exc:  # en Windows, Excel bloquea el archivo mientras está abierto
        raise PermissionError(f"No se pudo escribir {ruta_csv}: ciérralo en Excel u otro programa "
                              "y vuelve a correr con --solo-consolidar.") from exc
    ruta_rep = dir_salida / f"reporte_{lote}.md"
    ruta_rep.write_text(reporte(stats, lote, meta_roles), encoding="utf-8")
    return {"csv": ruta_csv, "reporte": ruta_rep}


def reporte(s: dict, lote: str, meta_roles: dict) -> str:
    fuentes = sorted(set(s["bruto"]))
    total = sum(s["final"].values())
    L = [f"# Vacantes — lote {lote}", "",
         "| Fuente | Filas crudas | Únicas | No TI | Texto < 200 | En el conjunto |",
         "|---|---|---|---|---|---|"]
    for f in fuentes:
        L.append(f"| {f} | {s['bruto'][f]} | {s['unicos'][f]} | {s['no_ti'][f]} | {s['cortas'][f]} | {s['final'][f]} |")
    L += ["", f"Duplicados por texto descartados (el mismo aviso con otro código o en la otra fuente): "
              f"{s['duplicado_entre_fuentes']}",
          f"**Total en el conjunto: {total}** · descripciones recortadas por la fuente: {s['truncadas']}"
          f" ({(s['truncadas'] / total if total else 0):.0%})",
          f"Origen: {dict(s['pais'])}", "", "## Vacantes por rol", "",
          "| Rol | Vacantes | Estado |", "|---|---|---|"]
    for rol in meta_roles["roles"]:
        n = s["roles"].get(rol, 0)
        estado = ("suficiente" if n >= meta_roles["meta_por_rol"] else
                  "muestra insuficiente" if n < meta_roles["minimo_por_rol"] else "por debajo de la meta")
        L.append(f"| {rol} | {n} | {estado} |")
    L.append(f"| (sin rol) | {s['roles'].get('(sin rol)', 0)} | entrenan el clasificador, no entran al mapa |")
    L += ["", f"Meta: ≥ {meta_roles['meta_por_rol']} por rol y ≥ {meta_roles['meta_total']} en total; "
              f"por debajo de {meta_roles['minimo_por_rol']} el rol se marca como muestra insuficiente.", "",
          "## Títulos excluidos como no TI más frecuentes", "",
          "Revisar: si aparece un título de TI aquí, ampliar `PATRONES_TI` en `src/vacantes/roles.py`.", ""]
    L += [f"- {t} ({n})" for t, n in s["titulos_no_ti"].most_common(25)]
    return "\n".join(L) + "\n"
