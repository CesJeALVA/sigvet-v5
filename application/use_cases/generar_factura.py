from application.use_cases.obtener_comprobante import ObtenerComprobante
from domain.entities.tienda import DatosTienda
from domain.ports.facturas import IGeneradorFactura


class GenerarFactura:
    """Emite la factura de una venta registrada (el formato lo decide el adaptador)."""

    def __init__(self, obtener_comprobante: ObtenerComprobante, generador: IGeneradorFactura, tienda: DatosTienda):
        self._comprobante = obtener_comprobante
        self._generador = generador
        self._tienda = tienda

    def ejecutar(self, venta_id: int) -> bytes:
        return self._generador.generar(self._comprobante.ejecutar(venta_id), self._tienda)
