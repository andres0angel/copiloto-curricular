# Selección de la fuente de vacantes (decisión D-4)

Documento de evidencia para el **Anexo E** y la sección **4.2** del informe.
Mediciones hechas el **16 de octubre de 2026**, desde un navegador, sobre los sitios en vivo.

## Criterios

Los criterios son los de D-4 de la especificación: volumen, accesibilidad, riqueza del texto, estabilidad y permisibilidad. Se aplica una regla previa a todos: **si el `robots.txt` o los términos de uso prohíben la extracción automatizada, la fuente se descarta**, sin importar su volumen. Cuando el `robots.txt` y los términos se contradicen, prevalecen los términos.

## Tabla comparativa

| Portal | Acceso | `robots.txt` | Términos de uso | Volumen TI medido | Texto | Decisión |
|---|---|---|---|---|---|---|
| **Servicio Público de Empleo** (buscadordeempleo.gov.co) | Exportación oficial a CSV del propio buscador; API JSON del sitio | No existe (404): sin restricciones | El enlace del portal a sus términos responde "página no encontrada". Es información pública de una entidad estatal | 284 291 ofertas en total; por término, ver abajo | Descripción recortada a ~1 000 caracteres | **Fuente principal** |
| **Get on Board** (getonbrd.com) | API pública oficial, sin autenticación, 120 resultados por página | Sin restricciones | La documentación de la API declara la API pública abierta a cualquiera | ~655 activas en 7 categorías de TI; ~110 en Colombia | Completo y estructurado (requisitos, funciones, deseables, etiquetas de tecnologías) | **Fuente complementaria** |
| elempleo.com | HTML | Prohíbe expresamente la extracción automatizada, la minería de texto y datos y el uso del contenido para aprendizaje automático o IA | Remite a los mismos términos | No se midió | — | **Descartado** |
| Computrabajo (co.computrabajo.com) | HTML | Permite las páginas de ofertas | El aviso legal prohíbe el acceso por robots o programas automáticos y la extracción de datos (*scraping*) | No se midió | — | **Descartado** |
| Magneto (magneto365.com) | HTML; publica mapas de sitio de vacantes | Permite casi todo el sitio | Los términos prohíben copiar o "scrappear" el contenido y usar *spiders* | No se midió | — | **Descartado** (prevalecen los términos) |

Los tres portales comerciales grandes de Colombia quedan fuera por sus términos de uso. Sus vacantes sí llegan al conjunto de datos, pero por otra vía: los empleadores y prestadores las reportan al Estado, y se toman solo del buscador del Servicio Público de Empleo. Nunca se accede a los sitios de esos portales.

## Por qué el Servicio Público de Empleo es la fuente principal

1. **Base legal.** El artículo 31 de la Ley 1636 de 2013 obliga a los empleadores a reportar sus vacantes al Servicio Público de Empleo. La Resolución 2605 de 2014 del Ministerio del Trabajo, modificada por la Resolución 2047 de 2021, lo reglamenta. El buscador es la consolidación oficial de la demanda laboral formal del país, no la muestra de un portal.
2. **Mercado colombiano.** Todas las vacantes son de Colombia, por departamento y municipio, que es el mercado del egresado.
3. **Acceso previsto por el propio sitio.** El buscador ofrece a cualquier usuario exportar los resultados a CSV y a Excel. El raspador usa esa misma exportación, con una pausa de al menos 2 s y un `User-Agent` que identifica el proyecto.
4. **Volumen suficiente.** Total de resultados por término el 16-10-2026 (cada término también trae vacantes ajenas a TI, que el filtro descarta):

| Término | Resultados | Término | Resultados |
|---|---|---|---|
| power bi | 1 572 | devops | 293 |
| desarrollador | 1 072 | ingeniero de sistemas | 284 |
| inteligencia artificial | 1 024 | .net | 258 |
| react | 687 | business intelligence | 213 |
| python | 624 | angular | 209 |
| analista de datos | 339 | frontend | 201 |
| backend | 315 | etl | 178 |
| machine learning | 121 | ingeniero de datos | 63 |
| científico de datos | 37 | data engineer | 34 |

### Limitaciones que se declaran

- **Descripción recortada.** El campo `DESCRIPCION_VACANTE` llega cortado en unos 1 000 caracteres. En una muestra de 23 vacantes ("desarrollador java"), 22 estaban recortadas. Se marca con `texto_truncado` y se cuantifica en el reporte de cada lote. Los requisitos técnicos suelen aparecer al inicio del aviso, pero los que quedan al final se pierden.
- **Filas repetidas.** La exportación repite una vacante por cada prestador que la publica. En la misma muestra hubo 68 filas para 23 vacantes. Se deduplica por `CODIGO_VACANTE`.
- **Codificación.** Parte de los textos llega con UTF-8 leído como Latin-1 ("tecnologÃ­a"). Se repara con `ftfy`.
- **Pocos roles de ML y de ingeniería de datos.** Hay pocas vacantes con título de científico de datos o de ingeniero de datos. Get on Board compensa ese hueco.

## Por qué Get on Board como complemento

- Es una **API pública documentada**, de modo que el acceso está previsto por el sitio y no depende del diseño HTML.
- Trae **texto completo** y bien estructurado, que sirve como contraste frente al texto recortado del Servicio Público.
- Aporta volumen en **datos y aprendizaje automático**: 115 vacantes en la categoría de ciencia de datos y 41 en ML e IA.
- Sus etiquetas de tecnologías, con sinónimos (por ejemplo Power BI con "PowerBI" y "Power Query"), **ayudan a construir el catálogo**. No se usan como etiquetas de entrenamiento ni de prueba.
- **Limitación:** el mercado es latinoamericano. La mayoría de las vacantes son de Chile o remotas, y solo unas 110 de Colombia. El país queda registrado en cada vacante, para poder analizar por separado.

## Volumen y acumulación

Ambas fuentes muestran solo las vacantes vigentes. Para llegar a la meta de ≥ 1 500 vacantes y ≥ 300 por rol, la captura se repite (por ejemplo, semanalmente) dentro del mismo lote. Cada corrida guarda sus crudos con fecha, y la consolidación los une y deduplica. Los roles que no lleguen a 150 vacantes se marcan como **muestra insuficiente** en el mapa de mercado (ESPEC. §9.6).

## Reproducibilidad

```bash
python -m src.scrapers.vacantes --prueba          # verificación rápida: un término y una categoría
python -m src.scrapers.vacantes                   # captura completa (≈ 10 minutos)
python -m src.scrapers.vacantes --solo-consolidar # reprocesa los crudos guardados, sin red
```

- **Crudos:** `data/raw/vacantes/<lote>/<fecha>/{spe,getonbrd}/`
- **Conjunto consolidado:** `data/vacantes/vacantes_<lote>.csv`
- **Reporte por lote:** `data/vacantes/reporte_<lote>.md`

Cada vacante tiene un identificador estable, `vid`. Las etiquetas manuales y la partición entre entrenamiento y prueba se guardan contra ese identificador.

## Referencias

- Ley 1636 de 2013, art. 31: obligación de reportar vacantes al Servicio Público de Empleo.
- Ministerio del Trabajo, Resolución 2605 de 2014 (modificada por la Resolución 2047 de 2021).
- Buscador de Empleo del Servicio Público de Empleo: https://www.buscadordeempleo.gov.co/
- Get on Board, *API Reference*: https://www.getonbrd.com/api-doc.html
- `robots.txt` y términos consultados el 16-10-2026: elempleo.com/robots.txt, co.computrabajo.com/avisolegal/, magneto365.com/co/politicas (términos de uso del sitio).
