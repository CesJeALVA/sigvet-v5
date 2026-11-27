"""Punto de entrada:  python main.py   →  http://localhost:8080"""
import os

from nicegui import app, ui

from bootstrap import crear_servicios
from demo_data import sembrar_catalogo_demo, sembrar_clientes_demo
from ui import registrar_paginas
from ui.facturas import DIR_FACTURAS, RUTA_FACTURAS
from ui.imagenes import DIR_IMAGENES, RUTA_ESTATICA

DB_URL = os.environ.get("SIGVET_DB_URL", "sqlite:///sigvet.db")

servicios = crear_servicios(DB_URL)
# Catálogo de demostración: solo con una base real y vacía (las pruebas usan SQLite en memoria).
if os.environ.get("SIGVET_DEMO", "1") == "1" and DB_URL not in ("sqlite://", "sqlite:///:memory:"):
    sembrar_catalogo_demo(servicios)
    sembrar_clientes_demo(servicios)
registrar_paginas(servicios)
app.add_static_files(RUTA_ESTATICA, DIR_IMAGENES)
app.add_static_files(RUTA_FACTURAS, DIR_FACTURAS)

if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="SIGVET",
        favicon="💻",
        storage_secret=os.environ.get("SIGVET_SECRET", "cambia-este-secreto"),
        host="0.0.0.0",
        port=int(os.environ.get("SIGVET_PORT", "8080")),
        show=os.environ.get("SIGVET_SHOW", "1") == "1",   # SIGVET_SHOW=0 para no abrir el navegador
        reload=False,
    )
