"""Etiquetado de vacantes con Gemini (solo en desarrollo, RF-07).

Dos conjuntos, en archivos separados para que nunca se mezclen:
  entrenamiento  vacantes con split=train de la partición congelada; sus etiquetas
                 entrenan el clasificador.
  prueba         las vacantes de prueba que Andrés ya etiquetó a mano; sus etiquetas
                 solo sirven para medir el acuerdo Gemini–humano (calidad del maestro).
                 Nunca se usan para entrenar: entrenar.py descarta cualquier vid de prueba.

Robustez (§9.9 de la especificación):
  - varios avisos por petición (`vacantes_por_peticion`) para respetar los límites diarios;
  - salida estructurada con esquema: los conceptos solo pueden ser slugs del catálogo;
  - reintentos con espera creciente ante 429 y errores 5xx; si se agota la cuota del
    día, guarda y termina: al volver a correrlo continúa donde quedó;
  - punto de control: un JSON por línea por vacante en data/etiquetado/gemini_<conjunto>_<lote>.jsonl.

La clave se lee de GEMINI_API_KEY en el archivo .env del proyecto. Nunca se imprime.

Uso:
    python -m src.etiquetado.gemini --conjunto prueba
    python -m src.etiquetado.gemini --conjunto entrenamiento [--limite N]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.catalogo.conceptos import cargar_conceptos
from src.etiquetado.particion import leer_particion
from src.etiquetado.prompt import esquema_respuesta, instruccion_sistema, mensaje_lote, validar_respuesta

RAIZ = Path(__file__).resolve().parents[2]


class CuotaAgotada(RuntimeError):
    """La cuota diaria del modelo se agotó: lo hecho queda guardado y se retoma otro día."""


class ClaveRechazada(RuntimeError):
    """Google rechazó la clave (por el SDK y por la API REST directa)."""


class _ErrorAPI(Exception):
    def __init__(self, code: int, texto: str):
        super().__init__(f"{code}: {texto}")
        self.code, self.texto = int(code or 0), texto


_PISTAS_CLAVE = ("api key", "api_key", "access_token_type_unsupported", "unauthenticated", "permission_denied",
                 "credential", "invalid authentication")
URL_API = "https://generativelanguage.googleapis.com/v1beta"


def _es_corte_de_red(e: Exception) -> bool:
    nombres = {type(x).__name__ for x in (e, e.__cause__, e.__context__) if x is not None}
    return any(n.endswith(("Timeout", "TimeoutError", "TimeoutException")) or n in
               ("ConnectError", "ConnectionError", "RemoteProtocolError", "ReadError", "WriteError") for n in nombres)


def _usar_certificados_del_sistema() -> None:
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:  # noqa: BLE001 — sin truststore se usan los certificados de requests
        pass



def leer_env(raiz: Path) -> None:
    """Carga variables de .env sin sobrescribir las que ya existan en el entorno."""
    ruta = raiz / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def ruta_checkpoint(raiz: Path, conjunto: str, lote: str) -> Path:
    return raiz / f"data/etiquetado/gemini_{conjunto}_{lote}.jsonl"


def leer_checkpoint(ruta: Path) -> dict[str, dict]:
    hechos: dict[str, dict] = {}
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                r = json.loads(linea)
                hechos[r["vid"]] = r
    return hechos


def seleccionar(raiz: Path, conjunto: str, lote: str) -> list[dict]:
    """Vacantes del conjunto pedido, en orden estable por vid."""
    particion = leer_particion(raiz / f"data/etiquetado/particion_{lote}.csv")
    with open(raiz / f"data/vacantes/vacantes_{lote}.csv", encoding="utf-8") as f:
        vacantes = {v["vid"]: v for v in csv.DictReader(f)}
    if conjunto == "entrenamiento":
        vids = [v for v in vacantes if particion.get(v, "train") == "train"]
    elif conjunto == "prueba":
        with open(raiz / f"data/etiquetado/etiquetas_manuales_{lote}.csv", encoding="utf-8") as f:
            vids = [r["vid"] for r in csv.DictReader(f)]
        assert all(particion.get(v) == "test" for v in vids), "una vacante etiquetada a mano no es de prueba"
    else:
        raise ValueError(conjunto)
    return [{"vid": v, "titulo": vacantes[v]["titulo_raw"], "texto": vacantes[v]["texto"],
             "texto_truncado": vacantes[v].get("texto_truncado", "").lower() in ("1", "true", "si", "sí")}
            for v in sorted(vids)]


class EtiquetadorGemini:
    """Llama a Gemini con el SDK oficial y, si Google rechaza la clave por esa vía, con la API REST directa.

    Desde mayo de 2026 AI Studio crea claves de autenticación con prefijo "AQ." en lugar de las "AIza…".
    Hay reportes de esas claves rechazadas por algunas versiones del SDK (401 ACCESS_TOKEN_TYPE_UNSUPPORTED o
    "API key not valid") que sí funcionan en el endpoint nativo con la cabecera x-goog-api-key. Por eso, ante
    un error de autenticación, se reintenta por REST con esa cabecera antes de rendirse.
    """

    def __init__(self, cfg: dict, sistema: str, esquema: dict):
        self.cfg = cfg
        self.sistema = sistema
        self.esquema = esquema
        self.clave = os.environ["GEMINI_API_KEY"].strip().strip('"').strip("'")
        self.rest = False
        self.cliente = None
        try:
            from google import genai  # importación diferida: solo se necesita al etiquetar
            from google.genai import types
            self.types = types
            # Sin límite de tiempo, una respuesta que nunca llega deja la corrida colgada (pasó el 07-11-2026).
            self.cliente = genai.Client(api_key=self.clave,
                                        http_options=types.HttpOptions(timeout=int(cfg.get("timeout_s", 240)) * 1000))
        except Exception as e:  # noqa: BLE001 — sin SDK utilizable, se usa REST
            print(f"  (SDK de Gemini no disponible: {type(e).__name__}; se usa la API REST)")
            self.rest = True
        self.candidatos = [cfg["modelo"], *cfg.get("modelos_alternativos", [])]
        self.modelo = self._elegir_modelo()

    # --- modelos -------------------------------------------------------------------------------
    def _listar_modelos(self) -> set[str]:
        if not self.rest:
            try:
                return {m.name.split("/")[-1] for m in self.cliente.models.list()}
            except Exception as e:  # noqa: BLE001
                print(f"  (el SDK no pudo listar modelos: {type(e).__name__}; se intenta por REST)")
        import requests
        _usar_certificados_del_sistema()
        r = requests.get(f"{URL_API}/models", headers={"x-goog-api-key": self.clave}, params={"pageSize": 1000}, timeout=60)
        if r.status_code != 200:
            raise _ErrorAPI(r.status_code, r.text[:500])
        return {m["name"].split("/")[-1] for m in r.json().get("models", [])}

    def _elegir_modelo(self) -> str:
        try:
            self.disponibles = self._listar_modelos()
        except Exception as e:  # noqa: BLE001 — sin listado, se intenta el configurado
            print(f"  (no se pudo listar modelos: {str(e)[:160]}; se usa {self.candidatos[0]})")
            self.disponibles = set()
            return self.candidatos[0]
        # Los listados pueden incluir modelos cerrados a cuentas nuevas: el 404 al llamar se maneja en etiquetar().
        self.candidatos = [m for m in self.candidatos if m in self.disponibles] + self._descubrir()
        if not self.candidatos:
            raise RuntimeError("La cuenta no tiene ningún modelo Flash disponible para generateContent")
        return self.candidatos[0]

    def _descubrir(self) -> list[str]:
        """Modelos Flash listados que no están en la configuración, del más nuevo al más viejo (respaldo)."""
        excluir = ("image", "tts", "live", "audio", "embed", "exp", "8b", "native", "computer", "robotics")
        def version(m: str) -> tuple:
            n = re.search(r"gemini-(\d+)(?:\.(\d+))?", m)
            return (int(n.group(1)), int(n.group(2) or 0)) if n else (0, 0)
        extra = [m for m in getattr(self, "disponibles", set()) if "flash" in m and m not in self.candidatos
                 and not any(x in m for x in excluir) and version(m) >= (3, 0)]
        return sorted(extra, key=lambda m: (version(m), "lite" not in m, "preview" not in m), reverse=True)

    def _siguiente_modelo(self, motivo: str) -> bool:
        """Pasa al siguiente modelo candidato. False si no queda ninguno."""
        i = self.candidatos.index(self.modelo) if self.modelo in self.candidatos else -1
        if i + 1 >= len(self.candidatos):
            return False
        siguiente = self.candidatos[i + 1]
        print(f"  aviso: {motivo} en {self.modelo}; se usa {siguiente}")
        self.modelo = siguiente
        return True

    # --- una llamada -----------------------------------------------------------------------------
    def _razonamiento(self, con_thinking: bool) -> dict:
        """Parámetros de razonamiento según la generación del modelo (vacío si no aplica o si el modelo los rechazó)."""
        if not con_thinking:
            return {}
        if "2.5" in self.modelo and self.cfg.get("thinking_budget") is not None:
            return {"thinking_budget": int(self.cfg["thinking_budget"])}
        if re.search(r"gemini-3", self.modelo) and self.cfg.get("thinking_level"):
            return {"thinking_level": str(self.cfg["thinking_level"])}
        return {}

    def _temperatura(self) -> float:
        # Google recomienda dejar los modelos 3.x en su temperatura por defecto (1.0): por debajo pueden entrar en
        # bucles. La reproducibilidad no depende de esto: cada etiqueta queda guardada con su modelo y su fecha.
        if re.search(r"gemini-3", self.modelo) and self.cfg.get("temperature_gemini3") is not None:
            return float(self.cfg["temperature_gemini3"])
        return float(self.cfg.get("temperature", 0.0))

    def _config(self, con_thinking: bool):
        t = self.types
        extra = {}
        r = self._razonamiento(con_thinking)
        if r:
            try:
                extra["thinking_config"] = t.ThinkingConfig(**r)
            except Exception:  # noqa: BLE001 — SDK sin ese campo: sin configuración de razonamiento
                pass
        return t.GenerateContentConfig(
            system_instruction=self.sistema,
            temperature=self._temperatura(),
            response_mime_type="application/json",
            response_schema=self.esquema,
            **extra,
        )

    def _cuerpo_rest(self, mensaje: str, con_thinking: bool) -> dict:
        gen = {"temperature": self._temperatura(), "responseMimeType": "application/json",
               "responseSchema": self.esquema}
        r = self._razonamiento(con_thinking)
        if "thinking_budget" in r:
            gen["thinkingConfig"] = {"thinkingBudget": r["thinking_budget"]}
        elif "thinking_level" in r:
            gen["thinkingConfig"] = {"thinkingLevel": r["thinking_level"]}
        return {"systemInstruction": {"parts": [{"text": self.sistema}]},
                "contents": [{"role": "user", "parts": [{"text": mensaje}]}], "generationConfig": gen}

    def _llamar(self, mensaje: str, con_thinking: bool) -> str:
        if not self.rest:
            from google.genai import errors
            try:
                r = self.cliente.models.generate_content(model=self.modelo, contents=mensaje, config=self._config(con_thinking))
                return r.text
            except errors.APIError as e:
                raise _ErrorAPI(e.code, str(e)) from e
            except Exception as e:  # noqa: BLE001 — tiempo agotado o conexión caída: se reintenta como un 504
                if _es_corte_de_red(e):
                    raise _ErrorAPI(504, f"sin respuesta a tiempo ({type(e).__name__})") from e
                raise
        import requests
        _usar_certificados_del_sistema()
        try:
            r = requests.post(f"{URL_API}/models/{self.modelo}:generateContent",
                              headers={"x-goog-api-key": self.clave, "Content-Type": "application/json"},
                              json=self._cuerpo_rest(mensaje, con_thinking), timeout=int(self.cfg.get("timeout_s", 240)))
        except requests.RequestException as e:
            raise _ErrorAPI(504, f"sin respuesta a tiempo ({type(e).__name__})") from e
        if r.status_code != 200:
            raise _ErrorAPI(r.status_code, r.text[:800])
        d = r.json()
        partes = d["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in partes if not p.get("thought"))

    def etiquetar(self, mensaje: str) -> dict:
        espera, con_thinking, saturado = 20.0, True, 0
        for intento in range(1, int(self.cfg.get("reintentos", 6)) + 1):
            try:
                return json.loads(self._llamar(mensaje, con_thinking))
            except _ErrorAPI as e:
                texto = e.texto.lower()
                if e.code in (400, 401, 403) and any(p in texto for p in _PISTAS_CLAVE):
                    if not self.rest:
                        print(f"  aviso: el SDK no aceptó la clave ({e.code}); se intenta con la API REST directa")
                        self.rest = True
                        continue
                    raise ClaveRechazada(e.texto[:400]) from e
                if e.code == 400 and "thinking" in texto and con_thinking:
                    con_thinking = False
                    continue
                if e.code == 404:
                    if self._siguiente_modelo("modelo no disponible para esta cuenta"):
                        con_thinking = True
                        continue
                    raise
                if e.code == 429 and ("perday" in texto or "per day" in texto):
                    # la cuota diaria es por modelo: se sigue con el siguiente candidato si lo hay
                    if self._siguiente_modelo("cuota diaria agotada"):
                        con_thinking = True
                        continue
                    raise CuotaAgotada(e.texto[:300]) from e
                if e.code in (503, 504):
                    # 503 = el modelo está saturado del lado de Google. Tras varios seguidos se prueba el siguiente.
                    saturado += 1
                    if saturado >= int(self.cfg.get("saturacion_para_cambiar", 3)) and self._siguiente_modelo("Google saturado (503)"):
                        saturado, espera, con_thinking = 0, 20.0, True
                        continue
                if e.code in (429, 500, 502, 503, 504):
                    print(f"  aviso: {e.code} (Google ocupado); reintento {intento} en {espera:.0f} s")
                    time.sleep(espera + random.uniform(0, 3))
                    espera = min(espera * 2, 300)
                    continue
                raise
            except json.JSONDecodeError:
                print(f"  aviso: respuesta no es JSON; reintento {intento}")
                time.sleep(5)
        raise RuntimeError("Gemini no respondió tras varios reintentos")


def exportar_csv(raiz: Path, conjunto: str, lote: str) -> Path:
    hechos = leer_checkpoint(ruta_checkpoint(raiz, conjunto, lote))
    salida = raiz / f"data/etiquetado/etiquetas_gemini_{conjunto}_{lote}.csv"
    with open(salida, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["vid", "conceptos", "ninguno", "modelo", "version_conceptos"])
        w.writeheader()
        for vid in sorted(hechos):
            r = hechos[vid]
            w.writerow({"vid": vid, "conceptos": ";".join(r["conceptos"]), "ninguno": "si" if r["ninguno"] else "no",
                        "modelo": r["modelo"], "version_conceptos": r["version_conceptos"]})
    return salida


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--conjunto", choices=["entrenamiento", "prueba"], required=True)
    ap.add_argument("--limite", type=int, default=0, help="máximo de vacantes nuevas en esta corrida (0 = todas)")
    ap.add_argument("--lote", default=None)
    args = ap.parse_args(argv)

    cfg_total = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    cfg, lote = cfg_total["gemini"], args.lote or cfg_total["lote"]
    leer_env(RAIZ)
    if not os.environ.get("GEMINI_API_KEY"):
        print("Falta GEMINI_API_KEY. Crea un archivo llamado .env en la carpeta del proyecto con la línea:\n"
              "    GEMINI_API_KEY=tu_clave\n(La clave se obtiene en https://aistudio.google.com/apikey)")
        return 2

    conceptos = cargar_conceptos(RAIZ)
    slugs = list(conceptos["conceptos"])
    ruta = ruta_checkpoint(RAIZ, args.conjunto, lote)
    hechos = leer_checkpoint(ruta)
    pendientes = [v for v in seleccionar(RAIZ, args.conjunto, lote) if v["vid"] not in hechos]
    if args.limite:
        pendientes = pendientes[: args.limite]
    print(f"Conjunto {args.conjunto}: {len(hechos)} ya etiquetadas, {len(pendientes)} por etiquetar.")
    if not pendientes:
        print(f"Nada por hacer. CSV: {exportar_csv(RAIZ, args.conjunto, lote)}")
        return 0

    etq = EtiquetadorGemini(cfg, instruccion_sistema(RAIZ, conceptos), esquema_respuesta(slugs))
    print(f"Modelo: {etq.modelo}")
    n_lote = int(cfg.get("vacantes_por_peticion", 15))
    inicio, nuevas, codigo = time.time(), 0, 0
    with open(ruta, "a", encoding="utf-8") as out:
        for i in range(0, len(pendientes), n_lote):
            grupo = pendientes[i:i + n_lote]
            vids = [v["vid"] for v in grupo]
            try:
                datos = etq.etiquetar(mensaje_lote(grupo))
            except CuotaAgotada as e:
                print(f"\nSe agotó la cuota diaria del modelo ({e}).\nLo etiquetado quedó guardado; "
                      "vuelve a correr el mismo comando mañana y continúa donde quedó.")
                codigo = 3
                break
            por_vid, problemas = validar_respuesta(datos, vids, set(slugs))
            for p in problemas:
                print(f"  aviso: {p}")
            ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
            for vid in vids:
                if vid in por_vid:  # los que faltan se piden de nuevo en la próxima corrida
                    out.write(json.dumps({"vid": vid, **por_vid[vid], "modelo": etq.modelo,
                                          "version_conceptos": conceptos["version"], "fecha": ahora},
                                         ensure_ascii=False) + "\n")
                    nuevas += 1
            out.flush()
            hecho = min(i + n_lote, len(pendientes))
            ritmo = (time.time() - inicio) / hecho
            print(f"  {hecho}/{len(pendientes)}  (~{ritmo * (len(pendientes) - hecho) / 60:.0f} min restantes)")
            time.sleep(float(cfg.get("pausa_segundos", 4.0)))
    print(f"\n{nuevas} vacantes nuevas etiquetadas. CSV: {exportar_csv(RAIZ, args.conjunto, lote)}")
    return codigo


def ejecutar(argv: list[str] | None = None) -> int:
    """main() con registro de errores en data/etiquetado/gemini_error.log (sin la clave), para diagnosticar a distancia."""
    log = RAIZ / "data/etiquetado/gemini_error.log"
    try:
        return main(argv)
    except ClaveRechazada as e:
        texto = str(e)
        codigo, mensaje = 4, ("\nGoogle rechazó la clave de Gemini (también por la API directa).\n"
                              "Revisa en https://aistudio.google.com/apikey que la clave exista, que esté copiada completa en .env\n"
                              "y que el proyecto tenga habilitada la Gemini API. Luego vuelve a abrir el .bat.")
    except Exception:  # noqa: BLE001
        import traceback
        texto, codigo, mensaje = traceback.format_exc(), 1, "\nError inesperado; el detalle quedó en data/etiquetado/gemini_error.log"
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    if clave:
        texto = texto.replace(clave, "<CLAVE>")
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"--- {datetime.now(timezone.utc).isoformat(timespec='seconds')} argv={argv or sys.argv[1:]}\n{texto}\n")
    print(texto[-1500:])
    print(mensaje)
    return codigo


if __name__ == "__main__":
    sys.exit(ejecutar())
