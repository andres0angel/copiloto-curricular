# Capítulo 2. Marco conceptual

Este capítulo explica solo los conceptos que el proyecto usa, y hasta el nivel necesario para entender las decisiones de los capítulos 5 y 6.

## 2.1 Grafos dirigidos acíclicos y planificación curricular

Un plan de estudios con prerrequisitos se representa como un grafo dirigido G = (V, E):
- cada asignatura es un nodo;
- cada relación "p es prerrequisito de i" es una arista p → i.

El grafo debe ser **acíclico**: si hubiera un ciclo, ninguna de sus asignaturas podría cursarse primero. Por eso validar la aciclicidad es una prueba de calidad de los datos. Un ciclo indica un error de transcripción.

En un grafo dirigido acíclico existe al menos un **orden topológico**: una secuencia de nodos en la que cada arista va hacia adelante [23]. Cualquier orden topológico es un orden válido para cursar las asignaturas si se toma una por periodo. El problema real tiene dos complicaciones:
- en cada periodo se cursan varias asignaturas, hasta una carga máxima de créditos;
- hay prerrequisitos de otras formas, como "una de estas" o "cursar a la vez".

De ahí salen dos medidas útiles:

- **Asignaturas compuerta:** las que tienen más descendientes en el grafo, es decir, las que desbloquean, directa o indirectamente, más asignaturas. Atrasar una compuerta atrasa todo lo que cuelga de ella.
- **Ruta mínima de graduación (H_min):** el menor número de periodos en que es posible terminar lo pendiente respetando prerrequisitos y carga. Programar tareas con precedencias y capacidad por periodo es NP-difícil en general. Aquí se calcula con una heurística por niveles que prioriza las compuertas. Esa cota sirve para fijar el horizonte del optimizador, que luego encuentra el plan óptimo dentro de él (sección 6.8).

## 2.2 Representación vectorial de texto

Un **embedding** es un vector de números reales que representa un texto, de modo que textos con significado parecido quedan cerca en el espacio vectorial. La similitud se mide con el **coseno** del ángulo entre vectores: 1 si apuntan en la misma dirección y 0 si son ortogonales.

Esa propiedad es la que el proyecto aprovecha. Dos textos que no comparten palabras pueden quedar cerca, por ejemplo "construir pipelines de datos" y "ETL con Airflow", o "bases de datos relacionales" y "SQL".

Los embeddings de oraciones modernos se obtienen con redes *transformer* preentrenadas en grandes corpus y ajustadas para que oraciones parafraseadas produzcan vectores cercanos. Sentence-BERT [24] mostró que ese ajuste, con redes siamesas sobre BERT, produce vectores aptos para comparar con coseno a bajo costo.

Para el español, y para un corpus que mezcla español con términos técnicos en inglés, conviene un modelo **multilingüe**. Reimers y Gurevych [25] propusieron *destilar* un modelo monolingüe de alta calidad en uno multilingüe: el alumno aprende a producir para cada traducción el mismo vector que el maestro produce para la oración original. El modelo usado aquí, `paraphrase-multilingual-MiniLM-L12-v2`, sigue esa receta:
- tiene 12 capas y vectores de 384 dimensiones;
- es una arquitectura MiniLM [26] con el vocabulario de XLM-R [27];
- corre en CPU en milisegundos por texto.

Su ventana es de 128 *tokens*, así que los textos largos se parten en ventanas y se promedian sus vectores.

## 2.3 Clasificación multietiqueta

En la clasificación **multiclase** cada ejemplo pertenece a exactamente una clase. En la **multietiqueta** cada ejemplo puede tener cualquier subconjunto de etiquetas [28], [29]. Una vacante pide a la vez SQL, nube y gestión ágil: es un problema multietiqueta.

La estrategia más simple, y una línea base difícil de superar con pocos datos, es **uno contra el resto** (*binary relevance*): un clasificador binario independiente por etiqueta. Ignora las correlaciones entre etiquetas, pero escala bien, se entrena en segundos y produce probabilidades interpretables por etiqueta. Con una regresión logística sobre embeddings:
- cada clasificador es un hiperplano en el espacio semántico;
- el **umbral de decisión** convierte la probabilidad en una marca.

Elegir ese umbral en un conjunto de validación separado evita ajustar el modelo a la prueba.

**Métricas.** La exactitud no sirve: en una matriz vacante × concepto casi todas las celdas son 0, y un clasificador que nunca marca nada tendría una exactitud cercana al 80 %. Se usan precisión (P), cobertura o *recall* (R) y su media armónica F1:
- **F1 micro:** suma aciertos, falsos positivos y falsos negativos de todas las etiquetas antes de calcular. Pesa más lo frecuente y resume el desempeño global.
- **F1 macro:** promedia el F1 de cada etiqueta. Trata igual a cada concepto, y por eso delata los conceptos raros mal aprendidos.

Como la muestra de prueba es finita, se reportan intervalos de confianza por **bootstrap** [35]: se remuestrean las vacantes con reemplazo, se recalcula la métrica miles de veces y se toman los percentiles 2,5 y 97,5.

## 2.4 Programación lineal entera

Un problema de **programación entera** optimiza una función lineal sobre variables que deben tomar valores enteros, sujetas a restricciones lineales [33]. Con variables binarias (0/1) se modelan decisiones discretas: "la asignatura i se cursa en el periodo t". Las restricciones lógicas se vuelven desigualdades: "si se cursa i en t, sus prerrequisitos se cursaron antes".

El problema es NP-difícil en general: no se conoce un algoritmo que lo resuelva en tiempo polinomial para todo caso. Aun así, los solucionadores modernos resuelven en segundos instancias de miles de variables porque combinan varias técnicas:
- la **relajación lineal**, que permite valores fraccionarios y da cotas para podar el árbol de búsqueda;
- planos de corte;
- propagación de restricciones;
- búsqueda guiada.

Este proyecto usa CP-SAT, de OR-Tools [34]. CP-SAT combina programación por restricciones, satisfacibilidad booleana y programación lineal, y se adapta bien a modelos con muchas restricciones lógicas, como los cruces de horario.

Dos nociones son clave:
- **Factibilidad:** si existe alguna solución que cumpla todas las restricciones. Cuando no existe, el modelo es infactible y hay que relajar restricciones en un orden justificado.
- **Optimización lexicográfica:** cuando hay varias metas en jerarquía, se optimiza la primera, se fija su valor y luego se optimiza la segunda. Así una meta secundaria nunca sacrifica la principal.

## 2.5 Modelos de lenguaje como herramienta de etiquetado

Entrenar un clasificador supervisado exige ejemplos etiquetados, y etiquetar miles de vacantes a mano es costoso. Una alternativa reciente es usar un **modelo de lenguaje grande** como anotador. Gilardi et al. [31] encontraron que ChatGPT superó a anotadores de plataformas de *crowdsourcing* en varias tareas de clasificación de texto, a una fracción del costo.

El esquema es una forma de **destilación** [30]: un modelo "maestro" grande y costoso etiqueta, y un modelo "alumno" pequeño y barato aprende a imitarlo. El alumno corre en local, sin red y sin costo por consulta, que es lo que exige el sistema entregado.

El riesgo es que **el alumno hereda los sesgos y errores del maestro**. Si el maestro infiere habilidades que el texto no menciona, el alumno aprenderá a inferirlas también. Por eso las etiquetas de un modelo de lenguaje deben validarse contra una muestra humana [32]. En este proyecto esa muestra humana es la vara de medir del alumno y también la del maestro (sección 4.5).
