"""Orquestador del pipeline de construcción (§10, RF-19, RF-20).

Cada etapa es idempotente y se puede correr suelta con --etapa; --todas corre las
que no necesitan red ni la clave de Gemini, en orden. Al final se registra la
corrida en la tabla `corrida` de la base local.

Etapas (en orden):
    malla          valida plan_sistemas.csv contra los topes (sin red: el PDF ya está en data/raw/malla)
    oferta         procesa la captura del SIA: contenidos, grupos y horarios  [--capturar: vuelve a capturar]
    plan_vigente   une la malla publicada con lo que aplica el SIA
    vacantes       consolida las vacantes capturadas (la captura corre en Windows: capturar_vacantes.bat)
    gemini         etiqueta el entrenamiento con Gemini (requiere GEMINI_API_KEY; etiquetar_con_gemini.bat)
    entrenar       clasificador sobre embeddings
    evaluar        contra la referencia humana (gate F1)
    mercado        mapa de mercado por rol
    vinculo        vínculo asignatura–concepto
    base           carga todo en data/copiloto.db

Uso:
    python scripts/run_pipeline.py --todas
    python scripts/run_pipeline.py --etapa entrenar --etapa evaluar
"""
from __future__ import annotations

import argparse
import sys
import json
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import yaml  # noqa: E402

ORDEN = ["malla", "oferta", "plan_vigente", "vacantes", "entrenar", "evaluar", "mercado", "vinculo", "base"]
TODAS = ["malla", "oferta", "plan_vigente", "entrenar", "evaluar", "mercado", "vinculo", "base"]


def correr(etapa: str, cfg: dict, capturar: bool = False) -> str:
    if etapa == "malla":
        from src.malla.validar import validar_csv
        hallazgos = validar_csv(RAIZ / "data/malla/plan_sistemas.csv", RAIZ / "data/malla/topes.yaml")
        errores = [h for h in hallazgos if getattr(h, "nivel", "") == "error"]
        if errores:
            raise RuntimeError("La malla tiene errores:\n" + "\n".join(map(str, errores)))
        return f"{len(hallazgos)} hallazgos, sin errores"
    if etapa == "oferta":
        from src.scrapers import sia
        if capturar:
            sia.capturar(RAIZ, cfg["periodo"], cfg["sia"]["consulta"], cfg["scraping"]["pausa_segundos"])
        s = sia.procesar(RAIZ, cfg["periodo"], str(cfg["plan_codigo"]))
        return f"{s['programadas']} asignaturas programadas, {s['grupos_habilitados']} grupos habilitados"
    if etapa == "plan_vigente":
        from src.malla import plan_vigente
        plan_vigente.main()
        return "plan vigente actualizado"
    if etapa == "vacantes":
        from src.scrapers.vacantes import main as vac
        return f"código de salida {vac(['--solo-consolidar'])}"
    if etapa == "gemini":
        from src.etiquetado.gemini import main as gem
        return f"código de salida {gem(['--conjunto', 'entrenamiento'])}"
    if etapa == "entrenar":
        from src.modelo.entrenar import entrenar
        r = entrenar(RAIZ, cfg, cfg["lote"])
        return f"etiquetas {r['fuente_etiquetas']}, umbral {r['umbral_decision']}, F1 validación {r['f1_micro_validacion']}"
    if etapa == "evaluar":
        from src.modelo.evaluar import evaluar
        s = evaluar(RAIZ, cfg, cfg["lote"])
        return ", ".join(f"{n} F1 {r['f1_micro']:.2f}" for n, r in s["resultados"].items())
    if etapa == "mercado":
        from src.mercado.mapa import construir_mapa
        r = construir_mapa(RAIZ, cfg, cfg["lote"])
        return f"{sum(r['total'].values())} vacantes con rol ({r['fuente']})"
    if etapa == "vinculo":
        from src.vinculo.vincular import vincular
        r = vincular(RAIZ, cfg, cfg["periodo"])
        return f"umbral {r['umbral']:.3f} ({r['origen_umbral']}), {r['vinculadas']}/{r['asignaturas']} asignaturas"
    if etapa == "base":
        from src.db.cargar import cargar_todo
        return str(cargar_todo(RAIZ, cfg))
    raise ValueError(etapa)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--etapa", action="append", choices=ORDEN + ["gemini"])
    ap.add_argument("--todas", action="store_true")
    ap.add_argument("--capturar", action="store_true", help="en la etapa oferta, captura de nuevo el SIA")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    etapas = TODAS if args.todas else (args.etapa or [])
    if not etapas:
        ap.print_help()
        return 2
    inicio = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ruta_t = RAIZ / f"data/validacion/tiempos_pipeline_{cfg['periodo']}.json"
    tiempos = json.loads(ruta_t.read_text(encoding="utf-8")) if ruta_t.exists() else {}
    for e in etapas:
        t = time.time()
        print(f"[{e}] ...", flush=True)
        resultado = correr(e, cfg, args.capturar)
        seg = time.time() - t
        print(f"[{e}] {resultado} ({seg:.1f} s)", flush=True)
        # última duración medida de cada etapa, para el informe (§7.7)
        tiempos[e] = {"segundos": round(seg, 1), "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      "capturar": bool(args.capturar) if e == "oferta" else None}
        ruta_t.parent.mkdir(parents=True, exist_ok=True)
        ruta_t.write_text(json.dumps(tiempos, indent=1, ensure_ascii=False), encoding="utf-8")
    from src.db.cargar import registrar_corrida
    cid = registrar_corrida(RAIZ, cfg, etapas, inicio, datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print(f"Corrida {cid} registrada en {cfg['db_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
