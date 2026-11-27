from pathlib import Path

from nicegui import app

from bootstrap import Servicios


def registrar_paginas(servicios: Servicios) -> None:
    from ui.layout import RUTA_ILUSTRACIONES
    from ui.paginas import acceso, administracion, clientes, inventario, ventas

    # Ilustraciones SVG por categoría (se usan cuando un producto no tiene foto propia).
    app.add_static_files(RUTA_ILUSTRACIONES, str(Path(__file__).parent / "static"))

    for modulo in (acceso, inventario, clientes, ventas, administracion):
        modulo.registrar(servicios)
