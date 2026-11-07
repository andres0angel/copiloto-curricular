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
