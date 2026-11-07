# Anexos

## Anexo A. Catálogo de competencias

Versión `fba4224a5ea2` de `data/catalogo/conceptos.yaml` (23 conceptos) y `catalogo.yaml` (74 herramientas). La frecuencia de un concepto es la fracción de vacantes que lo piden según las etiquetas de Gemini sobre las 3 347 vacantes de entrenamiento; la de una herramienta, según sus patrones sobre las 3 547 vacantes del lote.

*Tabla A.1. Conceptos*

| Concepto | Área | Curricular | Frecuencia | Se marca si… |
| ---------------------- | --------------- | ---------- | ----------: | ---------------------------------------- |
| Bases de datos y SQL (`bases_datos_sql`) | Datos e IA | sí | 39,0 % | Nombra SQL o un motor de bases de datos (MySQL, PostgreSQL, Oracle, SQL Server, MongoDB…) o pide manejar, diseñar o modelar bases de datos. |
| Programación y algoritmos (`programacion`) | Software | sí | 38,8 % | Nombra un lenguaje de programación de propósito general (Python, Java, C#, JavaScript, TypeScript, PHP, Go, Kotlin, C/C++, R…) o pide programar o desarrollar software, o estructuras de datos y algoritmos. Un framework solo (React, Spring, Django) no basta: marca su propio concepto. |
| Desarrollo backend y APIs (`backend`) | Software | sí | 26,3 % | Nombra frameworks o entornos de servidor (Node.js, Spring, .NET, Django, Flask, FastAPI, Laravel, NestJS, Express…) o pide construir o consumir APIs, servicios web o lógica de servidor. |
| Computación en la nube (`nube`) | Infraestructura | sí | 22,9 % | Nombra AWS, Azure o Google Cloud, o pide trabajar con la nube o con servicios cloud. |
| DevOps, integración y despliegue (`devops`) | Infraestructura | sí | 21,0 % | Nombra Git, CI/CD, Docker, Kubernetes, Terraform, Jenkins, GitHub Actions, monitoreo u observabilidad, o pide automatizar despliegues. |
| Infraestructura, sistemas operativos y soporte (`infraestructura`) | Infraestructura | sí | 19,5 % | Pide administrar servidores, sistemas operativos (Linux, Windows Server) o virtualización, o dar soporte técnico, mesa de ayuda o ITIL. |
| Desarrollo web frontend (`frontend`) | Software | sí | 17,9 % | Nombra tecnologías de interfaz web (HTML, CSS, React, Angular, Vue, Next.js, Svelte, Tailwind, Bootstrap…) o pide construir interfaces o vistas web. |
| Análisis de datos y BI (`analisis_bi`) | Datos e IA | sí | 17,9 % | Pide analizar datos, construir indicadores, reportes de datos, tableros o visualizaciones, o nombra herramientas de BI (Power BI, Tableau, Looker). |
| Calidad y pruebas de software (`calidad`) | Software | sí | 17,7 % | Pide probar software (pruebas unitarias, funcionales, automatizadas, de regresión), QA o TDD, o nombra herramientas de pruebas (Selenium, Cypress, JUnit, Jest). |
| Gestión de proyectos y métodos ágiles (`gestion_agil`) | Software | sí | 15,4 % | Nombra Scrum, Kanban, metodologías ágiles o gestión de proyectos, o herramientas de gestión (Jira, Trello). |
| Arquitectura y diseño de software (`arquitectura`) | Software | sí | 13,9 % | Pide diseñar arquitecturas de software, aplicar patrones de diseño, SOLID o código limpio, o nombra microservicios, eventos o mensajería (Kafka, RabbitMQ). |
| Ofimática (Excel) (`ofimatica`) | Transversal | no | 13,5 % | Pide Excel (básico o avanzado), tablas dinámicas, macros o herramientas ofimáticas. |
| Seguridad informática (`seguridad`) | Infraestructura | sí | 13,1 % | Pide ciberseguridad, seguridad de la información, gestión de vulnerabilidades, OWASP o desarrollo seguro, o autenticación y control de acceso (OAuth, JWT, IAM). |
| IA generativa y LLM (`ia_generativa`) | Datos e IA | sí | 12,0 % | Nombra IA generativa, LLM, GPT, ChatGPT, Copilot, prompts, RAG o agentes de IA. |
| Inglés (`ingles`) | Transversal | no | 10,1 % | Exige o valora un nivel de inglés (B1, B2, conversacional, técnico). |
| Redes (`redes`) | Infraestructura | sí | 10,0 % | Pide redes, TCP/IP, configuración de routers o switches, cableado estructurado o telecomunicaciones. |
| Ingeniería de datos (`ingenieria_datos`) | Datos e IA | sí | 9,5 % | Pide ETL, pipelines o integración de datos, procesamiento de big data, bodegas o lagos de datos, o gobierno y calidad de datos; o nombra herramientas como Airflow, Spark, Databricks, Snowflake o BigQuery. |
| Machine learning e IA (`ml_ia`) | Datos e IA | sí | 7,5 % | Pide construir, entrenar o desplegar modelos de machine learning, deep learning, NLP o visión por computador, o nombra herramientas como scikit-learn, TensorFlow, PyTorch o MLflow. Usar asistentes de IA generativa no basta: eso es IA generativa. |
| Ingeniería de requisitos (`requisitos`) | Software | sí | 6,0 % | Pide levantar, analizar o documentar requisitos, análisis funcional, historias de usuario o casos de uso. |
| Sistemas empresariales (ERP) (`erp`) | Transversal | sí | 5,6 % | Nombra un ERP (SAP, Odoo, Dynamics, Siesa…) o pide implementar, parametrizar o soportar un ERP. |
| Desarrollo móvil (`movil`) | Software | sí | 4,4 % | Nombra Android, iOS, Swift, Flutter o React Native, o pide desarrollar aplicaciones móviles. |
| Estadística (`estadistica`) | Datos e IA | sí | 3,3 % | Pide estadística, probabilidad, inferencia o modelos estadísticos, o nombra software estadístico (SPSS, SAS, Stata). |
| Diseño UX/UI (`ux_ui`) | Software | sí | 1,1 % | Pide diseño UX o UI, usabilidad o prototipos, o nombra herramientas de diseño de interfaces (Figma, Adobe XD). |

*Tabla A.2. Herramientas por concepto (nivel 2, detectadas por patrones)*

| Concepto | Herramientas (frecuencia en el lote) |
| ---------------- | ---------------------------------------- |
| Programación y algoritmos | Python 16,0 %; Java 8,8 %; JavaScript 8,0 %; TypeScript 6,4 %; C# 3,5 %; Estructuras de datos y algoritmos 1,9 % |
| Desarrollo web frontend | React 7,6 %; Angular 6,7 %; CSS 4,4 %; HTML 4,3 %; Next.js 1,9 %; Vue 1,4 % |
| Desarrollo backend y APIs | APIs y servicios web (REST, SOAP) 24,6 %; Node.js 6,9 %; .NET 5,7 %; Spring / Spring Boot 4,3 % |
| Arquitectura y diseño de software | Microservicios 8,1 %; Arquitectura de software 8,0 %; Patrones de diseño, SOLID y código limpio 7,7 %; Mensajería y eventos (Kafka, RabbitMQ) 4,2 % |
| Desarrollo móvil | Desarrollo móvil multiplataforma (Flutter, React Native) 2,2 %; Desarrollo móvil nativo (Android, iOS) 2,0 % |
| Diseño UX/UI | Diseño UX/UI 3,2 % |
| Calidad y pruebas de software | QA y pruebas funcionales 8,1 %; Automatización de pruebas 5,4 %; Pruebas unitarias y TDD 5,4 % |
| Ingeniería de requisitos | Ingeniería de requisitos y análisis funcional 5,4 % |
| Gestión de proyectos y métodos ágiles | Metodologías ágiles (Scrum, Kanban) 12,1 %; Gestión de proyectos 3,0 % |
| Bases de datos y SQL | Bases de datos (genérico) 23,8 %; SQL 23,0 %; PostgreSQL 6,1 %; SQL Server 5,9 %; Oracle Database 5,2 %; MySQL / MariaDB 4,3 %; Modelado de datos 4,1 %; NoSQL (genérico) 4,1 %; MongoDB 2,3 % |
| Ingeniería de datos | ETL / integración de datos 6,9 %; Almacenes de datos (data warehouse, data lake) 4,4 %; Big data (Spark, Hadoop, Databricks) 4,3 %; Gobierno y calidad de datos 4,1 %; Orquestación de flujos de datos (Airflow) 1,0 % |
| Análisis de datos y BI | Análisis de datos 11,2 %; Power BI 10,0 %; Visualización de datos y tableros 9,3 %; Inteligencia de negocios (BI) 6,6 % |
| Estadística | Estadística 8,5 % |
| Machine learning e IA | Machine learning 4,5 %; MLOps 1,2 %; Procesamiento de lenguaje natural 0,8 %; Deep learning (TensorFlow, PyTorch) 0,5 %; Visión por computador 0,5 % |
| IA generativa y LLM | IA generativa y LLM 7,2 % |
| DevOps, integración y despliegue | DevOps e integración y despliegue continuos (CI/CD) 16,2 %; Git y control de versiones 13,2 %; Docker y contenedores 7,0 %; Monitoreo y observabilidad 5,1 %; Kubernetes 4,7 %; Infraestructura como código (Terraform) 3,9 % |
| Computación en la nube | Computación en la nube (genérico) 20,1 %; AWS 12,7 %; Microsoft Azure 11,1 %; Google Cloud Platform 5,6 % |
| Infraestructura, sistemas operativos y soporte | Soporte técnico y mesa de ayuda (ITIL) 15,3 %; Infraestructura y servidores (Windows Server, virtualización) 5,3 %; Linux 4,3 % |
| Redes | Redes y telecomunicaciones 17,3 % |
| Seguridad informática | Ciberseguridad 7,0 %; Autenticación y control de acceso (OAuth, JWT, IAM) 4,5 %; Desarrollo seguro (OWASP) 2,2 % |
| Sistemas empresariales (ERP) | ERP (SAP, Odoo, Dynamics) 5,4 % |
| Ofimática (Excel) | Excel 9,9 % |
| Inglés | Inglés 10,7 % |

## Anexo B. Formulación matemática completa del planificador

Implementación: `src/recomendador/planificador.py`, función `_resolver`. Los valores de los parámetros son los de `config.yaml` en la corrida del periodo 2026-2.

### B.1 Conjuntos

| Símbolo | Definición |
|---|---|
| $P$ | Asignaturas pendientes del plan vigente, sin las que el SIA ya no asocia al plan (D16) ni las modalidades alternativas de trabajo de grado |
| $P^{obl} \subseteq P$ | Obligatorias pendientes |
| $P^{ele} = P \setminus P^{obl}$ | Optativas pendientes |
| $\mathcal{G}$ | Agrupaciones con créditos optativos exigidos (fundamentación y disciplinar) |
| $T = \{1,\dots,H\}$ | Periodos, con $H = H_{min} + h$ y $h = 1$ (`horizonte_extra`) |
| $C$ | Conceptos curriculares con peso positivo en el rol |
| $K_i$ | Grupos habilitados de $i$ en el periodo 1 (sin reservados ni exclusivos de repitentes) |
| $X$ | Pares de grupos $((i,k),(j,l))$, $i \neq j$, que comparten día y se solapan en hora |
| $Q_i$ | Condiciones de prerrequisito de $i$; cada una es $(\tau, k, A)$: tipo, cuántas, de cuáles |

$H_{min}$ es la cota inferior de semestres: se obtiene llenando cada periodo, en orden topológico, con las asignaturas cuyos prerrequisitos ya se cumplen, hasta la carga máxima, y sumando los créditos optativos y de libre elección pendientes (`src/malla/rutas.py`, `h_min`).

### B.2 Parámetros

| Símbolo | Definición | Valor |
|---|---|---|
| $cr_i$ | Créditos de $i$ | del plan |
| $w_c$ | Peso de $c$ en el rol: frecuencia en las vacantes del rol, normalizada sobre los conceptos curriculares ($\sum_c w_c = 1$) | del mapa de mercado |
| $a_{ic}$ | 1 si el vínculo dice que $i$ enseña $c$ (similitud ≥ umbral) | del vínculo |
| $cov^0_c$ | 1 si alguna asignatura aprobada enseña $c$ | de la entrada |
| $R_g$ | Créditos optativos pendientes de la agrupación $g$ | de la entrada y `topes.yaml` |
| $R^{LE}$ | Créditos de libre elección pendientes | ídem |
| $L^{max}$ | Carga máxima por periodo | 18 (preferencia del estudiante, 10–24) |
| $L^{min}$ | Carga mínima por periodo, salvo el último | 10 (Acuerdo 008/2008, art. 10) |
| $\delta$ | Holgura sobre los créditos de libre elección | 2 |
| $E_k$, $B_k$ | Créditos exigidos del componente $k$ y créditos ya aprobados en él | del plan y la entrada |
| $f_i$ | Fracción de avance exigida por $i$ en cada componente (requisito de avance) | p. ej. 0,8 y 1,0 para Trabajo de Grado |
| $s_{ic}$ | Similitud centrada entre $i$ y $c$ (similitud coseno menos la media del concepto) | del vínculo |
| $\theta$ | Umbral del vínculo; $a_{ic} = 1 \iff s_{ic} \ge \theta$ | 0,119 (calibrado) |
| $r_i$ | Relevancia de la optativa $i$ para el rol: $r_i = \sum_{c \in C} w_c\,(s_{ic} - \theta)^+$ (D21) | calculada |
| $\beta$ | Peso de la relevancia frente a la cobertura | 1 |
| $\rho$ | Fracción de la mejor relevancia por crédito que debe superar una optativa para proponerse como libre elección | 0,25 |
| $\mu$ | Costo de un crédito optativo excedente: $\mu = \rho \cdot \max_{i \in P^{ele}} r_i / cr_i$ | calculado por rol |
| $\lambda$ | Penalización por periodo usado, en fracción del peso total del rol | 0,05 |
| $\varepsilon$ | Penalización por optativa no programada en el periodo capturado | 0,002 |
| $d_i$ | Número de descendientes de $i$ en el grafo de prerrequisitos | del grafo |
| $\iota_{ik}$ | Incomodidad del grupo $k$ de $i$: 6 por bloque en sábado o domingo, 2 por bloque antes de las 7:00 o después de las 20:00 | — |
| $o_i$ | 1 si $i$ está programada en el periodo capturado | de la oferta |

### B.3 Variables

| Variable | Dominio | Significado |
|---|---|---|
| $x_{it}$ | $\{0,1\}$ | $i$ se cursa en el periodo $t$ |
| $le_t$ | $\{0,\dots,L^{max}\}$ | Créditos de libre elección externos en $t$ |
| $u_t$ | $\{0,1\}$ | El periodo $t$ se usa |
| $y_c$ | $\{0,1\}$ | $c$ queda cubierto |
| $g_{ik}$ | $\{0,1\}$ | Se elige el grupo $k$ de $i$ en el periodo 1 |
| $exc_g$ | $\mathbb{Z}_{\ge 0}$ | Créditos optativos de $g$ por encima de lo exigido |

Abreviaturas: $z_i = \sum_t x_{it}$ (se cursa en algún periodo) y $\ell_t = \sum_i cr_i x_{it} + le_t$ (carga del periodo).

### B.4 Función objetivo (lexicográfica)

Etapa 1:

$$\max \; F_1 = \sum_{c \in C} w_c\, y_c \;+\; \beta \sum_{i \in P^{ele}} r_i\, z_i \;-\; \beta\,\mu \sum_{g \in \mathcal{G}} exc_g \;-\; \lambda \sum_{t \in T} u_t \;-\; \varepsilon \sum_{i \in P^{ele}:\, o_i = 0} z_i$$

El segundo término (D21) premia las optativas que enseñan con más fuerza lo que el rol pide: con el umbral calibrado, el núcleo obligatorio ya cubre casi todos los conceptos y el primer término no distingue entre optativas. Para cada concepto, la cobertura vale $w_c$ y cada optativa suma a lo sumo $w_c \max_{i,c}(s_{ic}-\theta) \approx 0{,}32\, w_c$, de modo que cubrir un concepto sigue pesando más que especializarse en él. El tercer término cobra cada crédito optativo por encima de lo exigido: una optativa entra como libre elección solo si $r_i / cr_i > \rho \max_j r_j / cr_j$; si no, esos créditos quedan como libre elección a escogencia del estudiante ($le_t$).

Etapa 2, con $F_1 \ge F_1^*$ (el óptimo de la etapa 1):

$$\min \; F_2 = 10 \sum_{i \in P^{ele}} cr_i\, z_i \;+\; \sum_{i \in P}\sum_{t \in T} 2(t-1)\, cr_i\, (1+d_i)\, x_{it} \;+\; \sum_{t \in T} (t-1)\, le_t \;+\; \sum_{i}\sum_{k \in K_i} \iota_{ik}\, g_{ik}$$

En la implementación los coeficientes de $F_1$ se multiplican por 10 000 y se redondean, porque CP-SAT trabaja con enteros. Los términos de $F_2$, en orden de peso: no tomar optativas sin aporte más allá de lo exigido; adelantar lo que más desbloquea; dejar la libre elección para el final, y preferir franjas diurnas entre semana.

### B.5 Restricciones

$$\text{R1}\quad z_i = 1 \qquad \forall i \in P^{obl}$$

$$\text{R2}\quad z_i \le 1 \qquad \forall i \in P^{ele}$$

$$\text{R3}\quad \ell_t \le L^{max}\, u_t \qquad \forall t \in T; \qquad x_{it} \le u_t$$

$$\text{R4}\quad u_{t+1} = 1 \;\Rightarrow\; \ell_t \ge L^{min} \qquad \forall t < H$$

$$\text{R5}\quad u_t \ge u_{t+1} \qquad \forall t < H$$

$$\text{R6}\quad \sum_{p \in A \setminus S}\; \sum_{s \in \sigma_\tau(t)} x_{ps} \;\ge\; \big(k - |A \cap S|\big)\, x_{it} \qquad \forall i \in P,\; (\tau,k,A) \in Q_i,\; t \in T$$

donde $S$ son las asignaturas aprobadas, $\sigma_M(t) = \{1,\dots,t-1\}$ y $\sigma_{E,O,Y}(t) = \{1,\dots,t\}$ (correquisito permitido). Si $k \le |A \cap S|$, la condición ya se cumple y no se impone; si las asignaturas de $A$ que quedan en $P$ no alcanzan para completar $k$, se fija $z_i = 0$.

$$\text{R7}\quad \sum_{i \in g} cr_i\, z_i = R_g + exc_g \qquad \forall g \in \mathcal{G}$$

$$\text{R7'}\quad R^{LE} \;\le\; \sum_t le_t + \sum_g exc_g \;\le\; R^{LE} + \delta$$

(D17: el excedente optativo cuenta como libre elección; si esa opción se desactiva, $exc_g$ sale de R7'.)

$$\text{R7b}\quad B_k + \sum_{j \in k}\; \sum_{s < t} cr_j\, x_{js} \;\ge\; \lceil f_i E_k \rceil\, x_{it} \qquad \forall i \text{ con requisito de avance},\; k,\; t$$

$$\text{R8}\quad y_c \;\le\; cov^0_c + \sum_{i \in P} a_{ic}\, z_i \qquad \forall c \in C$$

$$\text{R9}\quad x_{i1} = 0 \qquad \forall i \in P: o_i = 0 \;\lor\; K_i = \varnothing$$

$$\text{R10}\quad \sum_{k \in K_i} g_{ik} = x_{i1} \qquad \forall i \in P: K_i \ne \varnothing$$

$$\text{R11}\quad g_{ik} + g_{jl} \le 1 \qquad \forall ((i,k),(j,l)) \in X$$

$$\text{R12}\quad g_{ik} = 0 \quad \text{si el grupo no tiene cupo (solo con } \texttt{exigir\_cupos}\text{, D15)}$$

$$\text{TG}\quad x_{TG,t} = 1 \;\Rightarrow\; u_{t+1} = 0 \qquad \forall t < H$$

Las restricciones condicionales (R4, TG) se escriben con `OnlyEnforceIf` y `AddImplication` de CP-SAT, sin constantes de tipo *big-M*. Las variables $g_{ik}$ y los pares de $X$ se crean solo para asignaturas cuyos prerrequisitos de tipo M ya se cumplen con lo aprobado, que son las únicas que pueden ir en el periodo 1.

### B.6 Relajación en cascada

Si el modelo es infactible, se resuelve de nuevo con relajaciones acumulativas, en este orden:

1. sin R4 (carga mínima);
2. sin R4 y con horizonte $H+1$, luego $H+2$ y $H+3$;
3. sin R4, con horizonte $H+3$ y sin R9 (oferta del periodo 1).

La salida lista qué se relajó. En los diez casos de validación no fue necesario relajar nada (tabla 7.12).

### B.7 Parámetros del solver

CP-SAT de OR-Tools con un hilo (`num_search_workers = 1`), semilla 42, límite determinista de 20 unidades para la etapa 1 y 5 para la etapa 2, y un límite de reloj de 30 s (RNF-03). Con un hilo y límites deterministas, el mismo caso produce el mismo plan en cualquier equipo. Si la etapa 2 agota su límite sin probar optimalidad, se usa la mejor solución encontrada: la cobertura ya quedó fijada en su óptimo en la etapa 1, y la salida lo indica como "desempate no probado óptimo".

## Anexo C. Prompt de etiquetado (versión final)

Modelo `gemini-3.8-flash`, temperatura 0.0, salida estructurada con el esquema de abajo, 30 vacantes por petición. El texto se arma en `src/etiquetado/prompt.py` a partir de la sección «Reglas» de `docs/guia_etiquetado.md` y de los criterios de `conceptos.yaml`: Gemini y el anotador humano leen las mismas reglas.

**Instrucción de sistema.**

```text
Eres un anotador experto en el mercado laboral de tecnología en Colombia.
Recibes avisos de empleo y un catálogo cerrado de conceptos. Para cada aviso,
marca qué conceptos del catálogo PIDE la vacante, siguiendo al pie de la letra
las reglas y los criterios de abajo. Es la misma guía que siguió un anotador humano.

Responde solo con el JSON pedido: un resultado por cada aviso, con su identificador
exacto, la lista de conceptos (slugs del catálogo) y `ninguno` = true solo si la
vacante no pide ningún concepto del catálogo. No expliques nada.

# Reglas
1. Marca lo que la vacante pide. Cuenta como pedido lo que aparece como requisito, como deseable o como función del cargo. El título también cuenta: "Analista de datos" marca *Análisis de datos y BI*, y "Desarrollador full stack" marca *Desarrollo web frontend* y *Desarrollo backend y APIs*.
2. No marques lo que no es una exigencia del cargo:
   - la descripción de la empresa o de sus productos ("somos líderes en inteligencia artificial");
   - los beneficios ("te pagamos el curso de inglés");
   - la formación académica ("profesional en ingeniería de sistemas").
3. Por herramienta o por actividad. Marca un concepto en cualquiera de estos casos:
   - la vacante nombra una de sus herramientas, que la página muestra bajo cada concepto;
   - nombra otra herramienta del mismo tipo que no esté en la lista: PHP → *Programación y algoritmos*, Django → *Desarrollo backend y APIs*, Tableau → *Análisis de datos y BI*;
   - describe la actividad del concepto aunque no nombre herramientas: "construir y mantener pipelines de datos" → *Ingeniería de datos*.
4. No infieras. Un framework no marca el lenguaje: "React" marca *Desarrollo web frontend*, pero no *Programación y algoritmos*, salvo que también nombre JavaScript o TypeScript. "Databricks" marca *Ingeniería de datos*, pero no *Computación en la nube*, salvo que la vacante nombre un proveedor o hable de la nube. Lo que el cargo probablemente usa pero el texto no dice no cuenta.
5. Inglés y Ofimática se marcan aunque no estén en el plan de estudios: *Inglés* si la vacante exige o valora un nivel; *Ofimática (Excel)* si pide Excel u ofimática.
6. Texto recortado. Varias descripciones del Servicio Público de Empleo llegan cortadas en unos 1 000 caracteres. Etiqueta solo lo que se ve; no completes lo que falta.
7. Ninguno. Si la vacante no pide ningún concepto del catálogo, márcala como "Ningún concepto del catálogo". Así queda distinguida de una vacante sin revisar.
8. En caso de duda, no marques y escribe la duda en la nota de la vacante. Las notas se revisan al final, para ajustar esta guía si hace falta.

# Catálogo de conceptos (slug — nombre. Criterio)
- programacion — Programación y algoritmos. Se marca si: Nombra un lenguaje de programación de propósito general (Python, Java, C#, JavaScript, TypeScript, PHP, Go, Kotlin, C/C++, R…) o pide programar o desarrollar software, o estructuras de datos y algoritmos. Un framework solo (React, Spring, Django) no basta: marca su propio concepto.
- frontend — Desarrollo web frontend. Se marca si: Nombra tecnologías de interfaz web (HTML, CSS, React, Angular, Vue, Next.js, Svelte, Tailwind, Bootstrap…) o pide construir interfaces o vistas web.
- backend — Desarrollo backend y APIs. Se marca si: Nombra frameworks o entornos de servidor (Node.js, Spring, .NET, Django, Flask, FastAPI, Laravel, NestJS, Express…) o pide construir o consumir APIs, servicios web o lógica de servidor.
- arquitectura — Arquitectura y diseño de software. Se marca si: Pide diseñar arquitecturas de software, aplicar patrones de diseño, SOLID o código limpio, o nombra microservicios, eventos o mensajería (Kafka, RabbitMQ).
- movil — Desarrollo móvil. Se marca si: Nombra Android, iOS, Swift, Flutter o React Native, o pide desarrollar aplicaciones móviles.
- ux_ui — Diseño UX/UI. Se marca si: Pide diseño UX o UI, usabilidad o prototipos, o nombra herramientas de diseño de interfaces (Figma, Adobe XD).
- calidad — Calidad y pruebas de software. Se marca si: Pide probar software (pruebas unitarias, funcionales, automatizadas, de regresión), QA o TDD, o nombra herramientas de pruebas (Selenium, Cypress, JUnit, Jest).
- requisitos — Ingeniería de requisitos. Se marca si: Pide levantar, analizar o documentar requisitos, análisis funcional, historias de usuario o casos de uso.
- gestion_agil — Gestión de proyectos y métodos ágiles. Se marca si: Nombra Scrum, Kanban, metodologías ágiles o gestión de proyectos, o herramientas de gestión (Jira, Trello).
- bases_datos_sql — Bases de datos y SQL. Se marca si: Nombra SQL o un motor de bases de datos (MySQL, PostgreSQL, Oracle, SQL Server, MongoDB…) o pide manejar, diseñar o modelar bases de datos.
- ingenieria_datos — Ingeniería de datos. Se marca si: Pide ETL, pipelines o integración de datos, procesamiento de big data, bodegas o lagos de datos, o gobierno y calidad de datos; o nombra herramientas como Airflow, Spark, Databricks, Snowflake o BigQuery.
- analisis_bi — Análisis de datos y BI. Se marca si: Pide analizar datos, construir indicadores, reportes de datos, tableros o visualizaciones, o nombra herramientas de BI (Power BI, Tableau, Looker).
- estadistica — Estadística. Se marca si: Pide estadística, probabilidad, inferencia o modelos estadísticos, o nombra software estadístico (SPSS, SAS, Stata).
- ml_ia — Machine learning e IA. Se marca si: Pide construir, entrenar o desplegar modelos de machine learning, deep learning, NLP o visión por computador, o nombra herramientas como scikit-learn, TensorFlow, PyTorch o MLflow. Usar asistentes de IA generativa no basta: eso es IA generativa.
- ia_generativa — IA generativa y LLM. Se marca si: Nombra IA generativa, LLM, GPT, ChatGPT, Copilot, prompts, RAG o agentes de IA.
- devops — DevOps, integración y despliegue. Se marca si: Nombra Git, CI/CD, Docker, Kubernetes, Terraform, Jenkins, GitHub Actions, monitoreo u observabilidad, o pide automatizar despliegues.
- nube — Computación en la nube. Se marca si: Nombra AWS, Azure o Google Cloud, o pide trabajar con la nube o con servicios cloud.
- infraestructura — Infraestructura, sistemas operativos y soporte. Se marca si: Pide administrar servidores, sistemas operativos (Linux, Windows Server) o virtualización, o dar soporte técnico, mesa de ayuda o ITIL.
- redes — Redes. Se marca si: Pide redes, TCP/IP, configuración de routers o switches, cableado estructurado o telecomunicaciones.
- seguridad — Seguridad informática. Se marca si: Pide ciberseguridad, seguridad de la información, gestión de vulnerabilidades, OWASP o desarrollo seguro, o autenticación y control de acceso (OAuth, JWT, IAM).
- erp — Sistemas empresariales (ERP). Se marca si: Nombra un ERP (SAP, Odoo, Dynamics, Siesa…) o pide implementar, parametrizar o soportar un ERP.
- ofimatica — Ofimática (Excel). Se marca si: Pide Excel (básico o avanzado), tablas dinámicas, macros o herramientas ofimáticas.
- ingles — Inglés. Se marca si: Exige o valora un nivel de inglés (B1, B2, conversacional, técnico).
```

**Mensaje de cada lote** (ejemplo con un aviso inventado).

```text
Etiqueta estos 1 avisos.

### Aviso 0123456789abcdef
Título: Analista de datos
Texto:
Buscamos analista con Power BI y SQL avanzado. Deseable Python.
```

**Esquema de respuesta.**

```json
{
 "type": "OBJECT",
 "properties": {
  "resultados": {
   "type": "ARRAY",
   "items": {
    "type": "OBJECT",
    "properties": {
     "vid": {
      "type": "STRING"
     },
     "conceptos": {
      "type": "ARRAY",
      "items": {
       "type": "STRING",
       "enum": [
        "programacion",
        "frontend",
        "backend",
        "arquitectura",
        "movil",
        "ux_ui",
        "calidad",
        "requisitos",
        "gestion_agil",
        "bases_datos_sql",
        "ingenieria_datos",
        "analisis_bi",
        "estadistica",
        "ml_ia",
        "ia_generativa",
        "devops",
        "nube",
        "infraestructura",
        "redes",
        "seguridad",
        "erp",
        "ofimatica",
        "ingles"
       ]
      }
     },
     "ninguno": {
      "type": "BOOLEAN"
     }
    },
    "required": [
     "vid",
     "conceptos",
     "ninguno"
    ]
   }
  }
 },
 "required": [
  "resultados"
 ]
}
```

## Anexo D. Diccionario de datos de la base

La base `data/copiloto.db` (SQLite) se crea con `src/db/schema.sql`. Cada tabla que depende del tiempo lleva `periodo` o `lote` en su clave (sección 5.5).

*Tabla D.1. Tablas y número de filas en la última carga*

| Tabla | Filas |
| ------------------------ | -----: |
| `asignatura` | 88 |
| `asignatura_competencia` | 1 848 |
| `bloque_horario` | 1 025 |
| `competencia` | 23 |
| `contenido` | 102 |
| `corrida` | 9 |
| `grupo` | 406 |
| `herramienta` | 74 |
| `prerrequisito` | 90 |
| `rol` | 6 |
| `rol_competencia` | 138 |
| `sqlite_sequence` | 1 |
| `vacante` | 3 547 |
| `vacante_competencia` | 13 017 |

*Esquema completo (con el significado de cada columna en los comentarios).*

```sql
-- Esquema de la base local (§7.2 de la especificación, ajustado a lo construido).
-- Regla D-5: lo que depende del tiempo lleva `periodo` (oferta académica) o `lote`
-- (captura de vacantes) en su clave; una corrida nueva nunca borra la anterior.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS asignatura (
    codigo            TEXT NOT NULL,
    periodo           TEXT NOT NULL,          -- plan vigente en ese periodo (malla + SIA)
    nombre            TEXT NOT NULL,
    creditos          INTEGER NOT NULL CHECK (creditos > 0),
    tipologia         TEXT NOT NULL,
    agrupacion        TEXT,
    componente        TEXT,
    obligatoria       INTEGER NOT NULL CHECK (obligatoria IN (0,1)),
    semestre_sugerido INTEGER,
    requisito_avance  TEXT,
    en_malla          INTEGER NOT NULL,
    en_sia            INTEGER NOT NULL,
    plan_codigo       TEXT NOT NULL,
    PRIMARY KEY (codigo, periodo)
);

-- Prerrequisitos como condiciones "k de estas asignaturas" (D16).
CREATE TABLE IF NOT EXISTS prerrequisito (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    condicion         INTEGER NOT NULL,
    tipo              TEXT NOT NULL,          -- M: antes; E/O/Y: antes o a la vez
    k                 INTEGER NOT NULL,
    prereq_codigo     TEXT NOT NULL,
    fuente            TEXT NOT NULL,          -- sia | malla
    PRIMARY KEY (asignatura_codigo, periodo, condicion, prereq_codigo)
);

CREATE TABLE IF NOT EXISTS contenido (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    texto             TEXT NOT NULL,
    programada        INTEGER NOT NULL,
    fecha_captura     TEXT NOT NULL,
    PRIMARY KEY (asignatura_codigo, periodo)
);

CREATE TABLE IF NOT EXISTS grupo (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    numero            TEXT NOT NULL,
    etiqueta          TEXT,
    docente           TEXT,
    cupos_disponibles INTEGER,
    habilitado        INTEGER NOT NULL,
    motivo            TEXT,
    fecha_captura     TEXT NOT NULL,
    PRIMARY KEY (asignatura_codigo, periodo, numero)
);

CREATE TABLE IF NOT EXISTS bloque_horario (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    numero            TEXT NOT NULL,
    dia               INTEGER NOT NULL CHECK (dia BETWEEN 1 AND 7),
    hora_inicio       INTEGER NOT NULL,        -- minutos desde 00:00
    hora_fin          INTEGER NOT NULL,
    CHECK (hora_fin > hora_inicio),
    PRIMARY KEY (asignatura_codigo, periodo, numero, dia, hora_inicio),
    FOREIGN KEY (asignatura_codigo, periodo, numero) REFERENCES grupo (asignatura_codigo, periodo, numero)
);

CREATE TABLE IF NOT EXISTS rol (nombre TEXT PRIMARY KEY);

CREATE TABLE IF NOT EXISTS competencia (          -- conceptos (nivel 1 del catálogo, D14)
    nombre        TEXT NOT NULL,
    version       TEXT NOT NULL,                   -- versión de conceptos.yaml
    etiqueta      TEXT NOT NULL,
    area          TEXT,
    curricular    INTEGER NOT NULL,
    descripcion   TEXT,
    PRIMARY KEY (nombre, version)
);

CREATE TABLE IF NOT EXISTS herramienta (         -- nivel 2 del catálogo
    nombre        TEXT NOT NULL,
    version       TEXT NOT NULL,
    etiqueta      TEXT NOT NULL,
    concepto      TEXT NOT NULL,
    PRIMARY KEY (nombre, version)
);

CREATE TABLE IF NOT EXISTS vacante (
    vid           TEXT NOT NULL,
    lote          TEXT NOT NULL,
    fuente        TEXT NOT NULL,
    url           TEXT,
    titulo_raw    TEXT,
    rol           TEXT,
    texto         TEXT NOT NULL,
    hash_texto    TEXT NOT NULL,
    fecha_captura TEXT NOT NULL,
    split         TEXT NOT NULL CHECK (split IN ('train','test')),
    PRIMARY KEY (vid, lote)
);

CREATE TABLE IF NOT EXISTS vacante_competencia (
    vid           TEXT NOT NULL,
    lote          TEXT NOT NULL,
    competencia   TEXT NOT NULL,
    origen        TEXT NOT NULL CHECK (origen IN ('gemini','manual','referencia_revisada','modelo','patrones')),
    PRIMARY KEY (vid, lote, competencia, origen)
);

CREATE TABLE IF NOT EXISTS rol_competencia (
    rol           TEXT NOT NULL,
    competencia   TEXT NOT NULL,
    lote          TEXT NOT NULL,
    n_vacantes    INTEGER NOT NULL,
    total_rol     INTEGER NOT NULL,
    frecuencia    REAL NOT NULL,
    peso          REAL NOT NULL,
    PRIMARY KEY (rol, competencia, lote)
);

CREATE TABLE IF NOT EXISTS asignatura_competencia (
    asignatura_codigo TEXT NOT NULL,
    competencia       TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    score             REAL NOT NULL,
    cubre             INTEGER NOT NULL CHECK (cubre IN (0,1)),
    PRIMARY KEY (asignatura_codigo, competencia, periodo)
);

CREATE TABLE IF NOT EXISTS corrida (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    periodo            TEXT NOT NULL,
    lote               TEXT NOT NULL,
    etapas             TEXT NOT NULL,
    fecha_inicio       TEXT NOT NULL,
    fecha_fin          TEXT,
    version_catalogo   TEXT,
    version_modelo     TEXT,
    version_plan       TEXT,
    n_vacantes         INTEGER,
    f1_micro           REAL,
    umbral_decision    REAL,
    umbral_similitud   REAL,
    notas              TEXT
);
```

## Anexo E. Portales de empleo evaluados

Tomado de `docs/seleccion_fuente_vacantes.md`, donde están la evidencia y las referencias de cada fila.

| Portal | Acceso | `robots.txt` | Términos de uso | Volumen TI medido | Texto | Decisión |
|---|---|---|---|---|---|---|
| **Servicio Público de Empleo** (buscadordeempleo.gov.co) | Exportación oficial a CSV del propio buscador; API JSON del sitio | No existe (404): sin restricciones | El enlace del portal a sus términos responde "página no encontrada". Es información pública de una entidad estatal | 284 291 ofertas en total; por término, ver abajo | Descripción recortada a ~1 000 caracteres | **Fuente principal** |
| **Get on Board** (getonbrd.com) | API pública oficial, sin autenticación, 120 resultados por página | Sin restricciones | La documentación de la API declara la API pública abierta a cualquiera | ~655 activas en 7 categorías de TI; ~110 en Colombia | Completo y estructurado (requisitos, funciones, deseables, etiquetas de tecnologías) | **Fuente complementaria** |
| elempleo.com | HTML | Prohíbe expresamente la extracción automatizada, la minería de texto y datos y el uso del contenido para aprendizaje automático o IA | Remite a los mismos términos | No se midió | — | **Descartado** |
| Computrabajo (co.computrabajo.com) | HTML | Permite las páginas de ofertas | El aviso legal prohíbe el acceso por robots o programas automáticos y la extracción de datos (*scraping*) | No se midió | — | **Descartado** |
| Magneto (magneto365.com) | HTML; publica mapas de sitio de vacantes | Permite casi todo el sitio | Los términos prohíben copiar o "scrappear" el contenido y usar *spiders* | No se midió | — | **Descartado** (prevalecen los términos) |

Los tres portales comerciales grandes de Colombia quedan fuera por sus términos de uso. Sus vacantes sí llegan al conjunto de datos, pero por otra vía: los empleadores y prestadores las reportan al Estado, y se toman solo del buscador del Servicio Público de Empleo. Nunca se accede a los sitios de esos portales.

## Anexo F. Casos de validación

Los diez casos se generan con `scripts/validar_casos.py`; cada plan pasa por el verificador independiente. Cursadas = número de asignaturas aprobadas que se dan como entrada. Aporte al rol: para una obligatoria, los conceptos del rol que aporta por primera vez; para una optativa, su relevancia para el rol (D21) multiplicada por 100 y, si los hay, sus conceptos nuevos.

### C01. Analista de datos, avance hasta el semestre 4

- Entrada: 15 asignaturas aprobadas, optativas aprobadas: ninguna, libre elección aprobada: 0 créditos, carga máxima 18.
- Salida: 7 semestres (H mín. 7), cobertura 100 %, relevancia de las optativas 17,5, estado óptimo, 1,4 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | ------- | ------------------ | -----: | -------------- | -------------- | -------------------- |
| 1 | 3007331 | Simulación de Sistemas | 3 | disciplinar obligatoria | Martes 14:00–16:00, Miércoles 08:00–10:00 | — |
| 1 | 3007847 | Bases de Datos I | 3 | disciplinar obligatoria | Martes 16:00–18:00, Jueves 16:00–18:00 | Nuevos: Computación en la nube, Desarrollo backend y APIs |
| 1 | 3007852 | Ingeniería de Requisitos | 3 | disciplinar obligatoria | Martes 18:00–20:00, Jueves 18:00–20:00 | — |
| 1 | 3007865 | Redes y Telecomunicaciones I | 3 | disciplinar obligatoria | Martes 08:00–10:00, Jueves 08:00–10:00 | Nuevos: Redes |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 10:00–12:00, Jueves 10:00–12:00 | — |
| 1 | 3011093 | Computación Paralela | 3 | disciplinar optativa | Miércoles 14:00–16:00, Viernes 14:00–16:00 | Relevancia 0,4 |
| 2 (tent.) | 3010440 | Calidad de Software | 3 | disciplinar obligatoria |  | Nuevos: Seguridad informática, Calidad y pruebas de software |
| 2 (tent.) | 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria |  | Nuevos: Machine learning e IA |
| 2 (tent.) | 3006915 | Estadística II | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,3 |
| 2 (tent.) | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa |  | Relevancia 0,5 |
| 3 (tent.) | 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3007872 | Sistemas Complejos | 3 | disciplinar optativa |  | Relevancia 0,5 |
| 3 (tent.) | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa |  | Relevancia 0,9 |
| 3 (tent.) | 3011034 | Servicios en la Nube | 3 | disciplinar optativa |  | Relevancia 0,4 |
| 4 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 2,6 |
| 4 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 10,2 |
| 4 (tent.) | 3009137 | Estadística III | 4 | fundamentacion optativa |  | Relevancia 0,4 |
| 4 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 1,2 |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 4 | libre elección |  | — |
| 5 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 5 (tent.) | — | Libre elección a escogencia del estudiante | 14 | libre elección |  | — |
| 6 (tent.) | — | Libre elección a escogencia del estudiante | 14 | libre elección |  | — |
| 7 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |

### C02. Analista de datos, avance hasta el semestre 7

- Entrada: 25 asignaturas aprobadas, optativas aprobadas: 3006915, 3007311, libre elección aprobada: 9 créditos, carga máxima 18.
- Salida: 4 semestres (H mín. 4), cobertura 100 %, relevancia de las optativas 17,0, estado óptimo, 0,1 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | ------- | ------------------ | -----: | -------------- | ------------------- | ---------- |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 10:00–12:00, Jueves 10:00–12:00 | — |
| 1 | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | Lunes 16:00–18:00, Martes 16:00–18:00, Jueves 16:00–18:00 | Relevancia 0,5 |
| 1 | 3007872 | Sistemas Complejos | 3 | disciplinar optativa | Lunes 14:00–16:00, Miércoles 14:00–16:00 | Relevancia 0,5 |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Martes 12:00–14:00, Jueves 12:00–14:00 | Relevancia 0,9 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Miércoles 08:00–12:00 | Relevancia 0,4 |
| 1 | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,3 |
| 2 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 10,2 |
| 2 (tent.) | 3009137 | Estadística III | 4 | fundamentacion optativa |  | Relevancia 0,4 |
| 2 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 1,2 |
| 2 (tent.) | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 3 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 2,6 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 14 | libre elección |  | — |
| 4 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 6 | libre elección |  | — |

### C03. Desarrollador backend, avance hasta el semestre 5

- Entrada: 19 asignaturas aprobadas, optativas aprobadas: ninguna, libre elección aprobada: 3 créditos, carga máxima 18.
- Salida: 6 semestres (H mín. 6), cobertura 100 %, relevancia de las optativas 20,8, estado óptimo, 0,3 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | --------- | ------------------ | -----: | -------------- | ------------- | -------------------- |
| 1 | 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria | Martes 14:00–16:00, Miércoles 16:00–18:00 | — |
| 1 | 3010440 | Calidad de Software | 3 | disciplinar obligatoria | Martes 16:00–18:00, Jueves 16:00–18:00 | Nuevos: Calidad y pruebas de software, Seguridad informática |
| 1 | 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria | Martes 10:00–12:00, Jueves 10:00–12:00 | Nuevos: Machine learning e IA |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 08:00–10:00, Jueves 08:00–10:00 | — |
| 1 | 3011019 | Desarrollo Web I | 3 | disciplinar optativa | Sábado 08:00–12:00 | Relevancia 3,2 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Miércoles 08:00–12:00 | Relevancia 1,4 |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 1000017-M | Física de Electricidad y Magnetismo | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3006907 | Métodos Numéricos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3011174 | Integración y Despliegue de Software | 3 | disciplinar optativa |  | Relevancia 1,1 |
| 3 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 0,3 |
| 3 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 4,0 |
| 3 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa |  | Relevancia 1,4 |
| 3 (tent.) | 3007851 | Gestión de Proyectos de Software | 3 | disciplinar optativa |  | Relevancia 1,4 |
| 3 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 1,7 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 4 (tent.) | 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa |  | Relevancia 4,0 |
| 4 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 2,2 |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 5 | libre elección |  | — |
| 5 (tent.) | — | Libre elección a escogencia del estudiante | 17 | libre elección |  | — |
| 6 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |

### C04. Desarrollador backend, avance hasta el semestre 8

- Entrada: 26 asignaturas aprobadas, optativas aprobadas: 3011019, 3007848, libre elección aprobada: 12 créditos, carga máxima 15.
- Salida: 5 semestres (H mín. 5), cobertura 100 %, relevancia de las optativas 14,9, estado óptimo, 0,3 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | --------- | ------------------ | -----: | -------------- | -------------------- | ---------- |
| 1 | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria | Martes 18:00–20:00, Jueves 18:00–20:00 | — |
| 1 | 3006907 | Métodos Numéricos | 4 | fundamentacion optativa | Martes 16:00–18:00, Jueves 16:00–18:00 | Relevancia 0,0 |
| 1 | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | Lunes 12:00–14:00, Miércoles 12:00–14:00, Viernes 12:00–14:00 | Relevancia 1,3 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Miércoles 08:00–12:00 | Relevancia 1,4 |
| 1 | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 2 (tent.) | 1000006-M | Cálculo en Varias Variables | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa |  | Relevancia 4,0 |
| 2 (tent.) | 3011174 | Integración y Despliegue de Software | 3 | disciplinar optativa |  | Relevancia 1,1 |
| 2 (tent.) | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 3 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 0,3 |
| 3 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa |  | Relevancia 1,4 |
| 3 (tent.) | 3007851 | Gestión de Proyectos de Software | 3 | disciplinar optativa |  | Relevancia 1,4 |
| 3 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 1,7 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 2,2 |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 7 | libre elección |  | — |
| 5 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |

### C05. Ingeniero de datos, avance hasta el semestre 6

- Entrada: 24 asignaturas aprobadas, optativas aprobadas: 3006927, libre elección aprobada: 6 créditos, carga máxima 18.
- Salida: 5 semestres (H mín. 5), cobertura 100 %, relevancia de las optativas 17,9, estado óptimo, 0,2 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | ------- | ------------------ | -----: | -------------- | -------------------- | ---------- |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 16:00–18:00, Jueves 16:00–18:00 | — |
| 1 | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | Lunes 12:00–14:00, Miércoles 12:00–14:00, Viernes 12:00–14:00 | Relevancia 1,5 |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Martes 12:00–14:00, Jueves 12:00–14:00 | Relevancia 1,7 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Miércoles 08:00–12:00 | Relevancia 3,0 |
| 1 | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa | Miércoles 16:00–20:00 | Relevancia 1,2 |
| 1 | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 3006915 | Estadística II | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 8,6 |
| 2 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 0,9 |
| 2 (tent.) | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 3 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa |  | Relevancia 0,9 |
| 3 (tent.) | 3009137 | Estadística III | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 11 | libre elección |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 12 | libre elección |  | — |
| 5 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |

### C06. Desarrollador frontend, avance hasta el semestre 5

- Entrada: 19 asignaturas aprobadas, optativas aprobadas: ninguna, libre elección aprobada: 0 créditos, carga máxima 18.
- Salida: 6 semestres (H mín. 6), cobertura 100 %, relevancia de las optativas 21,0, estado óptimo, 1,0 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | --------- | ------------------ | -----: | -------------- | ------------ | -------------------- |
| 1 | 3010440 | Calidad de Software | 3 | disciplinar obligatoria | Martes 16:00–18:00, Jueves 16:00–18:00 | Nuevos: Calidad y pruebas de software, Seguridad informática |
| 1 | 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria | Martes 10:00–12:00, Jueves 10:00–12:00 | — |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 08:00–10:00, Jueves 08:00–10:00 | — |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Martes 12:00–14:00, Jueves 12:00–14:00 | Relevancia 4,4 |
| 1 | 3011019 | Desarrollo Web I | 3 | disciplinar optativa | Sábado 08:00–12:00 | Relevancia 6,6 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Miércoles 08:00–12:00 | Relevancia 0,9 |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 1000006-M | Cálculo en Varias Variables | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3010391 | Geometría Aplicada | 4 | fundamentacion optativa |  | Relevancia 0,5 |
| 2 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 2,0; nuevos: Desarrollo móvil |
| 3 (tent.) | 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 0,1 |
| 3 (tent.) | 3011174 | Integración y Despliegue de Software | 3 | disciplinar optativa |  | Relevancia 1,2 |
| 3 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 1,4 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 2,2 |
| 4 (tent.) | 3007851 | Gestión de Proyectos de Software | 3 | disciplinar optativa |  | Relevancia 1,6 |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 8 | libre elección |  | — |
| 5 (tent.) | — | Libre elección a escogencia del estudiante | 18 | libre elección |  | — |
| 6 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |
| 6 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |

### C07. Ingeniero de ML, avance hasta el semestre 6

- Entrada: 24 asignaturas aprobadas, optativas aprobadas: 3009137, libre elección aprobada: 6 créditos, carga máxima 18.
- Salida: 5 semestres (H mín. 5), cobertura 100 %, relevancia de las optativas 14,8, estado óptimo, 0,2 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | --------- | ------------------ | -----: | -------------- | -------------------- | ---------- |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 10:00–12:00, Jueves 10:00–12:00 | — |
| 1 | 1000006-M | Cálculo en Varias Variables | 4 | fundamentacion optativa | Martes 12:00–14:00, Jueves 12:00–14:00 | Relevancia 0,1 |
| 1 | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | Lunes 12:00–14:00, Miércoles 12:00–14:00, Viernes 12:00–14:00 | Relevancia 0,7 |
| 1 | 3011034 | Servicios en la Nube | 3 | disciplinar optativa | Miércoles 08:00–12:00 | Relevancia 1,5 |
| 1 | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa | Miércoles 16:00–20:00 | Relevancia 4,0 |
| 1 | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,2 |
| 2 (tent.) | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa |  | Relevancia 1,6 |
| 2 (tent.) | 3011019 | Desarrollo Web I | 3 | disciplinar optativa |  | Relevancia 0,8 |
| 2 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 0,9 |
| 2 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 3 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 1,2 |
| 3 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 3,8 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 11 | libre elección |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 12 | libre elección |  | — |
| 5 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |

### C08. Ingeniero de ML, avance hasta el semestre 3

- Entrada: 10 asignaturas aprobadas, optativas aprobadas: ninguna, libre elección aprobada: 0 créditos, carga máxima 20.
- Salida: 7 semestres (H mín. 7), cobertura 100 %, relevancia de las optativas 15,1, estado óptimo, 0,6 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | ------- | ------------------ | -----: | -------------- | -------------- | ---------------------------------------- |
| 1 | 3007324 | Investigación de Operaciones I | 3 | disciplinar obligatoria | Miércoles 14:00–16:00, Viernes 10:00–12:00 | — |
| 1 | 3007741 | Estructura de Datos | 3 | disciplinar obligatoria | Miércoles 08:00–12:00 | Nuevos: Bases de datos y SQL, Análisis de datos y BI, DevOps, integración y despliegue, Ingeniería de datos, Gestión de proyectos y métodos ágiles |
| 1 | 3007853 | Ingeniería de Software | 3 | disciplinar obligatoria | Miércoles 12:00–14:00, Jueves 08:00–10:00 | Nuevos: Sistemas empresariales (ERP) |
| 1 | 3007867 | Sistemas Operativos | 3 | disciplinar obligatoria | Martes 14:00–16:00, Jueves 14:00–16:00 | Nuevos: Infraestructura, sistemas operativos y soporte |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Martes 16:00–18:00, Jueves 16:00–18:00 | — |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Martes 12:00–14:00, Jueves 12:00–14:00 | Relevancia 1,6; nuevos: Desarrollo backend y APIs |
| 1 | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 2 (tent.) | 3010651 | Estadística I | 3 | fundamentacion obligatoria |  | Nuevos: Estadística |
| 2 (tent.) | 3007847 | Bases de Datos I | 3 | disciplinar obligatoria |  | Nuevos: Computación en la nube |
| 2 (tent.) | 3007852 | Ingeniería de Requisitos | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 3007865 | Redes y Telecomunicaciones I | 3 | disciplinar obligatoria |  | Nuevos: Redes |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,2 |
| 2 (tent.) | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 3 (tent.) | 3007331 | Simulación de Sistemas | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3010440 | Calidad de Software | 3 | disciplinar obligatoria |  | Nuevos: Seguridad informática, Calidad y pruebas de software |
| 3 (tent.) | 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria |  | Nuevos: Machine learning e IA |
| 3 (tent.) | 3006915 | Estadística II | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 3 (tent.) | 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa |  | Relevancia 0,7 |
| 3 (tent.) | 3011019 | Desarrollo Web I | 3 | disciplinar optativa |  | Relevancia 0,8 |
| 4 (tent.) | 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 1,2 |
| 4 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 3,8 |
| 4 (tent.) | 3009137 | Estadística III | 4 | fundamentacion optativa |  | Relevancia 0,4 |
| 4 (tent.) | 3011034 | Servicios en la Nube | 3 | disciplinar optativa |  | Relevancia 1,5 |
| 4 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 4,0 |
| 5 (tent.) | 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria |  | — |
| 5 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 5 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 0,9 |
| 5 (tent.) | — | Libre elección a escogencia del estudiante | 10 | libre elección |  | — |
| 6 (tent.) | — | Libre elección a escogencia del estudiante | 19 | libre elección |  | — |
| 7 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |

### C09. Desarrollador full stack, avance hasta el semestre 7

- Entrada: 24 asignaturas aprobadas, optativas aprobadas: 3011034, libre elección aprobada: 15 créditos, carga máxima 18.
- Salida: 4 semestres (H mín. 4), cobertura 100 %, relevancia de las optativas 18,6, estado óptimo, 0,3 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | ------- | ------------------ | -----: | -------------- | -------------- | ------------- |
| 1 | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | Miércoles 08:00–10:00, Viernes 08:00–10:00 | — |
| 1 | 3006907 | Métodos Numéricos | 4 | fundamentacion optativa | Martes 16:00–18:00, Jueves 16:00–18:00 | Relevancia 0,0 |
| 1 | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | Martes 12:00–14:00, Jueves 12:00–14:00 | Relevancia 3,6 |
| 1 | 3011019 | Desarrollo Web I | 3 | disciplinar optativa | Sábado 08:00–12:00 | Relevancia 5,4 |
| 1 | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa | Miércoles 16:00–20:00 | Relevancia 1,4 |
| 1 | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 2 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 2 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 2 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 3,5 |
| 2 (tent.) | 3010391 | Geometría Aplicada | 4 | fundamentacion optativa |  | Relevancia 0,3 |
| 2 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 1,6; nuevos: Desarrollo móvil |
| 2 (tent.) | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 3 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 0,2 |
| 3 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa |  | Relevancia 1,2 |
| 3 (tent.) | 3007851 | Gestión de Proyectos de Software | 3 | disciplinar optativa |  | Relevancia 1,5 |
| 3 (tent.) | — | Libre elección a escogencia del estudiante | 8 | libre elección |  | — |
| 4 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 4 (tent.) | — | Libre elección a escogencia del estudiante | 4 | libre elección |  | — |

### C10. Desarrollador full stack, avance hasta el semestre 0

- Entrada: 0 asignaturas aprobadas, optativas aprobadas: ninguna, libre elección aprobada: 0 créditos, carga máxima 18.
- Salida: 9 semestres (H mín. 9), cobertura 100 %, relevancia de las optativas 20,1, estado óptimo, 1,4 s.
- Verificación: todas las restricciones se cumplen.

| Sem. | Código | Asignatura | Créd. | Tipología | Horario (sem. 1) | Aporte al rol |
| ------- | --------- | ------------------ | -----: | -------------- | -------------- | ---------------------------------------- |
| 1 | 1000008-M | Geometría Vectorial y Analítica | 4 | fundamentacion obligatoria | Miércoles 18:00–20:00, Viernes 18:00–20:00 | — |
| 1 | 3006906 | Matemáticas Discretas | 4 | fundamentacion obligatoria | Martes 08:00–10:00, Jueves 08:00–10:00 | — |
| 1 | 3010438 | Introducción a la Ingeniería de Sistemas e Informática | 2 | disciplinar obligatoria | Miércoles 14:00–16:00 | — |
| 1 | 1000004-M | Cálculo Diferencial | 4 | fundamentacion obligatoria | Martes 18:00–20:00, Jueves 18:00–20:00 | — |
| 1 | 3010435 | Fundamentos de Programación | 3 | disciplinar obligatoria | Martes 14:00–16:00, Miércoles 08:00–10:00 | Nuevos: Programación y algoritmos, Ingeniería de requisitos |
| 1 | — | Libre elección a escogencia del estudiante | 1 | libre elección |  | — |
| 2 (tent.) | 1000003-M | Álgebra Lineal | 4 | fundamentacion obligatoria |  | — |
| 2 (tent.) | 1000005-M | Cálculo Integral | 4 | fundamentacion obligatoria |  | — |
| 2 (tent.) | 1000019-M | Física Mecánica | 4 | fundamentacion obligatoria |  | — |
| 2 (tent.) | 3007744 | Programación Orientada a Objetos | 3 | disciplinar obligatoria |  | Nuevos: Desarrollo web frontend, Arquitectura y diseño de software, IA generativa y LLM, Diseño UX/UI |
| 2 (tent.) | 3010426 | Teoría de Lenguajes de Programación | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3007324 | Investigación de Operaciones I | 3 | disciplinar obligatoria |  | — |
| 3 (tent.) | 3007741 | Estructura de Datos | 3 | disciplinar obligatoria |  | Nuevos: Bases de datos y SQL, DevOps, integración y despliegue, Gestión de proyectos y métodos ágiles, Ingeniería de datos, Análisis de datos y BI |
| 3 (tent.) | 3007853 | Ingeniería de Software | 3 | disciplinar obligatoria |  | Nuevos: Sistemas empresariales (ERP) |
| 3 (tent.) | 3007867 | Sistemas Operativos | 3 | disciplinar obligatoria |  | Nuevos: Infraestructura, sistemas operativos y soporte |
| 3 (tent.) | 3010651 | Estadística I | 3 | fundamentacion obligatoria |  | — |
| 3 (tent.) | 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3007331 | Simulación de Sistemas | 3 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3007847 | Bases de Datos I | 3 | disciplinar obligatoria |  | Nuevos: Desarrollo backend y APIs, Computación en la nube |
| 4 (tent.) | 3007852 | Ingeniería de Requisitos | 3 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3007865 | Redes y Telecomunicaciones I | 3 | disciplinar obligatoria |  | Nuevos: Redes |
| 4 (tent.) | 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria |  | — |
| 4 (tent.) | 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa |  | Relevancia 3,6 |
| 5 (tent.) | 3010440 | Calidad de Software | 3 | disciplinar obligatoria |  | Nuevos: Calidad y pruebas de software, Seguridad informática |
| 5 (tent.) | 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria |  | Nuevos: Machine learning e IA |
| 5 (tent.) | 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 5 (tent.) | 3011019 | Desarrollo Web I | 3 | disciplinar optativa |  | Relevancia 5,4 |
| 5 (tent.) | 3011034 | Servicios en la Nube | 3 | disciplinar optativa |  | Relevancia 1,5 |
| 5 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 6 (tent.) | 1000017-M | Física de Electricidad y Magnetismo | 4 | fundamentacion optativa |  | Relevancia 0,0 |
| 6 (tent.) | 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa |  | Relevancia 0,2 |
| 6 (tent.) | 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa |  | Relevancia 1,2 |
| 6 (tent.) | 3007851 | Gestión de Proyectos de Software | 3 | disciplinar optativa |  | Relevancia 1,5 |
| 6 (tent.) | 3010391 | Geometría Aplicada | 4 | fundamentacion optativa |  | Relevancia 0,3 |
| 7 (tent.) | 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria |  | — |
| 7 (tent.) | 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria |  | — |
| 7 (tent.) | 3007848 | Bases de Datos II | 3 | disciplinar optativa |  | Relevancia 3,5 |
| 7 (tent.) | 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa |  | Relevancia 1,6; nuevos: Desarrollo móvil |
| 7 (tent.) | 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa |  | Relevancia 1,4 |
| 7 (tent.) | — | Libre elección a escogencia del estudiante | 2 | libre elección |  | — |
| 8 (tent.) | 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria |  | — |
| 8 (tent.) | — | Libre elección a escogencia del estudiante | 15 | libre elección |  | — |
| 9 (tent.) | 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria |  | — |
| 9 (tent.) | — | Libre elección a escogencia del estudiante | 10 | libre elección |  | — |

## Anexo G. Repositorio e instalación

Repositorio público: <https://github.com/andres0angel/copiloto-curricular>, con licencia MIT. El README permite instalar y ejecutar el sistema sin ayuda; estas son sus secciones de requisitos e instalación.

Para reproducir sin instalar nada, el notebook `notebooks/copiloto_end_to_end.ipynb` se abre en Google Colab desde el botón del README (<https://colab.research.google.com/github/andres0angel/copiloto-curricular/blob/main/notebooks/copiloto_end_to_end.ipynb>), clona el repositorio y reconstruye todos los artefactos en unos 10 minutos (guía en `docs/guia_colab.md`).

### Requisitos

- Windows 10/11 o Linux, con Python 3.10 o superior (probado con 3.10, 3.12 y 3.13).
- Unos 1,5 GB de disco para el entorno y el modelo de embeddings (~120 MB).
- Clave de la API de Gemini, **solo** si se quiere volver a etiquetar vacantes (`.env`, ver abajo). Para usar el copiloto o reproducir los resultados no hace falta.

### Instalación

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

## Anexo H. Malla curricular usada (plan vigente)

Plan 3534, periodo 2026-2: malla publicada (julio de 2024) conciliada con el SIA (D16). Prerrequisitos: «k de A» con tipo M (aprobado antes) o E/O/Y (antes o en el mismo periodo); la columna Fuente dice si vienen del SIA o de la malla. Las filas marcadas con * están en la malla pero el SIA ya no las asocia al plan.

| Código | Asignatura | Créd. | Tipología | Agrupación | Sem. sug. | Prerrequisitos | Fuente |
| --------- | ---------------------- | -----: | -------------- | ---------------- | ---- | --------------------- | ------ |
| 3010435 | Fundamentos de Programación | 3 | disciplinar obligatoria | ciencias de la computacion | 2 | — | sia |
| 3007744 | Programación Orientada a Objetos | 3 | disciplinar obligatoria | ciencias de la computacion | 3 | Fundamentos de Programación [M] | sia |
| 3010426 | Teoría de Lenguajes de Programación | 3 | disciplinar obligatoria | ciencias de la computacion | 3 | Fundamentos de Programación y Matemáticas Discretas [M] | sia |
| 3007741 | Estructura de Datos | 3 | disciplinar obligatoria | ciencias de la computacion | 4 | Programación Orientada a Objetos [M] | sia |
| 3007867 | Sistemas Operativos | 3 | disciplinar obligatoria | ciencias de la computacion | 4 | Teoría de Lenguajes de Programación [M] | sia |
| 3007847 | Bases de Datos I | 3 | disciplinar obligatoria | ciencias de la computacion | 5 | Estructura de Datos [M] | sia |
| 3007865 | Redes y Telecomunicaciones I | 3 | disciplinar obligatoria | ciencias de la computacion | 5 | Sistemas Operativos [M] | sia |
| 3010476 | Introducción a la Inteligencia Artificial | 3 | disciplinar obligatoria | ciencias de la computacion | 6 | 3006914 o Estadística I [M]; Bases de Datos I [M] | sia |
| 3011020 | Fundamentos de Analítica | 3 | disciplinar obligatoria | ciencias de la computacion | 6 | 3006914 o Estadística I [M]; Bases de Datos I [M] | sia |
| 3007853 | Ingeniería de Software | 3 | disciplinar obligatoria | ingenieria de software | 4 | Programación Orientada a Objetos [M] | sia |
| 3007852 | Ingeniería de Requisitos | 3 | disciplinar obligatoria | ingenieria de software | 5 | Ingeniería de Software [M] | sia |
| 3010440 | Calidad de Software | 3 | disciplinar obligatoria | ingenieria de software | 6 | Ingeniería de Requisitos [M] | sia |
| 3010439 | Proyecto Integrado de Ingeniería | 4 | disciplinar obligatoria | proyectos en ingenieria | 10 | Estructuración y Evaluación de Proyectos de Ingeniería [M] | sia |
| 3010408 | Fundamentos de Proyectos en Ingeniería | 3 | disciplinar obligatoria | proyectos en ingenieria | 8 | Introducción a la Ingeniería de Sistemas e Informática [M] | sia |
| 3010407 | Estructuración y Evaluación de Proyectos de Ingeniería | 3 | disciplinar obligatoria | proyectos en ingenieria | 9 | Fundamentos de Proyectos en Ingeniería [M] | sia |
| 3010438 | Introducción a la Ingeniería de Sistemas e Informática | 2 | disciplinar obligatoria | sistemas | 1 | — | sia |
| 3007324 | Investigación de Operaciones I | 3 | disciplinar obligatoria | sistemas | 4 | Álgebra Lineal y Fundamentos de Programación [M] | sia |
| 3007331 | Simulación de Sistemas | 3 | disciplinar obligatoria | sistemas | 5 | Investigación de Operaciones I [M]; 3006914 o Estadística I [M] | sia |
| 3010415 | Introducción al Análisis de Decisiones | 3 | disciplinar obligatoria | sistemas | 6 | Simulación de Sistemas [M] | sia |
| 3007202 | Fundamentos de Economía | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | — | sia |
| 3007311 | Dinámica de Sistemas | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Simulación de Sistemas [M] | sia |
| 3007323 | Investigación de Mercados | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Estadística II y Fundamentos de Mercadeo [M] | sia |
| 3007325 | Investigación de Operaciones II | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Investigación de Operaciones I [M] | sia |
| 3007595 | Redes Teleinformáticas I | 4 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Redes y Telecomunicaciones I [M] | sia |
| 3007596 | Redes Teleinformáticas II | 4 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Redes Teleinformáticas I [M] | sia |
| 3007597 | Redes Teleinformáticas III | 4 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Redes Teleinformáticas II [M] | sia |
| 3007848 | Bases de Datos II | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Bases de Datos I [M] | malla |
| 3007850 | Diseño y Construcción de Productos de Software | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Calidad de Software [M] | malla |
| 3007851 | Gestión de Proyectos de Software | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Calidad de Software [M] | malla |
| 3007854* | Técnicas de Aprendizaje Estadístico | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Inteligencia Artificial [M] | malla |
| 3007860* | Sistema de Recuperación de Información de web | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Inteligencia Artificial [M] | malla |
| 3007862 | Visión Artificial | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Inteligencia Artificial [M] | sia |
| 3007871* | Programación Matemática | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Investigación de Operaciones I [M] | malla |
| 3007872 | Sistemas Complejos | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Simulación de Sistemas [M] | sia |
| 3007873* | Teoría de la Organización Industrial | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Investigación de Operaciones I [M] | malla |
| 3009150 | Redes Neuronales Artificiales y Algoritmos Bioinspirados | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Inteligencia Artificial [M] | sia |
| 3009151 | Introducción a la Robótica | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Inteligencia Artificial [M] | malla |
| 3009430 | Análisis y Diseño de Algoritmos | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Estructura de Datos [M] | sia |
| 3009936* | Seguridad Web | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Estructura de Datos [M] | malla |
| 3010425 | Teoría Administrativa y Organizacional | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | — | sia |
| 3010500 | Gestión del Talento Humano | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Teoría Administrativa y Organizacional [M] | sia |
| 3010524 | Fundamentos de Mercadeo | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Teoría Administrativa y Organizacional [M] | sia |
| 3010585 | Creación de Videojuegos | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Programación Orientada a Objetos [M] | sia |
| 3010757* | Ciencias de la Computación y Aplicaciones Móviles | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Bases de Datos I y Redes y Telecomunicaciones I [M] | malla |
| 3010762 | Fundamentos de arquitectura de software | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | — | sia |
| 3010836* | Cátedra de Sistemas: una Visión Histórico-Cultural de la Computación | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Ingeniería de Sistemas e Informática [M] | malla |
| 3011018 | Creación Multimedia | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Programación Orientada a Objetos [M] | malla |
| 3011019 | Desarrollo Web I | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Bases de Datos I y Redes y Telecomunicaciones I [M] | sia |
| 3011021* | Programación para Ingeniería | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Álgebra Lineal y Fundamentos de Programación [M] | malla |
| 3011034 | Servicios en la Nube | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Bases de Datos I y Redes y Telecomunicaciones I [M] | sia |
| 3011093 | Computación Paralela | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Estructura de Datos [M] | sia |
| 3011166 | Fundamentos de Sistemas de Información e Inteligencia de Negocios | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Fundamentos de Programación [M] | sia |
| 3011167 | Ciberseguridad | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Redes y Telecomunicaciones I [M] | malla |
| 3011168 | Criptografía | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Estructura de Datos y Estadística I [M] | malla |
| 3011169 | Cátedra Industria TI | 2 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Ingeniería de Sistemas e Informática [M] | sia |
| 3011170 | Cátedra Lovelace – Turing | 2 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Ingeniería de Sistemas e Informática [M] | malla |
| 3011171* | Desarrollo Móvil | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Bases de Datos I [M] | malla |
| 3011172* | Desarrollo Web II | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Desarrollo Web I [M] | malla |
| 3011173 | Diseño de Experiencia de Usuario | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Ingeniería de Requisitos [M] | malla |
| 3011174 | Integración y Despliegue de Software | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Servicios en la Nube [M] | sia |
| 3011175 | Optimización Heurística | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Investigación de Operaciones I [M] | sia |
| 3011176 | Procesamiento de Lenguaje Natural | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | Introducción a la Inteligencia Artificial [M] | sia |
| 3011418 | Testing de software | 3 | disciplinar optativa | tecnologias de aplicacion y desarrollo profesional | — | — | sia |
| 3007868 | Trabajo de Grado | 6 | disciplinar obligatoria | trabajo de grado | 10 | — | sia |
| 3007869 | CURSOS DE POSGRADO | 6 | trabajo de grado | trabajo de grado | — | — | sia |
| 3010684 | Práctica de Extensión | 6 | trabajo de grado | trabajo de grado | — | — | sia |
| 1000008-M | Geometría Vectorial y Analítica | 4 | fundamentacion obligatoria | ciencias basicas | 1 | — | sia |
| 3006906 | Matemáticas Discretas | 4 | fundamentacion obligatoria | ciencias basicas | 1 | — | sia |
| 1000003-M | Álgebra Lineal | 4 | fundamentacion obligatoria | ciencias basicas | 2 | Geometría Vectorial y Analítica [M] | sia |
| 1000004-M | Cálculo Diferencial | 4 | fundamentacion obligatoria | ciencias basicas | 2 | — | sia |
| 1000005-M | Cálculo Integral | 4 | fundamentacion obligatoria | ciencias basicas | 3 | Cálculo Diferencial [M] | sia |
| 1000019-M | Física Mecánica | 4 | fundamentacion obligatoria | ciencias basicas | 3 | Cálculo Diferencial y Geometría Vectorial y Analítica [M] | sia |
| 3010651 | Estadística I | 3 | fundamentacion obligatoria | ciencias basicas | 4 | Cálculo Integral [M] | sia |
| 1000006-M | Cálculo en Varias Variables | 4 | fundamentacion optativa | ciencias basicas | — | Cálculo Integral [M] | sia |
| 1000007-M | Ecuaciones Diferenciales | 4 | fundamentacion optativa | ciencias basicas | — | Álgebra Lineal y Cálculo Integral [M] | sia |
| 1000009-M | Biología General | 3 | fundamentacion optativa | ciencias basicas | — | — | sia |
| 1000017-M | Física de Electricidad y Magnetismo | 4 | fundamentacion optativa | ciencias basicas | — | Física Mecánica [M] | sia |
| 1000020-M | Física de Oscilaciones, Ondas y Óptica | 4 | fundamentacion optativa | ciencias basicas | — | Ecuaciones Diferenciales [M] | sia |
| 3006825 | Laboratorio de Química General | 2 | fundamentacion optativa | ciencias basicas | — | Química General [Y] | sia |
| 3006829 | Química General | 3 | fundamentacion optativa | ciencias basicas | — | — | sia |
| 3006905 | Matemáticas Especiales | 4 | fundamentacion optativa | ciencias basicas | — | Ecuaciones Diferenciales [M] | sia |
| 3006907 | Métodos Numéricos | 4 | fundamentacion optativa | ciencias basicas | — | Álgebra Lineal y Cálculo Integral [M] | sia |
| 3006915 | Estadística II | 4 | fundamentacion optativa | ciencias basicas | — | 3006914 o Estadística I [M] | sia |
| 3006927 | Estadística Descriptiva y Exploratoria | 4 | fundamentacion optativa | ciencias basicas | — | Introducción al Manejo de Datos Estadísticos [M] | sia |
| 3006931 | Introducción al Manejo de Datos Estadísticos | 4 | fundamentacion optativa | ciencias basicas | — | — | sia |
| 3009137 | Estadística III | 4 | fundamentacion optativa | ciencias basicas | — | Estadística II [M] | sia |
| 3010334 | Fundamentos de Matemáticas | 4 | fundamentacion optativa | ciencias basicas | — | — | sia |
| 3010391 | Geometría Aplicada | 4 | fundamentacion optativa | ciencias basicas | — | Álgebra Lineal [M] | malla |

*Créditos exigidos por componente y agrupación (`data/malla/topes.yaml`).*

```yaml
fuente:
  documento: Programa Curricular - Ingeniería de Sistemas e Informática (Agrupaciones)
  editor: Vicedecanatura Académica, Facultad de Minas, Universidad Nacional de Colombia,
    Sede Medellín
  url: https://old-minas.medellin.unal.edu.co/images/Mallas-Actualizadas/Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf
  pagina_programa: https://minas.medellin.unal.edu.co/ingenieria-de-sistemas
  fecha_captura: '2026-10-16'
  fecha_modificacion_pdf: '2024-07-17'
  sha256: fc7a91aa42914258058db98b4c69861646a29810d2056fcfce1d6fe158b64957
creditos_totales_plan: 160
agrupaciones:
  ciencias_basicas:
    nombre: Ciencias Básicas
    componente: fundamentacion
    exigidos: 43
    obligatorios: 27
    optativos: 16
  ciencias_de_la_computacion:
    nombre: Ciencias de la Computación
    componente: disciplinar
    exigidos: 27
    obligatorios: 27
    optativos: 0
  ingenieria_de_software:
    nombre: Ingeniería de Software
    componente: disciplinar
    exigidos: 9
    obligatorios: 9
    optativos: 0
  sistemas:
    nombre: Sistemas
    componente: disciplinar
    exigidos: 11
    obligatorios: 11
    optativos: 0
  proyectos_en_ingenieria:
    nombre: Proyectos en Ingeniería
    componente: disciplinar
    exigidos: 10
    obligatorios: 10
    optativos: 0
  tecnologias_de_aplicacion_y_desarrollo_profesional:
    nombre: Tecnologías de Aplicación y Desarrollo Profesional
    componente: disciplinar
    exigidos: 22
    obligatorios: 0
    optativos: 22
  trabajo_de_grado:
    nombre: Trabajo de Grado
    componente: disciplinar
    exigidos: 6
    obligatorios: 6
    optativos: 0
topes_reglamento:
  libre_eleccion: 32
  fundamentacion_optativa: 16
  disciplinar_optativa: 22
contraste_pagina_1:
  suma_encabezados_semestre: 161
  libre_eleccion_pagina_1: 32
  optativas_ciencias_basicas_pagina_1: 16
  optativas_tecnologias_pagina_1: 23
```

## Anexo I. Runbook de reejecución en un periodo nuevo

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

El detalle de cada paso, con lo que hay que revisar a mano, está en `docs/manual_tecnico.md` §8.
