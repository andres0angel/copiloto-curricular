# Fuentes de datos

Registro de procedencia de cada dato que usa el sistema. Alimenta la sección 4.2
del informe ("Fuentes de datos") y el Anexo H ("Malla curricular usada").

---

## 1. Malla curricular y topes de créditos

### Documento fuente

| Campo | Valor |
|---|---|
| Documento | *Programa Curricular — Ingeniería de Sistemas e Informática* (Agrupaciones), 4 páginas |
| Editor | Vicedecanatura Académica, Facultad de Minas, Universidad Nacional de Colombia, Sede Medellín |
| URL usada | <https://old-minas.medellin.unal.edu.co/images/Mallas-Actualizadas/Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf> |
| Página del programa | <https://minas.medellin.unal.edu.co/ingenieria-de-sistemas> (enlace "Plan de Estudios") |
| Versión del PDF | creado 2022-09-13, modificado 2024-07-17 (metadatos del archivo) |
| Fecha de captura | 2026-10-16 |
| SHA-256 | `fc7a91aa42914258058db98b4c69861646a29810d2056fcfce1d6fe158b64957` |
| Copia local | `data/raw/malla/fc7a91aa4291_Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf` |
| Dato complementario | Total del plan: 160 créditos, según la página del programa |

### Referencia para el informe (IEEE)

> [X] Vicedecanatura Académica, Facultad de Minas, Universidad Nacional de Colombia, Sede Medellín, "Programa curricular — Ingeniería de Sistemas e Informática: agrupaciones," jul. 2024. [En línea]. Disponible en: https://old-minas.medellin.unal.edu.co/images/Mallas-Actualizadas/Programa_curricular_Ingenieria_de_Sistemas_e_Informatica-2.pdf. [Accedido: 16-oct-2026].

### Qué contiene

- **Página 1:** malla sugerida por semestres (I a X), con créditos por semestre y casillas de libre elección y optativas.
- **Páginas 2 a 4:** tablas por agrupación. Cada asignatura trae código, nombre, créditos, si es obligatoria y sus requisitos (códigos o porcentajes de avance). Cada agrupación cierra con los créditos exigidos, obligatorios y optativos.

### Historia de la captura

Se deja constancia porque el sitio de la Facultad se está migrando y las URL cambian sin aviso:

- **2022-09:** la primera versión del documento se publica en `minas.medellin.unal.edu.co/images/Mallas-Actualizadas/…Informatica.pdf`.
- **2024-07:** se publica la versión con sufijo `-2`, que agrega, entre otras, Integración y Despliegue de Software (3011174) y Computación Paralela (3011093).
- **Octubre de 2026:**
  - Las copias en `minas.medellin.unal.edu.co` y `scda.medellin.unal.edu.co` responden 404. El enlace "Plan de Estudios" de la página nueva del programa (`/malla_sistemas.html`) también está roto.
  - El sitio anterior se conserva en `old-minas.medellin.unal.edu.co`, enlazado desde la portada nueva. Allí siguen disponibles ambas versiones; se usa la de 2024.

### Por qué esta fuente y no el SIA

1. **Es pública.** No requiere sesión, lo que respeta RNF-06: el sistema no accede a información académica protegida.
2. **Es reproducible.** Cualquier persona puede descargar el mismo archivo y verificar el SHA-256.
3. **Es completa para el grafo.** Trae prerrequisitos con código y los totales de créditos por agrupación, que no aparecen juntos en otra fuente pública.
4. **Cambia poco.** La malla cambia con reformas curriculares, no cada semestre (ESPECIFICACION §15.1).

### Cómo se extrae

`python -m src.scrapers.malla_scraper` descarga el PDF y prueba las URL de `config.yaml` en orden. Después guarda el crudo con su procedencia (`.fuente.json`), lo lee por coordenadas y valida. Para reprocesar sin red se usa `--pdf data/raw/malla/<archivo>.pdf`.

**Por qué por coordenadas.** El PDF está diseñado en Illustrator. Al leerlo como texto plano, las columnas salen intercaladas. Además, en varias tablas la columna de requisitos está desplazada hasta 7 pt respecto de su fila, así que asignarla por cercanía pegaría prerrequisitos a la asignatura equivocada sin dar error. El parser reconstruye cada fila así:

- Usa las reglas horizontales que el propio PDF dibuja entre filas.
- Empareja por orden las celdas OBLIGATORIA con los códigos.
- Contrasta todo con los totales que trae el documento.

**Verificación.** Las 84 filas extraídas se revisaron una por una contra las páginas renderizadas. Ese resultado quedó congelado como prueba de regresión en `tests/fixtures/plan_sistemas_verificado.csv`.

### Contrastes automáticos que pasan

- La suma de créditos obligatorios de cada agrupación coincide con el total publicado (7 de 7).
- Las 27 obligatorias aparecen en la malla por semestres con los mismos créditos.
- La libre elección suma 32 por dos vías independientes: 160 menos 128 exigidos en agrupaciones, y la suma de las casillas de la página 1.
- El grafo de prerrequisitos es acíclico.

### Inconsistencias del documento fuente (pendientes de verificar)

El extractor reproduce el PDF tal cual. Lo siguiente queda reportado en `data/malla/reporte_extraccion.md` y, si se confirma el valor correcto, se corrige en `data/malla/correcciones.yaml`:

| # | Asignatura | Qué dice el PDF | Por qué es sospechoso |
|---|---|---|---|
| 1 | Física Mecánica (1000019-M) | Exige Estadística I (3010651) | La malla de la página 1 pone Física en el semestre 3 y Estadística I en el 4 |
| 2 | Ecuaciones Diferenciales (1000007-M, optativa) | Exige `1000004-M` con el nombre "Cálculo Integral" | 1000004-M es Cálculo Diferencial; código y nombre no coinciden |
| 3 | Fundamentos de Proyectos en Ingeniería (3010408) | Exige 3010414 (Introducción a la Ingeniería Administrativa) | No es asignatura de este plan; probablemente aplica a Ingeniería Administrativa |
| 4 | Total del plan | La página 1 suma 161 créditos y ubica 23 de optativas de Tecnologías | La agrupación exige 22 y el programa tiene 160 |

### Cambios al formato de §7.1 de la especificación

El CSV conserva las siete columnas de §7.1 en el mismo orden y agrega seis:

| Columna | Contenido | Motivo |
|---|---|---|
| `componente` | `fundamentacion` o `disciplinar` | Necesaria para evaluar requisitos de avance |
| `obligatoria` | `si` o `no` | Dato explícito del PDF; la tipología se deriva de él |
| `prerrequisitos_externos` | Códigos exigidos que no pertenecen al plan | Se separan para que el grafo no tenga nodos huérfanos y nada se pierda en silencio |
| `requisito_avance` | p. ej. `disciplinar:0.70;fundamentacion:1.00` | **Resuelve la decisión D10.** Hay prerrequisitos por porcentaje de avance (Proyectos en Ingeniería y Trabajo de Grado); el planificador necesitará una restricción adicional a R6 |
| `equivalentes` | Modalidades que satisfacen la asignatura | Trabajo de Grado se cumple también con Práctica de Extensión (3010684) o Cursos de Posgrado (3007869) |
| `semestre_sugerido` | Semestre de la malla de la página 1 | Contraste y referencia para la interfaz |

Otras decisiones:

- `facultad_dicta` queda vacía porque el PDF no la trae.
- Los códigos se conservan como los imprime el PDF, con el sufijo `-M` en las asignaturas de ciencias básicas. La página 1 los imprime sin sufijo; el extractor los empareja por el código base.
- Trabajo de Grado se tipifica como `disciplinar_obligatoria` dentro de la agrupación `trabajo_de_grado`.

---

## 2. Oferta del periodo (SIA)

- **Fuente:** Buscador de cursos público del Sistema de Información Académica (SIA) de la UNAL, https://sia.unal.edu.co/Catalogo/facespublico/public/servicioPublico.jsf?taskflowId=task-flow-AC_CatalogoAsignaturas. Es público: no requiere usuario ni contraseña (RNF-06).
- **Consulta:** Pregrado · 1102 Sede Medellín · 3068 Facultad de Minas · plan **3534 Ingeniería de Sistemas e Informática** · "Todas menos libre elección". El plan 3520, con el mismo nombre, es el anterior: tiene 66 asignaturas con códigos viejos.
- **Captura:** 6 de noviembre de 2026 (UTC 7 de noviembre), periodo 2026-2. Se hizo desde el navegador integrado de la app de Claude en el equipo del autor, porque el sitio no responde desde el entorno de desarrollo en la nube. Se ejecutó el mismo JavaScript que `src/scrapers/sia.py` repite con Playwright (`--capturar`).
- **Qué trae:**
  - La lista de 102 asignaturas, con código, nombre, créditos, tipología, descripción y marca de "sin programar".
  - El detalle de las 79 programadas: 406 grupos con profesor, franjas y cupos, y los prerrequisitos que aplica la matrícula.
  - De los 406 grupos, 377 quedan habilitados para un estudiante regular. Se excluyen los reservados a otras sedes o a PAET y los de repitentes.
- **Crudos:** `data/raw/sia/2026-2/catalogo_plan_3534.json` y `detalle_asignaturas_3534.json`.
- **Procesado:** `data/oferta/{contenidos,grupos,prerrequisitos_sia}_2026-2.csv` y `reporte_oferta_2026-2.md`.
- **Limitación:** la captura es de mitad del periodo, así que los cupos disponibles no anticipan los de la próxima inscripción (D15).

Referencia (IEEE): Universidad Nacional de Colombia, Dirección Nacional de Información Académica, "Buscador de cursos — Portal de Servicios Académicos (SIA)," 2026. [En línea]. Disponible: https://sia.unal.edu.co/Catalogo/facespublico/public/servicioPublico.jsf?taskflowId=task-flow-AC_CatalogoAsignaturas. [Accedido: 6-nov-2026].

## 3. Contenidos programáticos

Salen de la misma consulta del SIA: la columna DESCRIPCIÓN de la lista de resultados. Cubren las 102 asignaturas del plan en el SIA. Once descripciones tienen menos de 200 caracteres o están vacías (idiomas, trabajo de grado, Servicios en la nube, Creación multimedia). Para esas, el vínculo agrega el nombre de la agrupación (§9.5). Las 10 optativas de la malla que el SIA ya no asocia al plan no tienen descripción.

## 4. Vacantes

- **Fuente principal:** Buscador de Empleo del Servicio Público de Empleo (<https://www.buscadordeempleo.gov.co/>), por su exportación oficial a CSV.
- **Fuente complementaria:** API pública de Get on Board (<https://www.getonbrd.com/api-doc.html>).
- **Descartadas por sus términos de uso:** elempleo, Computrabajo y Magneto.

La comparación con las mediciones, la base legal y las limitaciones está en [`seleccion_fuente_vacantes.md`](seleccion_fuente_vacantes.md), que corresponde al Anexo E.
