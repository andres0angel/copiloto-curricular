# Validación del sistema: 10 casos de estudiante

Generado por `scripts/validar_casos.py`. Cada plan se verifica con reglas escritas aparte del modelo de optimización (`src/recomendador/verificar.py`).

| Caso | Rol | Avance | H_min | Semestres | Cobertura | Relevancia ×100 | Tiempo (s) | obligatorias | duplicadas | prerrequisitos | avance | creditos | carga | oferta_periodo_1 | cruces | trabajo_de_grado |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | analista de datos | sem. ≤ 4 | 7 | 7 | 100% | 18.3 | 1.3 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C02 | analista de datos | sem. ≤ 7 + 2 opt. | 4 | 4 | 100% | 17.6 | 0.1 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C03 | desarrollador backend | sem. ≤ 5 | 6 | 6 | 100% | 23.4 | 0.3 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C04 | desarrollador backend | sem. ≤ 8 + 2 opt. | 5 | 5 | 100% | 17.5 | 0.3 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C05 | ingeniero de datos | sem. ≤ 6 + 1 opt. | 5 | 5 | 100% | 18.6 | 0.2 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C06 | desarrollador frontend | sem. ≤ 5 | 6 | 6 | 100% | 22.3 | 0.4 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C07 | ingeniero de machine learning | sem. ≤ 6 + 1 opt. | 5 | 5 | 100% | 16.9 | 0.2 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C08 | ingeniero de machine learning | sem. ≤ 3 | 7 | 7 | 100% | 17.9 | 0.4 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C09 | desarrollador full stack | sem. ≤ 7 + 1 opt. | 4 | 4 | 100% | 19.3 | 0.1 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| C10 | desarrollador full stack | sem. ≤ 0 | 9 | 9 | 100% | 20.8 | 2.0 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |

## Caso C01 en detalle — analista de datos

Para el rol analista de datos los conceptos con más peso en las vacantes son: Análisis de datos y BI (38%), Bases de datos y SQL (23%), Programación y algoritmos (11%), Estadística (6%), Ingeniería de datos (6%). El plan cubre 19 de 19 conceptos del rol. Las optativas se eligieron para maximizar esa cobertura ponderada y, entre las que cubren lo mismo, las que más enseñan de lo que el rol pide (relevancia), sin alargar la carrera. Los créditos de libre elección solo se proponen en optativas del plan muy relevantes para el rol; el resto queda a tu escogencia.

**Semestre 1** (firme, 18 créditos)
- Simulación de Sistemas (3007331, 3 cr) — grupo 4: Martes 14:00–16:00, Miércoles 08:00–10:00. Obligatoria del plan.
- Bases de Datos I (3007847, 3 cr) — grupo 2: Martes 16:00–18:00, Jueves 16:00–18:00. Obligatoria del plan. Aporta por primera vez: Computación en la nube (2% del peso del rol), Desarrollo backend y APIs (1% del peso del rol).
- Ingeniería de Requisitos (3007852, 3 cr) — grupo 1: Martes 18:00–20:00, Jueves 18:00–20:00. Obligatoria del plan.
- Redes y Telecomunicaciones I (3007865, 3 cr) — grupo 2: Martes 08:00–10:00, Jueves 08:00–10:00. Obligatoria del plan. Aporta por primera vez: Redes (<1% del peso del rol).
- Fundamentos de Proyectos en Ingeniería (3010408, 3 cr) — grupo 2: Martes 10:00–12:00, Jueves 10:00–12:00. Obligatoria del plan.
- Fundamentos de arquitectura de software (3010762, 3 cr) — grupo 1: Martes 12:00–14:00, Jueves 12:00–14:00. Optativa elegida por el optimizador. Especializa en: Programación y algoritmos (11%), Gestión de proyectos y métodos ágiles (2%), Desarrollo backend y APIs (1%), Ingeniería de requisitos (1%), Desarrollo web frontend (1%), Infraestructura, sistemas operativos y soporte (<1%), DevOps, integración y despliegue (<1%), Arquitectura y diseño de software (<1%).

**Semestre 2** (tentativo, 18 créditos)
- Calidad de Software (3010440, 3 cr). Obligatoria del plan. Aporta por primera vez: Seguridad informática (1% del peso del rol), Calidad y pruebas de software (1% del peso del rol).
- Introducción a la Inteligencia Artificial (3010476, 3 cr). Obligatoria del plan. Aporta por primera vez: Machine learning e IA (2% del peso del rol).
- Estadística II (3006915, 4 cr). Optativa elegida por el optimizador. Especializa en: Estadística (6%), Machine learning e IA (2%).
- Introducción al Manejo de Datos Estadísticos (3006931, 4 cr). Optativa elegida por el optimizador. Especializa en: Estadística (6%).
- Redes Teleinformáticas I (3007595, 4 cr). Optativa elegida por el optimizador. Especializa en: Ingeniería de datos (6%), Computación en la nube (2%), Desarrollo backend y APIs (1%), Seguridad informática (1%), Desarrollo web frontend (1%), Redes (<1%).

**Semestre 3** (tentativo, 18 créditos)
- Introducción al Análisis de Decisiones (3010415, 3 cr). Obligatoria del plan.
- Fundamentos de Analítica (3011020, 3 cr). Obligatoria del plan.
- Estructuración y Evaluación de Proyectos de Ingeniería (3010407, 3 cr). Obligatoria del plan.
- Bases de Datos II (3007848, 3 cr). Optativa elegida por el optimizador. Especializa en: Análisis de datos y BI (38%), Bases de datos y SQL (23%), Ingeniería de datos (6%), Computación en la nube (2%), Desarrollo backend y APIs (1%), Infraestructura, sistemas operativos y soporte (<1%). No se ofreció en el periodo capturado: confirmar que se abra.
- Diseño y Construcción de Productos de Software (3007850, 3 cr). Optativa elegida por el optimizador. Especializa en: Bases de datos y SQL (23%), Ingeniería de datos (6%), Sistemas empresariales (ERP) (3%), Gestión de proyectos y métodos ágiles (2%), Ingeniería de requisitos (1%), Seguridad informática (1%), Calidad y pruebas de software (1%), DevOps, integración y despliegue (<1%), Arquitectura y diseño de software (<1%). No se ofreció en el periodo capturado: confirmar que se abra.
- Servicios en la Nube (3011034, 3 cr). Optativa elegida por el optimizador. Especializa en: Computación en la nube (2%), Machine learning e IA (2%).

**Semestre 4** (tentativo, 18 créditos)
- Estadística Descriptiva y Exploratoria (3006927, 4 cr). Optativa elegida por el optimizador. Especializa en: Análisis de datos y BI (38%), Bases de datos y SQL (23%), Estadística (6%), Ingeniería de datos (6%).
- Sistemas Complejos (3007872, 3 cr). Optativa elegida por el optimizador. Especializa en: Estadística (6%).
- Estadística III (3009137, 4 cr). Optativa elegida por el optimizador. Especializa en: Estadística (6%), Machine learning e IA (2%).
- Procesamiento de Lenguaje Natural (3011176, 3 cr). Optativa elegida por el optimizador. Especializa en: Programación y algoritmos (11%), Machine learning e IA (2%), IA generativa y LLM (2%).
- Libre elección a escoger: 4 créditos

**Semestre 5** (tentativo, 18 créditos)
- Proyecto Integrado de Ingeniería (3010439, 4 cr). Obligatoria del plan.
- Libre elección a escoger: 14 créditos

**Semestre 6** (tentativo, 14 créditos)
- Libre elección a escoger: 14 créditos

**Semestre 7** (tentativo, 6 créditos)
- Trabajo de Grado (3007868, 6 cr). Obligatoria del plan.


## Caso C02 en detalle — analista de datos

Para el rol analista de datos los conceptos con más peso en las vacantes son: Análisis de datos y BI (38%), Bases de datos y SQL (23%), Programación y algoritmos (11%), Estadística (6%), Ingeniería de datos (6%). El plan cubre 19 de 19 conceptos del rol. Las optativas se eligieron para maximizar esa cobertura ponderada y, entre las que cubren lo mismo, las que más enseñan de lo que el rol pide (relevancia), sin alargar la carrera. Los créditos de libre elección solo se proponen en optativas del plan muy relevantes para el rol; el resto queda a tu escogencia.

**Semestre 1** (firme, 18 créditos)
- Fundamentos de Proyectos en Ingeniería (3010408, 3 cr) — grupo 3: Miércoles 08:00–10:00, Viernes 08:00–10:00. Obligatoria del plan.
- Redes Teleinformáticas I (3007595, 4 cr) — grupo 2: Lunes 16:00–18:00, Martes 16:00–18:00, Jueves 16:00–18:00. Optativa elegida por el optimizador. Especializa en: Ingeniería de datos (6%), Computación en la nube (2%), Desarrollo backend y APIs (1%), Seguridad informática (1%), Desarrollo web frontend (1%), Redes (<1%).
- Sistemas Complejos (3007872, 3 cr) — grupo 1: Lunes 14:00–16:00, Miércoles 14:00–16:00. Optativa elegida por el optimizador. Especializa en: Estadística (6%).
- Fundamentos de arquitectura de software (3010762, 3 cr) — grupo 1: Martes 12:00–14:00, Jueves 12:00–14:00. Optativa elegida por el optimizador. Especializa en: Programación y algoritmos (11%), Gestión de proyectos y métodos ágiles (2%), Desarrollo backend y APIs (1%), Ingeniería de requisitos (1%), Desarrollo web frontend (1%), Infraestructura, sistemas operativos y soporte (<1%), DevOps, integración y despliegue (<1%), Arquitectura y diseño de software (<1%).
- Procesamiento de Lenguaje Natural (3011176, 3 cr) — grupo 1: Miércoles 16:00–20:00. Optativa elegida por el optimizador. Especializa en: Programación y algoritmos (11%), Machine learning e IA (2%), IA generativa y LLM (2%).
- Libre elección a escoger: 2 créditos

**Semestre 2** (tentativo, 17 créditos)
- Estructuración y Evaluación de Proyectos de Ingeniería (3010407, 3 cr). Obligatoria del plan.
- Introducción al Manejo de Datos Estadísticos (3006931, 4 cr). Optativa elegida por el optimizador. Especializa en: Estadística (6%).
- Bases de Datos II (3007848, 3 cr). Optativa elegida por el optimizador. Especializa en: Análisis de datos y BI (38%), Bases de datos y SQL (23%), Ingeniería de datos (6%), Computación en la nube (2%), Desarrollo backend y APIs (1%), Infraestructura, sistemas operativos y soporte (<1%). No se ofreció en el periodo capturado: confirmar que se abra.
- Diseño y Construcción de Productos de Software (3007850, 3 cr). Optativa elegida por el optimizador. Especializa en: Bases de datos y SQL (23%), Ingeniería de datos (6%), Sistemas empresariales (ERP) (3%), Gestión de proyectos y métodos ágiles (2%), Ingeniería de requisitos (1%), Seguridad informática (1%), Calidad y pruebas de software (1%), DevOps, integración y despliegue (<1%), Arquitectura y diseño de software (<1%). No se ofreció en el periodo capturado: confirmar que se abra.
- Estadística III (3009137, 4 cr). Optativa elegida por el optimizador. Especializa en: Estadística (6%), Machine learning e IA (2%).

**Semestre 3** (tentativo, 18 créditos)
- Estadística Descriptiva y Exploratoria (3006927, 4 cr). Optativa elegida por el optimizador. Especializa en: Análisis de datos y BI (38%), Bases de datos y SQL (23%), Estadística (6%), Ingeniería de datos (6%).
- Libre elección a escoger: 14 créditos

**Semestre 4** (tentativo, 17 créditos)
- Trabajo de Grado (3007868, 6 cr). Obligatoria del plan.
- Proyecto Integrado de Ingeniería (3010439, 4 cr). Obligatoria del plan.
- Libre elección a escoger: 7 créditos

