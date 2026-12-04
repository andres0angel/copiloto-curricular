# Capítulo 7. Resultados

Todas las cifras de este capítulo se generan con `scripts/informe_resultados.py` a partir de los archivos que produce el pipeline (periodo 2026-2, lote 2026-2); el anexo I explica cómo reproducirlas.

## 7.1 Datos obtenidos

El lote `2026-2` reúne 3 547 vacantes únicas (deduplicadas por huella del texto), capturadas el 2026-10-17. La tabla 7.1 las resume por fuente.

*Tabla 7.1. Vacantes del lote 2026-2 por fuente*

| Fuente | Vacantes | Con rol objetivo | Texto truncado | Mediana de palabras |
| --------- | --------: | --------: | --------: | --------: |
| Servicio Público de Empleo | 2 923 | 37,9 % | 77,7 % | 134 |
| Get on Board | 624 | 49,4 % | 0,0 % | 294 |
| **Total** | **3 547** | 39,9 % | 64,1 % | 136 |

El 40 % de las vacantes tiene uno de los seis roles objetivo según su título. El resto son cargos del área que no corresponden a un rol de la interfaz (los títulos más repetidos: "auxiliar de sistemas" (21), "tecnico en sistemas" (13), "ingeniero de sistemas" (11), "analista qa" (9)); se conservan para entrenar el clasificador, porque piden los mismos conceptos. El texto truncado (2 272 avisos del SPE) es un límite de la fuente, que publica solo un extracto: en esos casos el clasificador ve menos evidencia y la referencia humana también.

![Vacantes por rol y fuente](figuras/fig7_1_vacantes_por_rol.png)

*Figura 7.1. Vacantes por rol objetivo y fuente*

La tabla 7.2 da los mismos datos en cifras.

*Tabla 7.2. Vacantes por rol objetivo y fuente*

| Rol | Servicio Público de Empleo | Get on Board | Total |
| ------------- | --------: | -----: | -----: |
| Analista de datos | 457 | 15 | 472 |
| Desarrollador full stack | 170 | 120 | 290 |
| Ingeniero de ML | 163 | 39 | 202 |
| Desarrollador backend | 132 | 50 | 182 |
| Ingeniero de datos | 107 | 53 | 160 |
| Desarrollador frontend | 79 | 31 | 110 |

Quedan por debajo del mínimo de 150 vacantes: Desarrollador frontend. Sus pesos en el mapa de mercado (sección 7.3) se leen con esa reserva, y la interfaz lo advierte.

La tabla 7.3 muestra cómo se repartieron las vacantes entre entrenamiento y prueba.

*Tabla 7.3. Partición y etiquetado*

| Conjunto | Vacantes | Etiquetas |
| ----------------- | --------: | ----------------------------------- |
| Partición de entrenamiento | 3 347 | Gemini: 3 347 (100,0 %), 3,5 conceptos por vacante |
| Partición de prueba | 200 | Congelada; nunca entra al entrenamiento. Se etiquetaron a mano las 100 primeras en orden balanceado por rol |
| Referencia humana (primera pasada) | 100 | 4,1 conceptos por vacante |
| Referencia final (Gemini revisada por muestreo, D19) | 100 | 5,1 conceptos por vacante |

Del lado de la universidad, la tabla 7.4 resume el plan vigente y la oferta del periodo 2026-2.

*Tabla 7.4. Plan vigente y oferta 2026-2*

| Elemento | Cantidad |
| -------------------------- | --------: |
| Asignaturas del plan vigente | 88 |
| …de ellas, programadas en 2026-2 | 68 (77,3 %) |
| …con descripción de contenido en el SIA | 76 (86,4 %) |
| …solo en la malla publicada: el SIA ya no las asocia al plan y no se recomiendan | 10 |
| …solo en el SIA (2 disciplinar optativa; 2 trabajo de grado) | 4 |
| Grupos capturados | 406 |
| …habilitados para el estudiante regular | 377 (92,9 %) |
| Franjas horarias | 1 180 |

La cobertura de contenidos es la principal limitación de este lado: el vínculo asignatura–concepto se calcula con la descripción que publica el SIA, y 12 asignaturas no la tienen; para ellas el texto se reduce al nombre y a la agrupación, y el vínculo es menos confiable (capítulo 9).

## 7.2 Desempeño del clasificador

La evaluación se hace sobre las 100 vacantes de prueba, contra la referencia **Gemini revisada a mano por muestreo** (509 pares vacante–concepto positivos). El clasificador usa embeddings concatenados con TF-IDF (D20), con `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2@model_quint8_avx2.onnx`; etiquetas de entrenamiento de Gemini (gemini-3.5-flash-lite en el 91 %, gemini-3.6-flash en el 9 % de las vacantes); y un umbral de decisión de 0,40 elegido sobre la validación interna (no sobre la prueba). Los intervalos son de confianza al 95 % por bootstrap sobre vacantes (2000 remuestreos).

*Tabla 7.5. Desempeño micro y macro contra la referencia de prueba*

| Sistema | Precisión micro | Cobertura micro | F1 micro [IC 95 %] | F1 macro [IC 95 %] |
| --------------- | ---------: | ---------: | -----------: | -----------: |
| Clasificador (embeddings + regresión logística) | 0,84 | 0,77 | 0,80 [0,77–0,83] | 0,70 [0,63–0,74] |
| Patrones del catálogo (línea base) | 0,93 | 0,82 | 0,87 [0,85–0,89] | 0,80 [0,74–0,83] |

El clasificador alcanza un F1 micro de 0,80, 0,07 puntos por debajo de la línea base de patrones (los intervalos no se solapan). El criterio de aceptación de la fase 4 (F1 micro ≥ 0,70) **se cumple**.

**Sobre la referencia.** La referencia de prueba son las etiquetas de Gemini sobre las mismas vacantes, revisadas a mano por muestreo (sección 6.5): donde la primera pasada humana y Gemini difieren, manda Gemini, salvo en los desacuerdos que el autor juzgó. Hubo 493 desacuerdos vacante–concepto; en los 20 que se juzgaron, el juicio del autor coincidió con Gemini en 16 (80 %). Por eso la tabla mide sobre todo cuánto reproduce el clasificador local al etiquetador de desarrollo, que es el propósito del objetivo 3; la comparación independiente es contra la primera pasada humana.

La tabla 7.6 compara los tres sistemas contra la primera pasada humana, sin revisión.

*Tabla 7.6. Desempeño contra la primera pasada humana (referencia independiente de Gemini)*

| Sistema | Precisión micro | Cobertura micro | F1 micro |
| --------------- | ---------: | ---------: | -----: |
| Clasificador (embeddings + regresión logística) | 0,45 | 0,51 | 0,48 |
| Patrones del catálogo (línea base) | 0,44 | 0,48 | 0,46 |
| Gemini (maestro del etiquetado) | 0,42 | 0,52 | 0,46 |

La primera pasada y la referencia usada coinciden con F1 0,47: la referencia tiene 292 marcas que la primera pasada no tiene y le faltan 197 que la primera pasada sí tiene. 

La figura 7.2 muestra la curva precisión–cobertura del clasificador en la prueba al variar el umbral, con el punto de operación elegido y los sistemas de comparación.

![Curva precisión-cobertura](figuras/fig7_2_curva_precision_cobertura.png)

*Figura 7.2. Curva precisión–cobertura en la partición de prueba*

El umbral que maximizaría el F1 en la prueba sería 0,30 (F1 0,82), frente a 0,80 con el umbral elegido en validación. La diferencia es pequeña: el umbral elegido sin mirar la prueba generaliza.

La tabla 7.7 desagrega el resultado por concepto (soporte = vacantes de prueba que lo piden según la referencia).

*Tabla 7.7. Desempeño por concepto en la partición de prueba*

| Concepto | Soporte | Precisión | Cobertura | F1 | F1 patrones |
| ---------------- | -------: | ---------: | ---------: | ----: | --------: |
| Bases de datos y SQL | 53 | 0,89 | 0,92 | 0,91 | 0,99 |
| Computación en la nube | 37 | 0,89 | 0,92 | 0,91 | 0,99 |
| Desarrollo backend y APIs | 49 | 0,98 | 0,84 | 0,90 | 0,95 |
| Desarrollo web frontend | 27 | 0,82 | 1,00 | 0,90 | 0,88 |
| Programación y algoritmos | 54 | 0,86 | 0,93 | 0,89 | 0,95 |
| Inglés | 16 | 0,82 | 0,88 | 0,85 | 1,00 |
| Análisis de datos y BI | 29 | 0,81 | 0,86 | 0,83 | 0,87 |
| Redes | 3 | 1,00 | 0,67 | 0,80 | 0,86 |
| Machine learning e IA | 23 | 0,94 | 0,70 | 0,80 | 0,69 |
| Gestión de proyectos y métodos ágiles | 15 | 0,68 | 0,87 | 0,76 | 0,90 |
| Ingeniería de datos | 29 | 0,90 | 0,66 | 0,76 | 0,93 |
| Ofimática (Excel) | 8 | 0,75 | 0,75 | 0,75 | 0,86 |
| Estadística | 7 | 0,67 | 0,86 | 0,75 | 0,57 |
| DevOps, integración y despliegue | 32 | 0,71 | 0,78 | 0,75 | 0,97 |
| Calidad y pruebas de software | 26 | 0,89 | 0,62 | 0,73 | 0,79 |
| Desarrollo móvil | 6 | 0,80 | 0,67 | 0,73 | 0,67 |
| IA generativa y LLM | 12 | 0,62 | 0,83 | 0,71 | 0,96 |
| Arquitectura y diseño de software | 34 | 0,83 | 0,56 | 0,67 | 0,64 |
| Seguridad informática | 19 | 0,77 | 0,53 | 0,62 | 0,76 |
| Infraestructura, sistemas operativos y soporte | 10 | 1,00 | 0,40 | 0,57 | 0,47 |
| Diseño UX/UI | 4 | 1,00 | 0,25 | 0,40 | 0,55 |
| Ingeniería de requisitos | 11 | 0,00 | 0,00 | 0,00 | 0,15 |
| Sistemas empresariales (ERP) | 5 | 0,00 | 0,00 | 0,00 | 1,00 |

Entre los conceptos con al menos cinco vacantes de soporte, los mejor detectados son Bases de datos y SQL (0,91), Computación en la nube (0,91), Desarrollo backend y APIs (0,90), y los peores Sistemas empresariales (ERP) (0,00), Ingeniería de requisitos (0,00), Infraestructura, sistemas operativos y soporte (0,57). Con menos de cinco vacantes de soporte, el F1 de 2 conceptos (Redes, Diseño UX/UI) no es estimable con precisión útil y no se interpreta.

![F1 por concepto](figuras/fig7_3_f1_por_concepto.png)

*Figura 7.3. F1 por concepto: clasificador frente a patrones*

Para los cinco conceptos más frecuentes, la tabla 7.8 da la matriz de confusión binaria (en clasificación multietiqueta hay una por concepto).

*Tabla 7.8. Matriz de confusión de los cinco conceptos más frecuentes*

| Concepto | VP | FP | FN | VN |
| ------------ | ---: | ---: | ---: | ---: |
| Programación y algoritmos | 50 | 8 | 4 | 38 |
| Bases de datos y SQL | 49 | 6 | 4 | 41 |
| Desarrollo backend y APIs | 41 | 1 | 8 | 50 |
| Computación en la nube | 34 | 4 | 3 | 59 |
| Arquitectura y diseño de software | 19 | 4 | 15 | 62 |

En Desarrollo backend y APIs, Arquitectura y diseño de software dominan los falsos negativos: el clasificador omite el concepto más de lo que lo inventa. El capítulo 8 analiza ejemplos de cada tipo.

Por rol (la tabla 7.9), las cifras se apoyan en pocas vacantes y sirven solo para detectar diferencias grandes.

*Tabla 7.9. F1 micro por rol en la partición de prueba*

| Rol | Vacantes | Clasificador | Patrones |
| ------------- | --------: | ------------: | --------: |
| Sin rol objetivo | 20 | 0,70 | 0,83 |
| Analista de datos | 14 | 0,83 | 0,83 |
| Desarrollador backend | 11 | 0,90 | 0,91 |
| Desarrollador frontend | 12 | 0,74 | 0,88 |
| Desarrollador full stack | 15 | 0,84 | 0,89 |
| Ingeniero de datos | 15 | 0,82 | 0,91 |
| Ingeniero de ML | 13 | 0,77 | 0,81 |

## 7.3 Mapa de mercado

El mapa se calcula aplicando el clasificador a las 1 416 vacantes con rol objetivo: la frecuencia de un concepto en un rol es la fracción de sus vacantes que lo piden. La tabla 7.10 lista los cinco conceptos más pedidos por rol.

*Tabla 7.10. Cinco conceptos más pedidos por rol (fracción de vacantes)*

| Rol | Conceptos (frecuencia) |
| ------------- | ---------------------------------------- |
| Analista de datos (n=472) | Análisis de datos y BI 0,89; Bases de datos y SQL 0,54; Ofimática (Excel) 0,49†; Programación y algoritmos 0,25; Estadística 0,15 |
| Desarrollador backend (n=182) | Desarrollo backend y APIs 0,95; Programación y algoritmos 0,85; Bases de datos y SQL 0,60; Arquitectura y diseño de software 0,47; DevOps, integración y despliegue 0,46 |
| Ingeniero de datos (n=160) | Ingeniería de datos 0,96; Bases de datos y SQL 0,75; Computación en la nube 0,67; Programación y algoritmos 0,53; Análisis de datos y BI 0,39 |
| Desarrollador frontend (n=110) | Desarrollo web frontend 0,97; Programación y algoritmos 0,75; Desarrollo backend y APIs 0,64; DevOps, integración y despliegue 0,45; Calidad y pruebas de software 0,36 |
| Ingeniero de ML (n=202) | Machine learning e IA 0,83; IA generativa y LLM 0,61; Programación y algoritmos 0,45; Bases de datos y SQL 0,35; Computación en la nube 0,31 |
| Desarrollador full stack (n=290) | Desarrollo backend y APIs 0,94; Desarrollo web frontend 0,89; Programación y algoritmos 0,78; Bases de datos y SQL 0,69; DevOps, integración y despliegue 0,61 |

† Concepto no curricular (Ofimática (Excel) e Inglés): se informa en el mapa pero no entra en la optimización.

La figura 7.4 muestra el mapa completo; solo se rotulan las celdas de 0,5 o más (los valores exactos están en `data/mercado/rol_concepto_2026-2.csv`).

![Mapa de mercado](figuras/fig7_4_mapa_mercado.png)

*Figura 7.4. Frecuencia de cada concepto por rol objetivo († no curricular)*

**Validación de sensatez.** El mapa debe reproducir lo que se sabe del área. Se espera que Análisis de datos y BI y Bases de datos encabecen Analista de datos; que Ingeniería de datos y Nube pesen en Ingeniero de datos; que Frontend domine en Desarrollador frontend y que full stack combine frontend y backend; y que Machine learning encabece Ingeniero de ML. Las seis expectativas se cumplen: cada concepto característico está entre los cinco primeros de su rol.

## 7.4 Vínculo asignatura–concepto

Se calcularon 1 848 pares asignatura–concepto (88 asignaturas × 21 conceptos curriculares). El umbral de similitud, calibrado con 35 pares juzgados a mano (19 positivos, 5 "no sé" excluidos), es 0,119, con F1 0,84 contra ese juicio. Además, un par se vincula si los patrones del catálogo encuentran el concepto en el nombre o la descripción de la asignatura (D23): agregan 19 pares que el umbral no alcanzaba, como Estadística II–Estadística, y en los mismos juicios la unión sube el F1 a 0,87 sin falsos positivos nuevos. En total, 207 pares quedan marcados como "la asignatura enseña el concepto", y 60 de 88 asignaturas (68,2 %) quedan vinculadas a al menos un concepto.

![Distribución de la similitud](figuras/fig7_5_similitud_vinculo.png)

*Figura 7.5. Distribución de la similitud y umbral de decisión*

La tabla 7.11 muestra, por concepto, cuántas asignaturas lo enseñan según el umbral y las tres más similares.

*Tabla 7.11. Asignaturas vinculadas por concepto*

| Concepto | Asignaturas sobre el umbral | Tres más similares (similitud) |
| ---------------- | -----------: | ---------------------------------------- |
| Programación y algoritmos | 14 | Teoría de Lenguajes de Programación (0,24); Estructura de Datos (0,22); Programación Orientada a Objetos (0,21) |
| Desarrollo web frontend | 10 | Desarrollo Web I (0,36); Seguridad Web (0,26); Desarrollo Web II (0,21) |
| Desarrollo backend y APIs | 11 | Desarrollo Web I (0,24); Sistema de Recuperación de Información de web (0,18); Seguridad Web (0,18) |
| Arquitectura y diseño de software | 13 | Fundamentos de arquitectura de software (0,31); Diseño de Experiencia de Usuario (0,25); Programación Orientada a Objetos (0,21) |
| Desarrollo móvil | 6 | Desarrollo Móvil (0,18); Programación Matemática (0,15); Programación para Ingeniería (0,14) |
| Diseño UX/UI | 11 | Diseño de Experiencia de Usuario (0,25); Programación Matemática (0,19); Programación para Ingeniería (0,19) |
| Calidad y pruebas de software | 6 | Calidad de Software (0,27); Testing de software (0,26); Integración y Despliegue de Software (0,24) |
| Ingeniería de requisitos | 10 | Diseño de Experiencia de Usuario (0,19); Gestión de Proyectos de Software (0,18); Diseño y Construcción de Productos de Software (0,17) |
| Gestión de proyectos y métodos ágiles | 13 | Fundamentos de arquitectura de software (0,19); Programación para Ingeniería (0,18); Gestión de Proyectos de Software (0,17) |
| Bases de datos y SQL | 5 | Bases de Datos II (0,36); Bases de Datos I (0,33); Estructura de Datos (0,18) |
| Ingeniería de datos | 14 | Bases de Datos II (0,23); Programación Matemática (0,17); Redes Teleinformáticas I (0,16) |
| Análisis de datos y BI | 10 | Bases de Datos II (0,22); Fundamentos de Analítica (0,20); Bases de Datos I (0,18) |
| Estadística | 9 | Estadística Descriptiva y Exploratoria (0,25); Sistemas Complejos (0,19); Estadística III (0,19) |
| Machine learning e IA | 9 | Introducción a la Inteligencia Artificial (0,25); Procesamiento de Lenguaje Natural (0,20); Técnicas de Aprendizaje Estadístico (0,13) |
| IA generativa y LLM | 5 | Procesamiento de Lenguaje Natural (0,21); Programación Orientada a Objetos (0,15); Introducción a la Inteligencia Artificial (0,14) |
| DevOps, integración y despliegue | 8 | Diseño y Construcción de Productos de Software (0,18); Gestión de Proyectos de Software (0,18); Fundamentos de arquitectura de software (0,15) |
| Computación en la nube | 9 | Servicios en la Nube (0,31); Cátedra de Sistemas: una Visión Histórico-Cultural de la Computación (0,18); Bases de Datos II (0,16) |
| Infraestructura, sistemas operativos y soporte | 13 | Cátedra de Sistemas: una Visión Histórico-Cultural de la Computación (0,23); Desarrollo Web II (0,19); Ciencias de la Computación y Aplicaciones Móviles (0,19) |
| Redes | 10 | Redes y Telecomunicaciones I (0,44); Redes Teleinformáticas I (0,35); Redes Teleinformáticas III (0,28) |
| Seguridad informática | 11 | Criptografía (0,40); Ciberseguridad (0,39); Seguridad Web (0,38) |
| Sistemas empresariales (ERP) | 10 | Teoría de la Organización Industrial (0,20); Desarrollo Móvil (0,18); Ingeniería de Software (0,18) |

Sobre la muestra juzgada, el umbral acierta en 29 pares, marca 3 pares que el juicio humano rechaza y omite 3 que el juicio acepta.

- Aciertos (ejemplos): Ciberseguridad – Seguridad informática (0,389); Calidad de Software – Calidad y pruebas de software (0,266); Testing de software – Calidad y pruebas de software (0,263); Diseño de Experiencia de Usuario – Diseño UX/UI (0,255).
- Vínculos que el juicio rechaza: Bases de Datos II – Infraestructura, sistemas operativos y soporte (0,133); Cátedra de Sistemas: una Visión Histórico-Cultural de la Computación – Arquitectura y diseño de software (0,192); Cátedra de Sistemas: una Visión Histórico-Cultural de la Computación – Computación en la nube (0,182).
- Vínculos que el umbral omite: Redes Neuronales Artificiales y Algoritmos Bioinspirados – Machine learning e IA (0,104); Visión Artificial – Estadística (0,063); Desarrollo Web II – Arquitectura y diseño de software (0,089).

## 7.5 Casos de uso del planificador

Se definieron diez perfiles de estudiante que varían el rol, el avance, la carga máxima y las optativas ya aprobadas (definición en `scripts/validar_casos.py`). La tabla 7.12 resume la salida de cada uno.

*Tabla 7.12. Resumen de los diez casos de validación*

| Caso | Rol | Sem. | Cursadas | Carga máx. | H mín. | Semestres | Optativas | Relevancia | Libre (cr) | Tiempo (s) |
| ---- | ------------- | ----: | --------: | -----: | ----: | ---------: | ---------: | ----------: | -----: | ------: |
| C01 | Analista de datos | 4 | 15 | 18 | 7 | 7 | 11 | 18,3 | 32 | 1,3 |
| C02 | Analista de datos | 7 | 25 | 18 | 4 | 4 | 9 | 17,6 | 23 | 0,1 |
| C03 | Desarrollador backend | 5 | 19 | 18 | 6 | 6 | 14 | 23,4 | 21 | 0,3 |
| C04 | Desarrollador backend | 8 | 26 | 15 | 5 | 5 | 13 | 17,5 | 8 | 0,3 |
| C05 | Ingeniero de datos | 6 | 24 | 18 | 5 | 5 | 10 | 18,6 | 26 | 0,2 |
| C06 | Desarrollador frontend | 5 | 19 | 18 | 6 | 6 | 12 | 22,3 | 30 | 0,4 |
| C07 | Ingeniero de ML | 6 | 24 | 18 | 5 | 5 | 11 | 16,9 | 24 | 0,2 |
| C08 | Ingeniero de ML | 3 | 10 | 20 | 7 | 7 | 12 | 17,9 | 30 | 0,4 |
| C09 | Desarrollador full stack | 7 | 24 | 18 | 4 | 4 | 11 | 19,3 | 15 | 0,1 |
| C10 | Desarrollador full stack | 0 | 0 | 18 | 9 | 9 | 12 | 20,8 | 30 | 2,0 |

Sem. = semestre de la malla hasta el que el estudiante aprobó las obligatorias; Cursadas = asignaturas aprobadas; Semestres = duración del plan devuelto; Optativas = optativas que propone el plan; Relevancia = suma, sobre esas optativas, de la relevancia para el rol (D21, §6.8), multiplicada por 100; Libre (cr) = créditos de libre elección que el plan deja a escogencia del estudiante. Los diez casos se resolvieron con estado óptimo y sin relajar ninguna restricción.

En los diez casos el plan se gradúa en el mínimo teórico de semestres (H mín., la cota que imponen prerrequisitos y carga sin considerar electivas). El tiempo de resolución es de 0,1 a 2,0 s, muy por debajo del límite de 30 s.

La cobertura binaria del rol es de 100 % en los diez casos, igual a su techo. Lo ya cursado más las obligatorias pendientes, que entran al plan sin elección, ya tocan entre 96 % y 100 % del peso del rol: con el umbral calibrado, el núcleo obligatorio enseña casi todos los conceptos curriculares al menos una vez. Por eso la cobertura no sirve para comparar rutas y la tabla no la desglosa: lo que distingue a una ruta de otra es qué optativas elige y cuánto enseñan de lo que el rol pide, que mide la columna Relevancia. La sección 7.5.1 muestra que ese término hace que las optativas cambien con el rol.

### 7.5.1 Sensibilidad al rol

Para ver si la ruta cambia con el rol, un mismo estudiante (obligatorias aprobadas hasta el semestre 5, carga máxima 18) pidió un plan para cada uno de los seis roles, una vez con el objetivo completo y otra con β = 0, es decir, solo con la cobertura. La tabla 7.13 muestra las tres optativas de más relevancia de cada plan y la relevancia total en las dos variantes.

*Tabla 7.13. Optativas por rol para un mismo estudiante (semestre 5)*

| Rol | Optativas más relevantes elegidas (relevancia × 100) | Relevancia con β | Relevancia con β = 0 | Libre (cr) |
| ------------- | ------------------------------------- | ----------: | ----------: | -----: |
| Analista de datos | Bases de Datos II (10,2); Estadística Descriptiva y Exploratoria (2,6); Procesamiento de Lenguaje Natural (1,2) | 18,3 | 2,6 | 32 |
| Desarrollador backend | Bases de Datos II (4,0); Fundamentos de arquitectura de software (4,0); Desarrollo Web I (3,2) | 23,4 | 3,9 | 24 |
| Ingeniero de datos | Bases de Datos II (8,6); Servicios en la Nube (3,0); Fundamentos de arquitectura de software (1,7) | 19,5 | 3,4 | 32 |
| Desarrollador frontend | Desarrollo Web I (6,6); Fundamentos de arquitectura de software (4,4); Bases de Datos II (2,2) | 22,3 | 9,3 | 30 |
| Ingeniero de ML | Procesamiento de Lenguaje Natural (4,0); Bases de Datos II (3,8); Fundamentos de arquitectura de software (1,6) | 17,9 | 5,6 | 30 |
| Desarrollador full stack | Desarrollo Web I (5,4); Fundamentos de arquitectura de software (3,6); Bases de Datos II (3,5) | 20,8 | 4,2 | 30 |

Con el término de especialización, cada rol recibe entre 2,4 y 7,0 veces la relevancia que obtiene la ruta de solo cobertura, y las optativas siguen al rol. La de más relevancia es Bases de Datos II para analista de datos, desarrollador backend e ingeniero de datos; Desarrollo Web I para desarrollador frontend y desarrollador full stack; Procesamiento de Lenguaje Natural para ingeniero de ML. El índice de Jaccard entre los conjuntos de optativas de dos roles es en promedio 0,63: el par más distinto es analista de datos y desarrollador frontend (0,35) y el más parecido analista de datos e ingeniero de datos (0,83), dos roles que comparten buena parte de su demanda. Sin el término, la elección entre optativas que no cambian la cobertura queda a los desempates del solver: 6 de los 15 pares de roles reciben exactamente las mismas optativas, y las diferencias que quedan no responden al rol. Por ejemplo, para desarrollador backend la ruta calculada para desarrollador frontend tiene más relevancia (9,8) que la suya (3,9).

Bases de Datos II y Fundamentos de arquitectura de software aparecen en casi todas las rutas porque enseñan conceptos de peso en todos los roles (SQL, programación, backend). La diferencia entre roles está en el resto de las optativas y en cuántos créditos de libre elección conviene dedicar a optativas del plan: el planificador solo los propone cuando la relevancia por crédito de la optativa supera la cuarta parte de la mejor del rol (ρ = 0,25).

**Robustez frente a D17.** Los planes suponen que los créditos optativos por encima de lo exigido cuentan como libre elección (D17). Siete de los diez casos usan esa regla, con 2 a 12 créditos. Sin la regla, los diez casos terminan en los mismos semestres, los diez casos cumplen todas las restricciones y la relevancia de las optativas cambia a lo sumo 1,3 en la escala × 100. Sin la regla, el plan conserva las optativas relevantes y completa la libre elección con créditos externos: la regla no cambia ninguna conclusión del capítulo.

### Caso C01 en detalle: Analista de datos, semestre 4

*Tabla 7.14. Plan devuelto para el caso C01*

| Sem. | Código | Asignatura | Créd. | Tipología | Aporte al rol |
| ------- | ------- | ------------------ | ----- | -------------- | -------------------- |
| 1 | 3007331 | Simulación de Sistemas | 3 | disciplinar obligatoria | — |
| 1 | 3007847 | Bases de Datos I | 3 | disciplinar obligatoria | Nuevos: Computación en la nube, Desarrollo backend y APIs |
| 1 | 3007852 | Ingeniería de Requisitos | 3 | disciplinar obligatoria | — |
| 1 | 3007865 | Redes y Telecomunicaciones I | 3 | disciplinar obligatoria | Nuevos: Redes |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | — |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Relevancia 0,9 |
| 2 (tent.) | 3010440 | Calidad de Software | 3 | disciplinar obligatoria | Nuevos: Seguridad informática, Calidad y pruebas de software |
| 2 (tent.) | 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria | Nuevos: Machine learning e IA |
| 2 (tent.) | 3006915 | Estadística II | 4 | fundamentacion optativa | Relevancia 0,3 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa | Relevancia 0,3 |
| 2 (tent.) | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | Relevancia 0,5 |
| 3 (tent.) | 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria | — |
| 3 (tent.) | 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria | — |
| 3 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria | — |
| 3 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa | Relevancia 10,2 |
| 3 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa | Relevancia 0,9 |
| 3 (tent.) | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Relevancia 0,4 |
| 4 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa | Relevancia 2,6 |
| 4 (tent.) | 3007872 | Sistemas Complejos | 3 | disciplinar optativa | Relevancia 0,5 |
| 4 (tent.) | 3009137 | Estadística III | 4 | fundamentacion optativa | Relevancia 0,5 |
| 4 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa | Relevancia 1,2 |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 4 | libre elección | — |
| 5 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria | — |
| 5 (tent.) | — | Libre elección a escogencia del estudiante | 14 | libre elección | — |
| 6 (tent.) | — | Libre elección a escogencia del estudiante | 14 | libre elección | — |
| 7 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria | — |

*Tabla 7.15. Horario del primer semestre del caso C01*

| Asignatura | Grupo | Horario |
| ------------------ | ----- | ------------- |
| Simulación de Sistemas | 4 | Martes 14:00–16:00, Miércoles 08:00–10:00 |
| Bases de Datos I | 2 | Martes 16:00–18:00, Jueves 16:00–18:00 |
| Ingeniería de Requisitos | 1 | Martes 18:00–20:00, Jueves 18:00–20:00 |
| Redes y Telecomunicaciones I | 2 | Martes 08:00–10:00, Jueves 08:00–10:00 |
| Fundamentos de Proyectos en Ingeniería | 2 | Martes 10:00–12:00, Jueves 10:00–12:00 |
| Fundamentos de arquitectura de software | 1 | Martes 12:00–14:00, Jueves 12:00–14:00 |

Las optativas de más relevancia para el rol son Bases de Datos II, Estadística Descriptiva y Exploratoria y Procesamiento de Lenguaje Natural; las de relevancia baja completan los créditos optativos exigidos, que deben sumarse con asignaturas de 3 y 4 créditos. Cobertura lograda: 100 %; ningún concepto curricular del rol queda sin cubrir. Quedan 32 créditos de libre elección a escogencia del estudiante.

### Caso C05 en detalle: Ingeniero de datos, semestre 6

*Tabla 7.16. Plan devuelto para el caso C05*

| Sem. | Código | Asignatura | Créd. | Tipología | Aporte al rol |
| ------- | ------- | ------------------ | ----- | -------------- | ---------- |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | — |
| 1 | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | Relevancia 1,5 |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Relevancia 1,7 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Relevancia 3,0 |
| 1 | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa | Relevancia 1,2 |
| 1 | — | Libre elección a escogencia del estudiante | 2 | libre elección | — |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria | — |
| 2 (tent.) | 3006915 | Estadística II | 4 | fundamentacion optativa | Relevancia 0,1 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa | Relevancia 0,0 |
| 2 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa | Relevancia 1,5 |
| 2 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa | Relevancia 0,9 |
| 3 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa | Relevancia 8,6 |
| 3 (tent.) | 3009137 | Estadística III | 4 | fundamentacion optativa | Relevancia 0,1 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 11 | libre elección | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria | — |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 13 | libre elección | — |
| 5 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria | — |

*Tabla 7.17. Horario del primer semestre del caso C05*

| Asignatura | Grupo | Horario |
| ---------------- | ----- | ------------------- |
| Fundamentos de Proyectos en Ingeniería | 6 | Martes 14:00–16:00, Jueves 14:00–16:00 |
| Redes Teleinformáticas I | 2 | Lunes 16:00–18:00, Martes 16:00–18:00, Jueves 16:00–18:00 |
| Fundamentos de arquitectura de software | 1 | Martes 12:00–14:00, Jueves 12:00–14:00 |
| Servicios en la Nube | 1 | Miércoles 08:00–12:00 |
| Procesamiento de Lenguaje Natural | 1 | Miércoles 16:00–20:00 |

Las optativas de más relevancia para el rol son Bases de Datos II, Servicios en la Nube y Fundamentos de arquitectura de software; las de relevancia baja completan los créditos optativos exigidos, que deben sumarse con asignaturas de 3 y 4 créditos. Cobertura lograda: 100 %; ningún concepto curricular del rol queda sin cubrir. Quedan 26 créditos de libre elección a escogencia del estudiante.

## 7.6 Verificación de restricciones

Cada plan se verifica con un programa independiente del modelo de optimización (`src/recomendador/verificar.py`), que revisa las reglas sin usar el solver. La tabla 7.18 muestra el resultado; ✓ significa cero violaciones.

*Tabla 7.18. Verificación independiente de los diez planes*

| Caso | Oblig. | Sin repetir | Prerreq. | Req. avance | Créditos | Carga | Oferta P1 | Sin cruces | TG al final |
| ---- | :------: | :-------: | :--------: | :------: | :--------: | :-----: | :------: | :------: | :-----: |
| C01 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C02 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C03 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C04 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C05 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C06 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C07 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C08 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C09 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| C10 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Los diez planes cumplen todas las restricciones.

## 7.7 Desempeño computacional

La tabla 7.19 da el tiempo de la última ejecución medida de cada etapa en el computador de desarrollo (CPU, sin GPU).

*Tabla 7.19. Tiempo por etapa*

| Etapa | Segundos | Medido el |
| ------------------- | --------: | ---------- |
| Entrenamiento | 301,9 | 2026-11-07 |
| Evaluación | 4,0 | 2026-11-07 |
| Mapa de mercado | 135,7 | 2026-11-07 |
| Vínculo asignatura–concepto | 1,4 | 2026-11-07 |
| Carga de la base SQLite | 0,6 | 2026-11-07 |
| Extracción de la malla | 0,1 | 2026-11-07 |
| Oferta y contenidos (SIA) | 0,0 | 2026-11-07 |
| Plan vigente | 0,0 | 2026-11-07 |
| Consulta del planificador (10 casos) | 0,1–2,0 | — |

Las etapas de construcción que no capturan datos suman 7,4 minutos. Las capturas y el etiquetado dominan el costo de una reejecución porque respetan pausas entre solicitudes. La consulta, que es lo que espera el estudiante, se resuelve en segundos.
