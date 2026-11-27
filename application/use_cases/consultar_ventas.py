from datetime import date
from typing import Optional

from domain.entities.venta import EstadoVenta, TipoVenta, Venta
from domain.ports.repositorios import IRepositorioVentas


class ConsultarVentas:
    """RF-06 / RF-09: historial por vendedor, cliente, rango de fechas y tipo;
    permite filtrar solo créditos con saldo pendiente o solo los que están en mora."""

    def __init__(self, repo_ventas: IRepositorioVentas):
        self._ventas = repo_ventas

    def ejecutar(
        self,
        vendedor: Optional[str] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
        tipo: Optional[str] = None,
        cliente: Optional[str] = None,
        solo_pendientes: bool = False,
        solo_en_mora: bool = False,
    ) -> list[Venta]:
        ventas = self._ventas.listar(
            vendedor=vendedor or None,
            desde=desde, hasta=hasta,
            tipo=TipoVenta(tipo) if tipo else None,
            cliente=cliente or None,
        )
        if solo_pendientes:
            ventas = [v for v in ventas if v.tipo is TipoVenta.CREDITO and v.estado is not EstadoVenta.PAGADA]
        if solo_en_mora:
            ventas = [v for v in ventas if v.tipo is TipoVenta.CREDITO and v.tiene_mora]
        return ventas
