"""Almacenamiento de imágenes de referencia de productos (ui/imagenes.py)."""
from pathlib import Path

from ui.imagenes import DIR_IMAGENES, guardar_imagen, url_imagen


def test_guardar_imagen_escribe_el_archivo_con_nombre_unico():
    contenido = b"contenido-de-prueba"
    nombre1 = guardar_imagen("foto.png", contenido)
    nombre2 = guardar_imagen("foto.png", contenido)  # mismo nombre original, archivos distintos

    assert nombre1 != nombre2
    assert nombre1.endswith(".png") and nombre2.endswith(".png")
    assert (DIR_IMAGENES / nombre1).read_bytes() == contenido
    (DIR_IMAGENES / nombre1).unlink()
    (DIR_IMAGENES / nombre2).unlink()


def test_guardar_imagen_sin_extension_usa_jpg_por_defecto():
    nombre = guardar_imagen("sin_extension", b"x")
    assert nombre.endswith(".jpg")
    (DIR_IMAGENES / nombre).unlink()


def test_url_imagen():
    assert url_imagen("abc123.png") == "/imagenes/abc123.png"
    assert url_imagen(None) is None
