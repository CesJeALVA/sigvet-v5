from dataclasses import dataclass


@dataclass(frozen=True)
class DatosTienda:
    """Datos del negocio que salen impresos en la factura."""

    nombre: str = "SIGVET · Tienda de tecnología"
    nit: str = ""
    direccion: str = ""
    telefono: str = ""
