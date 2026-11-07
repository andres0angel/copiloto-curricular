"""Genera notebooks/copiloto_end_to_end.ipynb: recorrido de punta a punta, ejecutable en local y en Google Colab.

El notebook se escribe desde este script para que su contenido esté versionado como código y se pueda
regenerar si cambia el proyecto:

    python notebooks/generar_notebook.py
"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
C: list = []


def md(t: str) -> None:
    C.append(nbf.v4.new_markdown_cell(t.strip()))


def code(t: str) -> None:
    C.append(nbf.v4.new_code_cell(t.strip()))


md("""
# Copiloto de ruta curricular — recorrido reproducible de punta a punta

**Práctica Académica Especial · Ingeniería de Sistemas e Informática · Facultad de Minas · UNAL Medellín**
Autor: Andrés Felipe Díez Ángel · Director: Jaime Alberto Guzmán Luna · Datos del periodo 2026-2.

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andres0angel/copiloto-curricular/blob/main/notebooks/copiloto_end_to_end.ipynb) · Repositorio: [github.com/andres0angel/copiloto-curricular](https://github.com/andres0angel/copiloto-curricular)

Este notebook reproduce el sistema completo con los datos del proyecto y muestra cada pieza:

| # | Sección | Objetivo específico |
|---|---|---|
| 0 | Preparar el entorno (local o Colab) | — |
| 1 | Reconstruir los artefactos con el pipeline | todos |
| 2 | Malla y grafo de prerrequisitos | 1 |
| 3 | Oferta y contenidos del SIA | 2 |
| 4 | Vacantes, roles y catálogo de conceptos | 3 |
| 5 | Modelo de clasificación y su evaluación | 3 |
| 6 | Mapa de mercado por rol | 3 |
| 7 | Vínculo asignatura–concepto | 4 |
| 8 | Recomendador por optimización entera | 5 |
| 9 | Recomendación interactiva para un estudiante | 6 |
| 10 | Validación con 10 casos y trazabilidad | 5 |

**Qué no hace:** no vuelve a raspar el SIA ni las vacantes, ni llama a Gemini. Usa las capturas y las etiquetas que el
repositorio ya trae, así que no necesita claves. La sección 11 explica cómo repetir esas etapas si se quiere.

**Tiempo:** unos 10 minutos en Colab. La mayor parte es instalar dependencias y calcular los embeddings la primera vez.
""")

md("""
## 0. Preparar el entorno

Esta celda funciona en los dos casos:

- **En tu equipo**, con el repositorio clonado: abre el notebook desde la carpeta `notebooks/` y ejecútala tal cual.
- **En Google Colab**: clona el repositorio público de `REPO_URL`. Si prefieres trabajar con una copia propia,
  deja `REPO_URL` vacío: la celda te pedirá subir un `.zip` de la carpeta del proyecto
  (`python scripts/empaquetar_colab.py` lo genera en `dist/`).
""")
code("""
import os, sys, subprocess, zipfile
from pathlib import Path

REPO_URL = "https://github.com/andres0angel/copiloto-curricular.git"   # vacío ("") para subir un .zip en su lugar
EN_COLAB = "google.colab" in sys.modules

def buscar_raiz(desde: Path):
    for p in [desde, *desde.parents]:
        if (p / "config.yaml").exists() and (p / "src").is_dir():
            return p
    return None

RAIZ = buscar_raiz(Path.cwd())
if RAIZ is None and EN_COLAB:
    destino = Path("/content/copiloto-curricular")
    if not destino.exists():
        if REPO_URL:
            subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(destino)], check=True)
        else:
            from google.colab import files
            print("Sube un .zip con la carpeta del proyecto (la que tiene config.yaml):")
            subido = next(iter(files.upload()))
            with zipfile.ZipFile(subido) as z:
                z.extractall("/content")
    RAIZ = buscar_raiz(destino) or next(p.parent for p in Path("/content").rglob("config.yaml") if (p.parent / "src").is_dir())
if RAIZ is None:
    raise SystemExit("No encontré la carpeta del proyecto (la que tiene config.yaml)")
os.chdir(RAIZ)
sys.path.insert(0, str(RAIZ))
print("Proyecto en", RAIZ, "· Colab" if EN_COLAB else "· local")
""")
code("""
# Dependencias. En local, si ya instalaste requirements.txt, esta celda no cambia nada.
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True)
import importlib; importlib.invalidate_caches()
print("Dependencias listas")
""")
code("""
# Modelo de embeddings (unos 120 MB, una sola vez). Se descarga de Hugging Face en formato ONNX.
import yaml
cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
carpeta = Path("data/models/embeddings") / cfg["embeddings"]["carpeta"]
if not (carpeta / "manifiesto.json").exists():
    subprocess.run([sys.executable, "-m", "src.modelo.descargar_embeddings"], check=True)
print("Embeddings:", carpeta, "·", sorted(p.name for p in carpeta.iterdir()))
print(f"Periodo {cfg['periodo']} · lote {cfg['lote']} · plan {cfg['plan_codigo']}")
""")

md("""
## 1. Reconstruir los artefactos con el pipeline

`scripts/run_pipeline.py --todas` corre, en orden, las etapas que no necesitan red:

1. `malla`: extrae la malla del PDF versionado;
2. `oferta`: reprocesa la captura guardada del SIA;
3. `plan_vigente`: concilia malla y SIA;
4. `entrenar`: clasificador con las etiquetas de Gemini guardadas;
5. `evaluar`: contra la referencia de prueba;
6. `mercado`: mapa por rol;
7. `vinculo`: asignatura–concepto, con el umbral calibrado;
8. `base`: carga la base SQLite.

Cada corrida queda registrada en la tabla `corrida`. Si los artefactos ya existen, puedes saltar esta celda.
""")
code("""
REHACER = True
if REHACER:
    r = subprocess.run([sys.executable, "scripts/run_pipeline.py", "--todas"], capture_output=True, text=True)
    print(r.stdout[-3000:]); print(r.stderr[-2000:])
    r.check_returncode()
""")
code("""
import json
import pandas as pd
import matplotlib.pyplot as plt
pd.set_option("display.max_colwidth", 90)
from src.catalogo.conceptos import cargar_conceptos
conc = cargar_conceptos(RAIZ)
etq = {k: v["etiqueta"] for k, v in conc["conceptos"].items()}
""")

md("""
## 2. Malla y grafo de prerrequisitos

La malla publicada por la Facultad (PDF de julio de 2024, `data/raw/malla/`) se extrae a `data/malla/plan_sistemas.csv`
y se une con lo que el SIA aplica hoy al plan 3534: el **plan vigente** (D16). Los prerrequisitos del SIA mandan cuando
existen, porque son los que se validan al inscribir.
""")
code("""
from src.malla.rutas import cargar_plan, construir_grafo, compuertas, h_min
plan = cargar_plan(RAIZ, cfg["periodo"])
g = construir_grafo(plan)
pv = pd.read_csv(f"data/malla/plan_vigente_{cfg['periodo']}.csv")
print(f"{len(plan.asignaturas)} asignaturas · {g.number_of_edges()} aristas de prerrequisito · grafo acíclico")
print("Créditos exigidos por componente:", plan.exigidos_componente, "+ libre elección", plan.libre_eleccion)
pv.groupby(["tipologia", "programada"]).size().unstack(fill_value=0)
""")
code("""
pd.DataFrame([(c, plan.asignaturas[c].nombre, n) for c, n in compuertas(plan, 10)],
             columns=["código", "asignatura compuerta", "asignaturas que desbloquea"])
""")
code("""
from src.recomendador.creditos import estado_creditos
from src.recomendador.servicio import cursadas_hasta_semestre
for sem in (0, 3, 6):
    cur = cursadas_hasta_semestre(plan, sem)
    est = estado_creditos(plan, cur)
    print(f"Obligatorias aprobadas hasta el semestre {sem}: H_min = "
          f"{h_min(plan, cur, cfg['planificador']['carga_max_creditos'], est.por_componente(plan), est.libre_pendientes)} semestres")
""")

md("""
## 3. Oferta y contenidos del periodo (SIA)

Capturados del **Buscador de cursos público del SIA** (plan 3534). La lista trae la descripción de cada asignatura
(contenido programático) y marca las no programadas; el detalle trae grupos, franjas, cupos y prerrequisitos.
""")
code("""
print(open(f"data/oferta/reporte_oferta_{cfg['periodo']}.md", encoding="utf-8").read()[:2500])
""")
code("""
grupos = pd.read_csv(f"data/oferta/grupos_{cfg['periodo']}.csv")
grupos = grupos.astype({"codigo": str})
grupos[grupos.codigo == "3007847"][["codigo", "numero", "profesor", "franjas", "cupos_disponibles", "habilitado"]]
""")

md("""
## 4. Vacantes, roles y catálogo

Vacantes del Servicio Público de Empleo y de Get on Board; la selección está justificada en
`docs/seleccion_fuente_vacantes.md`. El rol se asigna **solo por el título**, para no hacer circular la evaluación. El
catálogo tiene dos niveles (D14): 23 conceptos que se etiquetan y 74 herramientas que detectan los patrones.
""")
code("""
vac = pd.read_csv(f"data/vacantes/vacantes_{cfg['lote']}.csv", usecols=["vid", "fuente", "rol"])
vac["rol"] = vac["rol"].fillna("(sin rol)")
pd.crosstab(vac["rol"], vac["fuente"], margins=True)
""")
code("""
pd.DataFrame([{"concepto": v["etiqueta"], "área": v["area"], "curricular": v["curricular"],
               "herramientas": len(v["herramientas"]), "ejemplos": v["muestra"]} for v in conc["conceptos"].values()])
""")

md("""
## 5. Modelo de clasificación y su evaluación

- **Entrenamiento:** 3 347 vacantes etiquetadas por Gemini durante el desarrollo, con la misma guía que siguió el autor.
- **Referencia de prueba (D19):** 100 vacantes congeladas. Es la etiqueta de Gemini revisada a mano por muestreo: en los
  desacuerdos con la primera pasada humana manda Gemini, salvo en 10 que el autor juzgó a ciegas.
- **Modelo (D20):** embeddings multilingües (ONNX, CPU) concatenados con TF-IDF, y una regresión logística por concepto.
  El umbral se elige en validación, nunca en la prueba.
""")
code("""
res = json.load(open(f"data/models/clasificador_{cfg['lote']}.json", encoding="utf-8"))
print({k: res[k] for k in ["fuente_etiquetas", "representacion", "n_entrenamiento", "n_validacion", "conceptos_activos",
                           "umbral_decision", "f1_micro_validacion", "segundos"]})
print("\\nAblación en validación (por qué embeddings + TF-IDF):")
pd.DataFrame(res["ablacion_validacion"]).T
""")
code("""
ev = json.load(open(f"data/models/evaluacion_{cfg['lote']}.json", encoding="utf-8"))
print("Referencia:", ev["referencia"], "·", ev["n_vacantes_prueba"], "vacantes")
tabla = pd.DataFrame([{"sistema": n, "precisión": r["precision_micro"], "cobertura": r["recall_micro"], "F1 micro": r["f1_micro"],
                       "IC 95 %": f"{r['ic95']['f1_micro'][0]:.2f}–{r['ic95']['f1_micro'][1]:.2f}", "F1 macro": r["f1_macro"]}
                      for n, r in ev["resultados"].items() if not (ev.get("referencia_basada_en_gemini") and n == "gemini")])
tabla.round(3)
""")
code("""
if ev.get("contra_primera_pasada"):
    print("Contra la primera pasada humana (referencia independiente de Gemini):")
    display(pd.DataFrame({k: {"F1 micro": v["f1_micro"], "precisión": v["precision_micro"], "cobertura": v["recall_micro"]}
                          for k, v in ev["contra_primera_pasada"].items()}).T.round(3))
""")
code("""
pc = pd.DataFrame(ev["resultados"]["clasificador"]["por_concepto"])
pc["concepto"] = pc["concepto"].map(etq)
pc.sort_values("soporte", ascending=False).round(2)
""")
code("""
curva = pd.DataFrame(ev["modelo"].get("curva_precision_cobertura_prueba", []))
if len(curva):
    ax = curva.plot(x="recall", y="precision", marker="o", legend=False, figsize=(5, 4))
    ax.set_xlabel("cobertura (recall)"); ax.set_ylabel("precisión"); ax.set_title("Curva precisión–cobertura (prueba)")
    plt.show()
""")
code("""
# Prueba el clasificador con un aviso cualquiera
from src.modelo.predecir import Clasificador
clf = Clasificador(RAIZ, cfg, cfg["lote"])
aviso = "Buscamos ingeniero de datos con experiencia en Python, SQL, Airflow y AWS. Deseable Power BI e inglés B2."
p = clf.probabilidades([aviso], "demo")[0]
pd.Series({etq[c]: round(float(x), 2) for c, x in zip(clf.conceptos, p)}).sort_values(ascending=False).head(8)
""")

md("""
## 6. Mapa de mercado

Peso de cada concepto en cada rol = fracción de las vacantes del rol que lo piden, según el clasificador. Es lo que el
recomendador maximiza.
""")
code("""
rc = pd.read_csv(f"data/mercado/rol_concepto_{cfg['lote']}.csv")
rc["concepto"] = rc["concepto"].map(etq)
mapa = rc.pivot(index="concepto", columns="rol", values="frecuencia")
mapa.loc[mapa.max(axis=1).sort_values(ascending=False).index].head(15).round(2)
""")

md("""
## 7. Vínculo asignatura–concepto

Similitud coseno entre el embedding de la asignatura (nombre y descripción del SIA) y el del concepto, **centrada por
concepto** (D8): se le resta la media del concepto sobre las 88 asignaturas. El umbral se calibró con 20 pares
juzgados a mano.
""")
code("""
from src.vinculo.vincular import umbral_vigente
print("Umbral:", umbral_vigente(RAIZ, cfg, cfg["periodo"]))
ac = pd.read_csv(f"data/vinculo/asignatura_concepto_{cfg['periodo']}.csv")
ac["asignatura"] = ac["asignatura"].map(lambda c: plan.asignaturas[c].nombre)
ac["concepto"] = ac["concepto"].map(etq)
ac[ac.cubre == 1].sort_values("score", ascending=False)
""")

md("""
## 8. Recomendador por optimización entera

CP-SAT decide qué asignatura cursar en qué semestre hasta graduarse. Maximiza la cobertura ponderada del rol más la
relevancia de las optativas elegidas (D21: cuánto enseñan de lo que el rol pide), con una penalización por semestre usado
y un costo por cada crédito optativo de más, para no llenar la libre elección con optativas de poco aporte. Respeta las obligatorias, los prerrequisitos ("k de estas"), los requisitos de avance,
los créditos por agrupación y de libre elección y la carga por semestre. En el primer semestre exige además oferta y
horarios sin cruces. La formulación completa está en el anexo B del informe.
""")
code("""
from src.recomendador.servicio import cargar_contexto, recomendar
ctx = cargar_contexto(RAIZ)

def mostrar(plan_salida):
    print(plan_salida["justificacion"])
    print(f"\\nCobertura {plan_salida['cobertura']:.0%} · relevancia de las optativas "
          f"{plan_salida['relevancia_optativas'] * 100:.1f} · {plan_salida['horizonte_usado']} semestres · "
          f"solver {plan_salida['estado_solver']} en {plan_salida['segundos_solver']} s")
    filas = []
    for s in plan_salida["semestres"]:
        for a in s["asignaturas"]:
            filas.append({"semestre": f"{s['indice']}{'' if s['firme'] else ' (tentativo)'}", "asignatura": a["nombre"],
                          "créditos": a["creditos"], "tipología": a["tipologia"].replace("_", " "),
                          "grupo y horario": (f"g{a['grupo']}: {a['horario_texto']}" if a.get("grupo") else ""),
                          "relevancia ×100": ("" if a["obligatoria"] else round(a["relevancia_rol"] * 100, 1)),
                          "conceptos nuevos": ", ".join(etq.get(x, x) for x in a.get("competencias_nuevas", []))})
        if s["creditos_libre_eleccion_externos"]:
            filas.append({"semestre": str(s["indice"]), "asignatura": "Libre elección a escoger",
                          "créditos": s["creditos_libre_eleccion_externos"], "tipología": "libre elección"})
    return pd.DataFrame(filas).fillna("")

mostrar(recomendar(ctx, "ingeniero_de_datos", cursadas_hasta_semestre(plan, 6)))
""")

md("""
## 9. Recomendación interactiva

Elige un rol y hasta qué semestre de la malla sugerida tienes aprobadas las obligatorias. Es lo mismo que hace la
interfaz local (`streamlit run src/app/streamlit_app.py`), sin la grilla de horario.
""")
code("""
import ipywidgets as w
from IPython.display import display, clear_output
roles = cfg["roles_objetivo"]
w_rol = w.Dropdown(options=[(r.replace("_", " ").capitalize(), r) for r in roles], description="Rol")
w_sem = w.IntSlider(value=4, min=0, max=10, description="Semestre")
w_carga = w.IntSlider(value=18, min=10, max=24, description="Carga máx.")
salida = w.Output()

def actualizar(_=None):
    with salida:
        clear_output()
        display(mostrar(recomendar(ctx, w_rol.value, cursadas_hasta_semestre(plan, w_sem.value),
                                   carga_max_creditos=w_carga.value)))

for x in (w_rol, w_sem, w_carga):
    x.observe(actualizar, names="value")
display(w.HBox([w_rol, w_sem, w_carga]), salida)
actualizar()
""")

md("""
## 10. Validación con 10 casos y trazabilidad

Cada plan se verifica con reglas escritas aparte del modelo (`src/recomendador/verificar.py`). Cada corrida del
pipeline queda registrada en la tabla `corrida` de `data/copiloto.db`.
""")
code("""
r = subprocess.run([sys.executable, "scripts/validar_casos.py"], capture_output=True, text=True)
print(r.stdout[-2500:])
casos = json.load(open(f"data/validacion/casos_{cfg['periodo']}.json", encoding="utf-8"))
pd.DataFrame([{"caso": c["caso"], "rol": c["rol"], "avance": c["avance_semestre"], "H mín.": c["h_min"],
               "semestres": c["semestres"], "cobertura": round(c["cobertura"], 2),
               "relevancia ×100": round(c["plan"]["relevancia_optativas"] * 100, 1), "segundos": c["segundos"],
               "cumple todas las reglas": c["cumple"]} for c in casos])
""")

md("""
**Sensibilidad al rol.** El mismo estudiante (obligatorias hasta el semestre 5) pide un plan para cada rol, con el
término de relevancia y sin él (β = 0). Con el término, cada rol recibe optativas distintas y más relevantes.
""")
code("""
sens = json.load(open(f"data/validacion/sensibilidad_rol_{cfg['periodo']}.json", encoding="utf-8"))
con, sin = sens["variantes"]["con_especializacion"], sens["variantes"]["solo_cobertura"]
display(pd.DataFrame([{"rol": r, "3 optativas más relevantes": "; ".join(a["nombre"] for a in d["optativas"][:3]),
                       "relevancia con β": round(d["relevancia_optativas"] * 100, 1),
                       "relevancia con β = 0": round(sin["roles"][r]["relevancia_optativas"] * 100, 1)}
                      for r, d in con["roles"].items()]))
print(f"Jaccard medio entre roles: con β {con['jaccard_medio']:.2f}, con β = 0 {sin['jaccard_medio']:.2f} "
      f"({sum(v >= 0.999 for v in sin['jaccard'].values())} de {len(sin['jaccard'])} pares idénticos sin el término)")
""")
code("""
import sqlite3
con = sqlite3.connect(cfg["db_path"])
pd.read_sql("SELECT id, periodo, lote, etapas, fecha_inicio, version_catalogo, version_modelo, f1_micro, "
            "umbral_decision, umbral_similitud FROM corrida ORDER BY id DESC LIMIT 5", con)
""")

md("""
## 11. Repetir las etapas que necesitan red (opcional)

El notebook no las corre porque dependen de servicios externos y de tiempo. Para un periodo nuevo, sigue el runbook del
README (y el anexo I del informe):

| Etapa | Comando | Qué necesita |
|---|---|---|
| Oferta y contenidos del SIA | `python scripts/run_pipeline.py --etapa oferta --capturar` | Navegador Chromium (Playwright) y acceso al SIA |
| Vacantes | `python scripts/run_pipeline.py --etapa vacantes` | Acceso al SPE y a Get on Board |
| Etiquetado con Gemini | `python -m src.etiquetado.gemini --conjunto entrenamiento` | `GEMINI_API_KEY` en `.env` o, en Colab, en *Secretos* |

En Colab, la clave se guarda en el panel de **Secretos** (ícono de llave) con el nombre `GEMINI_API_KEY`, y se pasa al
entorno así, sin escribirla en el notebook:

```python
from google.colab import userdata
os.environ["GEMINI_API_KEY"] = userdata.get("GEMINI_API_KEY")
```

Después se regeneran las cifras y figuras del informe con `python scripts/informe_resultados.py` y
`python scripts/informe_anexos.py`.
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb["metadata"]["colab"] = {"provenance": [], "toc_visible": True}
nbf.write(nb, RAIZ / "notebooks/copiloto_end_to_end.ipynb")
print(RAIZ / "notebooks/copiloto_end_to_end.ipynb")
