"""Publicación de las facturas en PDF: se guardan como archivos bajo data/facturas/ y se sirven en /facturas/...

El nombre incluye una firma (HMAC con SIGVET_SECRET) para que el enlace de una factura no se pueda adivinar
cambiando el número: la factura lleva datos personales del cliente y esa ruta no pasa por el login.
"""
import hashlib
import hmac
import os
from pathlib import Path

DIR_FACTURAS = Path(os.environ.get("SIGVET_FACTURAS", "data/facturas"))
DIR_FACTURAS.mkdir(parents=True, exist_ok=True)

RUTA_FACTURAS = "/facturas"   # montada en main.py con app.add_static_files


def _firma(venta_id: int) -> str:
    secreto = os.environ.get("SIGVET_SECRET", "cambia-este-secreto").encode()
    return hmac.new(secreto, f"factura-{venta_id}".encode(), hashlib.sha256).hexdigest()[:20]


def nombre_archivo(venta_id: int) -> str:
    return f"factura-{venta_id:06d}-{_firma(venta_id)}.pdf"


def publicar_pdf(venta_id: int, pdf: bytes) -> str:
    """Guarda el PDF y devuelve la URL para abrirlo o descargarlo."""
    nombre = nombre_archivo(venta_id)
    (DIR_FACTURAS / nombre).write_bytes(pdf)
    return f"{RUTA_FACTURAS}/{nombre}"
