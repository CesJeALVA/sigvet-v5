from domain.entities.venta import TipoVenta, Venta

from application.use_cases._caso_venta_base import CasoVentaBase


class RegistrarVentaContado(CasoVentaBase):
    """RF-05 (venta al contado) + RF-07 (descuento de stock). Queda a nombre de un cliente registrado."""

    def ejecutar(self, vendedor: str, cliente_id: int, lineas: list[tuple[int, int]]) -> Venta:
        """`lineas` es una lista de (producto_id, cantidad)."""
        cliente = self._cliente(cliente_id)
        venta = Venta(vendedor=vendedor, tipo=TipoVenta.CONTADO)
        venta.asignar_cliente(cliente)
        return self._registrar(venta, lineas)
