# Capítulo 9. Limitaciones

Este capítulo declara lo que el sistema no puede garantizar y por qué. Cada limitación dice de dónde viene, qué resultado compromete y qué la mitiga, si algo lo hace. Las cifras remiten al capítulo 7.

## 9.1 Vigencia temporal de los datos

Los datos del sistema no caducan al mismo ritmo. Ordenados de lo que caduca primero a lo que caduca último:

1. **Cupos.** La oferta se capturó el 7 de noviembre de 2026, a mitad del periodo 2026-2, cuando las inscripciones ya estaban hechas. Los cupos disponibles de ese día no dicen nada sobre los de la próxima inscripción. Por eso el planificador no los exige por defecto (D15): el plan puede proponer en el primer semestre un grupo que se llene antes de que el estudiante inscriba.
2. **Grupos y horarios.** Valen para un periodo. El primer semestre del plan es firme solo si la captura corresponde al periodo que el estudiante va a inscribir; recomendar para 2027-1 con la oferta de 2026-2 es, en sentido estricto, una aproximación.
3. **Vacantes.** El lote se capturó en un solo día (17 de octubre de 2026). La demanda de conceptos amplios, como bases de datos o desarrollo backend, cambia en años; la de herramientas concretas, en meses. La decisión de etiquetar por concepto y no por herramienta (D14) hace que el mapa de mercado envejezca más despacio que un catálogo de herramientas, pero no lo vuelve permanente: un concepto como IA generativa no existía hace pocos años.
4. **Contenidos y prerrequisitos.** Cambian poco entre periodos, pero cambian: la conciliación entre la malla publicada y el SIA encontró nueve prerrequisitos distintos y diez optativas que el SIA ya no asocia al plan (D16).
5. **Malla.** La versión usada es de julio de 2024. Cambia solo con una reforma curricular, que obliga a extraerla de nuevo.

El diseño asume esta caducidad en vez de esconderla: cada dato lleva su fecha de captura, la interfaz la muestra en el panel de supuestos y el runbook de reejecución (anexo I) dice qué recapturar cada periodo.

## 9.2 Tamaño de los conjuntos de datos

**Prueba.** La referencia de prueba tiene 100 vacantes, la meta mínima de D6, y no las 200 previstas. Con 100 vacantes, el F1 micro se estima con un intervalo de confianza de varios puntos (tabla 7.5), suficiente para comparar el clasificador con la línea base de patrones solo cuando la diferencia es grande. El F1 macro y el F1 por concepto son menos estables: dos conceptos (Redes y Diseño UX/UI) tienen menos de cinco vacantes de soporte en la prueba, y su F1 no se interpreta (tabla 7.7). Las cifras por rol se apoyan en 11 a 20 vacantes cada una y sirven solo para detectar diferencias grandes.

**Entrenamiento.** Las 3347 vacantes de entrenamiento son suficientes para un clasificador lineal sobre embeddings de 384 dimensiones, pero las etiquetas de los conceptos raros son pocas. Un concepto necesita al menos cinco ejemplos positivos para tener clasificador propio; los conceptos poco pedidos en el mercado colombiano (redes, desarrollo móvil, seguridad) quedan con pocos positivos y su detección es la menos confiable.

**Roles.** Desarrollador frontend quedó con 110 vacantes, por debajo del mínimo de 150 fijado en la metodología (tabla 7.2). Su mapa de mercado es el menos estable de los seis. La interfaz lo advierte.

**Calibración del vínculo.** El umbral se fijó con 35 pares útiles (40 juzgados, 5 "no sé"), juzgados por una sola persona y concentrados en la zona donde se decide. Es suficiente para ubicar el umbral en la zona correcta de la distribución, no para afinarlo a la segunda cifra decimal: la curva de F1 es plana entre 0,11 y 0,12, y umbrales de 0,09 a 0,13 dan F1 de 0,74 a 0,84 sobre la misma muestra.

## 9.3 Sesgo del etiquetado asistido

El clasificador aprende de las etiquetas de Gemini. Hereda, por construcción, sus criterios: si Gemini marca de más un concepto cuando la vacante solo lo menciona, el clasificador aprende a hacer lo mismo. La evaluación contra la referencia humana mide ese sesgo, pero no lo corrige.

Además, el maestro no fue uno solo. Las etiquetas de entrenamiento vienen en un 91 % de Gemini 3.5 Flash-Lite y las de prueba de Gemini Flash (sección 6.5), porque el modelo principal estaba saturado la noche del etiquetado. Flash-Lite marca algo menos que Flash, así que el clasificador aprendió de un maestro un poco más conservador que el que fija la referencia. Repetir el etiquetado del entrenamiento con un solo modelo Flash, con una cuota de pago, eliminaría esta fuente de error.

La referencia de prueba agrava este punto. Por decisión del autor (D19), es la de Gemini revisada a mano por muestreo: en los desacuerdos con la primera pasada manda Gemini, salvo en los veinte que se juzgaron. La tabla principal de la sección 7.2 mide, por eso, sobre todo cuánto reproduce el clasificador a su maestro, y no cuánto se acerca a un juicio humano independiente. Tres límites acompañan esa decisión:

- **Un solo anotador**, que además es quien desarrolla el sistema. No hay una segunda anotación independiente, así que no se puede reportar el acuerdo entre anotadores, que es la medida habitual de cuán bien definida está la tarea.
- **La primera pasada marcó menos de lo que la guía pedía**: tendió a marcar lo principal de cada aviso y no todo lo que pide. Por eso no sirve, sola, como referencia, aunque sea la única independiente de Gemini.
- **Veinte juicios son pocos** para estimar con precisión cuánto acierta Gemini en los desacuerdos: acertó en 16, y el intervalo de Wilson al 95 % va de 58 % a 92 %. Dan el orden de magnitud, no una cifra fina, y cubren 20 de 493 desacuerdos.

El informe reporta las cifras contra la primera pasada y contra la referencia revisada (sección 7.2), para que el lector vea cuánto depende el resultado de la referencia elegida.

## 9.4 Calidad desigual de los contenidos programáticos

El vínculo asignatura–concepto es tan bueno como el texto que describe cada asignatura:

- **Cobertura.** 12 de las 88 asignaturas del plan vigente no tienen descripción en el SIA (tabla 7.4). Para ellas, el texto se reduce al nombre y a la agrupación, y el vínculo depende de que el nombre sea explícito ("Bases de Datos I" lo es; "Proyecto Integrado de Ingeniería", no).
- **Heterogeneidad.** Las descripciones disponibles van de 17 a 305 palabras (mediana 110). Unas listan contenidos; otras solo objetivos generales. Una descripción corta y genérica produce similitudes bajas con todos los conceptos, aunque el curso los enseñe.
- **Profundidad.** La similitud de embeddings mide proximidad temática, no profundidad. Un curso que dedica una semana a un tema y otro que le dedica el semestre pueden quedar con similitudes parecidas. El umbral calibrado separa "lo enseña" de "no lo enseña"; la relevancia del planificador (D21) usa además cuánto supera cada par el umbral, pero ese margen sigue midiendo cercanía de vocabulario, no horas de clase. Nadie juzgó a mano si el orden de relevancia de las optativas coincide con el que daría un profesor.
- **Modelo genérico.** El modelo de embeddings es multilingüe y de propósito general; no se ajustó al dominio. Términos técnicos poco frecuentes en su entrenamiento pueden quedar mal representados.

El efecto práctico va en las dos direcciones. Un concepto que un curso enseña sin nombrarlo en su descripción no cuenta, y un curso que nombra una tecnología sin enseñarla cuenta de más; en la calibración hubo 3 errores de cada tipo en 35 pares (sección 7.4). Con el umbral calibrado, el vínculo resultó permisivo: la cobertura binaria llega al 100 % en todos los casos, y por eso el planificador distingue las rutas por relevancia y no por cobertura (sección 8.1).

## 9.5 Supuesto de oferta estable

El planificador asume que las asignaturas programadas en 2026-2 se ofrecen en todos los periodos siguientes. Es el supuesto más fuerte del sistema y afecta solo a los semestres 2 en adelante, que por eso se presentan como tentativos.

El supuesto falla con las electivas intermitentes: una optativa que se dicta un semestre sí y otro no puede aparecer en un semestre tentativo en que no se ofrecerá. No hay series históricas de oferta para estimar la probabilidad de cada asignatura; con una sola captura, cualquier modelo de la oferta futura sería una suposición más. El efecto se acota de dos formas:

- **Las obligatorias**, que son la mayoría de los créditos de un plan, se ofrecen todos los semestres, así que el supuesto rara vez cambia la duración del plan.
- **El plan se recalcula cada semestre** con la oferta nueva, de modo que un semestre tentativo nunca se inscribe sin volver a pasar por el planificador.

El trabajo futuro (capítulo 10) propone acumular capturas por periodo para reemplazar el supuesto por una frecuencia observada.

## 9.6 Alcance a un solo programa

El sistema cubre el plan 3534 de Ingeniería de Sistemas e Informática de la Sede Medellín. Hay tres consecuencias:

- **La libre elección se modela como créditos genéricos.** No se recomiendan asignaturas concretas de otros programas, aunque algunas enseñen conceptos del rol (por ejemplo, cursos de estadística de otras facultades).
- **Otras ingenierías requieren recaptura.** La arquitectura lo permite (sección 5.5), pero no se probó: no hay evidencia de que la extracción de la malla funcione con los PDF de otros programas sin ajustes.
- **Los roles son de software y datos.** El catálogo y los seis roles se definieron para este programa. Una ingeniería con otro perfil profesional necesita roles y, posiblemente, conceptos nuevos.

## 9.7 Las vacantes miden la demanda presente

El mapa de mercado describe lo que pedían las vacantes publicadas en octubre de 2026. Un estudiante que hoy está en cuarto semestre se gradúa, en el mejor caso, en 2028. El sistema no pronostica la demanda; recomienda para el mercado de hoy. Trabajar por concepto, y no por herramienta, reduce el riesgo, pero no lo elimina.

Las fuentes también recortan el mercado:

- **El Servicio Público de Empleo** concentra vacantes de empresas que publican por esa vía, con muchos cargos técnicos y de soporte (los títulos sin rol más repetidos son "auxiliar de sistemas" y "técnico en sistemas", sección 7.1), y el 78 % de sus avisos llega truncado.
- **Get on Board** concentra empresas de tecnología, muchas con trabajo remoto para Latinoamérica.
- **Faltan portales de uso masivo** cuyos términos prohíben el raspado (capítulo 4). La muestra no representa por igual a todos los sectores ni a todas las ciudades.

Además, el rol se asigna solo por el título de la vacante. Los títulos genéricos ("Desarrollador", "Ingeniero de software") quedan sin rol y no entran en el mapa, aunque sí en el entrenamiento. Inferir el rol desde la descripción ampliaría la muestra, pero haría circular el mapa: el rol saldría de las mismas palabras con que después se miden sus conceptos.

## 9.8 Supuestos normativos y de diseño

Dos parámetros del planificador dependen de una interpretación del reglamento que el autor cerró sin consultar a la dirección del programa, y otros dos se fijaron por criterio de diseño:

- **Los topes por tipología** (D9): 32 créditos de libre elección, 16 de fundamentación optativa y 22 de disciplinar optativa, tomados de la tabla de agrupaciones del plan publicado. Los 32 de libre elección coinciden con el mínimo del 20 % que fija el Acuerdo 033 de 2007 del CSU, pero ninguna fuente distinta del propio PDF confirma los otros dos. Si el SIA exigiera otra cifra, el plan propondría más o menos optativas.
- **Los créditos optativos por encima del tope** (D17): se cuentan como libre elección. Ninguna norma consultada lo regula de forma expresa. Sin la regla, los diez casos dan los mismos semestres y la misma relevancia (sección 7.5.1), así que el supuesto no afecta los resultados.
- **El peso de la relevancia (β = 1) y el umbral de la libre elección (ρ = 0,25)** (D21). Se eligieron para que la cobertura conserve la prioridad y para que la libre elección quede casi siempre a escogencia del estudiante, y se revisaron con los diez casos y la prueba de sensibilidad al rol (sección 7.5.1). No se validaron con estudiantes: otro valor de ρ cambia cuántas optativas propone el plan como libre elección.

Los cuatro están aislados en `config.yaml`. Si la interpretación cambia, se cambia esa opción y se reejecutan los casos, sin tocar el código.

El planificador supone además que el estudiante aprueba todo lo que inscribe. No modela la probabilidad de reprobar ni las cancelaciones, que en la práctica alargan los planes.

## 9.9 El sistema no sustituye la asesoría académica

El copiloto optimiza una sola cosa: qué tanto enseña la ruta de lo que piden las vacantes de un rol (cobertura y relevancia), sin alargar la carrera. No considera:

- el rendimiento del estudiante ni la dificultad de cada asignatura;
- sus intereses más allá del rol elegido;
- la calidad de la enseñanza de cada grupo;
- restricciones personales, como un horario de trabajo, salvo la carga máxima por semestre.

Tampoco se ha validado con personas distintas del autor: no hay estudio de usabilidad con estudiantes, y los planes no pasaron por el juicio de un asesor o del director, que la guía de fases preveía (sección 4.5). Lo que respalda que los planes son razonables es medible pero interno: el verificador independiente, la sensibilidad al rol y la robustez frente a los supuestos normativos (sección 7.5). Es un apoyo para preparar la conversación con el asesor, no un reemplazo de ella. La interfaz lo dice así.
