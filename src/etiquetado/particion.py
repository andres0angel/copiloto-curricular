"""Partición fija entrenamiento / prueba (ESPECIFICACION §6.1, D6).

La muestra de prueba son 200 vacantes que Andrés etiqueta a mano: es la verdad
de referencia contra la que se mide el modelo. Por eso:

  - Se elige UNA vez y se congela en data/etiquetado/particion_<lote>.csv,
    identificada por `vid` (estable entre reprocesos).
  - Se elige ANTES de etiquetar con Gemini, y Gemini nunca ve esas vacantes.
  - Vacantes capturadas después (capturas semanales) van siempre a `train`.

Diseño de la muestra: estratificada por rol (25 por cada uno de los 6 roles y
50 sin rol), y dentro de cada rol proporcional a la fuente. Sobrerrepresenta
los roles pequeños frente a su peso real, para que todas las familias de
competencias tengan ejemplos en la prueba; el informe debe declararlo.

Uso:
    python -m src.etiquetado.particion            # crea la partición si no existe
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

SEMILLA = 42
N_POR_ROL = 25
N_SIN_ROL = 50


def _repartir(total: int, tamanos: dict[str, int]) -> dict[str, int]:
    """Reparto proporcional con el método del mayor residuo."""
    suma = sum(tamanos.values())
    cuotas = {k: total * n / suma for k, n in tamanos.items()}
    base = {k: min(int(c), tamanos[k]) for k, c in cuotas.items()}
    faltan = total - sum(base.values())
    for k in sorted(cuotas, key=lambda k: -(cuotas[k] - int(cuotas[k]))):
        if faltan <= 0:
            break
        if base[k] < tamanos[k]:
            base[k] += 1
            faltan -= 1
    return base


def crear_particion(vacantes: list[dict], n_por_rol: int = N_POR_ROL, n_sin_rol: int = N_SIN_ROL,
                    semilla: int = SEMILLA) -> dict[str, str]:
    rng = random.Random(semilla)
    estratos: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for v in sorted(vacantes, key=lambda v: v["vid"]):
        estratos[v["rol"] or "(sin rol)"][v["fuente"]].append(v["vid"])
    prueba: set[str] = set()
    for rol in sorted(estratos):
        por_fuente = estratos[rol]
        n = n_sin_rol if rol == "(sin rol)" else n_por_rol
        n = min(n, sum(len(x) for x in por_fuente.values()))
        cupo = _repartir(n, {f: len(x) for f, x in por_fuente.items()})
        for fuente in sorted(por_fuente):
            prueba |= set(rng.sample(por_fuente[fuente], cupo[fuente]))
    return {v["vid"]: ("test" if v["vid"] in prueba else "train") for v in vacantes}


def _intercalar(grupos: dict[str, list]) -> list:
    """Intercala listas de modo que cualquier prefijo respete las proporciones de los grupos.

    En cada paso toma el grupo más atrasado respecto a su cuota (tamaño_g · paso / N):
    un prefijo de k elementos tiene de cada grupo su parte proporcional ±1.
    """
    total = sum(len(x) for x in grupos.values())
    tomados = dict.fromkeys(grupos, 0)
    salida = []
    for paso in range(1, total + 1):
        g = max((g for g in sorted(grupos) if tomados[g] < len(grupos[g])),
                key=lambda g: len(grupos[g]) * paso / total - tomados[g])
        salida.append(grupos[g][tomados[g]])
        tomados[g] += 1
    return salida


def orden_balanceado(vacantes: list[dict], semilla: int = SEMILLA) -> list[dict]:
    """Orden de presentación de la muestra de prueba.

    Cualquier prefijo queda balanceado por rol y, dentro de cada rol, por fuente:
    si el etiquetado se detiene en 50 o en 100, lo hecho sigue siendo una
    muestra estratificada de las 200.
    """
    rng = random.Random(semilla)
    estratos: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for v in sorted(vacantes, key=lambda v: v["vid"]):
        estratos[v["rol"] or "(sin rol)"][v["fuente"]].append(v)
    por_rol = {rol: _intercalar({f: rng.sample(x, len(x)) for f, x in sorted(fuentes.items())})
               for rol, fuentes in sorted(estratos.items())}
    return _intercalar(por_rol)


def leer_particion(ruta: Path) -> dict[str, str]:
    with open(ruta, encoding="utf-8") as f:
        return {r["vid"]: r["split"] for r in csv.DictReader(f)}


def split_de(vid: str, particion: dict[str, str]) -> str:
    """Las vacantes que no estaban al congelar la partición son siempre de entrenamiento."""
    return particion.get(vid, "train")


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    lote = next((a for a in args if not a.startswith("--")), "2026-2")
    raiz = Path(".")
    ruta = raiz / f"data/etiquetado/particion_{lote}.csv"
    with open(raiz / f"data/vacantes/vacantes_{lote}.csv", encoding="utf-8") as f:
        vacantes = list(csv.DictReader(f))
    if ruta.exists() and "--forzar" not in args:
        print(f"La partición ya existe y está congelada: {ruta}")
        return 0
    particion = crear_particion(vacantes)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["vid", "split", "rol", "fuente"])
        for v in sorted(vacantes, key=lambda v: v["vid"]):
            w.writerow([v["vid"], particion[v["vid"]], v["rol"], v["fuente"]])
    prueba = [v for v in vacantes if particion[v["vid"]] == "test"]
    salida = [{"vid": v["vid"], "titulo": v["titulo_raw"], "texto": v["texto"], "fuente": v["fuente"],
               "rol": v["rol"], "url": v["url"], "texto_truncado": v["texto_truncado"] == "True"}
              for v in sorted(prueba, key=lambda v: v["vid"])]
    (raiz / f"data/etiquetado/prueba_{lote}.json").write_text(
        json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Partición creada: {len(prueba)} de prueba, {len(vacantes) - len(prueba)} de entrenamiento -> {ruta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
