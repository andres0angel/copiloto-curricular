# Capítulo 1. Introducción

## 1.1 Planteamiento del problema

El plan de estudios de Ingeniería de Sistemas e Informática de la Universidad Nacional de Colombia, Sede Medellín, exige 160 créditos [1]. Una parte es un núcleo obligatorio. Otra parte queda a decisión del estudiante:

- **16 créditos** de optativas de fundamentación, entre 15 asignaturas de ciencias básicas;
- **22 créditos** de optativas disciplinares, en la agrupación *Tecnologías de Aplicación y Desarrollo Profesional*, entre 34 asignaturas que el SIA asocia hoy al plan;
- **32 créditos** de libre elección.

Esa decisión tiene más opciones de lo que parece. Elegir 7 de las 34 optativas disciplinares admite unos 5,4 millones de combinaciones, y 4 de las 15 de fundamentación, 1 365. Combinadas dan más de 7 300 millones de conjuntos posibles, sin contar el orden en que se cursan ni las restricciones de prerrequisitos, de requisitos de avance y de horario.

Hoy el estudiante elige sin dos informaciones que sí existen, aunque dispersas:

1. **Qué competencias pide el mercado para el rol al que aspira.** Están en miles de ofertas de empleo publicadas en texto libre. Cada aviso describe lo que pide con su propio vocabulario ("experiencia en pipelines con Airflow", "manejo de Power BI", "conocimientos en la nube"), y ninguna tabla lo resume.
2. **Cómo afecta el orden de inscripción el tiempo de graduación.** Los prerrequisitos forman cadenas largas: Fundamentos de Programación desbloquea, directa o indirectamente, 48 asignaturas. Además, algunas asignaturas exigen un porcentaje de avance, como Proyecto Integrado de Ingeniería y Trabajo de Grado.

Unir esas dos informaciones exige leer el texto de las vacantes con un modelo entrenado para ello y resolver un problema combinatorio con restricciones. Ninguna de las dos cosas se hace a mano con fiabilidad.

## 1.2 Pregunta de investigación

¿Es posible derivar automáticamente, del texto de las ofertas laborales, un criterio cuantitativo que oriente la elección de asignaturas electivas de un programa de ingeniería, y convertirlo en un plan de estudios factible que respete las restricciones curriculares reales del programa?

## 1.3 Objetivos

**Objetivo general.** Entrenar un modelo de clasificación de competencias que interprete la demanda del mercado laboral y usarlo, junto con el grafo de la malla curricular, para recomendar por optimización a un estudiante de Ingeniería de Sistemas e Informática las electivas y optativas que maximizan la cobertura de las competencias de un rol objetivo, respetando prerrequisitos, topes del reglamento y oferta vigente.

**Objetivos específicos.**

1. Modelar la malla y los prerrequisitos como un grafo dirigido acíclico y calcular rutas de graduación y asignaturas compuerta.
2. Extraer la oferta y el contenido vigentes del periodo 2026-2 mediante dos raspadores: uno para oferta y cupos, otro para contenidos programáticos.
3. Entrenar y evaluar un modelo de clasificación multietiqueta que, del texto de una vacante, marque qué competencias de un catálogo definido aparecen; cada vacante se representa con embeddings y se entrena un clasificador sencillo, con etiquetas generadas por Gemini y una muestra revisada a mano.
4. Vincular el contenido de cada asignatura con las competencias mediante embeddings, con umbral validado sobre una muestra.
5. Formular y resolver el recomendador como un problema de optimización entera sujeto a prerrequisitos, topes del reglamento y oferta del periodo.
6. Integrar los componentes en una interfaz local donde el estudiante fije rol y avance y obtenga la ruta recomendada con su justificación.

## 1.4 Alcance y delimitación

- **Programa:** Ingeniería de Sistemas e Informática, plan 3534 de la Facultad de Minas, Sede Medellín.
- **Periodo de datos:** oferta y contenidos del periodo académico 2026-2 y vacantes del lote 2026-2 (captura de octubre de 2026).
- **Roles objetivo:** analista de datos, desarrollador backend, desarrollador frontend, desarrollador full stack, ingeniero de datos e ingeniero de machine learning.
- **Ejecución:** local, en CPU y sin servicios de pago en tiempo de consulta. Gemini se usa solo durante el desarrollo, para etiquetar las vacantes de entrenamiento.
- **Fuera de alcance:**
  - el acceso a información académica protegida (el estudiante ingresa su propio avance);
  - la clasificación de candidatos a empleos;
  - la predicción de la oferta futura;
  - el análisis comparativo entre periodos;
  - los programas distintos al de Ingeniería de Sistemas e Informática.

  La arquitectura sí queda preparada para correr con otras ingenierías de la Facultad recargando datos (sección 5.5).

## 1.5 Metodología en resumen

El desarrollo siguió siete fases. Los capítulos 4 y 6 detallan cada una.

1. **Exploración y recolección:** selección de fuentes por medición y captura de la malla, la oferta, los contenidos y las vacantes.
2. **Arquitectura y grafo:** modelo de datos, plan vigente y grafo de prerrequisitos con rutas mínimas y compuertas.
3. **Catálogo, etiquetado y entrenamiento:**
   - catálogo de 23 conceptos que agrupan 74 herramientas;
   - muestra de prueba etiquetada a mano;
   - etiquetado del entrenamiento con Gemini;
   - clasificador sobre embeddings.
4. **Evaluación del modelo:** contra la referencia revisada a mano y contra la primera pasada humana, con intervalos de confianza y líneas base.
5. **Mapa de mercado y vínculo:** pesos de cada concepto por rol y similitud asignatura–concepto, con umbral calibrado.
6. **Planificador:** modelo de optimización entera multiperiodo con horarios en el primer periodo.
7. **Integración y cierre:** interfaz local, validación con diez casos, documentación.

## 1.6 Estructura del documento

- **Capítulo 2:** los conceptos que el proyecto usa.
- **Capítulo 3:** el trabajo existente y el vacío que este trabajo atiende.
- **Capítulo 4:** la metodología, las fuentes de datos y las consideraciones éticas.
- **Capítulos 5 y 6:** el diseño y la implementación del sistema, incluida la formulación matemática del planificador.
- **Capítulo 7:** los resultados.
- **Capítulo 8:** la discusión de los resultados.
- **Capítulo 9:** las limitaciones.
- **Capítulo 10:** las conclusiones por objetivo.
- **Anexos:** el catálogo, la formulación, el prompt de etiquetado, el diccionario de datos, la comparación de portales, los casos de validación, la malla y el runbook de reejecución.
