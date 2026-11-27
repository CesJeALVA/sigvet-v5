from abc import ABC, abstractmethod

from domain.entities.tienda import DatosTienda
from domain.entities.venta import Venta


class IGeneradorFactura(ABC):
    """Puerto de salida: el dominio no sabe en qué formato (PDF, HTML...) se emite la factura."""

    @abstractmethod
    def generar(self, venta: Venta, tienda: DatosTienda) -> bytes: ...
