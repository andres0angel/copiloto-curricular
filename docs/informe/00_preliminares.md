# Resumen {.unnumbered}

Los estudiantes de Ingeniería de Sistemas e Informática de la Universidad Nacional de Colombia, Sede Medellín, eligen optativas y créditos de libre elección sin saber qué competencias pide el mercado para el rol al que aspiran ni cómo el orden de inscripción afecta su tiempo de graduación. Este trabajo construye un sistema local que, dado un rol objetivo y el avance del estudiante, recomienda una ruta de asignaturas factible hasta la graduación.

El sistema reúne cuatro componentes. Un clasificador multietiqueta propio, que combina embeddings de oraciones y TF-IDF con regresión logística, marca 23 conceptos de un catálogo en el texto de las vacantes; se entrenó con 3 347 avisos etiquetados por Gemini, que no interviene en el sistema entregado. Un vínculo por similitud de embeddings, con umbral calibrado a mano, relaciona cada asignatura con los conceptos que enseña. El grafo de prerrequisitos, conciliado con el SIA, da la cota mínima de semestres. Un modelo de programación entera (CP-SAT) elige y ordena las asignaturas respetando prerrequisitos, topes de créditos, carga por semestre, oferta del periodo 2026-2 y cruces de horario.

El clasificador alcanza un F1 micro de 0,80 (IC 95 %: 0,77–0,83) contra la referencia de prueba, por encima del criterio de 0,70, aunque no supera a una línea base de patrones (0,87). El vínculo, que combina similitud de embeddings y los patrones del catálogo, reproduce el juicio humano con F1 de 0,87. En diez casos de validación, todos los planes cumplen las restricciones, terminan en el mínimo de semestres y se resuelven en dos segundos o menos. Como el núcleo obligatorio ya cubre casi todos los conceptos, la ruta se distingue por la relevancia de sus optativas, que cambian con el rol. El sistema es un apoyo para preparar la asesoría académica, no un reemplazo de ella.

**Palabras clave:** recomendación curricular; extracción de competencias; clasificación multietiqueta; embeddings de oraciones; programación entera; mercado laboral.

# Abstract {.unnumbered}

Students of Systems and Informatics Engineering at the Universidad Nacional de Colombia, Medellín campus, choose their electives without knowing which skills employers ask for in the role they aim at, or how the order of enrollment affects their time to graduation. This work builds a local system that, given a target role and a student's progress, recommends a feasible course plan up to graduation.

The system has four components. A custom multi-label classifier, which combines sentence embeddings and TF-IDF with logistic regression, tags 23 concepts from a catalog in job-posting text; it was trained on 3,347 postings labeled by Gemini, which plays no part in the delivered system. An embedding-similarity link, with a hand-calibrated threshold, relates each course to the concepts it teaches. The prerequisite graph of the curriculum, reconciled with the university's registration system, gives the minimum number of terms. An integer programming model (CP-SAT) selects and orders courses subject to prerequisites, credit requirements, term load, the 2026-2 course offering and schedule conflicts.

The classifier reaches a micro F1 of 0.80 (95 % CI: 0.77–0.83) against the test reference, above the 0.70 acceptance criterion, although it does not beat a pattern-matching baseline (0.87). The course–concept link reproduces human judgment with an F1 of 0.84. In ten validation cases, every plan satisfies all constraints, finishes in the minimum number of terms and is solved in under two seconds. Because the mandatory core already covers almost every concept, plans differ in the relevance of their electives, which change with the role. The system supports academic advising; it does not replace it.

**Keywords:** curriculum recommendation; skill extraction; multi-label classification; sentence embeddings; integer programming; labor market.

# Glosario {.unnumbered}

| Término | Significado en este trabajo |
|---|---|
| Asignatura compuerta | Asignatura con muchos descendientes en el grafo de prerrequisitos: mientras no se aprueba, bloquea a muchas otras |
| Bootstrap | Remuestreo con reemplazo de las vacantes de prueba para estimar el intervalo de confianza de una métrica |
| Catálogo de competencias | Lista cerrada de 23 conceptos (nivel 1) que agrupan 74 herramientas (nivel 2); ver anexo A |
| Afinidad (con el rol) | Relevancia de una optativa reescalada de 0 a 100 para la interfaz: 100 es la optativa del plan más afín al rol |
| Cobertura (del plan) | Suma de los pesos de los conceptos del rol que enseña alguna asignatura aprobada o planeada |
| Concepto | Competencia del nivel 1 del catálogo, nombrada como la nombraría un programa de curso (p. ej., "Bases de datos y SQL") |
| Concepto curricular | Concepto que una asignatura del plan puede enseñar; los no curriculares (inglés y ofimática) se informan pero no se optimizan |
| CP-SAT | Solucionador de programación por restricciones y entera de OR-Tools (Google) |
| DAG | Grafo dirigido acíclico; aquí, el de prerrequisitos |
| Embedding | Vector numérico que representa un texto de modo que textos de significado parecido quedan cerca |
| F1 micro / macro | Media armónica de precisión y cobertura, calculada sobre todos los pares vacante–concepto (micro) o como promedio de los F1 por concepto (macro) |
| H mín. | Cota inferior de semestres que le faltan a un estudiante, impuesta por prerrequisitos y carga máxima |
| Herramienta | Elemento del nivel 2 del catálogo (p. ej., PostgreSQL), detectado con patrones |
| Lote | Captura de vacantes identificada por una etiqueta (p. ej., 2026-2); se versiona aparte del periodo |
| Malla | Plan de estudios publicado por la Facultad, con asignaturas, créditos, tipologías y prerrequisitos |
| ONNX | Formato abierto para ejecutar modelos de aprendizaje automático sin el marco con que se entrenaron |
| Periodo | Semestre académico de la oferta (p. ej., 2026-2) |
| Plan vigente | Malla publicada conciliada con el SIA para un periodo (D16) |
| Primera pasada humana | Etiquetas que el autor asignó a mano a 100 vacantes de prueba; es la referencia independiente de Gemini (sección 7.2) |
| Referencia de prueba | Etiquetas de Gemini sobre esas 100 vacantes, revisadas a mano por muestreo (D19); contra ellas se evalúa el clasificador |
| Relevancia (de una optativa) | Cuánto enseña una optativa de lo que pide el rol: suma, sobre los conceptos que enseña, del peso del concepto por cuánto supera la similitud el umbral (D21) |
| Rol objetivo | Uno de los seis perfiles laborales entre los que elige el estudiante |
| SIA | Sistema de Información Académica de la Universidad; su Buscador de cursos publica la oferta |
| SPE | Servicio Público de Empleo de Colombia |
| Tipología | Clase de crédito según el plan: fundamentación, disciplinar (obligatoria u optativa), libre elección, trabajo de grado |
| Umbral de decisión | Probabilidad mínima para que el clasificador marque un concepto |
| Umbral de similitud | Similitud centrada mínima (coseno menos la media del concepto) para considerar que una asignatura enseña un concepto; calibrado en 0,119 |
| Vínculo | Relación asignatura–concepto calculada con embeddings y un umbral calibrado |
