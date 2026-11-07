# Guía de etiquetado por conceptos

Criterios para marcar qué **conceptos** del catálogo pide una vacante (decisión D14). Los usan:

- **Andrés,** al etiquetar a mano la muestra de prueba, que es la verdad de referencia. La meta mínima son las primeras 100 vacantes del orden de la página, y 200 si hay tiempo.
- **Gemini,** al etiquetar las vacantes de entrenamiento. El prompt reproduce estas mismas reglas y los criterios de cada concepto.

Si las dos etiquetas siguen reglas distintas, el F1 mide la diferencia entre las reglas y no la calidad del modelo. Por eso cualquier cambio a esta guía se aplica en los dos lados.

## Por qué se etiqueta por concepto

Los programas de las asignaturas describen contenidos ("bases de datos relacionales, SQL, normalización"), no herramientas ("PostgreSQL"). El vínculo asignatura–competencia y el recomendador necesitan unidades que aparezcan en los dos lados.

Por eso el catálogo tiene dos niveles:

- **Conceptos.** Son 23, están en `data/catalogo/conceptos.yaml` y son los que se etiquetan.
- **Herramientas.** Son 74, están en `data/catalogo/catalogo.yaml` y las detectan los patrones del catálogo. Cada una pertenece a un solo concepto.

Las herramientas no se etiquetan a mano porque una mención literal ("Power BI") no necesita un modelo para detectarse.

## Reglas

1. **Marca lo que la vacante pide.** Cuenta como pedido lo que aparece como requisito, como deseable o como función del cargo. El título también cuenta: "Analista de datos" marca *Análisis de datos y BI*, y "Desarrollador full stack" marca *Desarrollo web frontend* y *Desarrollo backend y APIs*.
2. **No marques lo que no es una exigencia del cargo:**
   - la descripción de la empresa o de sus productos ("somos líderes en inteligencia artificial");
   - los beneficios ("te pagamos el curso de inglés");
   - la formación académica ("profesional en ingeniería de sistemas").
3. **Por herramienta o por actividad.** Marca un concepto en cualquiera de estos casos:
   - la vacante nombra una de sus herramientas, que la página muestra bajo cada concepto;
   - nombra otra herramienta del mismo tipo que no esté en la lista: PHP → *Programación y algoritmos*, Django → *Desarrollo backend y APIs*, Tableau → *Análisis de datos y BI*;
   - describe la actividad del concepto aunque no nombre herramientas: "construir y mantener pipelines de datos" → *Ingeniería de datos*.
4. **No infieras.** Un framework no marca el lenguaje: "React" marca *Desarrollo web frontend*, pero no *Programación y algoritmos*, salvo que también nombre JavaScript o TypeScript. "Databricks" marca *Ingeniería de datos*, pero no *Computación en la nube*, salvo que la vacante nombre un proveedor o hable de la nube. Lo que el cargo probablemente usa pero el texto no dice no cuenta.
5. **Inglés y Ofimática** se marcan aunque no estén en el plan de estudios: *Inglés* si la vacante exige o valora un nivel; *Ofimática (Excel)* si pide Excel u ofimática.
6. **Texto recortado.** Varias descripciones del Servicio Público de Empleo llegan cortadas en unos 1 000 caracteres. Etiqueta solo lo que se ve; no completes lo que falta.
7. **Ninguno.** Si la vacante no pide ningún concepto del catálogo, márcala como "Ningún concepto del catálogo". Así queda distinguida de una vacante sin revisar.
8. **En caso de duda,** no marques y escribe la duda en la nota de la vacante. Las notas se revisan al final, para ajustar esta guía si hace falta.

## Criterios de cada concepto

El criterio de cada concepto está en el campo `se_marca` de `data/catalogo/conceptos.yaml`. La página los muestra en "Criterios de cada concepto" y al pasar el cursor sobre cada concepto.

El mismo texto va en el prompt de Gemini, así que se edita en un solo lugar.
