# Manual de usuario

Guía para estudiantes de Ingeniería de Sistemas e Informática (UNAL Medellín).

## Qué hace y qué no hace

El copiloto te propone un plan de asignaturas, semestre a semestre, hasta graduarte. Elige las optativas que más enseñan de lo que piden las empresas para el **rol** que te interesa, sin saltarse ninguna regla del plan de estudios:
- los prerrequisitos;
- los créditos exigidos por tipología;
- la carga por semestre;
- en el primer semestre, los grupos sin cruces de horario.

Lo que pide el mercado sale de miles de ofertas de empleo de Colombia y Latinoamérica, leídas por un modelo entrenado para eso.

**No reemplaza la asesoría académica.** Es un apoyo para decidir. Antes de inscribir, revisa el plan con tu tutor y verifica la oferta en el SIA.

## Cómo abrirlo

En Windows, abre `abrir_copiloto.bat` en la carpeta del proyecto. Se abre una pestaña del navegador con el copiloto; para cerrarlo, cierra la ventana negra.

## Paso a paso

1. **Elige tu rol objetivo** en el panel de la izquierda: analista de datos, desarrollador backend, frontend o full stack, ingeniero de datos o ingeniero de machine learning.
2. **Marca lo que ya aprobaste.**
   - Usa el control "Marcar las obligatorias … hasta el semestre" como atajo: marca todas las obligatorias de la malla sugerida hasta ese semestre.
   - Después ajusta la lista: quita las que no hayas aprobado y agrega las optativas que sí, buscándolas por nombre o código.
3. **Créditos de libre elección aprobados:** suma los créditos de cursos que viste fuera del plan (de otras carreras o facultades).
   - **Mejor aún, usa tu resumen del SIA:** en "Resumen de créditos del SIA" activa el interruptor y copia la columna APROBADOS de fundamentación optativa, disciplinar optativa y libre elección. Ese resumen manda sobre lo que el copiloto deduce de las materias marcadas.
4. **Preferencias.**
   - Créditos máximos por semestre: 18 por defecto. El mínimo reglamentario es 10, salvo en el último semestre.
   - Semestres de holgura: deja que el plan use uno más que el mínimo si eso mejora la cobertura.
   - Exigir cupos: los cupos que se ven son los del momento en que se tomaron los datos, a mitad de semestre. Actívalo solo si los datos son de la época de inscripción.

Cada cambio recalcula el plan en pocos segundos. Si pierdes o cancelas una materia, quítala de la lista y el plan se rehace.

![El copiloto con el rol Ingeniero de datos y las obligatorias hasta el semestre 5](informe/figuras/fig6_1_interfaz_plan.png)

## Cómo leer el resultado

- **Semestres mínimos (H_min):** lo más rápido que podrías terminar con la carga elegida.
- **Semestres del plan:** los que usa la recomendación. Solo pasa de H_min si gana cobertura con la holgura.
- **Cobertura del rol:** qué parte de la demanda del rol (ponderada por qué tan seguido la piden las empresas) tocan tus asignaturas, aprobadas y planeadas, al menos una vez. Solo cuenta lo que se enseña en el plan. Casi siempre sale 100 %: las obligatorias ya tocan casi todo lo que piden los seis roles. Lo que cambia de un rol a otro son las optativas, y eso lo mide la afinidad.

### Plan por semestre

- **Primer semestre: firme.** Usa la oferta real del SIA: asignaturas abiertas, grupo, horario y docente, sin cruces.
- **Semestres siguientes: tentativos.** Suponen que la oferta se mantiene igual y no revisan horarios. Tómalos como una guía del orden, no como una promesa.
- **Afinidad con el rol:** para todas las asignaturas, de 0 a 100, seguida de los conceptos del rol que enseña. 100 es la asignatura del plan que más enseña de lo que piden las vacantes de tu rol; 0, una en la que ningún concepto del rol supera el umbral del vínculo. Una optativa de afinidad baja suele estar para completar los créditos optativos exigidos, que hay que sumar con asignaturas de 3 y 4 créditos.
- **"Por qué":** cada asignatura trae su razón:
  - si es obligatoria, lo dice, y nombra los conceptos del rol que aporta por primera vez;
  - si es optativa, nombra en "Especializa en" los conceptos del rol que enseña, con su peso, o dice que completa créditos exigidos;
  - si no se ofreció en el periodo capturado, pide confirmar que se abra.
- **Libre elección (a tu escogencia):** créditos que el plan exige y que puedes tomar en lo que quieras. El copiloto solo te propone usarlos en una optativa del plan cuando es muy afín a tu rol; si no, te los deja libres.

![Pestaña de cobertura y optativas más afines al rol](informe/figuras/fig6_4_interfaz_afines.png)

### Otras pestañas

- **Horario del primer semestre:** la grilla semanal con los grupos propuestos.
- **Cobertura:**
  - qué conceptos del rol cubre tu ruta y cuáles no, y por qué no. Hay dos razones posibles: ninguna asignatura lo enseña, o no cupo en los créditos optativos frente a otros de más peso;
  - **optativas más afines al rol**: las doce de más afinidad, y si están en tu ruta, ya las aprobaste o no entraron. Es la lista para mirar si tienes créditos de libre elección y quieres especializarte más;
  - lo que el mercado pide y no está en el plan, como inglés u ofimática.
- **Qué pide el mercado:**
  - los conceptos más pedidos para tu rol y las herramientas más mencionadas;
  - las **asignaturas compuerta**: si las atrasas, se atrasa mucho más.
- **Supuestos y fuentes:** de dónde salen los datos y cuándo se tomaron.

## Preguntas frecuentes

**¿Por qué me recomienda una optativa que no se ofreció este semestre?**
Porque cubre algo valioso para tu rol y el plan supone que vuelve a ofrecerse. El aviso "confirmar que se abra" lo indica. Si no se abre, quítala del plan aprobado o espera la nueva oferta.

**¿Por qué no aparece una optativa que me interesa?**
Puede que el SIA ya no la asocie al plan 3534, que no aporte conceptos del rol elegido o que otra aporte más con los mismos créditos. Puedes cursarla igual: la cobertura de tu rol solo se mueve si enseña algo de lo que piden.

**¿Los semestres tentativos son exactos?**
No. Dependen de qué se abra cada semestre. El primero es el más confiable.

**¿Puedo usarlo para otro rol?**
Sí: cambia el rol y compara las optativas y su afinidad. Las obligatorias son las mismas; cambian las optativas. Roles cercanos, como ingeniero de datos e ingeniero de machine learning, comparten varias.

**¿Por qué la cobertura sale 100 % con cualquier rol?**
Porque las obligatorias del plan ya enseñan, al menos un poco, casi todo lo que piden las vacantes de estos seis roles. La cobertura dice si tu ruta toca cada tema; la afinidad dice cuánto lo profundizan las optativas. Para decidir entre optativas, mira la afinidad.

**¿Por qué una optativa muy afín no está en mi ruta?**
Hay tres razones posibles: sus prerrequisitos no se alcanzan a cumplir a tiempo; los créditos optativos ya se llenan con otras más afines; o el SIA ya no la asocia al plan, y entonces no aparece en la lista. Puedes tomarla con tus créditos de libre elección.

**Sale un aviso de que el rol tiene pocas vacantes. ¿Qué significa?**
Que el rol tiene menos vacantes en los datos que el mínimo fijado (150; desarrollador frontend tiene 110). Los pesos de sus conceptos son menos estables que los de los demás roles: tómalos como orientación general.

**¿De dónde salen los pesos de cada concepto?**
De qué fracción de las vacantes del rol lo pide, en la captura más reciente. Esas fracciones están en la pestaña "Qué pide el mercado". Los pesos de la pestaña "Cobertura" son las mismas fracciones, normalizadas para que sumen 100 % entre los conceptos que el plan puede enseñar.
