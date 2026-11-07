# Capítulo 3. Estado del arte

El trabajo se sitúa en la intersección de tres líneas: la extracción de competencias de ofertas laborales, los sistemas de recomendación de asignaturas y la planificación académica como problema de optimización. Este capítulo revisa cada una y cierra con el vacío que se atiende.

## 3.1 Extracción de competencias de ofertas laborales

Khaouja et al. [6] revisaron la identificación de habilidades en avisos de empleo y distinguieron tres familias de métodos:

- **Basados en diccionarios o taxonomías:** buscan en el texto términos de una lista curada. Son precisos para menciones literales, pero no reconocen paráfrasis ni habilidades descritas por su actividad.
- **Basados en modelos de tópicos y agrupamiento:** descubren grupos de términos sin supervisión. Exigen interpretar los grupos a mano.
- **Basados en aprendizaje supervisado:** aprenden de ejemplos etiquetados a marcar menciones (extracción por *spans*) o a asignar habilidades de un catálogo (clasificación).

La revisión de Senger et al. [7] sobre métodos de aprendizaje profundo confirma la transición hacia modelos basados en *transformers* y señala dos cuellos de botella: la escasez de datos anotados y la falta de comparabilidad entre trabajos con catálogos distintos.

En la extracción por *spans*, SkillSpan [8] publicó un corpus de avisos en inglés anotado por expertos con habilidades "duras" y "blandas". Mostró que un BERT adaptado al dominio de empleo (JobBERT) mejora la detección. Este enfoque produce menciones textuales que luego hay que normalizar contra un catálogo.

En la clasificación contra un catálogo, Gugnani y Misra [9] usaron embeddings de documento para inferir también habilidades **implícitas** en el aviso, y las aplicaron a la recomendación de empleos.

Decorte et al. [10] abordaron la clasificación contra los miles de habilidades de ESCO [12] como un problema de etiquetas extremo, y usaron un modelo de lenguaje grande para **generar datos sintéticos de entrenamiento**, a falta de anotación humana a gran escala. Nguyen et al. [11] evaluaron directamente modelos de lenguaje grandes como extractores de habilidades. Hallaron que son competitivos sin entrenamiento, pero tienden a sobregenerar y a confundir el formato de las menciones, lo que refuerza la necesidad de validar sus salidas.

Las taxonomías públicas, como ESCO [12] en Europa y O*NET [13] en Estados Unidos, ofrecen catálogos de miles de ocupaciones y habilidades. Este trabajo **no adopta ninguna directamente**, por tres razones:

1. Su granularidad es excesiva para el propósito. ESCO distingue miles de habilidades, mientras que los programas de curso se describen con unas decenas de áreas de contenido.
2. Su vocabulario no corresponde al mercado colombiano de tecnología ni al de los programas de la Universidad.
3. Lo que el recomendador necesita es un catálogo que aparezca **a la vez** en las vacantes y en los contenidos de las asignaturas.

El catálogo propio de dos niveles (conceptos y herramientas, sección 6.4) responde a esa necesidad y se construyó con evidencia de frecuencia, como recomienda la literatura.

Börner et al. [14] cuantificaron, con análisis de texto a gran escala, la brecha entre las habilidades que piden los empleos, las que enseñan los programas y las que aparecen en la investigación. Mostraron que comparar automáticamente el texto de vacantes y de programas académicos es viable e informativo. Su objetivo era diagnóstico, a nivel de sistema educativo, no la recomendación a un estudiante.

## 3.2 Sistemas de recomendación de asignaturas

La revisión sistemática de Urdaneta-Ponte et al. [15] clasifica los recomendadores educativos en tres grupos:

- **De filtrado colaborativo:** recomiendan lo que eligieron estudiantes parecidos.
- **Basados en contenido:** comparan atributos de los cursos con el perfil del estudiante.
- **Híbridos.**

La mayoría optimiza el ajuste a las preferencias o el desempeño esperado, no un objetivo externo como la empleabilidad.

En la línea colaborativa, Pardos et al. [17] entrenaron redes recurrentes sobre las trayectorias de inscripción de miles de estudiantes de UC Berkeley y discutieron la **escrutabilidad** de las recomendaciones neuronales: si el estudiante no entiende por qué se le recomienda algo, no confía en la recomendación. Jiang et al. [16] extendieron esa línea a la recomendación **orientada a una meta**: sugerir cursos que mejoran la probabilidad de un desempeño objetivo en un curso futuro. Morsy y Karypis [18] incorporaron la nota esperada como criterio.

Todos estos enfoques necesitan **historiales de muchos estudiantes**. Este proyecto no tiene acceso a esos datos: el alcance excluye la información académica protegida. Por eso el filtrado colaborativo no aplica, y la recomendación debe derivarse de información pública (vacantes, malla y oferta) y de reglas explícitas.

Parameswaran et al. [19] señalaron que la recomendación de cursos es un caso de **recomendación con restricciones complejas**: prerrequisitos, requisitos de grado y oferta por periodo. Mostraron que ignorarlas produce recomendaciones inválidas, y que satisfacerlas convierte el problema en uno combinatorio. Esa observación es la base de la formulación de este trabajo: la recomendación no se presenta como una lista ordenada, sino como un plan que cumple el reglamento.

## 3.3 Planificación académica como problema de optimización

Conviene distinguir dos problemas que comparten vocabulario:

- **El institucional** (*course timetabling*): asignar franjas, aulas y docentes a los cursos que ofrece una universidad. Lo revisaron Schaerf [22] y una amplia literatura posterior.
- **El del estudiante** (*degree planning*): elegir qué cursar y cuándo, dada la oferta. Es el de este trabajo.

En el problema del estudiante, Bowman [20] desarrolló planes de estudio óptimos para un programa de posgrado con pocas secciones por curso, para reducir los cambios de último momento y asegurar la graduación a tiempo. Christou et al. [21] formularon un modelo de programación lineal entera mixta para el American College of Greece:
- genera planes personalizados que cumplen las reglas de la institución;
- optimiza a la vez graduarse pronto, equilibrar la dificultad y maximizar la nota esperada, estimada con aprendizaje automático;
- el solucionador resuelve en segundos lo que a un asesor le tomaba más de una hora.

Ambos trabajos muestran que la programación entera es una herramienta adecuada para el problema del estudiante y que resuelve instancias reales en tiempos de uso interactivo. Ninguno incorpora la demanda del mercado laboral como criterio.

## 3.4 Vacío que atiende este trabajo

Las tres líneas tienen las piezas por separado:

- La extracción de competencias sabe leer el mercado, pero no se conecta con decisiones curriculares individuales.
- Los recomendadores de asignaturas personalizan, pero optimizan preferencias o notas, dependen de historiales que aquí no existen y rara vez garantizan factibilidad.
- La planificación por optimización garantiza factibilidad, pero optimiza tiempos y notas, no la pertinencia laboral.

Este trabajo combina las tres en un sistema para un programa concreto:

1. un **modelo propio** que extrae la demanda del mercado del texto libre de las vacantes, entrenado por destilación de un modelo de lenguaje grande y evaluado contra una referencia revisada a mano;
2. un **vínculo explícito** entre esa demanda y el contenido de cada asignatura, con un catálogo diseñado para existir en ambos lados;
3. un **planificador de optimización entera** que convierte la demanda en un plan semestre a semestre, que cumple todas las restricciones del plan y de la oferta y que explica cada elección.

Hasta donde alcanzó esta revisión, no hay un sistema que una la demanda laboral extraída automáticamente con las restricciones curriculares reales de un programa colombiano para recomendar a un estudiante individual. Ese es el aporte.
