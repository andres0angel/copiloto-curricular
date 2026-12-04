# Capítulo 6. Implementación

> Las cifras de este capítulo son las de la corrida final del 7 de noviembre de 2026. Sus fuentes son `docs/evaluacion_modelo.md`, `docs/mapa_mercado.md`, `docs/vinculo_asignaturas.md` y `docs/validacion_casos.md`, que el pipeline regenera, y los resultados completos están en el capítulo 7.

## 6.1 Entorno y tecnologías

Python 3.10 a 3.13, en Windows 11 (equipo del autor) y Linux (desarrollo). La tabla 6.1 lista las dependencias y por qué se eligió cada una.

*Tabla 6.1. Dependencias principales*

| Paquete | Versión mínima | Para qué | Por qué esta elección |
|---|---|---|---|
| pdfplumber | 0.11 | Extracción de la malla con coordenadas | Da la posición de cada carácter: permite reconstruir la tabla del PDF |
| requests, truststore | 2.32, 0.9 | Raspado HTTP con reintentos | `truststore` usa los certificados de Windows sin desactivar la verificación TLS |
| ftfy | 6.2 | Reparación de codificación de texto | El SPE entrega UTF-8 leído como Latin-1 |
| networkx | 3.3 | Grafo de prerrequisitos | Aciclicidad, descendientes, caminos |
| google-genai | 1.30 | Etiquetado con Gemini (solo desarrollo) | SDK oficial; salida estructurada con esquema |
| onnxruntime, tokenizers, huggingface_hub | 1.18, 0.19, 0.24 | Embeddings en CPU | Evita instalar PyTorch (cientos de MB en Windows) |
| scikit-learn, joblib | 1.5, 1.4 | Clasificador y serialización | Regresión logística uno contra el resto [36] |
| ortools | 9.10 | Planificador (CP-SAT) | Restricciones lógicas de cruces; determinista con un hilo |
| streamlit, pandas | 1.50, 2.2 | Interfaz local | Interfaz web local sin servidor externo; telemetría desactivada |
| matplotlib | 3.8 | Figuras del informe | Las figuras se generan desde los datos con `scripts/informe_resultados.py`, no a mano |
| pytest | 8.2 | Pruebas | Más de 150 pruebas, sin red ni claves |

## 6.2 Construcción del grafo curricular

1. **Extracción de la malla.** El PDF se extrajo con coordenadas (tolerancias de 1,5 pt). Las filas se delimitan con las líneas horizontales de la tabla, y el resultado se validó contra los créditos exigidos que el propio PDF declara por agrupación.
2. **Plan vigente.** La malla extraída se unió con lo que el SIA aplica al plan 3534 en 2026-2 (D16). Resultado: 88 asignaturas:
   - 27 obligatorias;
   - 59 optativas, de las cuales 49 están vigentes en el SIA;
   - 2 modalidades de trabajo de grado.
3. **Grafo.** Tiene 88 nodos y 86 aristas de prerrequisito y es acíclico. El camino más largo tiene 6 aristas: Fundamentos de Programación → Teoría de Lenguajes → Sistemas Operativos → Redes y Telecomunicaciones I → Redes Teleinformáticas I, II y III.

**Diferencias con el SIA.** El SIA cambió los prerrequisitos de 9 asignaturas:
- Para Física Mecánica corrigió un error de extracción: la malla extraída indicaba Estadística I, y el SIA exige Cálculo Diferencial y Geometría Vectorial.
- En tres asignaturas, "Estadística I" se cumple con cualquiera de sus dos códigos (condición "1 de 2").

Además, 10 optativas de la malla ya no están asociadas al plan en el SIA, y se agregaron 2 optativas nuevas que están programadas.

**Asignaturas compuerta.** La tabla 6.2 ordena las asignaturas por el número de descendientes que tienen en el grafo, es decir, cuántas asignaturas quedan bloqueadas mientras no se aprueben.

*Tabla 6.2. Diez asignaturas compuerta: número de asignaturas que desbloquean*

| # | Asignatura | Desbloquea |
|---|---|---|
| 1 | Fundamentos de Programación | 48 |
| 2 | Programación Orientada a Objetos | 29 |
| 3 | Cálculo Diferencial | 25 |
| 4 | Cálculo Integral | 22 |
| 5 | Estructura de Datos | 20 |
| 6 | Geometría Vectorial y Analítica | 18 |
| 7 | Estadística I | 16 |
| 8 | Álgebra Lineal | 15 |
| 9 | Bases de Datos I | 15 |
| 10 | Matemáticas Discretas | 12 |

**H_min.** Con 18 créditos por semestre, un estudiante que empieza necesita 9 semestres. Con las obligatorias aprobadas hasta el semestre 3 necesita 7, y hasta el 6, 5. La cota combina dos cosas: la programación por niveles, que prioriza compuertas y llena la capacidad sobrante con créditos optativos y de libre elección, y el mínimo aritmético (créditos pendientes ÷ carga).

## 6.3 Raspadores

**Servicio Público de Empleo.** El raspador usa la exportación CSV asíncrona del buscador oficial: solicita la exportación, consulta su estado y descarga el archivo. Se hicieron 32 búsquedas, con una pausa de al menos 2 s entre peticiones. Los crudos se guardan por fecha.

**Get on Board.** El raspador usa la API pública v0 por categoría (6 categorías de tecnología), con 120 avisos por página. Del aviso toma la descripción, las funciones y los deseables, y descarta los beneficios y la presentación de la empresa.

**Consolidación.** Se repara la codificación y se limpia el HTML. Se deduplica por (fuente, identificador) y luego por hash del texto normalizado. El rol se asigna por el título con patrones y exclusiones; por ejemplo, "desarrollador de marca" y "programador CNC" no son de TI. Si una fuente falla (SSL, DNS), la otra sigue y lo ya guardado se conserva.

**SIA.** El Buscador de cursos es una aplicación Oracle ADF: no tiene API, y sus listas solo reaccionan a eventos de teclado. La captura reproduce la navegación de una persona:
1. filtra por nivel, sede, facultad, plan y tipología;
2. lee la tabla de resultados;
3. abre el detalle de cada asignatura programada y vuelve a la lista.

El parser de horarios convierte "MARTES de 12:00 a 14:00." en (día 2, 720–840 min). Reconoció las 1 180 franjas, sin formatos fallidos.

Se excluyen 29 grupos que un estudiante regular no puede inscribir:
- 23 reservados a otras sedes o a programas PAET;
- 6 solo para repitentes.

## 6.4 Construcción del catálogo de competencias

1. **Candidatas.** 91 términos con sus patrones (expresiones regulares sobre el texto normalizado), propuestos a partir de los avisos y de las etiquetas de tecnologías de Get on Board.
2. **Medición.** Frecuencia en el lote, total y por rol. Se conservan las que aparecen en al menos el 3 % del total o el 10 % de algún rol.
3. **Decisión humana registrada** (`decisiones_catalogo.yaml`):
   - se incluyen bases de datos genéricas, nube genérica e inglés (no curricular);
   - se excluye "IA genérico";
   - se rescatan deep learning, NLP, visión, gestión de proyectos y móvil nativo, por existir optativas que los enseñan.

   Resultado: **74 herramientas**.
4. **Corrección de falsos positivos con pruebas de regresión.** Por ejemplo, "SQL Server" no es infraestructura, "pruebas de regresión" no es estadística y "Power BI" no se cuenta dos veces como BI.
5. **Conceptos** (D14, 20-oct-2026). Los programas de curso hablan de contenidos, no de herramientas, así que las 74 herramientas se agruparon en **23 conceptos**. Cada concepto tiene una `descripcion` con vocabulario de programa de curso y un criterio `se_marca` común al humano y a Gemini. Dos conceptos son no curriculares: inglés y ofimática. Deep learning, NLP y visión se unieron a Machine learning: aparecen en el 1,7 % de las vacantes y casi siempre junto a ML o IA generativa.

El catálogo completo está en el anexo A.

## 6.5 Etiquetado

**Referencia humana.**
- Se congelaron 200 vacantes de prueba por `vid` con semilla 42: 25 por rol y 50 sin rol, proporcionales por fuente.
- Se presentan en un orden balanceado, de modo que cualquier prefijo es representativo.
- Se etiquetaron en una página privada, con guardado automático por vacante y sin sugerencias de conceptos.
- El autor etiquetó **100 vacantes** (14 por rol en promedio y 20 sin rol), con 4,1 conceptos por vacante en promedio.

**Referencia de prueba (D19).** Al comparar su primera pasada con las sugerencias automáticas, el autor encontró que había marcado lo principal de cada aviso y no todo lo que pedía, y que las etiquetas de Gemini se ajustaban mejor a la guía. Se decidió entonces que la referencia de prueba fuera la de Gemini sobre las mismas 100 vacantes, revisada a mano por muestreo, como pide el objetivo específico 3:
- donde la primera pasada y Gemini coinciden, esa es la etiqueta;
- donde difieren, manda Gemini, salvo en 20 desacuerdos tomados al azar (la mitad en cada dirección, con semilla 42, en dos tandas de 10) que el autor juzgó sin saber quién había marcado qué; en esos manda su juicio;
- los juicios miden, además, con qué frecuencia acierta Gemini cuando difiere del autor.

Las dos pasadas difieren en 493 pares vacante–concepto. En los 20 juzgados, Gemini acertó en 16:
- cuando solo Gemini marcaba el concepto, el autor le dio la razón en 9 de 10;
- cuando solo la primera pasada lo marcaba, el autor lo retiró en 7 de 10.

El resultado respalda la decisión: en un desacuerdo, Gemini acierta más a menudo que la primera pasada (80 %, con un intervalo de Wilson al 95 % de 58 % a 92 % por el tamaño de la muestra).

La primera pasada se conserva como referencia independiente de Gemini y se reporta aparte (sección 7.2).

**Gemini.** Etiquetó las 100 vacantes de prueba y las 3 347 de entrenamiento la madrugada del 7 de noviembre de 2026, en unas dos horas, con estos parámetros:
- salida estructurada en la que los conceptos están restringidos a los 23 slugs, 30 avisos por petición (unas 116 peticiones);
- razonamiento mínimo y temperatura 1,0, la que Google recomienda para los modelos 3.x;
- reintentos con espera creciente, límite de 240 s por petición y punto de control por vacante;
- una lista ordenada de modelos (D5). Los modelos 2.5 ya no se abren a cuentas nuevas, y el primero de la lista, `gemini-3.8-flash`, estuvo saturado esa noche, así que el programa pasó solo a los siguientes.

Por eso las etiquetas vienen de dos modelos. Las de prueba son de Gemini Flash (3.8 en 30 vacantes y 3.6 en 70). Las de entrenamiento son de `gemini-3.6-flash` en 300 vacantes y de `gemini-3.5-flash-lite` en 3 047. Flash-Lite marca menos: 3,4 conceptos por vacante, frente a 3,9 de Flash en vacantes comparables. Contra los patrones del catálogo, Flash-Lite recupera el 78 % de lo que ellos detectan y Flash el 89 %. Es una diferencia moderada entre maestro de entrenamiento y referencia, y se discute en el capítulo 8.

El prompt completo está en el anexo C. Se arma con la sección "Reglas" de la guía y los criterios de `conceptos.yaml`, así que el humano y Gemini siguen exactamente los mismos criterios.

## 6.6 Entrenamiento del clasificador

**Embeddings.** Embedding de "título + texto" con `paraphrase-multilingual-MiniLM-L12-v2` en ONNX cuantizado a 8 bits.
- Los textos se parten en ventanas de 128 *tokens* y los vectores de cada ventana se promedian, ponderados por número de *tokens*. Un aviso mediano tiene unas 136 palabras, pero los de Get on Board superan las 300.
- Se aplica normalización L2.
- Los embeddings quedan en caché por hash del texto y del modelo.

**Representación (D20).** La primera versión usaba solo los embeddings. En la validación interna (15 % del entrenamiento, con etiquetas de Gemini; la prueba no interviene) llegó a un F1 micro de 0,65. Se compararon dos alternativas en esa misma validación (tabla 6.4): TF-IDF de palabras y bigramas sobre el texto normalizado, y la concatenación de embeddings y TF-IDF.

*Tabla 6.4. Ablación de la representación en la validación interna*

| Representación | C | Umbral | F1 micro | F1 macro |
|---|---:|---:|---:|---:|
| Embeddings | 1 | 0,65 | 0,65 | 0,61 |
| TF-IDF | 16 | 0,38 | 0,79 | 0,75 |
| Embeddings + TF-IDF | 16 | 0,40 | 0,78 | 0,74 |

La guía define cada concepto por menciones explícitas ("nombra SQL o un motor de bases de datos…"), y esa señal léxica es la que un embedding de oración diluye al promediar todo el aviso. Las dos variantes con TF-IDF quedan prácticamente empatadas, a menos de un punto. Se eligió la concatenación porque conserva la representación semántica que pide el objetivo 3, sin costo medible frente a TF-IDF solo. Cada entrenamiento vuelve a medir las tres variantes y las deja en `data/models/clasificador_<lote>.json`.

**Modelo.** `OneVsRestClassifier(LogisticRegression(class_weight="balanced", C=16, solver="liblinear"))`.
- C se eligió en la misma validación, con la rejilla 1, 4 y 16.
- El peso balanceado compensa la rareza de conceptos como Desarrollo móvil o Requisitos.
- Se descartan los conceptos con menos de 5 positivos.
- El umbral global se elige en validación por máximo F1 micro: 0,40.
- Al final se reentrena con entrenamiento y validación juntos.

**Tiempo.** 18,40 s en CPU con los embeddings ya en caché; calcularlos la primera vez toma unos 3,5 minutos en un equipo de dos núcleos (RNF-02: < 5 min).

## 6.7 Vínculo asignatura–competencia

**Textos.**
- **Asignatura:** nombre + descripción del SIA. Si la descripción tiene menos de 200 caracteres, se agrega la agrupación.
- **Concepto:** etiqueta + descripción + herramientas de ejemplo.

Se calcula el coseno entre los 88 × 21 pares de asignatura y concepto curricular.

**Escala por concepto.** La similitud coseno cruda tiene un nivel distinto en cada concepto: con el modelo usado, la media de "Ingeniería de requisitos" contra todas las asignaturas es 0,52 y la de "Desarrollo web frontend" 0,20. Con un umbral único, el primero vincularía casi cualquier asignatura y el segundo casi ninguna. Por eso a la similitud de cada par se le resta la media de su concepto: el puntaje dice cuánto más se parece la asignatura al concepto que lo típico. Se descartó estandarizar además por la desviación (z-score): fuerza a que cada concepto tenga asignaturas "sobresalientes" aunque ninguna lo enseñe. Con ella, los diez casos de validación quedaban con 100 % de cobertura porque, por ejemplo, Sistemas empresariales (ERP) se vinculaba con Desarrollo Móvil. Centrar conserva la dispersión: si ninguna asignatura sobresale, el concepto queda sin vínculo.

**Calibración.** Se juzgaron a mano 40 pares, barajados y sin puntaje visible, en dos tandas de 20. La mayoría de los 1 848 pares son negativos evidentes, y juzgarlos no informa el umbral; por eso la muestra se concentró en la zona de decisión:
- **primera tanda:** 16 pares del 15 % superior de similitud, en cuatro estratos iguales, y 4 de la franja inmediatamente inferior (percentiles 70–85), como control del supuesto de que por debajo casi no hay positivos. Se tomó cuando la escala era el z-score; los juicios siguen valiendo porque el umbral se recalcula con el puntaje centrado de cada par;
- **segunda tanda:** 20 pares con similitud centrada entre 0,04 y 0,30, la franja donde quedó el umbral después de la primera, para afinarlo.

El autor respondió "sí", "no" o "no sé" a la pregunta "¿esta asignatura enseña este concepto?". Hubo 19 síes, 16 noes y 5 "no sé", que se excluyen; quedan 35 pares útiles. El umbral es el que maximiza el F1 de "enseña el concepto" contra ese juicio: **0,119** de similitud centrada, con F1 de 0,84 (16 aciertos positivos, 3 falsos positivos y 3 falsos negativos). Con él quedan 188 vínculos y 52 de las 88 asignaturas vinculadas a al menos un concepto, con 3,6 conceptos en promedio por asignatura vinculada y un máximo de 9.

Los juicios se guardan con el puntaje vigente al calibrar y el nombre del modelo con su escala (`…+centrada-por-concepto`). Si cambian el modelo o la escala, la calibración deja de valer y el pipeline vuelve al umbral de la configuración hasta que se juzgue una muestra nueva.

**Patrones del catálogo (D23).** La similitud falla en asignaturas de descripción corta o con vocabulario distinto al del concepto: Estadística II, con 278 caracteres de descripción, quedaba sin vínculo con Estadística. Por eso un par también cuenta como vínculo si los patrones del catálogo, los mismos que detectan herramientas en las vacantes y que sirven de línea base (F1 0,87), encuentran el concepto en el nombre o la descripción de la asignatura. Agregan 19 pares; en los 35 juicios de calibración, la unión sube el F1 de 0,84 a 0,87 sin falsos positivos nuevos. Como un par vinculado solo por patrones no tiene margen de similitud sobre el umbral, para la relevancia (D21) recibe el margen típico, la mediana de los pares vinculados por similitud (0,033).

## 6.8 Formulación del planificador

Notación completa en el anexo B. El modelo se resuelve con OR-Tools CP-SAT.

**Conjuntos.**
- P: asignaturas pendientes del plan vigente. Se excluyen las que el SIA ya no asocia al plan y las modalidades alternativas de trabajo de grado.
- P_obl ⊆ P: las obligatorias pendientes.
- P_ele = P ∖ P_obl: las optativas pendientes.
- T = {1,…,H}: los periodos, con H = H_min + holgura.
- C: los conceptos curriculares con peso positivo en el rol.
- K_i: los grupos habilitados de i en el periodo 1.
- X: los pares de grupos que se cruzan.

**Parámetros.**
- cr_i: créditos de i.
- w_c: peso del concepto c en el rol (frecuencia normalizada sobre los conceptos curriculares).
- a_ic: 1 si la asignatura i cubre el concepto c.
- cov0_c: 1 si c ya está cubierto por lo aprobado.
- R_g: créditos optativos pendientes de la agrupación g.
- R_LE: créditos de libre elección pendientes.
- L_max, L_min: carga máxima y mínima por periodo.
- E_k: créditos exigidos del componente k.
- (τ, k, A): cada condición de prerrequisito, con su tipo, cuántas asignaturas exige y de qué conjunto.
- λ: penalización por periodo.
- ε: penalización a optativas no ofertadas en el periodo capturado.
- s_ic: similitud centrada entre la asignatura i y el concepto c (sección 6.7), y θ el umbral calibrado.
- r_i = Σ_c w_c (s_ic − θ)⁺: relevancia de la optativa i para el rol (D21). Solo suman los conceptos que i enseña según el umbral, cada uno por cuánto lo supera y por su peso en el rol.
- β: peso de la relevancia frente a la cobertura (1 por defecto).
- μ = ρ · max_i (r_i / cr_i): costo de cada crédito optativo por encima de lo exigido, con ρ = 0,25.

**Variables.**
- x_it ∈ {0,1}: i se cursa en el periodo t.
- le_t ∈ ℤ≥0: créditos de libre elección fuera del plan en t.
- u_t ∈ {0,1}: el periodo t se usa.
- y_c ∈ {0,1}: c queda cubierto.
- g_ik ∈ {0,1}: se elige el grupo k de i en el periodo 1.
- exc_g ∈ ℤ≥0: créditos optativos de la agrupación g por encima de R_g.

**Función objetivo** (lexicográfica, D18):

$$\text{(1)}\quad \max\; \sum_{c\in C} w_c\, y_c \;+\; \beta \sum_{i\in P_{ele}} r_i \sum_t x_{it} \;-\; \beta\,\mu \sum_g exc_g \;-\; \lambda \sum_{t\in T} u_t \;-\; \varepsilon \sum_{i\in P_{ele}:\,\neg\text{ofertada}} \sum_t x_{it}$$

$$\text{(2)}\quad \min\; 10\!\sum_{i\in P_{ele}} cr_i \sum_t x_{it} + \sum_{i,t} 2(t-1)\,cr_i\,(1+d_i)\,x_{it} + \sum_t (t-1)\,le_t + \sum_{i,k} \text{inc}_{ik}\, g_{ik}$$

donde d_i son los descendientes de i en el grafo e inc_ik penaliza las franjas de fin de semana o fuera de 7:00 a 20:00. La etapa (2) se resuelve fijando (1) en su óptimo.

**Especialización (D21).** La primera versión del objetivo tenía solo la cobertura binaria. Con el umbral calibrado, el vínculo es denso: lo ya cursado más las obligatorias pendientes tocan entre el 96 % y el 100 % del peso de cada rol, y la cobertura llegaba a su techo con cualquier elección de optativas. El solver elegía entonces las optativas por los desempates de la etapa 2, y estudiantes con roles distintos recibían las mismas; por ejemplo, Redes Teleinformáticas II y III aparecían en la ruta de un analista de datos. Se probaron dos alternativas que siguieron saturando: contar varios niveles de cobertura por concepto y contar solo la cobertura que aportan las optativas. La solución adoptada suma a la cobertura la relevancia r_i de cada optativa elegida, es decir, cuánto y con qué fuerza enseña lo que el rol pide. La cobertura conserva la prioridad: para cada concepto, cubrirlo vale w_c, y cada optativa que lo enseña suma a lo sumo 0,32·w_c, porque el mayor margen de similitud sobre el umbral es 0,32.

El término tiene un efecto secundario: cualquier optativa con relevancia positiva, por pequeña que sea, mejora el objetivo, y el plan llenaba los 32 créditos de libre elección con optativas de aporte marginal. Esos créditos son del estudiante, así que cada crédito optativo por encima de lo exigido cuesta μ: una optativa solo se propone como libre elección si su relevancia por crédito supera la cuarta parte de la mejor del rol. La sección 7.5.1 mide el efecto: con el término, las optativas cambian con el rol, y sin él no.

**Restricciones.** La tabla 6.3 da cada restricción con su interpretación; el anexo B las escribe completas.

*Tabla 6.3. Restricciones del planificador*

| # | Formulación | Interpretación |
|---|---|---|
| R1 | Σ_t x_it = 1, ∀ i ∈ P_obl | Cada obligatoria pendiente se cursa exactamente una vez |
| R2 | Σ_t x_it ≤ 1, ∀ i ∈ P_ele | Cada optativa se cursa a lo sumo una vez |
| R3 | Σ_i cr_i x_it + le_t ≤ L_max u_t, ∀ t | Carga máxima; un periodo sin usar queda vacío |
| R4 | Σ_i cr_i x_it + le_t ≥ L_min si u_{t+1} = 1 | Carga mínima de 10 créditos salvo en el último periodo (Acuerdo 008/2008, art. 10 [2]) |
| R5 | u_t ≥ u_{t+1} | Los periodos se usan en orden, sin huecos |
| R6 | Σ_{p ∈ A∖cursadas} Σ_{s<t} x_ps ≥ (k − \|A∩cursadas\|) x_it (tipo M; s ≤ t para E/O/Y) | Prerrequisitos "k de estas": aprobados antes, o cursados a la vez si el SIA lo permite |
| R7 | Σ_{i∈g} cr_i Σ_t x_it ≥ R_g, ∀g; R_LE ≤ Σ_t le_t + exc ≤ R_LE + 2 | Créditos optativos por agrupación y de libre elección; el excedente optativo (exc) cuenta como libre elección (D17), con una holgura de 2 por créditos en bloque |
| R7b | B_k + Σ_{j∈k} Σ_{s<t} cr_j x_js ≥ ⌈f E_k⌉ x_it | Requisito de avance: p. ej., el Trabajo de Grado exige el 80 % del componente disciplinar y el 100 % del de fundamentación |
| R8 | y_c ≤ cov0_c + Σ_i a_ic Σ_t x_it | Un concepto cuenta solo si alguna asignatura elegida lo enseña |
| R9 | x_i1 = 0 si i no está programada o no tiene grupos habilitados | En el periodo 1 solo se inscribe lo ofertado |
| R10 | Σ_{k∈K_i} g_ik = x_i1 | Un grupo por asignatura inscrita en el periodo 1 |
| R11 | g_ik + g_jl ≤ 1, ∀((i,k),(j,l)) ∈ X | Sin cruces de horario en el periodo 1 |
| R12 | g_ik = 0 si no hay cupo (opcional, D15) | Grupos con cupo |
| TG | x_TG,t ⇒ ¬u_{t+1} | El trabajo de grado cierra la carrera |

**Precómputo de cruces.** Dos bloques se cruzan si comparten día y se solapan (10:00–12:00 y 12:00–14:00 no se cruzan). Dos grupos se cruzan si algún par de sus bloques se cruza. Solo se crean variables de grupo para las asignaturas cuyos prerrequisitos ya están cumplidos, lo que mantiene el modelo pequeño.

**Infactibilidad.** Se relaja en cascada (§9.14 de la especificación):
1. sin R4;
2. H + 1, H + 2 y H + 3;
3. sin R9.

La salida informa qué se relajó.

**Determinismo.** Un hilo, semilla 42 y límites de tiempo deterministas (20 + 5 unidades): el mismo caso da el mismo plan en cualquier equipo.

**Justificación.** Cada asignatura del plan trae una explicación generada con reglas, sin modelo de lenguaje:
- si es obligatoria, lo dice, y nombra los conceptos del rol que aporta por primera vez en el plan con su peso;
- si es optativa, nombra los conceptos nuevos y, en "Especializa en", los demás conceptos del rol que enseña, de más a menos peso; si no enseña ninguno, indica que completa créditos optativos exigidos;
- si no se ofreció en el periodo capturado, pide confirmar que se abra.

A cada concepto faltante se le asocia un motivo: ninguna asignatura pendiente lo enseña, o las que lo enseñan compiten por los créditos optativos con conceptos de mayor peso. La salida incluye la relevancia de cada optativa (`relevancia_rol`) y la del plan (`relevancia_optativas`).

## 6.9 Implementación de la replicabilidad

Claves con periodo y lote (fragmento de `src/db/schema.sql`):

```sql
CREATE TABLE asignatura (codigo TEXT NOT NULL, periodo TEXT NOT NULL, ..., PRIMARY KEY (codigo, periodo));
CREATE TABLE rol_competencia (rol TEXT NOT NULL, competencia TEXT NOT NULL, lote TEXT NOT NULL, ...,
                              PRIMARY KEY (rol, competencia, lote));
CREATE TABLE corrida (id INTEGER PRIMARY KEY AUTOINCREMENT, periodo TEXT NOT NULL, lote TEXT NOT NULL,
                      etapas TEXT NOT NULL, fecha_inicio TEXT NOT NULL, fecha_fin TEXT, version_catalogo TEXT,
                      version_modelo TEXT, version_plan TEXT, n_vacantes INTEGER, f1_micro REAL,
                      umbral_decision REAL, umbral_similitud REAL, notas TEXT);
```

**Escritura por periodo.** Cada etapa lee el periodo de `config.yaml` y, al escribir, borra solo su periodo o lote: `DELETE FROM asignatura WHERE periodo = ?`. Una prueba automática carga dos periodos y verifica que ambos conviven.

**Etapas sueltas.**
- `python scripts/run_pipeline.py --etapa entrenar --etapa evaluar` reejecuta solo lo que caducó.
- `--todas` corre las etapas que no necesitan red.

Al final de cada ejecución se registra la corrida. El runbook completo está en el anexo I y en el README.

## 6.10 Interfaz

Aplicación Streamlit local (`abrir_copiloto.bat`). Las figuras 6.1 a 6.5 muestran la interfaz con la corrida final, para un estudiante con las obligatorias aprobadas hasta el semestre 5 y el rol Ingeniero de datos.

- **Panel lateral:**
  - rol objetivo, con un aviso cuando el rol tiene menos vacantes que el mínimo fijado;
  - atajo para marcar las obligatorias hasta un semestre de la malla sugerida;
  - lista de asignaturas aprobadas con búsqueda;
  - créditos de libre elección aprobados;
  - carga máxima, holgura y si se exigen cupos.
- **Cuerpo:**
  - indicadores: H_min, semestres del plan, cobertura y vacantes analizadas del rol, y un resumen con los conceptos de más peso;
  - pestañas: plan por semestre (el primero firme, con grupo, horario y docente; los demás tentativos), horario semanal del primer semestre, cobertura con faltantes y optativas más afines, qué pide el mercado con las compuertas pendientes, y supuestos y fuentes.

![Plan por semestre](figuras/fig6_1_interfaz_plan.png)

*Figura 6.1. Interfaz: indicadores, resumen y primer semestre del plan*

El plan por semestre (figura 6.1) muestra, para cada optativa, su **afinidad con el rol**: la relevancia del planificador (D21) reescalada de 0 a 100, donde 100 es la optativa del plan más afín al rol. La columna "Por qué", a la derecha de la tabla, da la justificación de cada asignatura.

![Horario](figuras/fig6_2_interfaz_horario.png){width=78%}

*Figura 6.2. Horario semanal del primer semestre, con los grupos propuestos*

![Cobertura](figuras/fig6_3_interfaz_cobertura.png){width=78%}

*Figura 6.3. Pestaña de cobertura: peso de cada concepto en el rol y si la ruta lo cubre*

![Optativas afines](figuras/fig6_4_interfaz_afines.png){width=78%}

*Figura 6.4. Optativas más afines al rol y si están en la ruta*

La tabla de optativas afines (figura 6.4) responde la pregunta que la cobertura no responde cuando llega al 100 %: qué optativas profundizan en lo que pide el rol. Solo lista las que el SIA asocia al plan (D16) y marca si están en la ruta, si ya se aprobaron o si no entraron.

![Qué pide el mercado](figuras/fig6_5_interfaz_mercado.png){width=78%}

*Figura 6.5. Qué pide el mercado: conceptos y herramientas más pedidos, y compuertas pendientes*

Los gráficos ordenan los conceptos de más a menos pedidos y muestran sus etiquetas completas. Cada cambio en las entradas recalcula el plan (RF-16) en uno o dos segundos. La interfaz no usa red ni envía telemetría.
