# Evaluación del modelo — lote 2026-2

Generado por `src/modelo/evaluar.py` el 2026-11-07. No editar a mano.

- Referencia: etiquetas Gemini revisada a mano por muestreo de 100 vacantes de prueba (509 marcas). Muestra estratificada por rol (D6): las cifras globales sobrerrepresentan los roles pequeños.
- Intervalos: bootstrap al 95 % sobre vacantes (2 000 réplicas).
- Clasificador entrenado con etiquetas de **gemini**, embeddings `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2@model_quint8_avx2.onnx`, umbral 0.4 elegido en validación.

## Resultado global

| Sistema | Precisión | Cobertura (recall) | F1 micro (IC 95 %) | F1 macro |
|---|---|---|---|---|
| Clasificador (embeddings + regresión logística) | 0.84 | 0.77 | **0.80** (0.77–0.83) | 0.70 |
| Línea base: patrones del catálogo | 0.93 | 0.82 | **0.87** (0.85–0.89) | 0.80 |
| Gemini (maestro que etiquetó el entrenamiento) | 1.00 | 0.99 | **1.00** (0.99–1.00) | 1.00 |

Gate de la fase 4 (F1 micro ≥ 0.70): **cumplido**.

## Contra la primera pasada (sin revisión)

| Sistema | F1 micro |
|---|---|
| Clasificador (embeddings + regresión logística) | 0.48 |
| Línea base: patrones del catálogo | 0.46 |
| Gemini (maestro que etiquetó el entrenamiento) | 0.46 |

Acuerdo entre la primera pasada y la revisada: F1 0.47 (la revisión agregó 292 marcas y quitó 197).

## Por rol (F1 micro)

| Rol | n | clasificador | patrones | gemini |
|---|---|---|---|---|
| (sin rol) | 20 | 0.70 | 0.83 | 0.99 |
| analista_de_datos | 14 | 0.83 | 0.83 | 1.00 |
| desarrollador_backend | 11 | 0.90 | 0.91 | 1.00 |
| desarrollador_frontend | 12 | 0.74 | 0.88 | 1.00 |
| desarrollador_full_stack | 15 | 0.84 | 0.89 | 1.00 |
| ingeniero_de_datos | 15 | 0.82 | 0.91 | 1.00 |
| ingeniero_de_machine_learning | 13 | 0.77 | 0.81 | 0.98 |

## Por concepto (clasificador)

| Concepto | Soporte | Predichos | Precisión | Cobertura | F1 |
|---|---|---|---|---|---|
| Programación y algoritmos | 54 | 58 | 0.86 | 0.93 | 0.89 |
| Bases de datos y SQL | 53 | 55 | 0.89 | 0.92 | 0.91 |
| Desarrollo backend y APIs | 49 | 42 | 0.98 | 0.84 | 0.90 |
| Computación en la nube | 37 | 38 | 0.89 | 0.92 | 0.91 |
| Arquitectura y diseño de software | 34 | 23 | 0.83 | 0.56 | 0.67 |
| DevOps, integración y despliegue | 32 | 35 | 0.71 | 0.78 | 0.75 |
| Ingeniería de datos | 29 | 21 | 0.90 | 0.66 | 0.76 |
| Análisis de datos y BI | 29 | 31 | 0.81 | 0.86 | 0.83 |
| Desarrollo web frontend | 27 | 33 | 0.82 | 1.00 | 0.90 |
| Calidad y pruebas de software | 26 | 18 | 0.89 | 0.62 | 0.73 |
| Machine learning e IA | 23 | 17 | 0.94 | 0.70 | 0.80 |
| Seguridad informática | 19 | 13 | 0.77 | 0.53 | 0.62 |
| Inglés | 16 | 17 | 0.82 | 0.88 | 0.85 |
| Gestión de proyectos y métodos ágiles | 15 | 19 | 0.68 | 0.87 | 0.76 |
| IA generativa y LLM | 12 | 16 | 0.62 | 0.83 | 0.71 |
| Ingeniería de requisitos | 11 | 1 | 0.00 | 0.00 | 0.00 |
| Infraestructura, sistemas operativos y soporte | 10 | 4 | 1.00 | 0.40 | 0.57 |
| Ofimática (Excel) | 8 | 8 | 0.75 | 0.75 | 0.75 |
| Estadística | 7 | 9 | 0.67 | 0.86 | 0.75 |
| Desarrollo móvil | 6 | 5 | 0.80 | 0.67 | 0.73 |
| Sistemas empresariales (ERP) | 5 | 0 | 0.00 | 0.00 | 0.00 |
| Diseño UX/UI | 4 | 1 | 1.00 | 0.25 | 0.40 |
| Redes | 3 | 2 | 1.00 | 0.67 | 0.80 |

## Curva precisión–cobertura del clasificador en la prueba (solo informativa)

El umbral se eligió en validación; esta curva muestra cómo cambiaría en la prueba.

| Umbral | Precisión | Cobertura | F1 |
|---|---|---|---|
| 0.10 | 0.63 | 0.90 | 0.74 |
| 0.15 | 0.70 | 0.88 | 0.78 |
| 0.20 | 0.75 | 0.86 | 0.80 |
| 0.25 | 0.77 | 0.84 | 0.80 |
| 0.30 | 0.81 | 0.82 | 0.82 |
| 0.35 | 0.83 | 0.80 | 0.82 |
| 0.40 | 0.84 | 0.77 | 0.80 |
| 0.45 | 0.86 | 0.74 | 0.80 |
| 0.50 | 0.88 | 0.74 | 0.80 |
| 0.55 | 0.89 | 0.72 | 0.80 |
| 0.60 | 0.90 | 0.71 | 0.79 |
| 0.65 | 0.91 | 0.68 | 0.78 |
| 0.70 | 0.92 | 0.66 | 0.77 |
| 0.75 | 0.94 | 0.64 | 0.76 |
| 0.80 | 0.95 | 0.61 | 0.75 |
| 0.85 | 0.96 | 0.58 | 0.72 |
| 0.90 | 0.97 | 0.51 | 0.67 |
