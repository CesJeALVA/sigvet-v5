from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Rol(str, Enum):
    VENDEDOR = "vendedor"
    ENCARGADO = "encargado"
    ADMIN = "administrador"


@dataclass
class Usuario:
    username: str
    rol: Rol
    password_hash: str
    nombre: str = ""
    activo: bool = True
    id: Optional[int] = None
