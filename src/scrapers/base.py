"""Interfaz común de los raspadores (ESPECIFICACION_TECNICA_v2 §9.3).

Regla: todo raspador guarda el contenido crudo antes de parsear, para poder
reprocesar sin volver a consultar el sitio.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


def usar_certificados_del_sistema() -> bool:
    """Valida HTTPS con los certificados del sistema operativo, como el navegador.

    Por defecto, `requests` usa la lista de certificados de `certifi`, que no
    completa certificados intermedios faltantes. Algunos sitios del Estado
    (p. ej. buscadordeempleo.gov.co) no envían la cadena completa: el
    navegador la completa, `requests` falla con CERTIFICATE_VERIFY_FAILED.
    `truststore` delega la verificación en el sistema (CryptoAPI en Windows),
    que sí la completa. La verificación sigue activa; nunca se desactiva.

    Se llama una sola vez, al inicio de cada punto de entrada que use la red.
    """
    try:
        import truststore
    except ImportError:
        return False
    truststore.inject_into_ssl()
    return True


def crear_sesion(user_agent: str, encabezados: dict | None = None):
    """Sesión HTTP con reintentos y espera creciente ante fallas transitorias.

    Reintenta errores de conexión (incluida la resolución DNS: "getaddrinfo
    failed"), cortes de lectura y respuestas 429/5xx, esperando 2, 4, 8, 16 s
    entre intentos y respetando el encabezado Retry-After del servidor.
    """
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    reintentos = Retry(total=5, connect=5, read=3, status=3, backoff_factor=2,
                       status_forcelist=(429, 500, 502, 503, 504), allowed_methods=None,
                       respect_retry_after_header=True, raise_on_status=False)
    sesion = requests.Session()
    adaptador = HTTPAdapter(max_retries=reintentos)
    sesion.mount("https://", adaptador)
    sesion.mount("http://", adaptador)
    sesion.headers.update({"User-Agent": user_agent, **(encabezados or {})})
    return sesion


class ScraperBase(ABC):
    """Contrato mínimo que comparten los raspadores del proyecto."""

    def __init__(self, user_agent: str, pausa_segundos: float = 2.0) -> None:
        self.user_agent = user_agent
        self.pausa_segundos = pausa_segundos

    @abstractmethod
    def raspar(self) -> list[dict]:
        """Devuelve los registros extraídos, ya validados."""

    def guardar_crudo(self, contenido: bytes | str, ruta: str | Path) -> Path:
        """Persiste el original (HTML, PDF, JSON) para auditoría y reproceso."""
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(contenido, str):
            ruta.write_text(contenido, encoding="utf-8")
        else:
            ruta.write_bytes(contenido)
        return ruta
