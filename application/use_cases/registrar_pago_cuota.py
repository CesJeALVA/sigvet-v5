from domain.entities.venta import Venta
from domain.exceptions import CuotaInvalida, VentaInvalida
from domain.ports.repositorios import IRepositorioVentas


class RegistrarPagoCuota:
    """RF-06: registra el pago de una cuota; el estado de la venta se deriva de las cuotas."""

    def __init__(self, repo_ventas: IRepositorioVentas):
        self._ventas = repo_ventas

    def ejecutar(self, venta_id: int, numero_cuota: int) -> Venta:
        venta = self._ventas.obtener(venta_id)
        if venta is None:
            raise VentaInvalida(f"No existe la venta {venta_id}.")
        if not venta.cuotas:
            raise CuotaInvalida("La venta no es a crédito.")
        venta.pagar_cuota(numero_cuota)
        return self._ventas.guardar(venta)
