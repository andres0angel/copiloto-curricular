# Registro de decisiones

Estado de las decisiones pendientes de la especificación técnica (§12). Cada entrada dice qué se decidió, con qué evidencia y qué cambió en el código. Alimenta los capítulos de diseño y de limitaciones del informe.

| # | Decisión | Estado | Resolución |
|---|---|---|---|
| D1 | Código del plan en el SIA | Resuelta (06-11-2026) | **3534**. El Buscador de cursos lista dos planes con el mismo nombre: el 3520 es el anterior (66 asignaturas, códigos viejos) y el 3534 coincide con la malla publicada (ver `fuentes_de_datos.md` §2). |
| D2 | Fuente de la malla | Resuelta (16-10-2026) | PDF oficial de la Vicedecanatura, procesado con un extractor validado (ver `fuentes_de_datos.md` §1). |
| D4 | Modelo de embeddings | Resuelta (06-11-2026) | `paraphrase-multilingual-MiniLM-L12-v2` en ONNX cuantizado, con onnxruntime y sin PyTorch. Los textos largos se parten en ventanas de 128 tokens y se promedian. |
| D5 | Modelo de Gemini | Resuelta (06-11-2026; revisada el 07-11-2026) | Flash más reciente con salida de esquema cerrado y razonamiento mínimo. La primera corrida mostró que los modelos 2.5 y 3-flash-preview ya no se abren a cuentas nuevas (404): se pasó a `gemini-3.8-flash` con alternativas 3.6 Flash y Flash-Lite, según la página de deprecaciones de la Gemini API. Para 3.x se deja la temperatura en 1.0, como recomienda Google; la reproducibilidad la da el registro de cada etiqueta con su modelo y su fecha. Si un modelo agota su cuota del día, se sigue con el siguiente. |
| D3 | Portal de vacantes | Resuelta (16-10-2026) | Servicio Público de Empleo como fuente principal y Get on Board como complementaria (ver `seleccion_fuente_vacantes.md`). |
| D6 | Tamaño y diseño de la muestra de prueba | Resuelta (17-10-2026; meta ajustada el 20-10-2026) | 200 vacantes estratificadas por rol, congeladas por `vid` en `data/etiquetado/particion_2026-2.csv`. La meta mínima es etiquetar las primeras 100 del orden balanceado, y 200 si hay tiempo (ver abajo). |
| D7 | Umbral de decisión del clasificador | Resuelta (06-11-2026) | Se elige automáticamente en validación (15 % del entrenamiento), maximizando el F1 micro. La prueba humana no interviene. |
| D8 | Umbral de similitud del vínculo | Resuelta (07-11-2026) | A la similitud se le resta la media de su concepto, porque el nivel de la similitud cruda cambia mucho entre conceptos (media 0,52 en requisitos y 0,20 en frontend). Se probó y descartó el z-score: forzaba vínculos en conceptos que ninguna asignatura enseña. Umbral calibrado: **0,119**, con F1 0,84 sobre 35 pares juzgados a ciegas por Andrés en dos tandas (40 pares, 5 "no sé"). Quedan 188 vínculos y 52 de 88 asignaturas vinculadas. |
| D9 | Topes por tipología y carga máxima | Resuelta (07-11-2026) | Topes de la tabla de agrupaciones del plan publicado (160 créditos): libre elección 32, fundamentación optativa 16, disciplinar optativa 22. Los 32 de libre elección son el 20 % de 160, el mínimo que fija el Acuerdo 033 de 2007 del CSU (art. 9, par. 1). Se usan los créditos exigidos y no la malla por semestres, que es una distribución sugerida (ver abajo). Carga máxima: el Estatuto no fija una por periodo, así que se deja como preferencia del estudiante, con 18 por defecto. |
| D10 | Prerrequisitos alternativos o por créditos | Resuelta (16-10-2026) | El plan sí tiene requisitos por porcentaje de avance (Proyectos en Ingeniería y Trabajo de Grado). Van en la columna `requisito_avance`; el planificador necesita una restricción adicional a R6. |
| D11 | Roles objetivo | Resuelta (17-10-2026) | Seis roles: se agrega `desarrollador_full_stack`. |
| D13 | Carga mínima `Lmin` | Resuelta (17-10-2026) | 10 créditos, no 9: lo fija el Acuerdo 008 de 2008 del CSU, art. 10. |
| D12 | λ (penalización por semestre) | Resuelta (06-11-2026) | 0.05 del peso total del rol. El objetivo es lexicográfico: primero cobertura y semestres, después los desempates (ver D18). |
| D14 | Nivel del catálogo que se etiqueta | Resuelta (20-10-2026) | Dos niveles: 23 conceptos (se etiquetan, entrena el modelo, los usa el recomendador) y 74 herramientas (detalle por patrones). Ver abajo. |
| D15 | Cupos en el periodo 1 | Resuelta (06-11-2026) | La captura se hizo a mitad del 2026-2, así que los cupos disponibles reflejan inscripciones ya hechas. Por eso no se exigen por defecto (`planificador.exigir_cupos: false`); la interfaz permite activarlo. En una captura hecha durante la ventana de inscripción conviene activarlo. |
| D16 | Plan vigente: malla publicada + SIA | Resuelta (06-11-2026) | Prerrequisitos del SIA cuando publica el detalle (9 cambios, entre ellos el de Física Mecánica, mal extraído del PDF), condiciones "k de estas", optativas nuevas programadas y exclusión de las que el SIA ya no asocia al plan. |
| D17 | Créditos optativos de más | Resuelta (07-11-2026) | Se cuentan como libre elección (`excedente_optativo_a_libre`). Ninguna norma lo prohíbe, y el Acuerdo 033 de 2007 admite en libre elección asignaturas de profundización y de otros programas. La regla no cambia ningún resultado: sin ella, los diez casos terminan en los mismos semestres, cumplen todo y la relevancia no cambia (ver abajo). Se puede desactivar en la configuración. |
| D20 | Representación del clasificador | Resuelta (07-11-2026) | Embeddings + TF-IDF de palabras y bigramas, regresión logística con C = 16. Elegida en la validación interna: embeddings solos F1 0,65; TF-IDF 0,79; ambos 0,78. Se conservan los embeddings, que pide el objetivo 3, sin costo medible. Cada entrenamiento repite la ablación. |
| D19 | Referencia de prueba | Resuelta (07-11-2026) | La de Gemini sobre las 100 vacantes etiquetadas a mano, revisada por muestreo: en los desacuerdos con la primera pasada manda Gemini, salvo en 20 que Andrés juzgó a ciegas, en dos tandas de 10; Gemini acertó en 16. Decisión de Andrés, porque al revisar encontró las etiquetas de Gemini más alineadas con los avisos. La primera pasada se reporta aparte como referencia independiente. La calibración del vínculo usa 20 pares por tanda, concentrados en la zona de decisión (máximo 30 respuestas por tanda). Revisa la decisión de la semana 9 de no usar una IA en la referencia de prueba. |
| D22 | Libre elección, afinidad y resumen del SIA | Resuelta (04-12-2026) | Tras revisar la interfaz con un caso real: (1) la libre elección externa ya no puede ser de 1 crédito por semestre y se muestra en materias reales (bloques de 3, con una de 2 o 4); (2) la afinidad se muestra para todas las asignaturas, obligatorias incluidas, con el número 0–100 y los conceptos del rol que la explican; (3) el estudiante puede ingresar los créditos aprobados por tipología de su historia académica del SIA, que mandan sobre lo deducido de las materias marcadas, también para los requisitos de avance; (4) OR-Tools se fija en <9.15 porque Smart App Control de Windows bloquea la 9.15. Los 10 casos siguen cumpliendo todas las reglas con los mismos semestres, cobertura y relevancia. |
| D23 | Vínculo con patrones del catálogo | Resuelta (04-12-2026) | La similitud dejaba sin vínculo asignaturas de descripción corta, como Estadística II–Estadística. Ahora un par también se vincula si los patrones del catálogo hallan el concepto en el nombre o la descripción. Agregan 19 pares (207 en total, 60 de 88 asignaturas); en los 35 juicios el F1 sube de 0,84 a 0,87 sin falsos positivos nuevos. Para la relevancia, esos pares reciben el margen típico (mediana de los vinculados por similitud). Los 10 casos siguen cumpliendo todo en H_min; Jaccard medio entre roles 0,63; relevancia 2,4 a 7,0 veces la de solo cobertura. |
| D21 | Objetivo del planificador: especialización | Resuelta (07-11-2026) | Con el umbral calibrado, la cobertura binaria se satura (las obligatorias ya tocan 96–100 % del peso de cada rol) y no distingue entre optativas. Se suma la relevancia de cada optativa elegida, r_i = Σ_c w_c (s_ic − θ)⁺, con peso β = 1, y cada crédito optativo por encima de lo exigido cuesta μ = ρ · max(r_i / cr_i), con ρ = 0,25, para no llenar la libre elección con optativas de aporte marginal. Ver abajo. |
| D18 | Convenciones del planificador | Resuelta (06-11-2026) | El trabajo de grado va en el último semestre usado. Desempates, solo después de maximizar la cobertura: menos optativas sin aporte, adelantar las compuertas, libre elección en lo que sobre y franjas diurnas entre semana. Se resuelve con CP-SAT, un hilo, semilla fija y límites de tiempo deterministas. |

## D9 y D13 — Carga por periodo según el Estatuto Estudiantil

Fuente: Acuerdo 008 de 2008 del Consejo Superior Universitario (Estatuto Estudiantil).

- **Carga mínima (art. 10).** Un estudiante de pregrado debe inscribir al menos 10 créditos por periodo. El parágrafo permite que el Consejo de Facultad autorice menos, con solicitud justificada. Por eso el planificador exige 10 en todos los periodos menos el último, donde puede quedar solo, por ejemplo, Trabajo de Grado (6 créditos).
- **Carga máxima.** El Estatuto no fija un máximo por periodo. El límite es el cupo total de créditos (art. 11): los créditos del plan más un cupo adicional de la mitad, con un máximo de 80, que se gana a razón de 2 por cada crédito aprobado. La carga máxima por semestre se deja como parámetro que fija el estudiante en la interfaz, con 18 por defecto, la carga más alta de la malla sugerida.
- **Consecuencia para R7.** Los topes por tipología se fijan en los créditos exigidos para graduarse, no en el cupo. Recomendar electivas por encima de lo exigido consumiría cupo sin acercar la graduación.
- **Topes por tipología (cierre, 07-11-2026).** Se toman de la tabla de agrupaciones del PDF oficial del plan, que declara 160 créditos y que el extractor valida agrupación por agrupación (`data/malla/topes.yaml`). La malla por semestres del mismo PDF suma 161 y ubica 23 créditos de optativas de Tecnologías, contra 22 exigidos: esa malla es una distribución sugerida, y lo que el SIA exige para graduarse son los créditos de la tabla. Los 32 créditos de libre elección son exactamente el 20 % de 160, el mínimo del Acuerdo 033 de 2007 del CSU (art. 9, par. 1). Se cerró sin consultar a la dirección del programa, por decisión de Andrés.

## D11 — Full stack como sexto rol

**Contexto.** En la primera captura (lote 2026-2, 17-10-2026) quedaron 290 vacantes con título full stack: es el segundo grupo más grande después de analista de datos. Con los cinco roles originales no entraban a ninguno, y desarrollador frontend quedaba con muestra insuficiente (110 vacantes).

**Opciones evaluadas.**

1. **Rol propio.** El mapa de mercado de cada rol se mantiene homogéneo.
2. **Contar cada vacante full stack en backend y en frontend a la vez.** Ambos roles superan la meta (472 y 400), pero el mapa de frontend absorbería competencias de backend (Java, SQL) y viceversa.
3. **Dejarlas fuera.** Se pierde el segundo perfil más demandado.

**Decisión.** Opción 1, tomada por Andrés el 17-10-2026.

**Cambios.**

- `roles_objetivo` en `config.yaml`.
- `PATRONES_ROL` en `src/vacantes/roles.py`: full stack se evalúa primero, de modo que "Desarrollador Java Full Stack" queda como full stack y no como backend.
- Pruebas en `tests/test_vacantes.py`.

**Pendiente.** Actualizar la lista de roles en la especificación técnica y en la interfaz.

## Desviaciones registradas respecto a la especificación

- **Los raspadores usan `requests` con `truststore`.** Así validan HTTPS con los certificados del sistema operativo. El buscador del Servicio Público de Empleo no envía la cadena de certificados completa: el navegador la completa, pero `certifi` no. La verificación nunca se desactiva.
- **Sin juicio del director sobre los casos (tarea 7.2 de la guía).** La guía preveía someter de tres a cinco casos al juicio del director. Por decisión de Andrés (07-11-2026) no se hizo. Lo reemplazan dos pruebas medibles: la sensibilidad al rol (las optativas cambian con el rol, D21) y la robustez frente a D17. Queda declarado como limitación en el capítulo 9 del informe.
- **El rol se asigna solo por el título (§9.7), nunca por la descripción.** Los títulos genéricos ("Desarrollador") quedan sin rol. Inferir el rol desde la descripción haría circular el mapa de mercado, porque el rol saldría de las mismas palabras con las que después se miden sus competencias.

## D6 — Muestra de prueba

- **Diseño.** 25 vacantes por cada uno de los 6 roles y 50 sin rol, en total 200. Dentro de cada rol, el reparto entre fuentes es proporcional. Semilla fija (42) sobre las vacantes ordenadas por `vid`.
- **Por qué estratificada.** Con una muestra aleatoria simple, frontend (3 % del conjunto) tendría unas 6 vacantes y sus competencias casi no se evaluarían. La estratificación sobrerrepresenta los roles pequeños: el F1 micro se reporta sobre esta muestra y el informe debe declararlo.
- **Congelada.** Se eligió antes de etiquetar con Gemini, que nunca ve estas vacantes. Las vacantes de capturas posteriores van siempre a entrenamiento (`split_de`).
- **Orden de etiquetado.** La página presenta las vacantes en un orden balanceado por rol y por fuente (`orden_balanceado`). Así, cualquier prefijo es a su vez una muestra estratificada, y si el etiquetado se detiene antes de 200, lo hecho sigue siendo representativo.
- **Meta mínima de 100 (20-10-2026).** Para reducir la carga de etiquetado, la meta mínima es el prefijo balanceado de 100 (unas 13 por rol y 25 sin rol); las otras 100 quedan reservadas, fuera de entrenamiento. Se descartó que una IA etiquetara parte de la prueba: la referencia mediría el acuerdo entre dos modelos de lenguaje, cuyos errores están correlacionados, y no la lectura humana. Con 100 vacantes, el intervalo del F1 es unas √2 veces más ancho que con 200. Con el etiquetado por conceptos (D14), 21 de los 23 conceptos tienen al menos 5 casos en las primeras 100; solo quedan por debajo Desarrollo móvil (3) e Ingeniería de requisitos (2). Las cifras son estimaciones con los patrones del catálogo, y las métricas por rol se reportan como indicativas.
- **Ayudas de la página.** El texto de un solo párrafo se parte en líneas al final de cada frase y antes de viñetas en línea, sin quitar ni reescribir palabras. El buscador marca con Enter y busca la palabra a la que se le hace doble clic. Se probó una fila de "más usadas" y se quitó al pasar a 23 conceptos, que caben en una pantalla. No se muestran resúmenes ni competencias sugeridas: un resumen hecho por un modelo decide qué se lee y puede cambiar la etiqueta (por ejemplo, "AWS" resumido como "nube").
- **Etiquetado.** Lo hace Andrés en una página privada que no sugiere competencias, para que la referencia sea independiente de cualquier detector. Los criterios están en `guia_etiquetado.md`, y son los mismos que recibirá Gemini.

## D14 — Dos niveles en el catálogo: conceptos y herramientas

- **Problema (planteado por Andrés el 20-10-2026).** Los cursos del plan se basan en contenidos, no en herramientas. Un programa dice "bases de datos relacionales, SQL, normalización", no "PostgreSQL" ni "Power BI". Con un catálogo de herramientas, la mayoría de las competencias no se conectarían con ningún curso, y el recomendador no podría usarlas.
- **Decisión.**
  - **Conceptos.** Son 23, están en `data/catalogo/conceptos.yaml` y agrupan las 74 herramientas de `catalogo.yaml`. Cada herramienta pertenece exactamente a un concepto, y `src/catalogo/conceptos.py` lo valida.
  - **Quién usa cada nivel.** El etiquetado manual, el de Gemini, el clasificador, el vínculo asignatura–concepto y el recomendador trabajan con conceptos. Las herramientas quedan como detalle para el mapa del mercado y la justificación de la ruta, por ejemplo: "para este rol piden Power BI; en la malla, lo más cercano es…".
- **Por qué también mejora el modelo y la evaluación.**
  - Las clases son más amplias, así que hay más ejemplos por clase.
  - Es justo donde los embeddings aportan sobre los patrones: entender una actividad descrita sin nombrar la herramienta.
  - En las primeras 100 vacantes de prueba hay 4,3 marcas por vacante en vez de 6,4, y 21 de 23 conceptos tienen al menos 5 casos, contra 55 de 74 herramientas.
- **Decisiones de Andrés sobre la agrupación.**
  - Deep learning, NLP y visión se unen a Machine learning ("Machine learning e IA"). Aparecen en 59 de 3 547 vacantes (1,7 %), 34 de ellas del rol de ML, y en 1 de las 100 de prueba. Las 21 que no mencionan ML las nombran junto a IA generativa (agentes, LLM), no como especialidad. El recomendador verá a Visión Artificial, PLN y Redes Neuronales como optativas que cubren el mismo concepto; la justificación las distingue por herramienta.
  - Excel queda como concepto no curricular (*Ofimática*), igual que inglés.
- **Momento.** El cambio se hizo antes de la primera etiqueta, así que no hubo que rehacer nada. La guía (`guia_etiquetado.md`) y la página se actualizaron. El campo `se_marca` de cada concepto es el criterio común para Andrés y Gemini.

## D15–D18 — Recomendador sobre datos reales (06-11-2026)

- **D16, plan vigente.** La malla publicada (PDF de julio de 2024) y el SIA no coinciden del todo:
  - 10 optativas de la malla ya no están asociadas al plan 3534 en el SIA. Entre ellas están Técnicas de Aprendizaje Estadístico, Seguridad Web, Desarrollo Móvil y Desarrollo Web II. Tampoco aparecen en el plan 3520. Se conservan en el plan, pero no se recomiendan.
  - Hay 6 optativas nuevas en el SIA. Se agregan las 2 que están programadas (Testing de software y Fundamentos de arquitectura de software). Las otras 4 no publican prerrequisitos y quedan fuera.
  - Los prerrequisitos del SIA corrigen un error de extracción del PDF: Física Mecánica exige Cálculo Diferencial y Geometría Vectorial, no Estadística I.

  El detalle está en `data/malla/reporte_plan_vigente_2026-2.md`.
- **D17, libre elección.** Que los créditos optativos por encima de lo exigido cuenten como libre elección es un supuesto, aislado en una sola opción de configuración. Se cerró el 07-11-2026 sin consultar a la dirección del programa (decisión de Andrés), con dos argumentos: el Acuerdo 033 de 2007 del CSU (art. 9, lit. c) admite en libre elección asignaturas de profundización y de otros programas, y la regla no altera los resultados. `scripts/validar_casos.py` repite los diez casos sin ella y guarda la comparación en `sensibilidad_rol_<periodo>.json` (`robustez_d17`): mismos semestres, todas las restricciones cumplidas y la misma relevancia; el plan conserva las optativas relevantes y completa la libre elección con créditos externos.
- **D18, objetivo en dos etapas.** Con un solo objetivo ponderado, los desempates (por ejemplo, preferir franjas diurnas) podían restar cobertura. Por eso se resuelve primero la cobertura ponderada menos λ por semestre, se fija ese óptimo y después se optimizan los desempates. Los 10 casos de validación se resuelven en menos de 10 s.

## D21 — Especialización en el objetivo del planificador (07-11-2026)

**Problema.** Con el umbral calibrado (0,119), el vínculo es denso: 188 pares, 52 asignaturas vinculadas, hasta 9 conceptos por asignatura (con D23: 207 pares y 60 asignaturas). Lo ya cursado más las obligatorias pendientes tocan entre el 96 % y el 100 % del peso de cada rol, así que la cobertura llegaba al 100 % en los diez casos con cualquier elección de optativas. El solver elegía las optativas por los desempates, y roles distintos recibían las mismas: analista de datos e ingeniero de datos tenían optativas idénticas, y Redes Teleinformáticas II y III aparecían en la ruta de un analista.

**Alternativas probadas.**
1. *Niveles de cobertura por concepto* (contar un concepto una, dos o tres veces). Seguía saturando: con el vínculo denso, cualquier plan alcanza los niveles.
2. *Cobertura solo con optativas* (que el concepto lo enseñe una optativa, no una obligatoria). También saturaba y castigaba a los roles cuyo núcleo ya está en las obligatorias.
3. *Relevancia ponderada* (adoptada). Cada optativa suma r_i = Σ_c w_c (s_ic − θ)⁺: cuánto supera el umbral en cada concepto del rol, ponderado por el peso del concepto.

**Libre elección.** Con la relevancia, cualquier optativa con r_i > 0 mejora el objetivo, y la ruta proponía 17 o 18 optativas disciplinares, llenando los 32 créditos de libre elección. Esos créditos son del estudiante. Cada crédito optativo por encima de lo exigido cuesta μ = ρ · max_i (r_i / cr_i): una optativa se propone como libre elección solo si su relevancia por crédito supera la fracción ρ = 0,25 de la mejor del rol.

**Resultado** (`data/validacion/sensibilidad_rol_2026-2.json`, sección 7.5.1 del informe). Mismo estudiante (obligatorias hasta el semestre 5), seis roles:
- con el término, la relevancia de cada ruta es de 2,4 a 7,0 veces la de la ruta de solo cobertura (2,3 a 6,5 antes de D23);
- la optativa de más relevancia es Desarrollo Web I para frontend y full stack, Procesamiento de Lenguaje Natural para ML y Bases de Datos II para analista, backend e ingeniero de datos;
- índice de Jaccard medio entre las optativas de dos roles: 0,63 (mín. 0,35, analista–frontend; máx. 0,83, analista–ingeniero de datos); antes de D23 era 0,55. Sin el término, 6 de los 15 pares de roles reciben exactamente las mismas optativas;
- los diez casos siguen cumpliendo todas las restricciones, en H_min semestres, y se resuelven en 0,1–2,0 s.

**Parámetros.** `planificador.peso_especializacion` (β) y `planificador.relevancia_minima_libre` (ρ) en `config.yaml`. Se fijaron por criterio y se revisaron con los casos; no se validaron con estudiantes ni profesores (informe, secciones 9.4 y 9.8).
