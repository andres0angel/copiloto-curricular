"""Oferta y contenidos del plan desde el Buscador de cursos público del SIA (RF-03, RF-04).

Fuente: https://sia.unal.edu.co/Catalogo/facespublico/public/servicioPublico.jsf
        ?taskflowId=task-flow-AC_CatalogoAsignaturas
Consulta: Pregrado · 1102 Sede Medellín · 3068 Facultad de Minas ·
          plan 3534 Ingeniería de Sistemas e Informática · "Todas menos libre elección".

El buscador es una aplicación Oracle ADF: no tiene API y carga con JavaScript.
La captura recorre la página como lo haría una persona:
  1. la lista de resultados trae, por asignatura, código, nombre, créditos,
     tipología y DESCRIPCIÓN (el contenido programático) y marca
     "ASIGNATURA SIN PROGRAMAR" a las que no se ofrecen en el periodo;
  2. el detalle de cada asignatura programada trae los grupos (profesor, franjas,
     cupos disponibles) y los prerrequisitos que aplica el sistema de matrícula.

Los crudos se guardan tal cual en data/raw/sia/<periodo>/ (regla "crudos primero")
y este módulo los convierte en tablas en data/oferta/:
    contenidos_<periodo>.csv   una fila por asignatura del plan en el SIA
    grupos_<periodo>.csv       una fila por grupo, con sus franjas
    prerrequisitos_sia_<periodo>.csv
    reporte_oferta_<periodo>.md

La captura del 2026-2 se hizo el 6 de noviembre de 2026 desde el navegador
integrado de la app de Claude, ejecutando el mismo JavaScript que usa
`capturar()`. `capturar()` lo repite con Playwright para periodos futuros.

Uso:
    python -m src.scrapers.sia                 # procesa los crudos del periodo de config.yaml
    python -m src.scrapers.sia --capturar      # captura de nuevo (requiere Playwright y Chromium)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.scrapers.horario import Bloque, parsear_linea

RAIZ = Path(__file__).resolve().parents[2]
URL = ("https://sia.unal.edu.co/Catalogo/facespublico/public/servicioPublico.jsf"
       "?taskflowId=task-flow-AC_CatalogoAsignaturas")

TIPOLOGIAS = {
    "FUND. OBLIGATORIA": "fundamentacion_obligatoria",
    "FUND. OPTATIVA": "fundamentacion_optativa",
    "DISCIPLINAR OBLIGATORIA": "disciplinar_obligatoria",
    "DISCIPLINAR OPTATIVA": "disciplinar_optativa",
    "TRABAJO DE GRADO": "trabajo_de_grado",
    "NIVELACIÓN": "nivelacion",
    "LIBRE ELECCIÓN": "libre_eleccion",
}
# Grupos que un estudiante regular del plan en Medellín no puede inscribir.
_GRUPO_RESTRINGIDO = re.compile(r"repitente|repitencia", re.I)
_FACULTAD_AJENA = re.compile(r"^(SEDE |FACULTAD PAET)", re.I)


def normalizar_tipologia(texto: str) -> str:
    base = re.sub(r"\s*\([A-Z]\)\s*$", "", texto.strip()).upper()
    return TIPOLOGIAS.get(base, base.lower().replace(" ", "_"))


def parsear_catalogo(datos: dict) -> list[dict]:
    filas = []
    for codigo, nombre, creditos, tipologia, descripcion in datos["filas"]:
        lineas = [x.strip() for x in nombre.splitlines() if x.strip()]
        filas.append({
            "codigo": codigo.strip(),
            "nombre": lineas[0],
            "programada": "ASIGNATURA SIN PROGRAMAR" not in nombre.upper(),
            "creditos": int(creditos),
            "tipologia_sia": tipologia.strip(),
            "tipologia": normalizar_tipologia(tipologia),
            "descripcion": " ".join(descripcion.split()),
        })
    return filas


def parsear_prerrequisitos(texto: str) -> list[dict]:
    """Condiciones de prerrequisito. Cada una: tipo (M, E, O, Y…), asignaturas y cuántas exige (k)."""
    if "Prerrequisitos" not in texto:
        return []
    bloque = texto.split("Prerrequisitos", 1)[1].split("Tipo de prerrequisito implica", 1)[0]
    condiciones, actual = [], None
    for linea in bloque.splitlines():
        linea = linea.strip()
        m = re.match(r"^Condición\s*(\d+)\s*Tipo\s*([A-Z])¿Todas\?\s*\[([SN])\]Número asignaturas\s*\[(\d*)\]", linea)
        if m:
            actual = {"condicion": int(m.group(1)), "tipo": m.group(2), "todas": m.group(3) == "S",
                      "numero": int(m.group(4)) if m.group(4) else None, "asignaturas": []}
            condiciones.append(actual)
            continue
        m = re.match(r"^(\d{6,7}(?:-[A-Z])?)(.+)$", linea)
        if m and actual is not None:
            actual["asignaturas"].append({"codigo": m.group(1), "nombre": m.group(2).strip()})
    for c in condiciones:
        c["k"] = len(c["asignaturas"]) if c["todas"] else (c["numero"] or 1)
    return condiciones


def parsear_detalle(codigo: str, texto: str) -> dict:
    """Grupos y prerrequisitos de una asignatura a partir del texto de su página de detalle."""
    lineas = [x.strip() for x in texto.splitlines()]
    grupos, g, no_reconocidas = [], None, []
    contenido = texto.split("Prerrequisitos", 1)[0]
    for linea in contenido.splitlines():
        linea = linea.strip()
        m = re.match(r"^\((\d+)\)\s*Grupo\s*(\d+)\s*(.*)$", linea)
        if m:
            g = {"codigo": codigo, "numero": m.group(2), "etiqueta": m.group(3).strip(" ()"), "profesor": "",
                 "facultad": "", "fecha_inicio": "", "fecha_fin": "", "bloques": [], "aulas": [],
                 "cupos_disponibles": None, "jornada": ""}
            grupos.append(g)
            continue
        if g is None or not linea:
            continue
        if linea.startswith("Profesor:"):
            g["profesor"] = linea.split(":", 1)[1].strip().rstrip(".")
        elif linea.startswith("Facultad:"):
            g["facultad"] = linea.split(":", 1)[1].strip()
        elif linea.startswith("Fecha:"):
            fechas = re.findall(r"\d{2}/\d{2}/\d{4}", linea)
            if len(fechas) == 2:
                g["fecha_inicio"], g["fecha_fin"] = fechas
        elif linea.startswith("Cupos disponibles:"):
            m = re.search(r"-?\d+", linea)
            g["cupos_disponibles"] = int(m.group()) if m else None
        elif linea.startswith("Jornada:"):
            g["jornada"] = linea.split(":", 1)[1].strip()
        elif re.search(r"\bde \d{1,2}:\d{2} a \d{1,2}:\d{2}", linea):
            b = parsear_linea(linea)
            if b:
                g["bloques"].append(b)
            else:
                no_reconocidas.append(linea)
        elif g["bloques"] and len(g["aulas"]) < len(g["bloques"]) and not linea.startswith(("Duración", "Horarios/Aula")):
            g["aulas"].append(linea)
    for g in grupos:
        g["habilitado"], g["motivo_no_habilitado"] = grupo_habilitado(g)
    nombre = next((x for x in lineas if x.endswith(f"({codigo})")), codigo)
    return {"codigo": codigo, "nombre": nombre.rsplit("(", 1)[0].strip(), "grupos": grupos,
            "prerrequisitos": parsear_prerrequisitos(texto), "horarios_no_reconocidos": no_reconocidas}


def grupo_habilitado(g: dict) -> tuple[bool, str]:
    """¿Puede inscribirlo un estudiante regular del plan en Medellín? (sin mirar cupos)"""
    if _GRUPO_RESTRINGIDO.search(g["etiqueta"]):
        return False, "solo repitentes"
    if g["facultad"] and _FACULTAD_AJENA.search(g["facultad"]):
        return False, f"reservado: {g['facultad']}"
    return True, ""  # los cupos se juzgan en el planificador (planificador.exigir_cupos)


def procesar(raiz: Path, periodo: str, plan: str) -> dict:
    crudos = raiz / f"data/raw/sia/{periodo}"
    cat = json.loads((crudos / f"catalogo_plan_{plan}.json").read_text(encoding="utf-8"))
    det = json.loads((crudos / f"detalle_asignaturas_{plan}.json").read_text(encoding="utf-8"))
    fecha = cat.get("fecha_captura", "")[:10]
    contenidos = parsear_catalogo(cat)
    detalles = {c: parsear_detalle(c, v["texto"]) for c, v in det["detalles"].items() if "texto" in v}
    salida = raiz / "data/oferta"
    salida.mkdir(parents=True, exist_ok=True)

    with open(salida / f"contenidos_{periodo}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["codigo", "nombre", "creditos", "tipologia", "tipologia_sia", "programada",
                                          "n_grupos_habilitados", "descripcion", "periodo", "fecha_captura"])
        w.writeheader()
        for c in contenidos:
            n = sum(g["habilitado"] for g in detalles.get(c["codigo"], {}).get("grupos", []))
            w.writerow({**c, "programada": "si" if c["programada"] else "no", "n_grupos_habilitados": n,
                        "periodo": periodo, "fecha_captura": fecha})
    with open(salida / f"grupos_{periodo}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["codigo", "numero", "etiqueta", "profesor", "facultad", "cupos_disponibles",
                                          "habilitado", "motivo_no_habilitado", "franjas", "aulas", "fecha_inicio",
                                          "fecha_fin", "periodo", "fecha_captura"])
        w.writeheader()
        for d in detalles.values():
            for g in d["grupos"]:
                w.writerow({**{k: g[k] for k in ("codigo", "numero", "etiqueta", "profesor", "facultad",
                                                  "cupos_disponibles", "motivo_no_habilitado", "fecha_inicio", "fecha_fin")},
                            "habilitado": "si" if g["habilitado"] else "no",
                            "franjas": ";".join(f"{b.dia}|{b.inicio}|{b.fin}" for b in g["bloques"]),
                            "aulas": " | ".join(g["aulas"]), "periodo": periodo, "fecha_captura": fecha})
    with open(salida / f"prerrequisitos_sia_{periodo}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["codigo", "condicion", "tipo", "k", "asignaturas"])
        w.writeheader()
        for d in detalles.values():
            for c in d["prerrequisitos"]:
                w.writerow({"codigo": d["codigo"], "condicion": c["condicion"], "tipo": c["tipo"], "k": c["k"],
                            "asignaturas": ";".join(a["codigo"] for a in c["asignaturas"])})

    grupos = [g for d in detalles.values() for g in d["grupos"]]
    sin_franja = [g for g in grupos if g["habilitado"] and not g["bloques"]]
    no_rec = [x for d in detalles.values() for x in d["horarios_no_reconocidos"]]
    stats = {
        "asignaturas_en_sia": len(contenidos),
        "programadas": sum(c["programada"] for c in contenidos),
        "con_detalle": len(detalles),
        "grupos": len(grupos),
        "grupos_habilitados": sum(g["habilitado"] for g in grupos),
        "grupos_no_habilitados": dict(Counter(g["motivo_no_habilitado"].split(":")[0] for g in grupos if not g["habilitado"])),
        "grupos_habilitados_sin_cupos_al_capturar": sum(g["habilitado"] and (g["cupos_disponibles"] or 0) <= 0 for g in grupos),
        "franjas": sum(len(g["bloques"]) for g in grupos),
        "franjas_no_reconocidas": len(no_rec),
        "grupos_habilitados_sin_franja": len(sin_franja),
        "descripcion_corta_<200": sum(len(c["descripcion"]) < 200 for c in contenidos),
        "fecha_captura": fecha,
    }
    (salida / f"reporte_oferta_{periodo}.md").write_text(_reporte(stats, periodo, plan), encoding="utf-8")
    return stats


def _reporte(s: dict, periodo: str, plan: str) -> str:
    filas = "\n".join(f"| {k.replace('_', ' ')} | {v} |" for k, v in s.items())
    return (f"# Oferta y contenidos del plan {plan} — periodo {periodo}\n\n"
            f"Fuente: Buscador de cursos público del SIA ({URL}).\n"
            "Consulta: Pregrado · Sede Medellín · Facultad de Minas · plan 3534 · todas las tipologías menos libre elección.\n\n"
            f"| Medida | Valor |\n|---|---|\n{filas}\n\n"
            "Un grupo no está habilitado cuando es solo para repitentes o está reservado a otra sede o a "
            "programas PAET. El planificador solo propone grupos habilitados. Los cupos disponibles son los del "
            "momento de la captura (a mitad del periodo); por eso el planificador no los exige por defecto "
            "(planificador.exigir_cupos, D15).\n")


# --- Captura con Playwright (periodos futuros) ---------------------------------------------------------

_JS_FUNCIONES = r"""
window.__cop = {
  espera: async (cond, ms=20000) => { const t0=Date.now(); while(Date.now()-t0<ms){ if(cond()) return true;
            await new Promise(r=>setTimeout(r,250)); } return false; },
  select: (etiqueta) => [...document.querySelectorAll('select')].find(s => {
            const l = document.querySelector(`label[for="${s.id}"]`); return l && l.textContent.trim().startsWith(etiqueta); }),
  enLista: () => document.body.innerText.includes('Resultado de la consulta'),
};
"""

_JS_FILAS = r"""
[...document.querySelectorAll('tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim()))
  .filter(c=>c.length>=5 && /^[0-9]{6,7}(-[A-Z])?$/.test(c[0]))
"""

_JS_DETALLE = r"""
async (cod) => {
  const c = window.__cop;
  const a = [...document.querySelectorAll('a')].find(a=>a.innerText.trim()===cod);
  if(!a) return {error:'sin enlace'};
  a.click();
  const ok = await c.espera(()=>document.body.innerText.includes('Información de la asignatura')
                                 && document.body.innerText.includes('('+cod+')'));
  const txt = document.body.innerText;
  const i = txt.indexOf('Información de la asignatura'), j = txt.indexOf('Universidad Nacional de Colombia--');
  const res = ok ? {texto: txt.slice(i, j>0?j:undefined)} : {error:'timeout detalle'};
  const v = [...document.querySelectorAll('a,button,div,span')]
              .filter(e=>e.innerText && e.innerText.trim()==='Volver' && e.offsetParent);
  if(v.length) v[v.length-1].click();
  await c.espera(()=>c.enLista() && [...document.querySelectorAll('a')].some(x=>/^\d{6,7}(-M)?$/.test(x.innerText.trim())));
  return res;
}
"""


def capturar(raiz: Path, periodo: str, consulta: dict, pausa: float = 1.0) -> None:  # pragma: no cover (red)
    """Repite con Playwright la captura hecha en el navegador. Guarda los mismos dos JSON crudos."""
    from playwright.sync_api import sync_playwright

    def elegir(page, etiqueta: str, prefijo: str) -> None:
        """Las listas de ADF solo reaccionan a eventos de teclado: se llega a la opción con flechas."""
        idx = page.evaluate("""([e, p]) => { const s = window.__cop.select(e);
                 return [...s.options].findIndex(o => o.text.trim().startsWith(p)); }""", [etiqueta, prefijo])
        if idx < 0:
            raise RuntimeError(f"No encontré la opción {prefijo!r} en {etiqueta!r}")
        tecla = "ArrowDown" if idx > 0 else "ArrowUp"
        page.evaluate("""([e, i]) => { const s = window.__cop.select(e); s.selectedIndex = i; s.focus(); }""",
                      [etiqueta, idx - 1 if idx > 0 else idx + 1])
        page.keyboard.press(tecla)
        page.wait_for_timeout(3000)

    crudos = raiz / f"data/raw/sia/{periodo}"
    crudos.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch()
        page = nav.new_page()
        page.goto(URL, wait_until="networkidle")
        page.evaluate(_JS_FUNCIONES)
        for etiqueta, valor in [("Nivel de estudio", consulta["nivel"]), ("Sede", consulta["sede"]),
                                ("Facultad", consulta["facultad"]), ("Plan de estudios", consulta["plan"]),
                                ("Tipología de asignatura", consulta["tipologia"])]:
            elegir(page, etiqueta, valor)
        page.get_by_text("Mostrar", exact=True).click()
        page.wait_for_function("document.body.innerText.includes('Resultado de la consulta')", timeout=60000)
        filas = page.evaluate(_JS_FILAS)
        ahora = datetime.now(timezone.utc).isoformat()
        plan = consulta["plan"].split()[0]
        (crudos / f"catalogo_plan_{plan}.json").write_text(json.dumps(
            {"fuente": "SIA Buscador de cursos (público)", "url": URL, "consulta": consulta,
             "fecha_captura": ahora, "filas": filas}, ensure_ascii=False, indent=1), encoding="utf-8")
        detalles = {}
        for fila in filas:
            if "SIN PROGRAMAR" in fila[1].upper():
                continue
            detalles[fila[0]] = page.evaluate(_JS_DETALLE, fila[0])
            page.wait_for_timeout(int(pausa * 1000))
        (crudos / f"detalle_asignaturas_{plan}.json").write_text(json.dumps(
            {"fuente": "SIA Buscador de cursos (público) - detalle por asignatura", "plan": plan,
             "fecha_captura": datetime.now(timezone.utc).isoformat(), "detalles": detalles},
            ensure_ascii=False, indent=1), encoding="utf-8")
        nav.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Oferta y contenidos del plan desde el SIA")
    ap.add_argument("--capturar", action="store_true", help="captura de nuevo con Playwright antes de procesar")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    periodo, plan = cfg["periodo"], str(cfg["plan_codigo"])
    if args.capturar:
        capturar(RAIZ, periodo, cfg["sia"]["consulta"], cfg["scraping"]["pausa_segundos"])
    stats = procesar(RAIZ, periodo, plan)
    for k, v in stats.items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
