# Copiloto de ruta curricular — Ingeniería de Sistemas e Informática

Práctica Académica Especial · Facultad de Minas · Universidad Nacional de Colombia, Sede Medellín
Autor: Andrés Felipe Díez Ángel · Director: Jaime Alberto Guzmán Luna · Datos del periodo 2026-2

[![Abrir la app](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://copiloto-curricular-unal.streamlit.app) [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andres0angel/copiloto-curricular/blob/main/notebooks/copiloto_end_to_end.ipynb)

**Usar el copiloto en la nube, sin instalar nada:** https://copiloto-curricular-unal.streamlit.app (Streamlit Community Cloud; si estuvo inactiva, tarda un minuto en despertar).

## Qué hace

El estudiante da dos entradas:
- un **rol objetivo**: analista de datos; desarrollador backend, frontend o full stack; ingeniero de datos o de machine learning;
- las **asignaturas que ya aprobó**.

Con eso, el sistema propone un plan semestre a semestre hasta graduarse. El plan elige las optativas que más enseñan de los conceptos que el mercado laboral pide para ese rol (cobertura y relevancia, D21) y respeta lo siguiente:
- prerrequisitos y requisitos de avance;
- créditos exigidos por tipología;
- carga mínima y máxima por semestre;
- en el primer semestre, la oferta real del SIA, con grupos sin cruces de horario.

Cada asignatura recomendada trae su justificación.

La demanda del mercado sale de 3 547 vacantes leídas con un **modelo propio de clasificación**: embeddings multilingües y TF-IDF, con una regresión logística por concepto. Ese modelo marca qué conceptos pide cada aviso. Se entrenó con etiquetas de Gemini y se evaluó contra una referencia revisada a mano. Gemini solo se usó durante el desarrollo. El sistema entregado corre en local, en CPU y sin servicios externos.

**Resultados principales (periodo 2026-2):**
- **Clasificador:** F1 micro de 0,80 (IC 95 % 0,77–0,83) contra la referencia de prueba; el criterio de aceptación era 0,70.
- **Mapa de mercado:** coherente con lo que se sabe del área en los seis roles.
- **Vínculo asignatura–concepto:** similitud de embeddings con umbral calibrado con 35 pares juzgados a mano, más los patrones del catálogo (F1 0,87 contra esos juicios).
- **Planes de validación:** los diez casos cumplen todas las restricciones del reglamento y de la oferta, terminan en el mínimo de semestres y se resuelven en menos de dos segundos.
- **Sensibilidad al rol:** para un mismo estudiante, las optativas cambian con el rol (índice de Jaccard medio 0,63 entre roles); sin el término de relevancia, 6 de 15 pares de roles recibirían las mismas.

El detalle está en el informe ([`docs/informe/informe_final.pdf`](docs/informe/informe_final.pdf)).

## Documentación

| Documento | Para quién | Qué tiene |
|---|---|---|
| [`docs/informe/informe_final.pdf`](docs/informe/informe_final.pdf) | Director y jurado | Informe completo: problema, estado del arte, método, diseño, resultados, discusión, limitaciones y anexos |
| Este README | Quien instala y ejecuta | Instalación, ejecución, pipeline, runbook, estructura, pruebas |
| [`docs/guia_colab.md`](docs/guia_colab.md) | Quien quiere reproducir sin instalar nada | Cómo correr el notebook en Google Colab |
| [`docs/manual_tecnico.md`](docs/manual_tecnico.md) | Quien mantiene o extiende el sistema | Arquitectura, módulos, datos, modelo, formulación, extensión, reejecución, mantenimiento |
| [`docs/manual_usuario.md`](docs/manual_usuario.md) | Estudiantes | Cómo usar la interfaz y leer el plan |
| [`docs/decisiones.md`](docs/decisiones.md) | Todos | Registro de decisiones D1–D21, con alternativas y criterio |
| [`docs/bitacora.md`](docs/bitacora.md) | Director | Bitácora semanal del desarrollo |
| [`docs/fuentes_de_datos.md`](docs/fuentes_de_datos.md), [`docs/seleccion_fuente_vacantes.md`](docs/seleccion_fuente_vacantes.md) | Todos | Procedencia de la malla, el SIA y las vacantes |
| [`docs/guia_etiquetado.md`](docs/guia_etiquetado.md) | Quien etiqueta | Reglas comunes para el etiquetado humano y el de Gemini |
| [`notebooks/copiloto_end_to_end.ipynb`](notebooks/copiloto_end_to_end.ipynb) | Todos | Recorrido reproducible de punta a punta, en local o en Colab |

## Requisitos

- Windows 10/11 o Linux, con Python 3.10 o superior (probado con 3.10, 3.12 y 3.13).
- Unos 1,5 GB de disco para el entorno y el modelo de embeddings (~120 MB).
- Clave de la API de Gemini, **solo** si se quiere volver a etiquetar vacantes (`.env`, ver abajo). Para usar el copiloto o reproducir los resultados no hace falta.

## Instalación

En Windows, los archivos `.bat` crean el entorno solos en `%LOCALAPPDATA%\copiloto-curricular-venv`, fuera de OneDrive. A mano:

```bash
git clone https://github.com/andres0angel/copiloto-curricular.git
cd copiloto-curricular
python -m venv .venv
.venv\Scripts\activate             # Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m src.modelo.descargar_embeddings     # una vez: modelo multilingüe en ONNX (~120 MB)
python scripts/run_pipeline.py --todas        # reconstruye el modelo, el mapa, el vínculo y la base (unos 5 min)
```

**Sin instalar nada:** pulsa el botón **Abrir en Colab** de arriba y, en Colab, **Entorno de ejecución → Ejecutar todas**. El notebook clona este repositorio, instala lo necesario y reconstruye todo en unos 10 minutos. Detalles en [`docs/guia_colab.md`](docs/guia_colab.md).

## Usar el copiloto

```bash
streamlit run src/app/streamlit_app.py        # Windows: abrir_copiloto.bat · macOS/Linux: ./abrir_copiloto.sh
```

Se abre en el navegador, en `http://localhost:8501`. Elige el rol, marca lo aprobado y revisa el plan con la afinidad de cada optativa, el horario del primer semestre, la cobertura, las optativas más afines al rol y los supuestos. La guía para estudiantes está en [`docs/manual_usuario.md`](docs/manual_usuario.md).

## Configuración (`config.yaml`)

| Clave | Para qué |
|---|---|
| `periodo`, `lote` | Semestre de la oferta académica y captura de vacantes. Ver *Reejecución* |
| `plan_codigo` | Plan en el SIA (3534) |
| `embeddings.*` | Modelo de embeddings (D4) |
| `gemini.*` | Modelos y alternativas, temperatura, razonamiento, tamaño de lote, pausas y límite de tiempo del etiquetado (solo desarrollo, D5) |
| `clasificador.*` | Representación (D20), regularización, semilla, mínimo de positivos por concepto, fracción de validación |
| `vinculo.*` | Escala (centrada por concepto), umbral inicial de similitud y tamaños de las muestras de revisión y calibración (D8, D19) |
| `planificador.*` | Carga máxima y mínima, holgura de semestres, λ, cupos, libre elección |
| `topes_reglamento` | Créditos exigidos por tipología (D9) |
| `roles_objetivo` | Los 6 roles |
| `sia.consulta` | Filtros del Buscador de cursos |
| `vacantes.*` | Términos de búsqueda y metas de volumen |

No hay valores del periodo escritos en el código: todo sale de aquí.

## Construir los datos (pipeline)

Cada etapa es idempotente y se puede correr suelta. Toda corrida queda registrada en la tabla `corrida` de `data/copiloto.db`, y la duración de cada etapa en `data/validacion/tiempos_pipeline_<periodo>.json`.

| Etapa | Comando | Tiempo aprox. | Requiere |
|---|---|---|---|
| Malla | `python scripts/run_pipeline.py --etapa malla` | 10 s | el PDF guardado en `data/raw/malla/` |
| Oferta y contenidos | `python scripts/run_pipeline.py --etapa oferta --capturar` | 3 min | red, Playwright y Chromium (sin `--capturar`, reprocesa la captura guardada) |
| Plan vigente | `python scripts/run_pipeline.py --etapa plan_vigente` | 1 s | — |
| Vacantes | `capturar_vacantes.bat` o `python scripts/run_pipeline.py --etapa vacantes` | 10 min | red |
| Etiquetado Gemini | `etiquetar_con_gemini.bat` o `python -m src.etiquetado.gemini --conjunto prueba` y `--conjunto entrenamiento` | 30–60 min | `GEMINI_API_KEY` |
| Revisión por muestreo | `python -m src.etiquetado.revision` (página) y `--aplicar <carpeta>` (respuestas) | 10 min de juicio humano | — |
| Calibración del vínculo | `python -m src.vinculo.vincular --muestra` y `--calibrar <carpeta>` | 10 min de juicio humano | modelo de embeddings |
| Entrenar, evaluar, mercado, vínculo, base | `construir_modelo.bat` o `python scripts/run_pipeline.py --todas` | 2–5 min | modelo de embeddings |
| Validación de 10 casos | `python scripts/validar_casos.py` | 1 min | — |
| Cifras, figuras y anexos del informe | `python scripts/informe_resultados.py` y `python scripts/informe_anexos.py` | 1 min | — |
| PDF del informe | `python scripts/construir_informe.py` | 1 min | pandoc y XeLaTeX |

La clave de Gemini va en un archivo `.env` en la raíz del proyecto, con la línea `GEMINI_API_KEY=tu_clave`. Ese archivo está en `.gitignore` y nunca se versiona.

**Resultados que produce el pipeline** (todos generados, no se editan a mano):
- [`docs/evaluacion_modelo.md`](docs/evaluacion_modelo.md): métricas del clasificador contra la referencia revisada y la primera pasada humana.
- [`docs/mapa_mercado.md`](docs/mapa_mercado.md): los conceptos principales por rol.
- [`docs/vinculo_asignaturas.md`](docs/vinculo_asignaturas.md): qué conceptos cubre cada asignatura.
- [`docs/validacion_casos.md`](docs/validacion_casos.md): los 10 casos verificados.
- [`docs/informe/07_resultados.md`](docs/informe/07_resultados.md) y [`docs/informe/anexos.md`](docs/informe/anexos.md): capítulo de resultados y anexos del informe, con sus figuras en `docs/informe/figuras/`.

## Reejecución en un periodo nuevo (runbook)

```
 1. config.yaml: periodo y lote nuevos (p. ej. "2027-1").
 2. ¿Hubo reforma curricular? Sí: python scripts/run_pipeline.py --etapa malla y revisar data/malla/reporte_extraccion.md.
 3. python scripts/run_pipeline.py --etapa oferta --capturar     # oferta, grupos, horarios y contenidos del SIA
 4. python scripts/run_pipeline.py --etapa plan_vigente          # revisar data/malla/reporte_plan_vigente_<periodo>.md
 5. capturar_vacantes.bat (una o varias veces)                   # lote nuevo; el anterior se conserva
 6. python -m src.catalogo.frecuencias                           # ¿tecnologías nuevas frecuentes? Si sí: ampliar el catálogo,
                                                                 # etiquetar un lote adicional con Gemini y reentrenar
 7. python scripts/run_pipeline.py --etapa entrenar --etapa evaluar   # si el F1 cae del umbral, ampliar el etiquetado
 8. python scripts/run_pipeline.py --etapa mercado --etapa vinculo --etapa base
 9. python scripts/validar_casos.py
10. python scripts/informe_resultados.py && python scripts/informe_anexos.py
11. streamlit run src/app/streamlit_app.py
```

**Qué se reutiliza:** la malla (salvo reforma), el catálogo, las etiquetas y el modelo.
**Qué se recaptura:** la oferta, los contenidos y las vacantes.

Una reejecución cuesta del orden de un día, casi todo esperando a los raspadores. El detalle está en el [manual técnico](docs/manual_tecnico.md#8-reejecución).

## Estructura

```
config.yaml              parámetros de todo el sistema
*.bat                    lanzadores para Windows: capturar vacantes, etiquetar con Gemini, construir el modelo, abrir el copiloto
data/raw/                crudos: PDF de la malla y captura del SIA (las vacantes crudas no se versionan)
data/malla/              malla extraída, topes, plan vigente
data/oferta/             contenidos, grupos y prerrequisitos del SIA por periodo
data/vacantes/           vacantes consolidadas por lote
data/catalogo/           catálogo: herramientas (catalogo.yaml) y conceptos (conceptos.yaml)
data/etiquetado/         partición, etiquetas manuales, de Gemini y de referencia; respuestas de la revisión
data/models/             modelo de embeddings y clasificador (se regeneran, no se versionan)
data/mercado/ data/vinculo/ data/validacion/   salidas del pipeline, muestra y juicios de calibración
docs/                    decisiones, fuentes, manuales, bitácora y reportes generados
docs/informe/            capítulos del informe en Markdown, figuras, anexos y PDF
notebooks/               notebook de punta a punta y su generador
scripts/                 run_pipeline.py, validar_casos.py, informe_resultados.py, informe_anexos.py, construir_informe.py
src/scrapers/            malla, SIA (oferta y contenidos), vacantes, parser de horarios
src/malla/               validación, plan vigente, grafo, rutas y compuertas
src/catalogo/            catálogo de herramientas y conceptos
src/etiquetado/          partición, páginas de etiquetado y revisión, Gemini
src/modelo/              embeddings, entrenamiento, evaluación, predicción
src/mercado/ src/vinculo/ src/recomendador/ src/db/ src/app/
tests/                   pruebas automáticas
```

## Pruebas

```bash
pytest
```

Son más de 160 pruebas, y no usan la red ni la clave de Gemini.

## Limitaciones conocidas

Las limitaciones están completas en el capítulo 9 del informe. Las principales:
- **Oferta futura:** el primer semestre usa la oferta capturada del periodo vigente. Los semestres siguientes son **tentativos**, porque suponen que la oferta se mantiene.
- **Cupos:** los capturados son de mitad de periodo, así que no se exigen por defecto (D15).
- **Créditos optativos de más:** que cuenten como libre elección es un supuesto declarado (D17); sin él, los planes de validación no cambian.
- **Referencia de prueba:** es la etiqueta de Gemini revisada a mano por muestreo (D19). La tabla principal mide sobre todo cuánto reproduce el modelo local a su maestro; la comparación independiente es contra la primera pasada humana.
- **Etiquetas de entrenamiento:** el 91 % viene de Gemini Flash-Lite y la referencia de Flash, porque el modelo principal estaba saturado la noche del etiquetado.
- **Demanda:** las vacantes reflejan la demanda de hoy, no la del momento de graduarse.
- **Asesoría:** el sistema es un apoyo y **no reemplaza la asesoría académica**.

Problemas frecuentes:
- **"No está descargado el modelo de embeddings"**: corre `python -m src.modelo.descargar_embeddings`.
- **PermissionError al escribir un CSV**: está abierto en Excel; ciérralo.
- **SSL en Windows**: el proyecto usa los certificados del sistema (`truststore`); actualiza Windows si persiste.
- **Gemini responde 404 "no longer available to new users"**: ese modelo ya no se abre a cuentas nuevas. Pon en `gemini.modelo` uno vigente; la lista está en la página de deprecaciones de la Gemini API. El programa además prueba solo los alternativos.
- **Gemini responde 503 repetidos**: el modelo está saturado del lado de Google. El programa reintenta y, después de tres seguidos, pasa al modelo alternativo.
- **La clave empieza por `AQ.`**: es el formato nuevo de claves de AI Studio. Si el SDK la rechaza, el programa reintenta por la API REST con la cabecera `x-goog-api-key`. Los errores quedan en `data/etiquetado/gemini_error.log`, sin la clave.

## Licencia y cita

Código bajo licencia MIT ([`LICENSE`](LICENSE)). Datos: fuentes públicas citadas en [`docs/fuentes_de_datos.md`](docs/fuentes_de_datos.md). Los textos de las vacantes se publican sin los correos ni los teléfonos de quien recluta, que se reemplazan por marcadores al consolidar (`src/vacantes/texto.py`, `ocultar_contactos`).

Para citar:

> Díez Ángel, A. F. (2026). *Copiloto de ruta curricular orientada al mercado laboral para Ingeniería de Sistemas e Informática* [Práctica Académica Especial, Universidad Nacional de Colombia, Sede Medellín].
