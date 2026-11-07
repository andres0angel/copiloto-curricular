"""Evidencia para construir el catálogo de competencias (ESPECIFICACION §9.8).

Mide en cuántas vacantes aparece cada competencia candidata (data/catalogo/
candidatos.yaml), en total, por rol y por fuente, y propone un borrador de
catálogo con la regla de §9.8: entra si aparece en al menos el 3 % de las
vacantes, o en al menos el 10 % de las de algún rol (para no perder
competencias específicas de un rol, como Airflow en ingeniería de datos).

La decisión final es humana: fusionar, separar, renombrar o descartar.

Uso:
    python -m src.catalogo.frecuencias            # mide y genera el borrador
    python -m src.catalogo.frecuencias --aprobar  # aplica decisiones_catalogo.yaml -> catalogo.yaml
Salidas en data/catalogo/:
    evidencia_candidatas.csv   frecuencias de cada candidata
    catalogo_borrador.yaml     propuesta para revisar
    revision_catalogo.md       guía de revisión con las decisiones pendientes
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from src.vacantes.texto import normalizar

UMBRAL_TOTAL = 0.03
UMBRAL_ROL = 0.10
MIN_VACANTES_ROL = 100


def cargar_candidatas(ruta: Path) -> dict[str, dict]:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    for slug, c in datos.items():
        c["_re"] = [re.compile(p) for p in c["patrones"]]
    return datos


def detectar(texto_norm: str, candidatas: dict[str, dict]) -> set[str]:
    return {slug for slug, c in candidatas.items() if any(r.search(texto_norm) for r in c["_re"])}


def medir(vacantes: list[dict], candidatas: dict[str, dict]) -> dict:
    roles = sorted({v["rol"] for v in vacantes if v["rol"]})
    n_rol = Counter(v["rol"] or "(sin rol)" for v in vacantes)
    n_fuente = Counter(v["fuente"] for v in vacantes)
    df = Counter()
    df_rol: dict[str, Counter] = defaultdict(Counter)
    df_fuente: dict[str, Counter] = defaultdict(Counter)
    for v in vacantes:
        encontradas = detectar(normalizar(f"{v['titulo_raw']} {v['texto']}"), candidatas)
        v["_competencias"] = encontradas
        for s in encontradas:
            df[s] += 1
            df_rol[v["rol"] or "(sin rol)"][s] += 1
            df_fuente[v["fuente"]][s] += 1
    total = len(vacantes)
    filas = []
    for slug, c in candidatas.items():
        fila = {"slug": slug, "etiqueta": c["etiqueta"], "categoria": c["categoria"],
                "n_vacantes": df[slug], "pct_total": round(df[slug] / total, 4)}
        for r in roles:
            fila[f"pct_{r}"] = round(df_rol[r][slug] / n_rol[r], 4) if n_rol[r] else 0.0
        for f in sorted(n_fuente):
            fila[f"pct_{f}"] = round(df_fuente[f][slug] / n_fuente[f], 4)
        rol_max = max(roles, key=lambda r: fila[f"pct_{r}"]) if roles else ""
        fila["rol_max"] = rol_max
        fila["pct_rol_max"] = fila.get(f"pct_{rol_max}", 0.0)
        cumple_total = fila["pct_total"] >= UMBRAL_TOTAL
        cumple_rol = any(fila[f"pct_{r}"] >= UMBRAL_ROL and n_rol[r] >= MIN_VACANTES_ROL for r in roles)
        fila["propuesta"] = "incluir" if (cumple_total or cumple_rol) else "excluir"
        if c.get("nota"):
            fila["propuesta"] = "decidir"
        fila["motivo"] = ("≥3 % del total" if cumple_total else
                          f"≥10 % en {rol_max}" if cumple_rol else "baja frecuencia")
        fila["nota"] = c.get("nota", "")
        filas.append(fila)
    filas.sort(key=lambda f: -f["n_vacantes"])
    sin_ninguna = sum(1 for v in vacantes if not v["_competencias"])
    return {"filas": filas, "roles": roles, "n_rol": n_rol, "n_fuente": n_fuente, "total": total,
            "sin_ninguna": sin_ninguna,
            "media_por_vacante": sum(len(v["_competencias"]) for v in vacantes) / total}


def etiquetas_no_cubiertas(ruta_tags: Path, vacantes: list[dict], candidatas: dict, minimo: float = 0.01) -> list[dict]:
    """Etiquetas de Get on Board frecuentes que ninguna candidata reconoce (control de completitud)."""
    if not ruta_tags.exists():
        return []
    tags = json.loads(ruta_tags.read_text(encoding="utf-8"))
    textos = [normalizar(f"{v['titulo_raw']} {v['texto']}") for v in vacantes]
    salida = []
    for tid, t in tags.items():
        nombre = normalizar(t.get("nombre") or tid)
        if len(nombre) < 3 or detectar(nombre, candidatas):
            continue
        patron = re.compile(rf"(?<![a-z0-9]){re.escape(nombre)}(?![a-z0-9])")
        n = sum(1 for x in textos if patron.search(x))
        if n / len(textos) >= minimo:
            salida.append({"etiqueta_getonbrd": t.get("nombre"), "n_vacantes": n, "pct": round(n / len(textos), 4)})
    return sorted(salida, key=lambda x: -x["n_vacantes"])


def escribir_salidas(med: dict, no_cubiertas: list[dict], candidatas: dict, dir_salida: Path, lote: str) -> dict[str, Path]:
    dir_salida.mkdir(parents=True, exist_ok=True)
    rutas = {"evidencia": dir_salida / "evidencia_candidatas.csv",
             "borrador": dir_salida / "catalogo_borrador.yaml",
             "revision": dir_salida / "revision_catalogo.md"}
    with open(rutas["evidencia"], "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(med["filas"][0].keys()))
        w.writeheader()
        w.writerows(med["filas"])

    borrador = {}
    for fila in med["filas"]:
        if fila["propuesta"] == "excluir":
            continue
        c = candidatas[fila["slug"]]
        entrada = {"etiqueta": c["etiqueta"], "categoria": c["categoria"], "patrones": c["patrones"],
                   "frecuencia": f"{fila['pct_total']:.1%} del total; {fila['pct_rol_max']:.0%} en {fila['rol_max']}"}
        if fila["propuesta"] == "decidir":
            entrada["DECIDIR"] = c["nota"]
        borrador[fila["slug"]] = entrada
    encabezado = (f"# BORRADOR del catálogo de competencias — lote {lote}.\n"
                  "# Generado por src/catalogo/frecuencias.py. NO es el catálogo final:\n"
                  "# revísalo con data/catalogo/revision_catalogo.md y guarda tu versión como\n"
                  "# data/catalogo/catalogo.yaml (sin las claves `frecuencia` ni `DECIDIR`).\n\n")
    rutas["borrador"].write_text(encabezado + yaml.safe_dump(borrador, allow_unicode=True, sort_keys=False, width=120),
                                 encoding="utf-8")
    rutas["revision"].write_text(guia_revision(med, no_cubiertas, borrador, lote), encoding="utf-8")
    return rutas


def guia_revision(med: dict, no_cubiertas: list[dict], borrador: dict, lote: str) -> str:
    filas = {f["slug"]: f for f in med["filas"]}
    incl = [s for s in borrador if filas[s]["propuesta"] == "incluir"]
    dec = [s for s in borrador if filas[s]["propuesta"] == "decidir"]
    excl = [f for f in med["filas"] if f["propuesta"] == "excluir"]
    L = [f"# Revisión del catálogo de competencias — lote {lote}", "",
         f"Base: {med['total']} vacantes ({dict(med['n_fuente'])}). Cada candidata se buscó en título y descripción.",
         f"En promedio, cada vacante menciona {med['media_por_vacante']:.1f} candidatas; "
         f"{med['sin_ninguna']} vacantes ({med['sin_ninguna'] / med['total']:.0%}) no mencionan ninguna.", "",
         f"**Propuesta:** {len(incl)} competencias que pasan el umbral + {len(dec)} por decidir = "
         f"{len(incl) + len(dec)} (la especificación pide 40–80).", "",
         "## Qué tienes que hacer", "",
         "1. **Decidir** cada candidata marcada `DECIDIR` (abajo).",
         "2. **Revisar las fusiones** de la tabla: cada fila agrupa términos que el borrador trata como una sola "
         "competencia (p. ej. \"Big data\" junta Spark, Hadoop y Databricks). Si una agrupación no te convence, sepárala.",
         "3. **Mirar las excluidas**: si alguna te parece importante para tu rol objetivo, súbela.",
         "4. **Revisar las etiquetas de Get on Board no cubiertas**: si alguna es una competencia que falta, agrégala.",
         "5. Guardar tu versión como `data/catalogo/catalogo.yaml`. Desde ahí la toma el resto del sistema.", "",
         "## Decisiones pendientes", ""]
    for s in dec:
        f = filas[s]
        L.append(f"- **{f['etiqueta']}** (`{s}`, {f['pct_total']:.0%} de las vacantes): {f['nota']}")
    L += ["", "## Propuestas para incluir", "",
          "| Competencia | Categoría | % total | Rol donde más aparece | Motivo |", "|---|---|---|---|---|"]
    for s in incl:
        f = filas[s]
        L.append(f"| {f['etiqueta']} | {f['categoria']} | {f['pct_total']:.1%} | "
                 f"{f['rol_max']} ({f['pct_rol_max']:.0%}) | {f['motivo']} |")
    L += ["", "## Excluidas por baja frecuencia", "",
          "| Competencia | % total | Rol donde más aparece |", "|---|---|---|"]
    for f in excl:
        L.append(f"| {f['etiqueta']} | {f['pct_total']:.1%} | {f['rol_max']} ({f['pct_rol_max']:.0%}) |")
    L += ["", "## Revisión de sensatez: las 10 más frecuentes por rol", ""]
    for r in med["roles"]:
        top = sorted(med["filas"], key=lambda f: -f[f"pct_{r}"])[:10]
        L.append(f"- **{r}** ({med['n_rol'][r]} vacantes): " + ", ".join(f"{f['etiqueta']} {f[f'pct_{r}']:.0%}" for f in top))
    L += ["", "## Etiquetas de Get on Board frecuentes que el borrador no cubre", "",
          "Aparecen en al menos el 1 % de las vacantes y ninguna candidata las reconoce. "
          "Si alguna es una competencia real, hay que agregarla.", ""]
    L += [f"- {t['etiqueta_getonbrd']} ({t['n_vacantes']}, {t['pct']:.1%})" for t in no_cubiertas] or ["Ninguna."]
    return "\n".join(L) + "\n"


def aprobar(raiz: Path = Path(".")) -> Path:
    """Genera data/catalogo/catalogo.yaml a partir de la evidencia y las decisiones humanas.

    Entra toda candidata con propuesta "incluir", más las que la revisión decide
    incluir o rescatar; salen las que decide excluir. Ninguna decisión puede
    referirse a una candidata inexistente.
    """
    d = raiz / "data/catalogo"
    candidatas = yaml.safe_load((d / "candidatos.yaml").read_text(encoding="utf-8"))
    dec = yaml.safe_load((d / "decisiones_catalogo.yaml").read_text(encoding="utf-8"))
    with open(d / "evidencia_candidatas.csv", encoding="utf-8") as f:
        evidencia = {r["slug"]: r for r in csv.DictReader(f)}

    rescatar = dec.get("rescatar") or {}
    citadas = set(dec.get("incluir") or []) | set(dec.get("excluir") or []) | set(rescatar) | set(dec.get("no_curricular") or [])
    desconocidas = citadas - set(candidatas)
    if desconocidas:
        raise ValueError(f"decisiones_catalogo.yaml cita candidatas inexistentes: {sorted(desconocidas)}")
    pendientes = {s for s, r in evidencia.items() if r["propuesta"] == "decidir"} - set(dec.get("incluir") or []) - set(dec.get("excluir") or [])
    if pendientes:
        raise ValueError(f"Faltan decisiones sobre: {sorted(pendientes)}")

    seleccion = ({s for s, r in evidencia.items() if r["propuesta"] == "incluir"}
                 | set(dec.get("incluir") or []) | set(rescatar)) - set(dec.get("excluir") or [])
    catalogo = {}
    for slug in sorted(seleccion, key=lambda s: (candidatas[s]["categoria"], s)):
        c, r = candidatas[slug], evidencia[slug]
        catalogo[slug] = {
            "etiqueta": c["etiqueta"],
            "categoria": c["categoria"],
            "curricular": slug not in (dec.get("no_curricular") or []),
            "origen": ("rescatada: " + rescatar[slug]) if slug in rescatar else
                      ("decision humana" if slug in (dec.get("incluir") or []) else "umbral de frecuencia"),
            "frecuencia_lote": float(r["pct_total"]),
            "patrones": c["patrones"],
        }
    contenido = yaml.safe_dump(catalogo, allow_unicode=True, sort_keys=False, width=120)
    version = hashlib.sha256(contenido.encode()).hexdigest()[:12]
    encabezado = (f"# Catálogo de competencias — versión {version}\n"
                  f"# {len(catalogo)} competencias. Generado por src/catalogo/frecuencias.py --aprobar a partir de\n"
                  f"# evidencia_candidatas.csv (lote {dec.get('lote_evidencia')}) y decisiones_catalogo.yaml\n"
                  f"# (revisado por {dec.get('revisado_por')}, {dec.get('fecha')}). No editar a mano.\n\n")
    ruta = d / "catalogo.yaml"
    ruta.write_text(encabezado + contenido, encoding="utf-8")
    return ruta


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    raiz = Path(".")
    if "--aprobar" in args:
        ruta = aprobar(raiz)
        print(f"catalogo: {ruta}")
        return 0
    lote = (args or ["2026-2"])[0]
    candidatas = cargar_candidatas(raiz / "data/catalogo/candidatos.yaml")
    with open(raiz / f"data/vacantes/vacantes_{lote}.csv", encoding="utf-8") as f:
        vacantes = list(csv.DictReader(f))
    med = medir(vacantes, candidatas)
    no_cubiertas = etiquetas_no_cubiertas(raiz / "data/catalogo/etiquetas_getonbrd.json", vacantes, candidatas)
    rutas = escribir_salidas(med, no_cubiertas, candidatas, raiz / "data/catalogo", lote)
    for k, r in rutas.items():
        print(f"{k}: {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
