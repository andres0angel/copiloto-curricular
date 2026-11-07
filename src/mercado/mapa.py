"""Mapa de mercado: qué conceptos pide cada rol y con qué peso (RF-10, §9.11).

1. Se clasifican todas las vacantes con rol (el clasificador entrenado; si aún no
   existe, los patrones del catálogo, y la salida lo declara).
2. Por rol y concepto: n_vacantes, frecuencia = n / total del rol y
   peso = frecuencia normalizada para que los pesos del rol sumen 1.
3. Detalle por herramienta con los patrones del catálogo (menciones literales).
4. Advertencia si un rol tiene menos vacantes que vacantes.minimo_por_rol.

Salidas (lote = captura de vacantes, D-5):
    data/mercado/rol_concepto_<lote>.csv
    data/mercado/rol_herramienta_<lote>.csv
    docs/mapa_mercado.md

Uso:
    python -m src.mercado.mapa
"""
from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.modelo.datos import DetectorPatrones, cargar_vacantes, texto_vacante

RAIZ = Path(__file__).resolve().parents[2]


def clasificar_vacantes(raiz: Path, cfg: dict, lote: str, vacantes: list[dict]) -> tuple[list[set[str]], str]:
    ruta = raiz / f"data/models/clasificador_{lote}.joblib"
    textos = [texto_vacante(v) for v in vacantes]
    if ruta.exists():
        from src.modelo.predecir import Clasificador
        clf = Clasificador(raiz, cfg, lote, corpus_respaldo=[texto_vacante(v) for v in cargar_vacantes(raiz, lote)])
        return clf.predecir(textos, f"mercado_{lote}"), f"clasificador ({clf.meta.get('fuente_etiquetas')})"
    det = DetectorPatrones(raiz)
    return [det(t) for t in textos], "patrones del catálogo"


def construir_mapa(raiz: Path, cfg: dict, lote: str) -> dict:
    conceptos = cargar_conceptos(raiz)
    roles = cfg["roles_objetivo"]
    vacantes = [v for v in cargar_vacantes(raiz, lote) if v["rol"] in roles]
    predichos, fuente = clasificar_vacantes(raiz, cfg, lote, vacantes)
    det = DetectorPatrones(raiz)
    total = Counter(v["rol"] for v in vacantes)
    n = defaultdict(Counter)
    herr = defaultdict(Counter)
    for v, cs in zip(vacantes, predichos):
        n[v["rol"]].update(cs)
        herr[v["rol"]].update(det.herramientas(texto_vacante(v)))
    filas, filas_h = [], []
    for rol in roles:
        frec = {c: n[rol][c] / total[rol] for c in conceptos["conceptos"]} if total[rol] else {}
        suma = sum(frec.values()) or 1.0
        for c, f in sorted(frec.items(), key=lambda x: -x[1]):
            filas.append({"rol": rol, "concepto": c, "n_vacantes": n[rol][c], "total_rol": total[rol],
                          "frecuencia": round(f, 4), "peso": round(f / suma, 5),
                          "curricular": "si" if conceptos["conceptos"][c]["curricular"] else "no", "lote": lote})
        for h, k in herr[rol].most_common():
            filas_h.append({"rol": rol, "herramienta": h, "n_vacantes": k, "total_rol": total[rol],
                            "frecuencia": round(k / total[rol], 4) if total[rol] else 0, "lote": lote})
    carpeta = raiz / "data/mercado"
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, datos in [(f"rol_concepto_{lote}.csv", filas), (f"rol_herramienta_{lote}.csv", filas_h)]:
        with open(carpeta / nombre, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(datos[0]))
            w.writeheader()
            w.writerows(datos)
    minimo = int(cfg["vacantes"]["minimo_por_rol"])
    resumen = {"fuente": fuente, "total": dict(total), "insuficientes": [r for r in roles if total[r] < minimo],
               "minimo": minimo, "fecha": datetime.now(timezone.utc).date().isoformat()}
    etiq_h = {k: v["etiqueta"] for k, v in det.catalogo.items()}
    (raiz / "docs/mapa_mercado.md").write_text(_informe(filas, filas_h, conceptos, resumen, lote, etiq_h), encoding="utf-8")
    return resumen


def _informe(filas: list[dict], filas_h: list[dict], conceptos: dict, r: dict, lote: str,
             etiq_h: dict[str, str] | None = None) -> str:
    etiq_h = etiq_h or {}
    etiq = {k: v["etiqueta"] for k, v in conceptos["conceptos"].items()}
    lin = [f"# Mapa de mercado — lote {lote}", "",
           f"Generado por `src/mercado/mapa.py` el {r['fecha']}. Conceptos detectados con: **{r['fuente']}**.", "",
           "Frecuencia = porcentaje de vacantes del rol que piden el concepto. Peso = frecuencia normalizada "
           "(suma 1 por rol); es lo que maximiza el recomendador.", ""]
    if r["insuficientes"]:
        lin += [f"**Advertencia:** estos roles tienen menos de {r['minimo']} vacantes y su perfil es menos "
                f"estable: {', '.join(f'{x} ({r['total'][x]})' for x in r['insuficientes'])}.", ""]
    for rol in r["total"]:
        lin += [f"## {rol.replace('_', ' ').capitalize()} ({r['total'][rol]} vacantes)", "",
                "| # | Concepto | Frecuencia | Peso |", "|---|---|---|---|"]
        top = [f for f in filas if f["rol"] == rol][:15]
        for i, f in enumerate(top, 1):
            nc = "" if f["curricular"] == "si" else " *(no curricular)*"
            lin.append(f"| {i} | {etiq[f['concepto']]}{nc} | {f['frecuencia']:.0%} | {f['peso']:.3f} |")
        hs = [f for f in filas_h if f["rol"] == rol][:10]
        lin += ["", "Herramientas más mencionadas: " + ", ".join(f"{etiq_h.get(h['herramienta'], h['herramienta'])} ({h['frecuencia']:.0%})" for h in hs), ""]
    return "\n".join(lin)


def main() -> int:
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    r = construir_mapa(RAIZ, cfg, cfg["lote"])
    print(f"Mapa de mercado con {r['fuente']}: {r['total']}")
    if r["insuficientes"]:
        print(f"Roles con muestra insuficiente (< {r['minimo']}): {r['insuficientes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
