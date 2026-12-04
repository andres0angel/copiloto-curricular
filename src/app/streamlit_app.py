"""Interfaz local del copiloto de ruta curricular (RF-17, §9.15).

Ejecutar desde la carpeta del proyecto:
    streamlit run src/app/streamlit_app.py

Solo lee artefactos ya construidos y resuelve el planificador: no raspa, no llama
a Gemini ni entrena (D-3, RNF-01). Cada cambio en las entradas recalcula el plan (RF-16).
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.recomendador.servicio import afinidad_rol, cargar_contexto, cursadas_hasta_semestre, recomendar  # noqa: E402
from src.scrapers.horario import NOMBRE_DIA  # noqa: E402

st.set_page_config(page_title="Copiloto de ruta curricular", page_icon="🧭", layout="wide")

NOMBRE_ROL = {
    "analista_de_datos": "Analista de datos",
    "desarrollador_backend": "Desarrollador backend",
    "ingeniero_de_datos": "Ingeniero de datos",
    "desarrollador_frontend": "Desarrollador frontend",
    "ingeniero_de_machine_learning": "Ingeniero de machine learning",
    "desarrollador_full_stack": "Desarrollador full stack",
}
TIPOLOGIA = {
    "fundamentacion_obligatoria": "Fund. obligatoria", "fundamentacion_optativa": "Fund. optativa",
    "disciplinar_obligatoria": "Disc. obligatoria", "disciplinar_optativa": "Disc. optativa",
    "trabajo_de_grado": "Trabajo de grado",
}


@st.cache_resource(show_spinner="Cargando datos del periodo…")
def contexto():
    return cargar_contexto(RAIZ)


@st.cache_resource
def nombres_herramientas() -> dict[str, str]:
    """Etiqueta legible de cada herramienta del catálogo ("etl" → "ETL y pipelines de datos")."""
    import yaml
    ruta = RAIZ / "data/catalogo/catalogo.yaml"
    if not ruta.exists():
        return {}
    cat = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    return {k: v.get("etiqueta", k) for k, v in cat.items() if isinstance(v, dict)}


@st.cache_data(show_spinner="Calculando la ruta óptima…", max_entries=64)
def resolver(rol: str, cursadas: tuple[str, ...], libre: int, carga_max: int, extra: int, cupos: bool,
             sia: tuple[tuple[str, int], ...] = ()):
    return recomendar(contexto(), rol, set(cursadas), libre, creditos_sia=dict(sia) or None,
                      carga_max_creditos=carga_max, horizonte_extra=extra, exigir_cupos=cupos)


def opciones_cursadas(ctx) -> tuple[list[str], dict[str, str]]:
    plan = ctx.plan
    orden = sorted(plan.asignaturas.values(),
                   key=lambda a: (not a.obligatoria, a.semestre_sugerido or 99, a.agrupacion, a.nombre))
    etiquetas = {a.codigo: f"{a.nombre} · {a.codigo} · {a.creditos} cr"
                 + (f" · sem. {a.semestre_sugerido}" if a.semestre_sugerido else " · optativa") for a in orden}
    return [a.codigo for a in orden], etiquetas


def grilla_horario(semestre: dict) -> pd.DataFrame | None:
    filas = []
    for a in semestre["asignaturas"]:
        for b in a.get("bloques", []):
            filas.append((b["dia"], b["inicio"], b["fin"], a["nombre"], a.get("grupo", "")))
    if not filas:
        return None
    horas = range(min(f[1] for f in filas) // 60, (max(f[2] for f in filas) + 59) // 60)
    dias = sorted({f[0] for f in filas} | {1, 2, 3, 4, 5})
    tabla = pd.DataFrame("", index=[f"{h:02d}:00" for h in horas], columns=[NOMBRE_DIA[d] for d in dias])
    for dia, ini, fin, nombre, grupo in filas:
        for h in range(ini // 60, (fin + 59) // 60):
            celda = f"{nombre} (g{grupo})"
            actual = tabla.at[f"{h:02d}:00", NOMBRE_DIA[dia]]
            tabla.at[f"{h:02d}:00", NOMBRE_DIA[dia]] = f"{actual} / {celda}" if actual else celda
    return tabla


def barras(df: pd.DataFrame, x: str, y: str, color: str | None = None, titulo_x: str | None = None):
    """Barras horizontales ordenadas de mayor a menor, con la etiqueta completa y el valor en porcentaje."""
    enc = {"x": alt.X(f"{x}:Q", title=titulo_x or x, axis=alt.Axis(format="%", grid=True)),
           "y": alt.Y(f"{y}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=340, labelOverlap=False)),
           "tooltip": [alt.Tooltip(f"{y}:N"), alt.Tooltip(f"{x}:Q", format=".1%")]}
    if color:
        enc["color"] = alt.Color(f"{color}:N", title=None, legend=alt.Legend(orient="top"),
                                 scale=alt.Scale(domain=["Cubierto", "Falta"], range=["#2a78d6", "#eb6834"]))
        enc["tooltip"].append(alt.Tooltip(f"{color}:N"))
    else:
        enc["color"] = alt.value("#2a78d6")
    grafico = alt.Chart(df).mark_bar(cornerRadiusEnd=2, height={"band": 0.75}).encode(**enc)
    return grafico.properties(height=max(140, 30 * len(df)))


@st.cache_data(max_entries=16)
def afinidad(rol: str) -> dict[str, tuple[float, list[str]]]:
    """Afinidad 0–100 de cada asignatura del plan con el rol y los conceptos que la explican (ver servicio.afinidad_rol)."""
    return afinidad_rol(contexto(), rol)


def texto_afinidad(v: tuple[float, list[str]] | None) -> str:
    if not v or v[0] < 0.5:
        return "0 · no enseña lo que pide el rol"
    return f"{v[0]:.0f} · " + ", ".join(v[1][:3])


def main() -> None:
    ctx = contexto()
    etiq = {c: v["etiqueta"] for c, v in ctx.conceptos["conceptos"].items()}
    st.title("🧭 Copiloto de ruta curricular")
    st.caption("Ingeniería de Sistemas e Informática · Facultad de Minas · UNAL Medellín · "
               f"oferta {ctx.fuentes['periodo']} (capturada el {ctx.fuentes['fecha_captura_oferta']}) · "
               f"vacantes del lote {ctx.fuentes['lote']}. Es un apoyo para decidir: no reemplaza la asesoría académica.")

    with st.sidebar:
        st.header("Tu perfil")
        rol = st.selectbox("Rol objetivo", list(NOMBRE_ROL), format_func=NOMBRE_ROL.get)
        minimo = int(ctx.cfg["vacantes"]["minimo_por_rol"])
        if ctx.total_rol.get(rol, 0) < minimo:
            st.warning(f"Este rol tiene {ctx.total_rol.get(rol, 0)} vacantes en el lote, menos que el mínimo de {minimo}: "
                       "su perfil de competencias es menos estable que el de los demás roles.")
        st.subheader("Tu avance")
        semestre = st.slider("Marcar las obligatorias de la malla sugerida hasta el semestre", 0, 10, 0,
                             help="Atajo para empezar; luego ajusta la lista materia por materia.")
        codigos, etiquetas_c = opciones_cursadas(ctx)
        por_defecto = sorted(cursadas_hasta_semestre(ctx.plan, semestre))
        cursadas = st.multiselect("Asignaturas aprobadas", codigos, default=por_defecto,
                                  format_func=etiquetas_c.get, key=f"cursadas_{semestre}",
                                  placeholder="Busca por nombre o código…")
        with st.expander("Resumen de créditos del SIA (opcional)", expanded=False):
            usar_sia = st.toggle("Usar mi resumen del SIA", False,
                                 help="Copia la columna APROBADOS de tu historia académica. Si planeas desde el "
                                      "próximo semestre, suma lo inscrito que esperas aprobar.")
            sia_fo = st.number_input("Fund. optativa aprobados (de 16)", 0, 16, 0, disabled=not usar_sia)
            sia_do = st.number_input("Disc. optativa aprobados (de 22)", 0, 22, 0, disabled=not usar_sia)
            sia_le = st.number_input("Libre elección aprobados (de 32)", 0, 32, 0, disabled=not usar_sia)
            st.caption("Las obligatorias se toman de las asignaturas marcadas arriba: márcalas también.")
        sia = (("disciplinar_optativa", int(sia_do)), ("fundamentacion_optativa", int(sia_fo)),
               ("libre_eleccion", int(sia_le))) if usar_sia else ()
        libre = 0 if usar_sia else st.number_input("Créditos de libre elección aprobados (cursos fuera del plan)", 0, 60, 0)
        st.subheader("Preferencias")
        carga_max = st.slider("Créditos máximos por semestre", 10, 24,
                              int(ctx.cfg["planificador"]["carga_max_creditos"]))
        extra = st.slider("Semestres de holgura sobre el mínimo", 0, 2, int(ctx.cfg["planificador"]["horizonte_extra"]))
        cupos = st.toggle("Exigir cupos disponibles (dato de mitad del periodo)", False)

    try:
        out = resolver(rol, tuple(sorted(cursadas)), int(libre), carga_max, extra, cupos, sia)
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo calcular un plan con estas entradas: {e}")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Semestres mínimos (H_min)", out["h_min"])
    c2.metric("Semestres del plan", out["horizonte_usado"])
    c3.metric("Cobertura del rol", f"{out['cobertura']:.0%}",
              help="Peso de los conceptos del rol que tu ruta toca al menos una vez, sobre el total curricular. "
                   "Las obligatorias ya tocan casi todos; lo que distingue a las optativas es su afinidad con el rol.")
    c4.metric("Vacantes analizadas del rol", out["fuentes"]["vacantes_del_rol"])
    if out["relajaciones"]:
        st.warning("Para encontrar un plan se relajó: " + "; ".join(out["relajaciones"]))
    st.info(out["justificacion"])
    afin = afinidad(rol)
    en_ruta = {a["codigo"] for se in out["semestres"] for a in se["asignaturas"]}
    aprobadas = set(cursadas)
    candidatas_libre = [ctx.plan.asignaturas[i].nombre for i, v in sorted(afin.items(), key=lambda x: -x[1][0])
                        if i not in en_ruta and i not in aprobadas and not ctx.plan.asignaturas[i].obligatoria
                        and ctx.plan.asignaturas[i].programada and v[0] >= 0.5][:3]

    t_plan, t_horario, t_cob, t_mercado, t_sup = st.tabs(
        ["Plan por semestre", "Horario del primer semestre", "Cobertura", "Qué pide el mercado", "Supuestos y fuentes"])

    with t_plan:
        for s in out["semestres"]:
            etiqueta = "**firme**" if s["firme"] else "*tentativo*"
            with st.expander(f"Semestre {s['indice']} — {s['creditos']} créditos — {etiqueta}", expanded=s["firme"]):
                if not s["firme"]:
                    st.caption("Tentativo: asume que la oferta se mantiene; no se validan horarios.")
                filas = [{"Asignatura": a["nombre"], "Código": a["codigo"], "Créditos": a["creditos"],
                          "Tipología": TIPOLOGIA.get(a["tipologia"], a["tipologia"]),
                          "Afinidad con el rol": texto_afinidad(afin.get(a["codigo"])),
                          **({"Grupo": a.get("grupo", ""), "Horario": a.get("horario_texto", ""),
                              "Docente": a.get("docente", "")} if s["firme"] else {}),
                          "Por qué": a["justificacion"]} for a in s["asignaturas"]]
                if s["creditos_libre_eleccion_externos"]:
                    bl = s["bloques_libre_eleccion"]
                    detalle = (f"{len(bl)} materia de {bl[0]} créditos" if len(bl) == 1 else
                               f"{len(bl)} materias ({' + '.join(map(str, bl))} créditos)")
                    filas.append({"Asignatura": f"Libre elección a tu escogencia: {detalle}", "Código": "LE",
                                  "Créditos": s["creditos_libre_eleccion_externos"], "Tipología": "Libre elección",
                                  "Afinidad con el rol": ("Sugeridas: " + "; ".join(candidatas_libre))
                                  if candidatas_libre else "La eliges tú",
                                  **({"Grupo": "", "Horario": "", "Docente": ""} if s["firme"] else {}),
                                  "Por qué": "Créditos de libre elección que exige el plan. Puedes tomar optativas "
                                             "del plan afines al rol o cursos de otros programas."})
                st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
        st.caption("Afinidad con el rol: 100 es la asignatura del plan que más enseña de lo que piden las vacantes del "
                   "rol; al lado, los conceptos del rol que enseña. 0 = ningún concepto del rol supera el umbral del "
                   "vínculo asignatura–concepto, calibrado con juicios a mano.")

    with t_horario:
        primero = out["semestres"][0] if out["semestres"] else None
        tabla = grilla_horario(primero) if primero else None
        if tabla is None:
            st.write("El primer semestre no tiene asignaturas con horario publicado.")
        else:
            st.dataframe(tabla, width="stretch", height=min(40 + 35 * len(tabla), 700))
            st.caption("Grupos de la oferta capturada en el SIA. Verifica en el SIA antes de inscribir.")

    with t_cob:
        pesos = {c: w for c, w in contexto().pesos_rol[rol].items() if w > 0}
        curric = {c for c, v in ctx.conceptos["conceptos"].items() if v["curricular"]}
        filas = []
        for c, w in sorted(pesos.items(), key=lambda x: -x[1]):
            if c not in curric:
                continue
            estado = "Cubierto" if c in out["competencias_cubiertas"] else "Falta"
            filas.append({"Concepto": etiq[c], "Peso en el rol": w, "Estado": estado})
        df = pd.DataFrame(filas)
        st.caption("Peso de cada concepto en el rol: qué tan seguido lo piden sus vacantes, normalizado para que los pesos "
                   "sumen 100 %. Cubierto = alguna asignatura de tu ruta, aprobada o planeada, lo enseña.")
        st.altair_chart(barras(df, "Peso en el rol", "Concepto", color="Estado"), width="stretch")
        if out["competencias_faltantes"]:
            st.subheader("Lo que tu ruta no cubre")
            for f in out["competencias_faltantes"]:
                st.markdown(f"- **{f['etiqueta']}** ({f['peso']:.1%} del peso): {f['motivo']}")
        st.subheader("Optativas más afines al rol")
        top = sorted(((i, v) for i, v in afin.items() if not ctx.plan.asignaturas[i].obligatoria),
                     key=lambda x: -x[1][0])[:12]
        st.dataframe(pd.DataFrame([{"Asignatura": ctx.plan.asignaturas[i].nombre, "Código": i,
                                    "Créditos": ctx.plan.asignaturas[i].creditos, "Afinidad": round(v[0]),
                                    "Enseña": ", ".join(v[1][:3]),
                                    "En tu ruta": "Ya aprobada" if i in aprobadas else ("Sí" if i in en_ruta else "No")}
                                   for i, v in top]),
                     hide_index=True, width="stretch", height=36 * (len(top) + 1) + 4,
                     column_config={"Afinidad": st.column_config.ProgressColumn("Afinidad", min_value=0, max_value=100,
                                                                                format="%d")})
        st.caption("Si una muy afín no está en tu ruta, suele ser porque sus prerrequisitos no alcanzan a tiempo o porque "
                   "los créditos optativos se llenan con otras más afines. Puedes tomarla como libre elección.")
        st.subheader("Pedidos por el mercado, fuera del plan de estudios")
        for f in out["no_curriculares"]:
            st.markdown(f"- **{f['etiqueta']}**: lo pide el {f['frecuencia']:.0%} de las vacantes del rol.")

    with t_mercado:
        f = ctx.frecuencia_rol[rol]
        top = sorted(f.items(), key=lambda x: -x[1])[:15]
        st.altair_chart(barras(pd.DataFrame({"Concepto": [etiq[c] for c, _ in top], "Vacantes que lo piden": [v for _, v in top]}),
                               "Vacantes que lo piden", "Concepto", titulo_x="Fracción de las vacantes del rol que lo piden"),
                        width="stretch")
        hs = ctx.herramientas_rol.get(rol, [])[:15]
        if hs:
            nh = nombres_herramientas()
            st.caption("Herramientas más mencionadas: " + "; ".join(f"{nh.get(h, h)} ({v:.0%})" for h, v in hs))
        st.subheader("Asignaturas compuerta pendientes")
        st.caption("Las que más asignaturas desbloquean: atrasarlas alarga la carrera.")
        st.table(pd.DataFrame(out["compuertas_pendientes"], columns=["Código", "Asignatura", "Asignaturas que desbloquea"]))

    with t_sup:
        for s in out["supuestos"]:
            st.markdown(f"- {s}")
        fu = out["fuentes"]
        st.markdown(f"- Vínculo asignatura–concepto: umbral {fu['umbral_vinculo']}.")
        st.markdown(f"- Vacantes capturadas hasta el {fu['fecha_captura_vacantes']} (lote {fu['lote']}); "
                    f"oferta y contenidos del SIA del {fu['fecha_captura_oferta']} (periodo {fu['periodo']}).")
        st.markdown(f"- Solver: {out['estado_solver']} en {out['segundos_solver']} s.")
        st.markdown("Fuentes: malla publicada por la Facultad de Minas, Buscador de cursos del SIA, "
                    "Servicio Público de Empleo y Get on Board. Detalle en `docs/fuentes_de_datos.md`.")


main()
