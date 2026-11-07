"""Carga los artefactos del pipeline a la base local SQLite (data/copiloto.db).

Idempotente y acumulativa (D-5, RF-18): cada tabla se reemplaza solo para el
`periodo` o `lote` que se está cargando (DELETE ... WHERE periodo = ?), nunca
completa; las corridas anteriores conviven con la nueva.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.etiquetado.particion import leer_particion

ESQUEMA = Path(__file__).with_name("schema.sql")


def conectar(ruta: Path) -> sqlite3.Connection:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta)
    con.executescript(ESQUEMA.read_text(encoding="utf-8"))
    return con


def _leer(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _hash_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()[:12] if ruta.exists() else ""


def cargar_todo(raiz: Path, cfg: dict) -> dict:
    raiz = Path(raiz)
    periodo, lote, plan = cfg["periodo"], cfg["lote"], str(cfg["plan_codigo"])
    con = conectar(raiz / cfg["db_path"])
    n = {}
    with closing(con), con:
        # Plan vigente y prerrequisitos
        con.execute("DELETE FROM asignatura WHERE periodo=?", (periodo,))
        con.execute("DELETE FROM prerrequisito WHERE periodo=?", (periodo,))
        filas = _leer(raiz / f"data/malla/plan_vigente_{periodo}.csv")
        for r in filas:
            con.execute("INSERT INTO asignatura VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (r["codigo"], periodo, r["nombre"], int(r["creditos"]), r["tipologia"], r["agrupacion"],
                         r["componente"], int(r["obligatoria"] == "si"),
                         int(r["semestre_sugerido"]) if r["semestre_sugerido"] else None, r["requisito_avance"],
                         int(r["en_malla"] == "si"), int(r["en_sia"] == "si"), plan))
            for k, cond in enumerate(json.loads(r["prerrequisitos"] or "[]"), 1):
                for p in cond["asignaturas"]:
                    con.execute("INSERT OR IGNORE INTO prerrequisito VALUES (?,?,?,?,?,?,?)",
                                (r["codigo"], periodo, k, cond["tipo"], cond["k"], p, r["fuente_prerrequisitos"]))
        n["asignatura"] = len(filas)
        # Contenidos y oferta
        con.execute("DELETE FROM contenido WHERE periodo=?", (periodo,))
        cont = _leer(raiz / f"data/oferta/contenidos_{periodo}.csv")
        con.executemany("INSERT INTO contenido VALUES (?,?,?,?,?)",
                        [(r["codigo"], periodo, r["descripcion"], int(r["programada"] == "si"), r["fecha_captura"]) for r in cont])
        n["contenido"] = len(cont)
        con.execute("DELETE FROM bloque_horario WHERE periodo=?", (periodo,))
        con.execute("DELETE FROM grupo WHERE periodo=?", (periodo,))
        grupos = _leer(raiz / f"data/oferta/grupos_{periodo}.csv")
        for r in grupos:
            cupos = int(r["cupos_disponibles"]) if r["cupos_disponibles"] not in ("", "None") else None
            con.execute("INSERT OR REPLACE INTO grupo VALUES (?,?,?,?,?,?,?,?,?)",
                        (r["codigo"], periodo, r["numero"], r["etiqueta"], r["profesor"], cupos,
                         int(r["habilitado"] == "si"), r["motivo_no_habilitado"], r["fecha_captura"]))
            for f in [f for f in r["franjas"].split(";") if f]:
                dia, ini, fin = map(int, f.split("|"))
                con.execute("INSERT OR IGNORE INTO bloque_horario VALUES (?,?,?,?,?,?)",
                            (r["codigo"], periodo, r["numero"], dia, ini, fin))
        n["grupo"] = len(grupos)
        # Catálogo (conceptos y herramientas) por versión
        conc = cargar_conceptos(raiz)
        cat = yaml.safe_load((raiz / "data/catalogo/catalogo.yaml").read_text(encoding="utf-8"))
        v = conc["version"]
        for s, c in conc["conceptos"].items():
            con.execute("INSERT OR REPLACE INTO competencia VALUES (?,?,?,?,?,?)",
                        (s, v, c["etiqueta"], c["area"], int(c["curricular"]), " ".join(c["descripcion"].split())))
            for h in c["herramientas"]:
                con.execute("INSERT OR REPLACE INTO herramienta VALUES (?,?,?,?)", (h, v, cat[h]["etiqueta"], s))
        for rol in cfg["roles_objetivo"]:
            con.execute("INSERT OR IGNORE INTO rol VALUES (?)", (rol,))
        # Vacantes y etiquetas del lote
        con.execute("DELETE FROM vacante WHERE lote=?", (lote,))
        con.execute("DELETE FROM vacante_competencia WHERE lote=?", (lote,))
        particion = leer_particion(raiz / f"data/etiquetado/particion_{lote}.csv")
        vac = _leer(raiz / f"data/vacantes/vacantes_{lote}.csv")
        con.executemany("INSERT INTO vacante VALUES (?,?,?,?,?,?,?,?,?,?)",
                        [(r["vid"], lote, r["fuente"], r["url"], r["titulo_raw"], r["rol"] or None, r["texto"],
                          r["hash_texto"], r["fecha_captura"], particion.get(r["vid"], "train")) for r in vac])
        n["vacante"] = len(vac)
        etiquetas = [("manual", f"data/etiquetado/etiquetas_manuales_{lote}.csv"),
                     ("referencia_revisada", f"data/etiquetado/etiquetas_referencia_revisada_{lote}.csv"),
                     ("gemini", f"data/etiquetado/etiquetas_gemini_entrenamiento_{lote}.csv"),
                     ("gemini", f"data/etiquetado/etiquetas_gemini_prueba_{lote}.csv")]
        n_et = 0
        for origen, ruta in etiquetas:
            for r in _leer(raiz / ruta):
                for c in [c for c in r["conceptos"].split(";") if c]:
                    con.execute("INSERT OR IGNORE INTO vacante_competencia VALUES (?,?,?,?)", (r["vid"], lote, c, origen))
                    n_et += 1
        n["vacante_competencia"] = n_et
        # Mapa de mercado y vínculo
        con.execute("DELETE FROM rol_competencia WHERE lote=?", (lote,))
        rc = _leer(raiz / f"data/mercado/rol_concepto_{lote}.csv")
        con.executemany("INSERT INTO rol_competencia VALUES (?,?,?,?,?,?,?)",
                        [(r["rol"], r["concepto"], lote, int(r["n_vacantes"]), int(r["total_rol"]),
                          float(r["frecuencia"]), float(r["peso"])) for r in rc])
        n["rol_competencia"] = len(rc)
        con.execute("DELETE FROM asignatura_competencia WHERE periodo=?", (periodo,))
        ac = _leer(raiz / f"data/vinculo/asignatura_concepto_{periodo}.csv")
        con.executemany("INSERT INTO asignatura_competencia VALUES (?,?,?,?,?)",
                        [(r["asignatura"], r["concepto"], periodo, float(r["score"]), int(r["cubre"])) for r in ac])
        n["asignatura_competencia"] = len(ac)
    return n


def registrar_corrida(raiz: Path, cfg: dict, etapas: list[str], inicio: str, fin: str, notas: str = "") -> int:
    raiz = Path(raiz)
    periodo, lote = cfg["periodo"], cfg["lote"]
    resumen = raiz / f"data/models/clasificador_{lote}.json"
    evaluacion = raiz / f"data/models/evaluacion_{lote}.json"
    r = json.loads(resumen.read_text(encoding="utf-8")) if resumen.exists() else {}
    ev = json.loads(evaluacion.read_text(encoding="utf-8")) if evaluacion.exists() else {}
    f1 = ev.get("resultados", {}).get("clasificador", {}).get("f1_micro")
    from src.vinculo.vincular import umbral_vigente
    u_sim, _ = umbral_vigente(raiz, cfg, periodo)
    con = conectar(raiz / cfg["db_path"])
    with closing(con), con:
        cur = con.execute(
            "INSERT INTO corrida (periodo, lote, etapas, fecha_inicio, fecha_fin, version_catalogo, version_modelo, "
            "version_plan, n_vacantes, f1_micro, umbral_decision, umbral_similitud, notas) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (periodo, lote, ",".join(etapas), inicio, fin, cargar_conceptos(raiz)["version"],
             f"clasificador_{lote}.joblib ({r.get('fuente_etiquetas', '-')}, {r.get('embeddings', '-')})" if r else None,
             _hash_archivo(raiz / f"data/malla/plan_vigente_{periodo}.csv"), r.get("n_total"), f1,
             r.get("umbral_decision"), u_sim, notas))
        return int(cur.lastrowid)
