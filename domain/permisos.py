"""RF-10: matriz de permisos por rol (regla de negocio, independiente de la UI)."""
from enum import Enum

from domain.entities.usuario import Rol
from domain.exceptions import AccesoDenegado


class Permiso(str, Enum):
    CONSULTAR_CATALOGO = "consultar_catalogo"
    REGISTRAR_PRODUCTO = "registrar_producto"
    EDITAR_PRODUCTO = "editar_producto"
    ARMAR_PC = "armar_pc"
    REGISTRAR_VENTA = "registrar_venta"
    VER_FACTURA = "ver_factura"
    COBRAR_CUOTA = "cobrar_cuota"
    VER_STOCK_BAJO = "ver_stock_bajo"
    VER_DASHBOARD = "ver_dashboard"
    GESTIONAR_USUARIOS = "gestionar_usuarios"
    GESTIONAR_CLIENTES = "gestionar_clientes"


PERMISOS_POR_ROL: dict[Rol, frozenset[Permiso]] = {
    Rol.VENDEDOR: frozenset({
        Permiso.CONSULTAR_CATALOGO, Permiso.ARMAR_PC, Permiso.REGISTRAR_VENTA, Permiso.VER_FACTURA,
        Permiso.COBRAR_CUOTA, Permiso.GESTIONAR_CLIENTES,
    }),
    Rol.ENCARGADO: frozenset({
        Permiso.CONSULTAR_CATALOGO, Permiso.REGISTRAR_PRODUCTO, Permiso.ARMAR_PC, Permiso.VER_STOCK_BAJO,
    }),
    Rol.ADMIN: frozenset({
        Permiso.CONSULTAR_CATALOGO, Permiso.REGISTRAR_PRODUCTO, Permiso.EDITAR_PRODUCTO, Permiso.ARMAR_PC,
        Permiso.VER_FACTURA, Permiso.VER_STOCK_BAJO, Permiso.VER_DASHBOARD, Permiso.GESTIONAR_USUARIOS,
        Permiso.GESTIONAR_CLIENTES,
    }),
}


def tiene_permiso(rol: Rol, permiso: Permiso) -> bool:
    return permiso in PERMISOS_POR_ROL.get(rol, frozenset())


def exigir_permiso(rol: Rol, permiso: Permiso) -> None:
    if not tiene_permiso(rol, permiso):
        raise AccesoDenegado(f"El rol '{rol.value}' no tiene el permiso '{permiso.value}'.")
