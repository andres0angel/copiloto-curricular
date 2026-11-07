"""Captura y consolidación de vacantes.

Uso (desde la raíz del repositorio):
    python -m src.scrapers.vacantes --prueba          # un término y una categoría, para verificar
    python -m src.scrapers.vacantes                   # captura completa de ambas fuentes
    python -m src.scrapers.vacantes --fuente spe      # solo Servicio Público de Empleo
    python -m src.scrapers.vacantes --solo-consolidar # reprocesa los crudos guardados, sin red

Cada corrida guarda los crudos en data/raw/vacantes/<lote>/<fecha>/<fuente>/.
Correrlo varios días dentro del mismo lote acumula vacantes nuevas: la
consolidación lee todas las fechas del lote y deduplica.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from src.scrapers.base import usar_certificados_del_sistema
from src.scrapers.vacantes_getonbrd import VacantesGetOnBoardScraper, leer_crudos_getonbrd
from src.scrapers.vacantes_spe import VacantesSPEScraper, leer_crudos_spe
from src.vacantes.consolidar import consolidar, exportar

POR_DEFECTO = {
    "lote": "2026-2",
    "dir_crudos": "data/raw/vacantes",
    "dir_salida": "data/vacantes",
    "terminos_spe": ["desarrollador"],
    "categorias_getonbrd": ["programming"],
    "meta_por_rol": 300, "minimo_por_rol": 150, "meta_total": 1500,
}


def cargar_config(ruta: Path) -> tuple[dict, dict]:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    cfg = {**POR_DEFECTO, **(datos.get("vacantes") or {})}
    cfg["lote"] = datos.get("lote") or cfg["lote"]  # el lote es global (ESPEC. §6.1)
    scraping = datos.get("scraping") or {}
    cfg["user_agent"] = scraping.get("user_agent", "PAE-UNAL-investigacion-academica")
    cfg["pausa_segundos"] = max(2.0, float(scraping.get("pausa_segundos", 2.0)))
    cfg["roles"] = datos.get("roles_objetivo") or []
    return cfg, datos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Captura y consolida vacantes.")
    ap.add_argument("--fuente", choices=["spe", "getonbrd", "todas"], default="todas")
    ap.add_argument("--prueba", action="store_true", help="Un término y una categoría, para verificar.")
    ap.add_argument("--solo-consolidar", action="store_true", help="No usa la red: reprocesa los crudos.")
    ap.add_argument("--lote")
    ap.add_argument("--config", type=Path, default=Path("config.yaml"))
    args = ap.parse_args(argv)

    cfg, _ = cargar_config(args.config)
    lote = args.lote or cfg["lote"]
    dir_crudos = Path(cfg["dir_crudos"]) / lote

    fallas: list[str] = []
    if not args.solo_consolidar:
        usar_certificados_del_sistema()
        fuentes = []
        if args.fuente in ("spe", "todas"):
            fuentes.append(("Servicio Público de Empleo", VacantesSPEScraper(
                cfg["terminos_spe"], dir_crudos, cfg["user_agent"], cfg["pausa_segundos"])))
        if args.fuente in ("getonbrd", "todas"):
            fuentes.append(("Get on Board", VacantesGetOnBoardScraper(
                cfg["categorias_getonbrd"], dir_crudos, cfg["user_agent"], cfg["pausa_segundos"])))
        # Una fuente caída no detiene a la otra; lo ya guardado se conserva y se
        # reutiliza en la siguiente corrida.
        for nombre, scraper in fuentes:
            try:
                n = len(scraper.raspar(solo_primero=args.prueba))
                print(f"{nombre}: {n} registros capturados")
            except Exception as exc:  # noqa: BLE001 — se reporta y se sigue con la otra fuente
                fallas.append(f"{nombre}: {type(exc).__name__}: {exc}")
                print(f"\nERROR en {nombre}: {type(exc).__name__}: {exc}\n")

    registros = leer_crudos_spe(dir_crudos) + leer_crudos_getonbrd(dir_crudos)
    if not registros:
        print("No hay crudos para consolidar.")
        return 1
    vacantes, stats = consolidar(registros, lote)
    rutas = exportar(vacantes, stats, lote, Path(cfg["dir_salida"]),
                     {"roles": cfg["roles"], "meta_por_rol": cfg["meta_por_rol"],
                      "minimo_por_rol": cfg["minimo_por_rol"], "meta_total": cfg["meta_total"]})
    print(f"Conjunto: {len(vacantes)} vacantes · roles: {dict(stats['roles'])}")
    print(f"csv: {rutas['csv']}\nreporte: {rutas['reporte']}")
    if fallas:
        print("\nFuentes con error (el conjunto se generó solo con lo capturado):")
        for f in fallas:
            print(f"  - {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
