# Bitácora de desarrollo

Una entrada por semana: qué se hizo, qué se atascó, qué se decidió y qué sigue. Las entradas desde la semana del 12 de octubre se reconstruyeron a partir del registro de trabajo, los archivos y las decisiones fechadas en `decisiones.md`. La de las semanas 1 a 7 se reconstruyó a partir de los documentos de planeación del proyecto.

## Semanas 1–7 · 24 de agosto – 11 de octubre de 2026 (formulación)

**Qué se hizo**
- Cronograma radicado del 24 de agosto al 12 de diciembre de 2026, en siete fases.
- Hacia la semana 3: propuesta técnica y plan de seguimiento con objetivos, riesgos y mitigaciones.
- 13 de septiembre: especificación técnica v2 y guía de ejecución por fases. El alcance creció de "electivas de un solo periodo" a un plan semestre a semestre hasta graduarse, con horarios en el primer periodo y un pipeline reejecutable por periodo. La fase del planificador pasó de 2 a 3 semanas, a costa de la holgura de la fase final.
- Formato de entrega: código en módulos (`src/`) y un notebook de punta a punta como demostración.
- Primer notebook y revisión de fuentes de vacantes y de la malla.

**Qué se atascó**
- La extracción de la malla desde el PDF oficial no funcionó en este periodo; se resolvió en la semana 8 con un extractor por coordenadas.
- Las tareas de las fases 1 y 2 (malla, fuentes, grafo) se hicieron en la semana 8, después de lo previsto; el resto del trabajo se comprimió en las semanas 8 a 11.

**Qué sigue:** extraer la malla, elegir la fuente de vacantes con una prueba medida y construir el catálogo de competencias.

## Semana 8 · 12–18 de octubre de 2026

**Qué se hizo**
- Malla curricular:
  - Los dos enlaces publicados del PDF devolvían 404 por la migración del sitio de la Facultad; se encontró la copia en `old-minas`.
  - Se escribió un extractor con coordenadas que valida contra los totales del propio PDF, y se registraron las inconsistencias del documento.
- Vacantes:
  - Se eligieron el Servicio Público de Empleo y Get on Board (anexo E).
  - Primera captura: 3,547 vacantes de TI deduplicadas.
- Roles: se asignan por título, con exclusiones de falsos positivos ("desarrollador de marca", vendedores, etc.).
- Catálogo: medición de frecuencias de 91 candidatas y aprobación de 74 herramientas.
- Muestra de prueba: 200 vacantes estratificadas y congeladas.
- Página de etiquetado manual publicada.

**Qué se atascó**
- SSL del SPE en Windows: se resolvió con `truststore`, sin desactivar la verificación.
- Get on Board falló por DNS: se aislaron las fuentes entre sí y se agregaron reintentos.
- El CSV no se podía escribir mientras estaba abierto en Excel: ahora sale un mensaje claro.

**Decisiones**
- D2, D3, D10, D13.
- D11: full stack como sexto rol (290 vacantes).
- Catálogo con inglés, nube y bases de datos genéricas, y sin "IA genérico".

**Qué sigue:** etiquetar la muestra de prueba.

## Semana 9 · 19–25 de octubre de 2026

**Qué se hizo**
- La página de etiquetado quedó con orden balanceado, de modo que cualquier prefijo es representativo, y con ayudas de lectura que no sugieren conceptos.
- Se pasó a etiquetar por concepto (D14): 23 conceptos que agrupan las 74 herramientas.

**Decisiones**
- Meta mínima de 100 vacantes etiquetadas (D6).
- Se descartó que una IA etiquetara parte de la prueba: la referencia mediría el acuerdo entre dos modelos de lenguaje, no la lectura humana.
- Deep learning, NLP y visión se unen a Machine learning.
- Excel queda como concepto no curricular.

**Qué sigue:** terminar el etiquetado; conseguir la clave de Gemini.

## Semanas 10–11 · 26 de octubre – 8 de noviembre de 2026

**Qué se hizo**
- Andrés etiquetó 100 vacantes de prueba, unas 14 por rol y 20 sin rol.
- Captura del SIA (Buscador de cursos público, plan 3534): descripción de 102 asignaturas, oferta 2026-2 con 406 grupos y prerrequisitos de matrícula. Resuelve D1 y los objetivos de oferta y contenidos.
- **Plan vigente** (D16): se unió la malla publicada con el SIA, lo que corrigió un prerrequisito mal extraído e identificó optativas retiradas y nuevas.
- Se construyeron:
  - el etiquetado con Gemini, con salida estructurada y punto de control;
  - los embeddings ONNX sin PyTorch;
  - el entrenamiento y la evaluación con IC bootstrap;
  - el mapa de mercado;
  - el vínculo con calibración;
  - el planificador CP-SAT multiperiodo con horarios;
  - el verificador independiente y la validación de 10 casos;
  - la base SQLite acumulativa con registro de corridas;
  - la interfaz Streamlit y el notebook de punta a punta.

**Qué se atascó**
- La comparación de las 100 etiquetas manuales con los patrones dio un acuerdo bajo (F1 0.46). La primera pasada marcó lo principal de cada vacante, no todo lo pedido. Se propuso una revisión dirigida de los casos dudosos, que reportará ambas cifras.
- Desde el entorno de desarrollo en la nube no se alcanzan Hugging Face, Gemini ni el SIA. El SIA se capturó con el navegador del equipo de Andrés; el modelo de embeddings y el etiquetado con Gemini corren en su Windows.

**Decisiones:** D4, D5, D7, D12, D15, D16 y D18; D17 queda por confirmar con el director.

**Qué sigue**
- Correr `etiquetar_con_gemini.bat`.
- Responder la página de revisión: 10 desacuerdos humano–Gemini y 20 pares para calibrar el vínculo (D19).
- Construir el modelo final, la evaluación y el informe.
- Reunión con el director: topes D9, D17, las 4 inconsistencias del PDF y los 3 a 5 casos para su juicio.

### 6–7 de noviembre de 2026 · corrida final

**Qué se hizo**
- **Etiquetado con Gemini** en el equipo de Andrés, la madrugada del 7: 100 vacantes de prueba y 3 347 de entrenamiento en unas dos horas. Hubo que adaptar el programa cuatro veces:
  - claves nuevas de AI Studio (prefijo "AQ."), que el SDK no aceptaba: se agregó una vía REST;
  - modelos 2.5 cerrados a cuentas nuevas (404): lista de modelos 3.x con descubrimiento y paso automático al siguiente;
  - una petición colgada casi una hora: límite de 240 s y reintento;
  - saturación (503) del modelo principal: tras tres seguidas, se pasa al siguiente modelo.
- **Referencia de prueba (D19).** Andrés decidió que, en los desacuerdos con su primera pasada, mande Gemini, porque al revisar encontró sus etiquetas más alineadas con los avisos. Juzgó a ciegas 20 desacuerdos en dos tandas: Gemini acertó en 16. Esta decisión revisa la de la semana 9 de no usar una IA en la referencia; la primera pasada se conserva y se reporta aparte.
- **Clasificador (D20).** Con embeddings solos, F1 0,65 en validación. La ablación mostró que TF-IDF llega a 0,79 y la concatenación a 0,78; se adoptó la concatenación. En la prueba: F1 micro 0,80 [0,77–0,83], por encima del criterio de 0,70; los patrones llegan a 0,87.
- **Vínculo (D8).** Se cambió la escala a similitud centrada por concepto: el z-score forzaba vínculos y daba 100 % de cobertura en todos los casos. Calibración en dos tandas de 20 pares: umbral 0,119, F1 0,84 sobre 35 pares útiles.
- **Planificador (D21).** Con el umbral calibrado, la cobertura se saturaba y las optativas no cambiaban con el rol. Se probaron niveles de cobertura y cobertura solo por optativas, sin éxito, y se adoptó un término de relevancia por optativa, con un costo para no llenar la libre elección. Para un mismo estudiante, las rutas de los seis roles ahora difieren (Jaccard medio 0,55), y los diez casos siguen en H_min y sin violaciones.
- **Interfaz.** Columna "Afinidad con el rol" en el plan y tabla de las optativas más afines al rol.
- **Notebook** replicable en Colab (`notebooks/copiloto_end_to_end.ipynb`, guía en `docs/guia_colab.md`) y **informe final** compilado a PDF desde los capítulos en Markdown, con el capítulo 7 y los anexos generados desde los datos.

**Qué se atascó**
- La cuota gratuita de Gemini y la saturación del modelo Flash obligaron a etiquetar el 91 % del entrenamiento con Flash-Lite, que marca algo menos que el Flash de la referencia. Queda documentado como limitación (informe, sección 9.3).
- Después de las 10 primeras respuestas, Andrés no encontró la segunda pestaña de la página de revisión (la de calibración). Se agregó el paso automático a la segunda parte, un botón y un contador de respondidas; luego se agregó una segunda tanda de preguntas.

**Decisiones:** D8, D19, D20 y D21 resueltas; D5 revisada. D9 y D17 se cerraron sin consultar al director, por decisión de Andrés: los topes son los del plan publicado (la libre elección coincide con el 20 % del Acuerdo 033 de 2007) y la regla del excedente optativo no cambia ningún resultado de los diez casos. El juicio del director sobre 3 a 5 casos se reemplazó por las pruebas de sensibilidad al rol y de robustez.

- **Repositorio público** en github.com/andres0angel/copiloto-curricular. Antes de publicarlo se ocultaron los correos y teléfonos de reclutadores que traían 19 avisos (`ocultar_contactos`, aplicado al consolidar) y se reentrenó: el F1 micro pasó de 0,81 a 0,80 y las demás conclusiones no cambiaron. El notebook abre en Colab desde el README.

**Qué sigue:** sustentación.
