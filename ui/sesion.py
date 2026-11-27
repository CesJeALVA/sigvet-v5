"""Sesión del usuario guardada en el almacenamiento del navegador de NiceGUI."""
from typing import Optional

from nicegui import app

from domain.entities.usuario import Rol, Usuario


def iniciar_sesion(usuario: Usuario) -> None:
    app.storage.user["usuario"] = {
        "username": usuario.username,
        "rol": usuario.rol.value,
        "nombre": usuario.nombre or usuario.username,
    }


def cerrar_sesion() -> None:
    app.storage.user.pop("usuario", None)


def usuario_actual() -> Optional[dict]:
    return app.storage.user.get("usuario")


def rol_actual() -> Optional[Rol]:
    u = usuario_actual()
    return Rol(u["rol"]) if u else None


def app_storage():
    """Almacenamiento por usuario del navegador (sesión y tema elegido)."""
    return app.storage.user
