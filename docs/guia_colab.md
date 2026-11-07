# Reproducir el proyecto en Google Colab

El notebook [`notebooks/copiloto_end_to_end.ipynb`](../notebooks/copiloto_end_to_end.ipynb) reconstruye el sistema completo en Google Colab, sin instalar nada en el equipo. Tampoco necesita claves: usa las capturas y las etiquetas que el repositorio ya trae. Toma unos 10 minutos.

## Qué hace el notebook

1. Obtiene el proyecto, desde GitHub o desde un `.zip` que subes.
2. Instala las dependencias de `requirements.txt`.
3. Descarga el modelo de embeddings de Hugging Face (~120 MB).
4. Corre el pipeline completo sin red: malla, oferta, plan vigente, entrenamiento, evaluación, mapa de mercado, vínculo y base.
5. Muestra cada resultado:
   - el grafo y las asignaturas compuerta;
   - la oferta del SIA;
   - las vacantes por rol;
   - la ablación del clasificador y su evaluación;
   - el mapa de mercado y el vínculo;
   - un plan de ejemplo.
6. Abre un recomendador interactivo: eliges rol, semestre y carga, y ves el plan.
7. Corre los 10 casos de validación y muestra el registro de corridas.

## Opción A: desde GitHub (un clic)

1. Abre el notebook en Colab con este botón: [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andres0angel/copiloto-curricular/blob/main/notebooks/copiloto_end_to_end.ipynb)
   (o, en Colab, **Archivo → Abrir notebook → GitHub**, pega `https://github.com/andres0angel/copiloto-curricular` y elige `notebooks/copiloto_end_to_end.ipynb`).
2. Menú **Entorno de ejecución → Ejecutar todas**. La primera celda clona el repositorio en `/content/copiloto-curricular`.

Colab puede advertir que el notebook no es de Google. Es normal en cualquier notebook abierto desde GitHub: acepta para continuar.

## Opción B: subir la carpeta en un .zip

Sirve para correr una copia propia, con cambios que no están en GitHub.

1. En tu equipo, genera el paquete con `python scripts/empaquetar_colab.py`. Queda en `dist/copiloto_colab.zip`, sin modelos, cachés ni el archivo `.env`.
2. En Colab, **Archivo → Subir notebook** y elige `notebooks/copiloto_end_to_end.ipynb`.
3. En la primera celda de código, deja `REPO_URL = ""` y ejecútala. Aparece un botón **Elegir archivos**: sube el `.zip`.
4. Menú **Entorno de ejecución → Ejecutar todas**.

## Qué esperar de cada celda

| Sección | Tiempo en Colab | Qué muestra |
|---|---|---|
| 0. Entorno | 1–2 min | Ruta del proyecto, dependencias instaladas y modelo de embeddings descargado |
| 1. Pipeline | 4–6 min | Una línea por etapa, con su duración. La de entrenamiento es la más larga la primera vez, porque calcula los embeddings de 3 547 vacantes |
| 2–7 | segundos | Tablas y gráficas del informe |
| 8–9 | segundos por plan | Plan semestre a semestre con justificación; el recomendador interactivo |
| 10 | 30 s | Los 10 casos con su verificación y el registro de corridas |

Las cifras deben coincidir con las del capítulo 7 del informe. La única diferencia posible está en los tiempos.

## Volver a etiquetar con Gemini (opcional)

No hace falta para reproducir los resultados. Si quieres repetir el etiquetado:

1. Crea una clave en [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
2. En Colab, abre el panel **Secretos** (ícono de llave, a la izquierda) y crea uno llamado `GEMINI_API_KEY` con la clave. Activa el acceso para este notebook.
3. En una celda nueva, corre lo siguiente:
   ```python
   from google.colab import userdata
   os.environ["GEMINI_API_KEY"] = userdata.get("GEMINI_API_KEY")
   !python -m src.etiquetado.gemini --conjunto prueba
   !python -m src.etiquetado.gemini --conjunto entrenamiento
   ```
4. Vuelve a correr la sección 1.

La clave nunca debe escribirse dentro del notebook.

La cuota gratuita de Gemini es pequeña y cambia con el tiempo. Si se agota, el programa guarda lo hecho y continúa en la próxima corrida.

## Problemas frecuentes

- **"No encontré la carpeta del proyecto"**: el `.zip` no tiene `config.yaml` en su raíz ni en una subcarpeta. Comprime la carpeta `copiloto-curricular` completa.
- **Error al descargar el modelo de embeddings**: Hugging Face puede fallar por momentos. Vuelve a ejecutar la celda.
- **El recomendador interactivo no aparece**: en Colab hay que permitir los widgets la primera vez. Si sigue sin aparecer, usa la sección 8, que hace lo mismo sin widgets.
- **La sesión se reinició**: Colab borra todo al reiniciar. Ejecuta de nuevo desde la primera celda.
