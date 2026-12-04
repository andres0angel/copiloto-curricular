# Manual técnico

Para quien vaya a mantener o extender el copiloto de ruta curricular. Complementa la especificación técnica (`ESPECIFICACION_TECNICA_v2.md`) con lo que efectivamente se construyó. Las decisiones con su evidencia están en [`decisiones.md`](decisiones.md) y las fuentes en [`fuentes_de_datos.md`](fuentes_de_datos.md).

## 1. Arquitectura

El sistema separa dos tiempos (§4.1 de la especificación):

- **Construcción** (offline, una vez por periodo). Raspa, etiqueta, entrena, evalúa y calcula el mapa de mercado y el vínculo. Produce artefactos en `data/` y los carga en `data/copiloto.db`.
- **Consulta** (online, en la interfaz). Lee los artefactos, arma el modelo de optimización y lo resuelve. No usa red, ni Gemini, ni entrenamiento.

```mermaid
flowchart LR
  subgraph Construcción
    PDF[PDF de la malla] --> MS[malla_scraper] --> PS[plan_sistemas.csv + topes.yaml]
    SIA[Buscador de cursos SIA] --> SS[sia.py] --> OF[contenidos / grupos / prerrequisitos]
    PS & OF --> PV[plan_vigente.py] --> PVC[plan_vigente_periodo.csv]
    SPE[Servicio Público de Empleo] & GOB[Get on Board] --> VS[vacantes.py] --> V[vacantes_lote.csv]
    V --> CAT[catálogo: herramientas → conceptos]
    V --> PART[partición prueba/entrenamiento]
    PART --> MAN[etiquetado manual de la prueba]
    PART --> GEM[etiquetado Gemini del entrenamiento]
    GEM & V --> ENT[entrenar.py: embeddings + LR]
    ENT & MAN --> EVA[evaluar.py: gate F1]
    ENT & V --> MER[mapa.py: rol × concepto]
    PVC & OF --> VIN[vincular.py: asignatura × concepto]
    PVC & OF & MER & VIN --> DB[(copiloto.db)]
  end
  subgraph Consulta
    UI[Streamlit] --> SRV[servicio.py] --> PLN[planificador.py · CP-SAT]
    PVC & OF & MER & VIN --> SRV
    PLN --> OUT[plan por semestre + horario + justificación]
  end
```

Por qué importa la separación: la consulta es rápida (menos de 10 s), reproducible y sin dependencias externas (RNF-01). Todo lo costoso o externo queda en la construcción y deja rastro en la tabla `corrida`.

## 2. Módulos

| Módulo | Responsabilidad | Entradas | Salidas |
|---|---|---|---|
| `src/scrapers/base.py` | Interfaz común de raspadores; sesión HTTP con reintentos y certificados del sistema | — | — |
| `src/scrapers/malla_scraper.py` | Extrae la malla del PDF con coordenadas y la valida contra sus propios totales | PDF | `plan_sistemas.csv`, `topes.yaml`, reporte |
| `src/scrapers/sia.py` | Captura (Playwright) y procesa el Buscador de cursos | crudos JSON | `contenidos_`, `grupos_`, `prerrequisitos_sia_<periodo>.csv` |
| `src/scrapers/horario.py` | Texto de franja → bloque (día, minutos); cruces | "MARTES de 12:00 a 14:00." | `Bloque` |
| `src/scrapers/vacantes*.py` | SPE (exportación CSV) y Get on Board (API pública) | red | crudos por fecha |
| `src/vacantes/` | Limpieza, normalización, roles por título, consolidación y deduplicación; oculta correos y teléfonos de quien recluta (`ocultar_contactos`) después de deduplicar | crudos | `vacantes_<lote>.csv` |
| `src/catalogo/` | Frecuencias de candidatas, aprobación del catálogo, conceptos | vacantes, decisiones | `catalogo.yaml`, `conceptos.yaml` |
| `src/etiquetado/` | Partición congelada, página de etiquetado manual, exportación, Gemini | vacantes | particiones y etiquetas |
| `src/modelo/` | Embeddings ONNX, entrenamiento, predicción, evaluación | etiquetas, vacantes | `clasificador_<lote>.joblib`, `evaluacion_<lote>.json` |
| `src/mercado/mapa.py` | Frecuencia y peso de cada concepto por rol | modelo, vacantes con rol | `rol_concepto_<lote>.csv` |
| `src/vinculo/vincular.py` | Similitud asignatura–concepto, muestra y calibración del umbral | plan vigente, conceptos | `asignatura_concepto_<periodo>.csv` |
| `src/malla/plan_vigente.py` | Une la malla publicada con lo que aplica el SIA (D16) | malla, SIA | `plan_vigente_<periodo>.csv` |
| `src/malla/rutas.py` | Grafo, compuertas, elegibles, H_min | plan vigente | — |
| `src/recomendador/` | Créditos pendientes, planificador CP-SAT, verificador independiente, servicio | todo lo anterior | plan (contrato §8) |
| `src/db/` | Esquema SQLite y carga acumulativa por periodo y lote | artefactos | `copiloto.db` |
| `src/app/streamlit_app.py` | Interfaz local | servicio | — |
| `scripts/run_pipeline.py` | Orquestador con `--etapa` y registro de corrida | `config.yaml` | — |
| `scripts/validar_casos.py` | Los 10 casos con verificación automática | servicio | `docs/validacion_casos.md` |

Contratos principales:

- `servicio.recomendar(ctx, rol, cursadas, libre_externos, **ajustes) -> dict` devuelve el contrato §8 de la especificación, con estos campos adicionales: `competencias_nuevas` por asignatura, `relajaciones`, `no_curriculares`, `compuertas_pendientes` y `fuentes`.
- `verificar.verificar(plan, salida, cursadas, cfg) -> {regla: [violaciones]}` es independiente del solver.
- `Clasificador(raiz, cfg, lote).predecir(textos) -> list[set[str]]`.

## 3. Datos

### 3.1 Archivos

Todo archivo de datos lleva `periodo` (oferta académica) o `lote` (captura de vacantes) en el nombre. Los crudos se guardan antes de procesar: `data/raw/malla/`, `data/raw/sia/<periodo>/` y `data/raw/vacantes/<lote>/<fecha>/`.

### 3.2 Diccionario de la base (`src/db/schema.sql`)

| Tabla | Clave | Columnas | Significado |
|---|---|---|---|
| `asignatura` | (codigo, periodo) | nombre, creditos, tipologia, agrupacion, componente, obligatoria, semestre_sugerido, requisito_avance, en_malla, en_sia, plan_codigo | Plan vigente en ese periodo |
| `prerrequisito` | (asignatura_codigo, periodo, condicion, prereq_codigo) | tipo, k, fuente | Condición "k de estas": tipo M = antes; E/O/Y = antes o a la vez |
| `contenido` | (asignatura_codigo, periodo) | texto, programada, fecha_captura | Descripción del SIA |
| `grupo` | (asignatura_codigo, periodo, numero) | etiqueta, docente, cupos_disponibles, habilitado, motivo, fecha_captura | Grupos del periodo |
| `bloque_horario` | (asignatura_codigo, periodo, numero, dia, hora_inicio) | hora_fin | Franjas en minutos desde las 00:00 |
| `rol` | nombre | — | Roles objetivo |
| `competencia` | (nombre, version) | etiqueta, area, curricular, descripcion | Conceptos por versión del catálogo |
| `herramienta` | (nombre, version) | etiqueta, concepto | Nivel 2 del catálogo |
| `vacante` | (vid, lote) | fuente, url, titulo_raw, rol, texto, hash_texto, fecha_captura, split | Vacantes por lote |
| `vacante_competencia` | (vid, lote, competencia, origen) | — | Etiquetas: gemini, manual, manual_revisada, modelo, patrones |
| `rol_competencia` | (rol, competencia, lote) | n_vacantes, total_rol, frecuencia, peso | Mapa de mercado |
| `asignatura_competencia` | (asignatura_codigo, competencia, periodo) | score, cubre | Vínculo |
| `corrida` | id | periodo, lote, etapas, fechas, versiones de catálogo, modelo y plan, n_vacantes, f1_micro, umbrales, notas | Trazabilidad (RF-20) |

Cada carga borra solo las filas de su periodo o lote: `DELETE ... WHERE periodo = ?`. Las corridas anteriores conviven con la nueva, y hay una prueba automática que lo comprueba.

## 4. Modelo de clasificación

- **Catálogo** (D14): 23 conceptos que agrupan 74 herramientas. Cada herramienta pertenece a un solo concepto, y `src/catalogo/conceptos.py` lo valida. El campo `se_marca` de cada concepto es el criterio común para el etiquetado manual y para Gemini.
- **Partición** (D6): 200 vacantes de prueba, estratificadas por rol y por fuente, congeladas por `vid`. Se presentan en un orden balanceado, así que cualquier prefijo es representativo. Andrés etiquetó las primeras 100.
- **Etiquetado con Gemini** (`src/etiquetado/gemini.py`):
  - 30 avisos por petición, con salida estructurada en la que los conceptos están restringidos por `enum` a los slugs del catálogo.
  - Modelo y alternativas en `config.yaml` (D5). Si un modelo da 404, se satura (tres 503 seguidos) o agota su cuota del día, se pasa al siguiente; cada etiqueta guarda el modelo que la produjo.
  - Temperatura 1,0 en los modelos 3.x (recomendación de Google) y razonamiento bajo.
  - Reintentos con espera creciente ante 429 y 5xx, y límite de 240 s por petición. Si Google rechaza la clave por el SDK, se reintenta por REST con `x-goog-api-key` (claves «AQ.»). Los errores quedan en `data/etiquetado/gemini_error.log`, sin la clave.
  - Punto de control JSONL por vacante. Las vacantes de prueba se etiquetan en un archivo aparte y forman la referencia de prueba (D19); nunca entran al entrenamiento.
  - El prompt se arma con la sección "Reglas" de `docs/guia_etiquetado.md` y los criterios de `conceptos.yaml` (anexo C).
- **Representación:** el modelo multilingüe `paraphrase-multilingual-MiniLM-L12-v2` en ONNX cuantizado, que corre en CPU sin PyTorch. Admite 128 tokens, así que los textos largos se parten en ventanas y se promedian, ponderando por tokens. Los embeddings se guardan en caché por hash del texto y del modelo.
- **Representación del clasificador** (D20): embeddings concatenados con TF-IDF de palabras y bigramas (`clasificador.representacion`). Cada entrenamiento repite la ablación en validación (solo embeddings, solo TF-IDF, ambos) y la deja en `data/models/clasificador_<lote>.json`.
- **Clasificador:** `OneVsRestClassifier(LogisticRegression(class_weight="balanced", C=16))`.
  - Se descartan los conceptos con menos de 5 positivos.
  - El umbral global se elige en validación (15 %), maximizando el F1 micro (D7).
  - Al final se reentrena con entrenamiento y validación juntos.
- **Evaluación** (`src/modelo/evaluar.py`):
  - Referencia: la de Gemini revisada a mano por muestreo (D19); la primera pasada humana se reporta aparte.
  - Compara tres sistemas: el clasificador, la línea base de patrones y Gemini (este último solo contra la primera pasada, porque la referencia parte de sus etiquetas).
  - Reporta P/R/F1 micro y macro con IC bootstrap al 95 % (2 000 réplicas), el resultado por concepto y por rol, y la curva precisión–cobertura.
  - Si existe la referencia revisada, también informa el resultado contra la primera pasada.

## 5. Vínculo asignatura–concepto

`score = coseno(emb(asignatura), emb(concepto)) − media_asignaturas(coseno(·, emb(concepto)))`: la similitud se centra por concepto (`vinculo.escala: "centrada"`, D8), porque el nivel de la similitud cruda cambia mucho de un concepto a otro. Se descartó el z-score: obliga a que todo concepto tenga asignaturas vinculadas. Los textos se construyen así:
- **Asignatura:** nombre + descripción del SIA. Si la descripción tiene menos de 200 caracteres, se agrega la agrupación.
- **Concepto:** etiqueta + `descripcion` (escrita con vocabulario de programa de curso) + herramientas de ejemplo.

`cubre = score ≥ umbral`. El umbral se calibra con pares de la zona de decisión que se juzgan a ciegas, en tandas de 20:
- `python -m src.vinculo.vincular --muestra` toma la primera tanda: 16 pares del 15 % superior de similitud, en cuatro estratos, y 4 de control de los percentiles 70–85;
- `python -m src.vinculo.vincular --ampliar 20` agrega otra tanda de pares con puntaje entre 0,04 y 0,30, donde suele quedar el umbral (semilla 43, sin repetir pares);
- `python -m src.vinculo.vincular --calibrar DIR` elige el umbral que maximiza el F1 de todos los pares juzgados. Exige al menos 12 juicios útiles; los "no sé" se excluyen.

En 2026-2 se juzgaron 40 pares (35 útiles): umbral 0,119, F1 0,84, 188 vínculos, 52 de 88 asignaturas vinculadas. Con los patrones del catálogo (D23, `vinculo.usar_patrones`), 207 vínculos, 60 asignaturas y F1 0,87 contra los mismos juicios. Al calibrar, los puntajes de los pares juzgados se recalculan con la escala vigente, y el archivo de calibración guarda el modelo y la escala con que se hizo; si cualquiera de los dos cambia, el sistema vuelve al umbral inicial y lo declara. Los conceptos no curriculares (inglés, ofimática) no se vinculan.

## 5.1 Revisión por muestreo y calibración: flujo completo

Las dos tareas humanas se hacen en una sola página (`src/etiquetado/plantilla_revision.html`), con un máximo de 30 preguntas:

1. `python -m src.vinculo.vincular --muestra` escribe los 20 pares en `data/vinculo/muestra_calibracion_<periodo>.json` (`--ampliar 20` agrega una tanda más al mismo archivo).
2. `python -m src.etiquetado.revision` arma `data/etiquetado/revision_<lote>.html`. Contiene los desacuerdos humano–Gemini tomados al azar (`vinculo.n_muestra_revision`, 20 en 2026-2; con n = 20 la muestra incluye la de n = 10, así que una segunda tanda no repite preguntas) y los pares de calibración.
3. La página se publica como artefacto privado con almacenamiento (colecciones `revision` y `calibracion`). La persona responde con un toque o una tecla, y cada respuesta se guarda sola.
4. Las respuestas se exportan como un JSON por documento:
   - `revision` a `data/etiquetado/revision_respuestas/`;
   - `calibracion` a `data/vinculo/juicios/`.
5. `python -m src.etiquetado.revision --aplicar data/etiquetado/revision_respuestas` escribe la referencia (`etiquetas_referencia_revisada_<lote>.csv`) y el resumen con los aciertos de Gemini (`revision_resumen_<lote>.json`).
6. `python -m src.vinculo.vincular --calibrar data/vinculo/juicios` escribe `data/vinculo/calibracion_<periodo>.json` y recalcula el vínculo.
7. `python scripts/run_pipeline.py --etapa evaluar --etapa vinculo --etapa base` y `python scripts/validar_casos.py`.

Las respuestas exportadas se versionan, así que los pasos 5 a 7 son reproducibles sin la página.

## 5.2 Notebook y Colab

`notebooks/copiloto_end_to_end.ipynb` se genera con `python notebooks/generar_notebook.py`, de modo que su contenido está versionado como código. Detecta si corre en Colab y en ese caso obtiene el proyecto (de GitHub o de un `.zip`), instala dependencias y descarga los embeddings; después corre `run_pipeline.py --todas` y muestra cada resultado. Guía paso a paso: [`guia_colab.md`](guia_colab.md).

## 5.3 Informe

Los capítulos están en `docs/informe/*.md`. Los que dependen de datos se generan:
- `scripts/informe_resultados.py` escribe el capítulo 7 y sus figuras;
- `scripts/informe_anexos.py` escribe los anexos A, C, D, F, H e I. El anexo B (formulación) está escrito a mano en `anexo_b_formulacion.md`.

`scripts/construir_informe.py` compila todo a PDF con pandoc y XeLaTeX. Antes de compilar convierte las leyendas `*Tabla X.Y.*` y `*Figura X.Y.*` en leyendas reales, para que entren en los índices, y lista los marcadores ⟨…⟩ que quedan pendientes. La portada sale de `docs/informe/metadatos.yaml`.

## 6. Formulación del planificador

`src/recomendador/planificador.py`, resuelto con OR-Tools CP-SAT.

**Conjuntos.**
- `P`: asignaturas pendientes del plan vigente. Se excluyen las que el SIA ya no asocia al plan y las modalidades alternativas de trabajo de grado.
- `P_obl ⊆ P`: obligatorias pendientes.
- `P_ele`: optativas.
- `T = {1..H}`, con `H = H_min + horizonte_extra`.
- `C`: conceptos curriculares con peso > 0 en el rol.
- `K_i`: grupos habilitados de i en el periodo 1.

**Parámetros.**
- `cr_i`: créditos.
- `w_c`: peso del concepto en el rol, normalizado sobre los curriculares.
- `a_ic`: 1 si i cubre c.
- `cov0_c`: 1 si c ya está cubierto por lo aprobado.
- `R_g`: créditos optativos pendientes de la agrupación g.
- `R_LE`: créditos de libre elección pendientes.
- `Lmax`, `Lmin`: carga máxima y mínima.
- `E_k`: créditos exigidos del componente k.
- Condiciones de prerrequisito `(tipo, k, A)`.
- `λ`: penalización por periodo.
- `s_ic`, `θ`: similitud centrada asignatura–concepto y umbral calibrado del vínculo.
- `r_i = Σ_c w_c (s_ic − θ)⁺`: relevancia de la optativa i para el rol (D21). La calcula `servicio.relevancia_rol` a partir del campo `margen` del contexto, que guarda `score − umbral` de cada par vinculado.
- `β` (`peso_especializacion`, 1,0) y `ρ` (`relevancia_minima_libre`, 0,25); `μ = β ρ max_i (r_i / cr_i)`.

**Variables.**
- `x_it ∈ {0,1}`: i se cursa en el periodo t.
- `le_t ∈ ℤ≥0`: créditos de libre elección fuera del plan en t.
- `u_t ∈ {0,1}`: el periodo t se usa.
- `y_c ∈ {0,1}`: c queda cubierto.
- `g_ik ∈ {0,1}`: se elige el grupo k de i (solo t = 1).

**Restricciones.**

| # | Restricción | Interpretación |
|---|---|---|
| R1 | Σ_t x_it = 1, ∀ i ∈ P_obl | Toda obligatoria pendiente se cursa una vez |
| R2 | Σ_t x_it ≤ 1, ∀ i ∈ P_ele | Cada optativa, a lo sumo una vez |
| R3 | Σ_i cr_i x_it + le_t ≤ Lmax · u_t | Carga máxima; un periodo sin usar va vacío |
| R4 | Σ_i cr_i x_it + le_t ≥ Lmin si u_{t+1} = 1 | Carga mínima salvo en el último periodo (Acuerdo 008/2008, art. 10) |
| R5 | u_t ≥ u_{t+1} | Periodos en orden, sin huecos |
| R6 | Σ_{p∈A∖cursadas} Σ_{s<t (M) o s≤t (E/O/Y)} x_ps ≥ (k − \|A ∩ cursadas\|) · x_it | Prerrequisitos "k de estas" |
| R7 | Σ_{i∈g} cr_i Σ_t x_it ≥ R_g; Σ_t le_t + excedente ≥ R_LE; Σ_t le_t + excedente ≤ R_LE + holgura | Créditos optativos y de libre elección; el excedente optativo cuenta como libre elección (D17) |
| R7b | créditos del componente k aprobados antes de t ≥ frac · E_k · x_it | Requisito de avance (Proyecto Integrado, Trabajo de Grado) |
| R8 | y_c ≤ cov0_c + Σ_i a_ic Σ_t x_it | Un concepto cuenta solo si alguna asignatura elegida lo cubre |
| R9 | x_i1 = 0 si i no está programada o no tiene grupos habilitados | Oferta del periodo 1 |
| R10 | Σ_k g_ik = x_i1 | Un grupo por asignatura inscrita en el periodo 1 |
| R11 | g_ik + g_jl ≤ 1 para cada par de grupos que se cruzan | Sin cruces de horario; los cruces se precalculan |
| R12 | g_ik = 0 si no hay cupos (solo con `exigir_cupos`) | D15 |
| TG | x_TG,t ⇒ ¬u_{t+1} | El trabajo de grado cierra la carrera (D18) |

**Objetivo lexicográfico (D18).**
1. Primero se maximiza `Σ_c w_c y_c + β Σ_{i∈P_ele} r_i Σ_t x_it − μ Σ_g exc_g − λ Σ_t u_t − ε Σ_{i no ofertada} Σ_t x_it`. El segundo término (D21) distingue entre optativas cuando la cobertura ya está saturada; el tercero cobra cada crédito optativo por encima de lo exigido, para que la libre elección se use en optativas del plan solo si son muy relevantes.
2. Con ese valor fijo, se minimizan los desempates: `10 Σ_{i∈P_ele} cr_i Σ_t x_it` (optativas sin aporte) + `Σ 2(t−1) cr_i (1 + desbloquea_i) x_it` (adelantar compuertas) + `Σ (t−1) le_t` + incomodidad de las franjas.

Los pesos se escalan a enteros (×10 000).

**Salida.** Además del contrato §8 de la especificación, cada asignatura trae `relevancia_rol` y `competencias_especializa`, y el plan trae `relevancia_optativas`. La interfaz muestra la relevancia reescalada a una "afinidad" de 0 a 100, donde 100 es la optativa del plan más afín al rol (`streamlit_app.afinidad`); las optativas que el SIA ya no asocia al plan no entran en esa escala (D16).

**Sensibilidad al rol.** `scripts/validar_casos.py` resuelve, además de los diez casos, el mismo estudiante para los seis roles con β de la configuración y con β = 0, y guarda los conjuntos de optativas, su índice de Jaccard y la relevancia cruzada en `data/validacion/sensibilidad_rol_<periodo>.json`. Es la prueba de regresión de D21: si un cambio en el vínculo o en el objetivo hace que las rutas dejen de cambiar con el rol, se ve ahí.

**Infactibilidad.** Se relaja en cascada: primero sin R4, luego H+1, H+2 y H+3, y por último sin R9. La salida informa qué se relajó.

**Determinismo.** Un hilo, semilla 42 y límites de tiempo deterministas: el mismo caso da el mismo plan en cualquier equipo.

## 7. Guías de extensión

**Otro programa de la Facultad.**
1. Cambiar la URL del PDF en `config.yaml` → `malla.urls` y correr `malla_scraper`. Revisar `reporte_extraccion.md` y `correcciones.yaml`.
2. Cambiar `plan_codigo` y `sia.consulta.plan`, y luego correr `--etapa oferta --capturar` y `--etapa plan_vigente`.
3. Ajustar `topes_reglamento` (sale de `topes.yaml`).
4. El catálogo, el modelo y el mapa de mercado se conservan. Los roles se pueden cambiar en `roles_objetivo` y en `src/vacantes/roles.py`.

**Otro rol.**
1. Agregar sus patrones de título en `src/vacantes/roles.py` (`PATRONES_ROL`, en orden de precedencia) y su nombre en `roles_objetivo`.
2. Reconsolidar las vacantes (`--solo-consolidar`) y correr `--etapa mercado`.

**Otra fuente de vacantes.**
1. Crear un raspador que herede de `ScraperBase`, guarde crudos y devuelva registros con `fuente`, `id_fuente`, `titulo_raw`, `texto` y `url`.
2. Registrarlo en `src/scrapers/vacantes.py` y su lector en `consolidar.py`.
3. La deduplicación por `vid` y por hash de texto ya cubre los cruces entre fuentes.

**Un concepto nuevo.**
1. Agregar sus herramientas a `candidatos.yaml` y correr `python -m src.catalogo.frecuencias`.
2. Decidir en `decisiones_catalogo.yaml`, correr `--aprobar` y agregar el concepto en `conceptos.yaml` con `descripcion`, `se_marca`, `muestra` y `herramientas`.
3. Cambiar el catálogo cambia su versión: hay que volver a etiquetar con Gemini (el entrenamiento completo) y repetir la revisión por muestreo de la referencia.

## 8. Reejecución

El runbook paso a paso está en el [README](../README.md#reejecución-en-un-periodo-nuevo-runbook).

| Artefacto | En un periodo nuevo | Costo |
|---|---|---|
| Malla y topes | Se reutilizan salvo reforma | 0 |
| Plan vigente | Se recalcula con la oferta nueva | segundos |
| Oferta, grupos, horarios, contenidos | Se recapturan siempre | 3 min |
| Vacantes | Lote nuevo; el anterior se conserva | 10 min por captura |
| Catálogo y conceptos | Se revisan una vez al año | decisión humana |
| Etiquetas (manuales y Gemini) | Se reutilizan; se amplían si cambia el catálogo | 30–60 min si hay que ampliar |
| Clasificador | Se reutiliza o se reentrena | 20 s (3,5 min si hay que calcular los embeddings) |
| Mapa de mercado | Se recalcula con el lote nuevo | 1 min |
| Vínculo | Se recalcula si cambió el contenido; el umbral se reutiliza | segundos |

**Decisiones humanas en el camino:**
- revisar si hubo reforma curricular;
- revisar el catálogo si aparecen tecnologías nuevas frecuentes;
- recalibrar el umbral del vínculo si cambia el modelo de embeddings;
- revisar el reporte del plan vigente.

**Verificar que la corrida quedó bien registrada:** `SELECT * FROM corrida ORDER BY id DESC LIMIT 1` en `data/copiloto.db`.

## 9. Mantenimiento: cuando un raspador se rompe

- **Malla.** Los enlaces cambian con la migración del sitio de la Facultad: agregar la URL nueva a `malla.urls`. Si cambia el formato del PDF, las pruebas de regresión (`tests/test_malla.py`) lo detectan contra `tests/fixtures/plan_sistemas_verificado.csv`.
- **SIA.**
  - El buscador es Oracle ADF. Las listas solo reaccionan a eventos de teclado, por eso se elige con flechas.
  - Si cambian los textos de las etiquetas ("Nivel de estudio", "Plan de estudios"…), ajustar `capturar()`.
  - Si cambia el formato del detalle, ajustar `parsear_detalle` y sus pruebas.
  - La sesión caduca: si aparece "Página caducada", se recarga la página y se vuelve a filtrar.
- **Servicio Público de Empleo.** Usa la exportación CSV asíncrona del buscador. Si falla con SSL en Windows, revisar `truststore`.
- **Get on Board.** Usa la API pública v0. Si cambia el esquema, ajustar `parsear_pagina_getonbrd`.
- **Gemini.** Si un modelo deja de existir, el script toma el siguiente de `gemini.modelos_alternativos`. Si la cuota diaria se agota, se vuelve a correr al día siguiente.

## 10. Pruebas

`pytest` corre más de 160 pruebas, sin red ni claves, y cubre:
- la extracción de la malla, comparada con un archivo verificado;
- la limpieza y los roles de vacantes;
- el catálogo y los conceptos;
- la partición y el orden balanceado;
- el prompt y la reanudación de Gemini, con un etiquetador simulado;
- el cambio a REST con claves «AQ.», el paso al modelo siguiente ante 404, saturación o cuota diaria, y el reintento ante peticiones colgadas;
- la revisión por muestreo (muestra equilibrada, sin revelar quién marcó qué; la referencia solo cambia en lo juzgado) y la muestra y calibración del vínculo, incluida la escala centrada;
- los embeddings, con un modelo ONNX diminuto de prueba;
- el parser de horarios y los cruces, incluidos los bordes exactos;
- el parser del SIA;
- el plan vigente real (acíclico);
- H_min y las compuertas;
- el planificador, con óptimo conocido;
- el verificador;
- las métricas y los umbrales;
- la base de datos, incluida la convivencia de dos periodos.
