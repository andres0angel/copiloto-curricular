# Capítulo 5. Diseño del sistema

## 5.1 Arquitectura general

El sistema separa dos tiempos de ejecución (figura 5.1).

- **Construcción** (offline, una vez por periodo): raspa la malla, el SIA y las vacantes; construye el catálogo; etiqueta; entrena y evalúa el clasificador; calcula el mapa de mercado y el vínculo; y deja todo en archivos versionados por periodo o lote y en una base SQLite.
- **Consulta** (online, en la interfaz): con el rol y el avance del estudiante, lee esos artefactos, arma el modelo de optimización, lo resuelve y presenta el plan.

La separación responde a tres requisitos:

1. **Rapidez:** el estudiante espera segundos, no los minutos que toma entrenar.
2. **Independencia de servicios externos** (RNF-01): Gemini y la red se usan solo en la construcción.
3. **Auditabilidad:** toda recomendación sale de un optimizador con restricciones y pesos explícitos, no de un modelo de lenguaje (D-3).

![Arquitectura del sistema](figuras/fig5_1_arquitectura.png)

*Figura 5.1. Arquitectura: construcción (offline, por periodo) y consulta (en la interfaz)*

## 5.2 Modelo de datos

La base local tiene 13 tablas (diccionario completo en el anexo D):

- **Plan y oferta:** `asignatura`, `prerrequisito`, `contenido`, `grupo`, `bloque_horario`.
- **Catálogo:** `competencia`, `herramienta`.
- **Mercado:** `rol`, `vacante`, `vacante_competencia`, `rol_competencia`.
- **Vínculo:** `asignatura_competencia`.
- **Trazabilidad:** `corrida`.

Hay dos decisiones de diseño:

- **Prerrequisitos como condiciones.** Cada prerrequisito es una condición "k de estas asignaturas", con un tipo: M (aprobado antes) o E/O/Y (antes o a la vez). Así se representan los prerrequisitos alternativos que publica el SIA, por ejemplo "Estadística I, en cualquiera de sus dos códigos", sin perder los conjuntivos.
- **Claves con periodo o lote.** Toda tabla que depende del tiempo lleva en su clave el `periodo` (semestre de la oferta académica) o el `lote` (captura de vacantes). Se separan porque el mercado laboral no se mueve al ritmo del calendario académico (sección 5.5).

## 5.3 Componentes

La tabla 5.1 describe cada componente, sus entradas y salidas, y la decisión de diseño que lo define.

*Tabla 5.1. Componentes del sistema*

| Componente | Responsabilidad | Entradas → salidas | Decisión de diseño |
|---|---|---|---|
| Extractor de la malla | Convertir el PDF de la Facultad en una tabla validada | PDF → `plan_sistemas.csv`, `topes.yaml` | Extracción por coordenadas y validación contra los totales del propio PDF |
| Captura del SIA | Oferta, grupos, franjas, prerrequisitos y contenidos | Buscador de cursos → 3 tablas por periodo | Captura que reproduce la navegación de una persona; crudos guardados primero |
| Plan vigente | Unir lo publicado y lo que se aplica | Malla + SIA → plan del periodo | Manda el SIA en prerrequisitos; se registra cada diferencia (D16) |
| Raspadores de vacantes | Captura diaria acumulable por lote | SPE + Get on Board → vacantes deduplicadas | Fuentes aisladas entre sí: si una falla, la otra sigue |
| Catálogo | Conceptos que aparecen en vacantes y en cursos | Frecuencias + decisiones humanas → `conceptos.yaml` | Dos niveles: concepto (curricular) y herramienta (mercado) (D14) |
| Etiquetado | Referencia humana y entrenamiento | Partición → etiquetas | Misma guía para humano y Gemini; prueba congelada |
| Clasificador | Texto de vacante → conceptos | Embeddings + TF-IDF → probabilidades por concepto | Lineal: entrena en segundos en CPU (D20) |
| Mapa de mercado | Peso de cada concepto por rol | Predicciones → `rol_competencia` | Frecuencia normalizada; advertencia por muestra insuficiente |
| Vínculo | Qué asignatura enseña qué concepto | Embeddings de asignatura y concepto → `asignatura_competencia` | Umbral calibrado con juicio humano |
| Planificador | Plan semestre a semestre | Todo lo anterior + avance → plan | CP-SAT; objetivo lexicográfico; relajación en cascada |
| Verificador | Comprobar el plan sin usar el solver | Plan → violaciones | Reglas escritas aparte del modelo |
| Interfaz | Consulta del estudiante | Rol + avance → plan, horario, cobertura | Solo lee artefactos; sin red |

## 5.4 Decisiones de arquitectura y sus alternativas

Para cada decisión, la tabla 5.2 nombra la alternativa descartada, el criterio y lo que se sacrificó.

*Tabla 5.2. Decisiones de arquitectura, alternativas y criterio*

| Decisión | Alternativas consideradas | Criterio | Consecuencia asumida |
|---|---|---|---|
| Clasificación multietiqueta sobre embeddings + TF-IDF | Ajuste fino de un *transformer*; extracción por reglas; embeddings solos | Viabilidad en CPU y en el tiempo del proyecto; las reglas no captan paráfrasis; los embeddings solos diluyen las menciones explícitas (F1 de validación 0,65 frente a 0,78, D20) | El alumno es lineal: no capta interacciones finas entre conceptos |
| Etiquetar por concepto (23) y no por herramienta (74) | Catálogo plano de herramientas | Los programas de curso hablan de contenidos, no de herramientas; más ejemplos por clase | Se pierde granularidad en el modelo. Se recupera con patrones para el detalle |
| Gemini solo en el etiquetado | Gemini en el flujo de consulta | Independencia de servicios externos, costo cero por consulta, reproducibilidad | El alumno hereda los sesgos del maestro: se mide también contra la primera pasada humana |
| Embeddings ONNX sin PyTorch | sentence-transformers con PyTorch | Instalación liviana en Windows; mismo resultado numérico | Hay que reproducir el *pooling* a mano (probado) |
| Optimización entera para recomendar | Modelo de aprendizaje; reglas heurísticas | Auditabilidad: cada elección se explica por restricciones y pesos | Requiere datos normativos correctos (topes, prerrequisitos) |
| CP-SAT en lugar de CBC | PuLP + CBC | Restricciones lógicas de cruces y relajación; resultados deterministas | Dependencia de OR-Tools |
| Objetivo lexicográfico | Suma ponderada única | Los desempates nunca restan cobertura | Dos resoluciones por consulta (segundos) |
| Prerrequisitos del SIA sobre los de la malla | Solo la malla publicada | El SIA es lo que se valida al inscribir; corrigió un error de extracción | Si el SIA cambia sin aviso, el plan vigente cambia: se registra |
| Supuesto de oferta estable en los periodos 2 en adelante | Predecir la oferta futura | No hay series históricas de oferta para estimarla | Los semestres 2 en adelante son tentativos y así se declaran |
| Sin exigir cupos por defecto | Exigir cupos (R12) | La captura es de mitad de periodo | El primer semestre puede proponer un grupo que luego se llene |

## 5.5 Diseño para la replicabilidad

El sistema no es una fotografía del periodo 2026-2: es un pipeline que se vuelve a correr cada semestre.

**Parametrización.** `config.yaml` concentra todo lo que cambia entre corridas:
- `periodo`, `lote`, `plan_codigo` y la consulta del SIA;
- los modelos de embeddings y de Gemini;
- los umbrales y los parámetros del planificador (carga, holgura, λ, cupos);
- los topes de créditos;
- los roles;
- los términos de búsqueda de vacantes.

El código no tiene valores del periodo escritos adentro: el periodo se lee de la configuración y forma parte de los nombres de archivo y de las claves de la base.

**Versionado de los datos.** `periodo` y `lote` forman parte de las claves primarias de las tablas que dependen del tiempo. Sin eso, cada corrida sobrescribiría la anterior y se perdería la posibilidad de comparar periodos: qué electivas se ofrecen de forma intermitente, o cómo cambia la demanda de un concepto. El catálogo se versiona por el hash de su archivo.

**Periodo y lote.** El periodo identifica el semestre de la oferta académica. El lote identifica la captura de vacantes. Se separan porque puede convenir refrescar las vacantes a mitad de semestre sin cambiar de periodo académico.

**Registro de ejecuciones.** Cada corrida de `scripts/run_pipeline.py` inserta una fila en `corrida` con lo siguiente:
- periodo, lote y etapas ejecutadas;
- fechas;
- versión del catálogo, del modelo (archivo, fuente de etiquetas y embeddings) y del plan vigente (hash);
- número de vacantes;
- F1 micro;
- umbrales de decisión y de similitud.

Meses después se puede saber con qué configuración se produjo un resultado.

**Qué se reutiliza y qué se regenera** (detalle en el anexo I):
- **Se reutilizan:** la malla (salvo reforma), el catálogo, las etiquetas y el modelo.
- **Se recapturan:** la oferta, los contenidos y las vacantes.
- **Se recalculan:** el plan vigente, el mapa y el vínculo.

Reejecutar cuesta del orden de un día, casi todo esperando a los raspadores, y no un semestre.

**Idempotencia.** Cada etapa reemplaza solo los datos de su periodo o lote (`DELETE … WHERE periodo = ?`, nunca un borrado global). Reejecutar una etapa no duplica ni borra corridas anteriores, y una prueba automática verifica que dos periodos conviven en la base.

**Aislamiento de la capa de extracción.** Cada raspador está detrás de una interfaz común que guarda primero los crudos y devuelve registros normalizados. Si una fuente cambia su estructura, se toca solo su raspador; el resto del sistema consume las mismas tablas. Los crudos guardados permiten reprocesar sin volver a consultar el sitio.

**Extensión a otros programas.** Para correr el sistema sobre otra ingeniería de la Facultad hay que hacer cuatro cosas:
1. cambiar la URL del PDF de su malla y extraerla;
2. cambiar el código de plan en la consulta del SIA y recapturar;
3. ajustar los topes;
4. si cambian los roles de interés, ajustar sus patrones de título.

El catálogo, el modelo y el mapa de mercado se conservan.

**Límites de la replicabilidad.** No se automatizan y exigen intervención humana:
- la revisión del catálogo cuando aparecen tecnologías nuevas con frecuencia alta;
- la actualización de la malla ante una reforma curricular;
- la revisión del reporte de diferencias entre la malla y el SIA;
- la recalibración del umbral del vínculo si cambia el modelo de embeddings;
- la ampliación del etiquetado si el F1 cae del umbral.
