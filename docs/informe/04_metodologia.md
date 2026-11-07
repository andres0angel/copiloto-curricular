# Capítulo 4. Metodología

## 4.1 Tipo de investigación

Es una investigación **aplicada, de desarrollo tecnológico**. Se construye un sistema que resuelve un problema concreto y se evalúa con métricas cuantitativas y con casos de uso. Hay dos instrumentos de evaluación:

- **Cuantitativo, para el modelo:** precisión, cobertura y F1 contra una referencia revisada a mano, con intervalos de confianza.
- **Verificación, para el sistema:** comprobación automática de restricciones en diez casos de estudiante, sensibilidad de la ruta al rol y robustez frente a los supuestos normativos.

## 4.2 Fuentes de datos

La tabla 4.1 resume las fuentes, qué aporta cada una y sus limitaciones.

*Tabla 4.1. Fuentes de datos*

| Fuente | Qué aporta | Volumen | Periodo | Limitaciones |
|---|---|---|---|---|
| PDF *Programa curricular — Ingeniería de Sistemas e Informática* (Vicedecanatura Académica, Facultad de Minas) [1] | Asignaturas, créditos, tipologías, agrupaciones, prerrequisitos, requisitos de avance, malla sugerida | 84 asignaturas | Versión de julio de 2024 | El PDF tiene 4 inconsistencias internas documentadas. Uno de sus prerrequisitos se extrajo mal y lo corrigió el SIA (D16) |
| Buscador de cursos del SIA [3] | Asignaturas asociadas al plan 3534, descripción (contenido programático), estado programada/no programada, grupos, franjas, cupos y prerrequisitos de matrícula | 102 asignaturas; 79 programadas; 406 grupos; 1 180 franjas | 2026-2, capturado el 6-nov-2026 | Los cupos son de mitad de periodo (D15). 11 descripciones tienen menos de 200 caracteres |
| Servicio Público de Empleo [4] | Vacantes formales de Colombia que los empleadores reportan por obligación legal (Ley 1636 de 2013) | 2 923 vacantes de TI | Lote 2026-2 (17-oct-2026) | El 78 % de las descripciones llega recortado en unos 1 000 caracteres |
| Get on Board [5] | Vacantes de tecnología de Latinoamérica, con texto completo y estructurado | 624 vacantes | Lote 2026-2 | Mercado mayormente chileno o remoto; el país queda registrado por vacante |

La **selección del portal de vacantes** se hizo por medición y no por suposición (anexo E). Se compararon cinco portales con estos criterios: volumen, acceso, riqueza del texto, estabilidad, y `robots.txt` y términos de uso. Regla previa: se descarta todo portal cuyos términos prohíban la extracción automatizada. Los tres portales comerciales más grandes del país (elempleo.com, Computrabajo y Magneto) quedaron fuera por sus términos de uso. El Servicio Público de Empleo se eligió como fuente principal por tres razones:
- su base legal, que lo hace la consolidación oficial de la demanda formal;
- el acceso previsto por el propio sitio (exportación a CSV);
- su volumen.

Get on Board, con API pública documentada, complementa los roles de datos y aprendizaje automático y aporta texto completo.

Tras deduplicar por fuente e identificador, y luego por hash del texto, quedaron **3 547 vacantes de TI**. El rol se asignó por el título, con patrones y exclusiones, y nunca por la descripción, para que la evaluación no sea circular (tabla 4.2):

*Tabla 4.2. Vacantes por rol objetivo en el lote 2026-2*

| Rol | Vacantes |
|---|---|
| Analista de datos | 472 |
| Desarrollador full stack | 290 |
| Ingeniero de machine learning | 202 |
| Desarrollador backend | 182 |
| Ingeniero de datos | 160 |
| Desarrollador frontend | 110 |

Las 2 131 restantes son de TI sin un rol objetivo. No entran al mapa de mercado, pero sí al entrenamiento del clasificador.

## 4.3 Consideraciones éticas y legales

- **Datos públicos y acceso previsto.** Solo se usaron fuentes públicas, por los mecanismos que cada sitio ofrece:
  - la exportación del buscador del Servicio Público de Empleo;
  - la API pública de Get on Board;
  - el buscador público del SIA;
  - el PDF publicado por la Facultad.

  Se respetaron `robots.txt` y los términos de uso. Se usó un `User-Agent` identificable, pausas de al menos 2 s entre peticiones y ningún reintento en bucle ante un bloqueo.
- **Sin información académica protegida.** No se accedió al historial académico de ningún estudiante. El sistema no pide usuario ni contraseña del SIA: el estudiante ingresa su avance.
- **Sin datos personales de candidatos.** Las vacantes describen puestos, no personas. Algunos avisos traen el correo o el teléfono de quien recluta (19 de 3 547); al consolidar se reemplazan por marcadores, para que no queden en el repositorio público. Los nombres de docentes provienen de la publicación oficial de la oferta, que es pública. Se usan solo para mostrar el grupo, como hace el propio SIA.
- **Uso responsable de modelos de lenguaje.** Gemini se usó solo para etiquetar vacantes públicas durante el desarrollo, y sus etiquetas se revisaron a mano por muestreo (D19). El sistema entregado no envía datos a servicios externos.
- **Advertencia al usuario.** La interfaz y el manual de usuario declaran que la herramienta es un apoyo y no reemplaza la asesoría académica.

## 4.4 Fases del desarrollo

El trabajo siguió las siete fases de la tabla 4.3; cada una terminó con un entregable verificable.

*Tabla 4.3. Fases del desarrollo*

| Fase | Qué se hizo | Qué produjo |
|---|---|---|
| 1. Exploración y recolección | Selección de fuentes por medición; extractor de la malla con coordenadas; captura del SIA y de vacantes | Malla validada, topes, crudos con fecha de captura |
| 2. Arquitectura y grafo | Modelo de datos con periodo y lote; plan vigente (malla + SIA); grafo, compuertas y H_min | Base SQLite, plan vigente de 88 asignaturas, grafo acíclico |
| 3. Catálogo, etiquetado y entrenamiento | Catálogo por frecuencia con decisiones humanas registradas; partición congelada; etiquetado manual de la prueba; etiquetado del entrenamiento con Gemini; clasificador sobre embeddings | Catálogo de 23 conceptos y 74 herramientas; 100 vacantes de referencia; conjunto de entrenamiento; clasificador |
| 4. Evaluación | Comparación con la referencia revisada y con la primera pasada humana, con líneas base e intervalos | Informe de evaluación (gate F1 ≥ 0,70) |
| 5. Mapa y vínculo | Pesos por rol; similitud asignatura–concepto con umbral calibrado | `rol_competencia`, `asignatura_competencia` |
| 6. Planificador | Modelo CP-SAT multiperiodo con horarios; verificador independiente | Planes válidos en segundos |
| 7. Integración | Interfaz, notebook, validación de 10 casos, documentación | Sistema local de punta a punta |

## 4.5 Instrumentos de validación

**Del modelo de clasificación.**

1. **Referencia humana.** Se apartaron 200 vacantes de prueba, estratificadas por rol y por fuente y congeladas antes de cualquier etiquetado automático (D6). El autor etiquetó a mano las primeras 100 del orden balanceado.
   - La página de etiquetado no sugería conceptos, para que la referencia fuera independiente de cualquier detector.
   - Ni Gemini ni el clasificador se entrenaron nunca con estas vacantes.
   - La guía de etiquetado es la misma para el humano y para Gemini.
2. **Referencia revisada por muestreo (D19).** La primera pasada resultó marcar menos de lo que la guía pedía. La referencia final es la de Gemini sobre las mismas vacantes, revisada a mano: en 20 desacuerdos con la primera pasada, tomados al azar, el autor decide sin saber quién marcó qué. Se reportan los resultados contra esa referencia y contra la primera pasada, que es la única independiente de Gemini.
3. **Métricas.** P, R y F1 micro y macro con intervalos bootstrap al 95 %, desempeño por concepto y por rol, y curva precisión–cobertura.
4. **Líneas base.** Se compara con:
   - un detector de patrones del catálogo, que es una regla sin aprendizaje;
   - el propio Gemini (el maestro).

   Un F1 aislado no dice nada; comparado contra estas líneas base, sí.
5. **Umbral del clasificador.** Se elige en un conjunto de validación separado del entrenamiento (15 %), nunca en la prueba.

**Del vínculo asignatura–concepto.** Se toman 40 pares asignatura–concepto, en dos tandas de 20, en la zona de similitud donde se decide el umbral (sección 6.7). El autor la juzga sin ver el puntaje y en orden aleatorio, respondiendo: ¿la asignatura enseña ese concepto? Se elige el umbral que maximiza el F1 de esa muestra.

**Del sistema completo.** Diez casos de estudiante con roles y avances distintos.
- Para cada uno, un verificador escrito aparte del modelo de optimización comprueba:
  - obligatorias completas y sin repetir;
  - prerrequisitos;
  - requisitos de avance;
  - créditos por agrupación y de libre elección;
  - carga por semestre;
  - oferta y ausencia de cruces en el primer semestre;
  - trabajo de grado al final.
- Se mide el tiempo de resolución.
- **Sensibilidad al rol.** El mismo estudiante pide un plan para cada uno de los seis roles, con y sin el término de relevancia (D21); se comparan las optativas elegidas con el índice de Jaccard y la relevancia que obtiene cada ruta.
- **Robustez normativa.** Los diez casos se repiten sin la regla que cuenta el excedente optativo como libre elección (D17), para ver si el supuesto cambia algún resultado.

La guía de fases preveía además someter de tres a cinco casos al juicio del director; esa revisión cualitativa no se hizo, y las dos pruebas anteriores la reemplazan con criterios medibles (sección 9.9).
