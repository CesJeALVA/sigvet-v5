"""Almacenamiento simple de imágenes de referencia de productos, como archivos en disco
(bajo data/images/, el mismo volumen que persiste la base SQLite)."""
import os
import uuid
from pathlib import Path
from typing import Optional

DIR_IMAGENES = Path(os.environ.get("SIGVET_IMAGENES", "data/images"))
DIR_IMAGENES.mkdir(parents=True, exist_ok=True)

RUTA_ESTATICA = "/imagenes"  # montada en main.py con app.add_static_files
EXTENSIONES_PERMITIDAS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}   # sin SVG: un SVG subido podría traer scripts


def guardar_imagen(nombre_original: str, contenido: bytes) -> str:
    """Guarda el archivo con un nombre único y devuelve el nombre (no la ruta completa)."""
    extension = Path(nombre_original).suffix.lower() or ".jpg"
    nombre = f"{uuid.uuid4().hex}{extension}"
    (DIR_IMAGENES / nombre).write_bytes(contenido)
    return nombre


def eliminar_imagen(nombre: str | None) -> None:
    """Borra del disco una foto que ya no usa ningún producto (p. ej. al reemplazarla desde la edición)."""
    if not nombre or Path(nombre).name != nombre:      # solo nombres simples: nunca rutas
        return
    try:
        (DIR_IMAGENES / nombre).unlink(missing_ok=True)
    except OSError:
        pass


def url_imagen(nombre: str | None) -> str | None:
    return f"{RUTA_ESTATICA}/{nombre}" if nombre else None


async def guardar_subida(evento) -> Optional[str]:
    """Guarda lo que llega de `ui.upload`. Devuelve el nombre del archivo, o None si no es una imagen válida.
    Compatible con NiceGUI 3.x (`evento.file`) y con 1.x/2.x (`evento.name` + `evento.content`)."""
    archivo = getattr(evento, "file", None)
    if archivo is not None:
        nombre, datos = archivo.name, await archivo.read()
    else:
        nombre, datos = evento.name, evento.content.read()
    if Path(nombre).suffix.lower() not in EXTENSIONES_PERMITIDAS:
        return None
    return guardar_imagen(nombre, datos)
