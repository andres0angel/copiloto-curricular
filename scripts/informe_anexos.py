"""Genera los anexos del informe (docs/informe/anexos.md) a partir de los archivos del proyecto.

A  Catálogo de competencias, con área y frecuencia      ← data/catalogo/*.yaml + vacantes y etiquetas
B  Formulación del planificador                         ← docs/informe/anexo_b_formulacion.md (escrito a mano)
C  Prompt de etiquetado, versión final                  ← src/etiquetado/prompt.py (el mismo texto que recibe Gemini)
D  Diccionario de datos de la base                      ← src/db/schema.sql + conteos de data/copiloto.db
E  Portales de empleo evaluados                         ← docs/seleccion_fuente_vacantes.md
F  Los diez casos de validación                         ← data/validacion/casos_<periodo>.json
G  Repositorio e instalación                            ← README.md
H  Malla usada (plan vigente)                           ← data/malla/plan_vigente_<periodo>.csv
I  Runbook de reejecución                               ← README.md

Uso:
    python scripts/informe_anexos.py
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

from informe_resultados import NOMBRE_ROL, entero, leer_csv, leer_json, num, pct, tabla  # noqa: E402
from src.catalogo.conceptos import cargar_conceptos  # noqa: E402

NOMBRE_AREA = {"software": "Software", "datos_ia": "Datos e IA", "infraestructura": "Infraestructura", "transversal": "Transversal"}


def seccion_md(ruta: Path, titulo: str) -> str:
    """Texto de una sección '## titulo' de un Markdown, hasta la siguiente sección del mismo nivel."""
    texto = ruta.read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(titulo)}\s*\n(.*?)(?=^## |\Z)", texto, re.S | re.M)
    return m.group(1).strip() if m else f"⟨no se encontró la sección «{titulo}» en {ruta.name}⟩"


def anexo_a(cfg: dict) -> list[str]:
    lote = cfg["lote"]
    datos = cargar_conceptos(RAIZ)
    conceptos = datos["conceptos"]
    catalogo = yaml.safe_load((RAIZ / "data/catalogo/catalogo.yaml").read_text(encoding="utf-8"))
    # frecuencia de conceptos: etiquetas de entrenamiento (Gemini si existen; si no, patrones)
    gem = RAIZ / f"data/etiquetado/etiquetas_gemini_entrenamiento_{lote}.csv"
    vac = leer_csv(RAIZ / f"data/vacantes/vacantes_{lote}.csv")
    from src.modelo.datos import DetectorPatrones
    det = DetectorPatrones(RAIZ)
    herr = {v["vid"]: det.herramientas(f"{v['titulo_raw']}\n{v['texto']}") for v in vac}
    if gem.exists():
        filas = leer_csv(gem)
        frec = Counter(c for f in filas for c in f["conceptos"].split(";") if c)
        base, fuente = len(filas), f"las etiquetas de Gemini sobre las {entero(len(filas))} vacantes de entrenamiento"
    else:
        from src.catalogo.conceptos import conceptos_de
        frec = Counter(c for h in herr.values() for c in conceptos_de(h, datos))
        base, fuente = len(vac), f"los patrones del catálogo sobre las {entero(len(vac))} vacantes del lote (provisional)"
    frec_h = Counter(h for hs in herr.values() for h in hs)
    out = ["## Anexo A. Catálogo de competencias", "",
           f"Versión `{datos['version']}` de `data/catalogo/conceptos.yaml` (23 conceptos) y `catalogo.yaml` "
           f"({len(catalogo)} herramientas). La frecuencia de un concepto es la fracción de vacantes que lo piden según "
           f"{fuente}; la de una herramienta, según sus patrones sobre las {entero(len(vac))} vacantes del lote.", "",
           "*Tabla A.1. Conceptos*", ""]
    filas = []
    for slug, c in sorted(conceptos.items(), key=lambda x: -frec.get(x[0], 0)):
        filas.append([f"{c['etiqueta']} (`{slug}`)", NOMBRE_AREA.get(c.get("area"), c.get("area", "")),
                      "sí" if c.get("curricular") else "no", pct(frec.get(slug, 0), base), " ".join(c["se_marca"].split())])
    out += [tabla(["Concepto", "Área", "Curricular", "Frecuencia", "Se marca si…"], filas, "lllrl"), "",
            "*Tabla A.2. Herramientas por concepto (nivel 2, detectadas por patrones)*", ""]
    filas = []
    for slug, c in conceptos.items():
        hs = sorted(c["herramientas"], key=lambda h: -frec_h.get(h, 0))
        filas.append([c["etiqueta"], "; ".join(f"{catalogo[h]['etiqueta']} {pct(frec_h.get(h, 0), len(vac))}" for h in hs)])
    out += [tabla(["Concepto", "Herramientas (frecuencia en el lote)"], filas, "ll"), ""]
    return out


def anexo_c(cfg: dict) -> list[str]:
    from src.etiquetado.prompt import esquema_respuesta, instruccion_sistema, mensaje_lote
    datos = cargar_conceptos(RAIZ)
    g = cfg["gemini"]
    ejemplo = mensaje_lote([{"vid": "0123456789abcdef", "titulo": "Analista de datos",
                             "texto": "Buscamos analista con Power BI y SQL avanzado. Deseable Python.", "texto_truncado": False}])
    return ["## Anexo C. Prompt de etiquetado (versión final)", "",
            f"Modelo `{g['modelo']}`, temperatura {g.get('temperature', 0)}, salida estructurada con el esquema de "
            f"abajo, {g['vacantes_por_peticion']} vacantes por petición. El texto se arma en `src/etiquetado/prompt.py` "
            "a partir de la sección «Reglas» de `docs/guia_etiquetado.md` y de los criterios de `conceptos.yaml`: Gemini y el "
            "anotador humano leen las mismas reglas.", "",
            "**Instrucción de sistema.**", "", "```text", instruccion_sistema(RAIZ, datos), "```", "",
            "**Mensaje de cada lote** (ejemplo con un aviso inventado).", "", "```text", ejemplo, "```", "",
            "**Esquema de respuesta.**", "", "```json",
            json.dumps(esquema_respuesta(list(datos["conceptos"])), ensure_ascii=False, indent=1), "```", ""]


def anexo_d(cfg: dict) -> list[str]:
    sql = (RAIZ / "src/db/schema.sql").read_text(encoding="utf-8")
    out = ["## Anexo D. Diccionario de datos de la base", "",
           "La base `data/copiloto.db` (SQLite) se crea con `src/db/schema.sql`. Cada tabla que depende del tiempo lleva "
           "`periodo` o `lote` en su clave (sección 5.5).", ""]
    db = RAIZ / cfg["db_path"]
    if db.exists():
        con = sqlite3.connect(db)
        tablas = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        filas = [[f"`{t}`", entero(con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])] for t in tablas]
        con.close()
        out += ["*Tabla D.1. Tablas y número de filas en la última carga*", "", tabla(["Tabla", "Filas"], filas), ""]
    out += ["*Esquema completo (con el significado de cada columna en los comentarios).*", "", "```sql", sql.strip(), "```", ""]
    return out


def anexo_f(cfg: dict) -> list[str]:
    casos = leer_json(RAIZ / f"data/validacion/casos_{cfg['periodo']}.json") or []
    etiq = {k: v["etiqueta"] for k, v in cargar_conceptos(RAIZ)["conceptos"].items()}
    out = ["## Anexo F. Casos de validación", "",
           "Los diez casos se generan con `scripts/validar_casos.py`; cada plan pasa por el verificador independiente. "
           "Cursadas = número de asignaturas aprobadas que se dan como entrada. Aporte al rol: para una obligatoria, los "
           "conceptos del rol que aporta por primera vez; para una optativa, su relevancia para el rol (D21) multiplicada "
           "por 100 y, si los hay, sus conceptos nuevos.", ""]
    for c in casos:
        p = c["plan"]
        out += [f"### {c['caso']}. {NOMBRE_ROL.get(c['rol'], c['rol'])}, avance hasta el semestre {c['avance_semestre']}", "",
                f"- Entrada: {c['n_cursadas']} asignaturas aprobadas, optativas aprobadas: "
                f"{', '.join(c['optativas_aprobadas']) or 'ninguna'}, libre elección aprobada: {c['libre_aprobada']} créditos, "
                f"carga máxima {c['carga_max']}.",
                f"- Salida: {c['semestres']} semestres (H mín. {c['h_min']}), cobertura {pct(c['cobertura'], 1, 0)}, "
                f"relevancia de las optativas {num(p.get('relevancia_optativas', 0) * 100, 1)}, "
                f"estado {c['estado']}, {num(c['segundos'], 1)} s"
                + (f", relajaciones: {', '.join(c['relajaciones'])}" if c["relajaciones"] else "") + ".",
                "- Verificación: " + ("todas las restricciones se cumplen." if c["cumple"] else
                                      "; ".join(f"{k}: {len(v)}" for k, v in c["violaciones"].items() if v)), ""]
        filas = []
        for s in p["semestres"]:
            nombre_s = f"{s['indice']}{'' if s['firme'] else ' (tent.)'}"
            for a in s["asignaturas"]:
                nuevos = ", ".join(etiq.get(x, x) for x in a.get("competencias_nuevas", []))
                if a["obligatoria"]:
                    aporte = f"Nuevos: {nuevos}" if nuevos else "—"
                else:
                    aporte = f"Relevancia {num(a.get('relevancia_rol', 0) * 100, 1)}" + (f"; nuevos: {nuevos}" if nuevos else "")
                filas.append([nombre_s, a["codigo"], a["nombre"], a["creditos"], a["tipologia"].replace("_", " "),
                              a.get("horario_texto", "") if s["indice"] == 1 else "", aporte])
            if s.get("creditos_libre_eleccion_externos"):
                filas.append([nombre_s, "—", "Libre elección a escogencia del estudiante", s["creditos_libre_eleccion_externos"],
                              "libre elección", "", "—"])
        out += [tabla(["Sem.", "Código", "Asignatura", "Créd.", "Tipología", "Horario (sem. 1)", "Aporte al rol"],
                      filas, "lllrlll"), ""]
    return out


def anexo_h(cfg: dict) -> list[str]:
    plan = leer_csv(RAIZ / f"data/malla/plan_vigente_{cfg['periodo']}.csv")
    nombre = {a["codigo"]: a["nombre"] for a in plan}
    out = ["## Anexo H. Malla curricular usada (plan vigente)", "",
           f"Plan 3534, periodo {cfg['periodo']}: malla publicada (julio de 2024) conciliada con el SIA (D16). "
           "Prerrequisitos: «k de A» con tipo M (aprobado antes) o E/O/Y (antes o en el mismo periodo); la columna Fuente dice "
           "si vienen del SIA o de la malla. Las filas marcadas con * están en la malla pero el SIA ya no las asocia al plan.", ""]
    filas = []
    orden = sorted(plan, key=lambda a: (a["componente"], a["agrupacion"], a["semestre_sugerido"] or "99", a["codigo"]))
    for a in orden:
        conds = []
        for c in json.loads(a["prerrequisitos"] or "[]"):
            ids = c.get("asignaturas") or c.get("codigos") or []
            k = c.get("k", 1)
            ns = [nombre.get(x, x) for x in ids]
            if k >= len(ids):
                texto = " y ".join(ns)
            elif k == 1:
                texto = " o ".join(ns)
            else:
                texto = f"{k} de ({', '.join(ns)})"
            conds.append(texto + f" [{c.get('tipo', 'M')}]")
        filas.append([a["codigo"] + ("*" if a["en_sia"] != "si" else ""), a["nombre"], a["creditos"],
                      a["tipologia"].replace("_", " "), a["agrupacion"].replace("_", " "), a["semestre_sugerido"] or "—",
                      "; ".join(conds) or "—", a["fuente_prerrequisitos"] or "—"])
    out += [tabla(["Código", "Asignatura", "Créd.", "Tipología", "Agrupación", "Sem. sug.", "Prerrequisitos", "Fuente"],
                  filas, "llrlllll"), ""]
    topes = yaml.safe_load((RAIZ / "data/malla/topes.yaml").read_text(encoding="utf-8"))
    out += ["*Créditos exigidos por componente y agrupación (`data/malla/topes.yaml`).*", "", "```yaml",
            yaml.safe_dump(topes, allow_unicode=True, sort_keys=False).strip(), "```", ""]
    return out


def main() -> int:
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    readme = RAIZ / "README.md"
    b = RAIZ / "docs/informe/anexo_b_formulacion.md"
    partes = ["# Anexos", ""]
    partes += anexo_a(cfg)
    partes += [b.read_text(encoding="utf-8").strip(), ""] if b.exists() else ["## Anexo B. Formulación del planificador", "", "⟨pendiente⟩", ""]
    partes += anexo_c(cfg)
    partes += anexo_d(cfg)
    partes += ["## Anexo E. Portales de empleo evaluados", "",
               "Tomado de `docs/seleccion_fuente_vacantes.md`, donde están la evidencia y las referencias de cada fila.", "",
               seccion_md(RAIZ / "docs/seleccion_fuente_vacantes.md", "Tabla comparativa"), ""]
    partes += anexo_f(cfg)
    partes += ["## Anexo G. Repositorio e instalación", "",
               "Repositorio público: <https://github.com/andres0angel/copiloto-curricular>, con licencia MIT. El README "
               "permite instalar y ejecutar el sistema sin ayuda; estas son sus secciones de requisitos e instalación.", "",
               "Para reproducir sin instalar nada, el notebook `notebooks/copiloto_end_to_end.ipynb` se abre en Google Colab "
               "desde el botón del README "
               "(<https://colab.research.google.com/github/andres0angel/copiloto-curricular/blob/main/notebooks/copiloto_end_to_end.ipynb>), "
               "clona el repositorio y reconstruye todos los artefactos en unos 10 minutos (guía en `docs/guia_colab.md`).", "",
               "### Requisitos", "", seccion_md(readme, "Requisitos"), "", "### Instalación", "", seccion_md(readme, "Instalación"), ""]
    partes += anexo_h(cfg)
    partes += ["## Anexo I. Runbook de reejecución en un periodo nuevo", "",
               seccion_md(readme, "Reejecución en un periodo nuevo (runbook)"), "",
               "El detalle de cada paso, con lo que hay que revisar a mano, está en `docs/manual_tecnico.md` §8.", ""]
    ruta = RAIZ / "docs/informe/anexos.md"
    ruta.write_text("\n".join(partes).rstrip() + "\n", encoding="utf-8")
    print(ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
