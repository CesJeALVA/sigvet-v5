from domain.entities.cliente import Cliente
from domain.entities.venta import TipoVenta, Venta
from domain.exceptions import ClienteEnMora
from domain.value_objects.nombre_cliente import normalizar_nombre

from application.use_cases._caso_venta_base import CasoVentaBase


def _es_del_cliente(venta: Venta, cliente: Cliente) -> bool:
    """Las ventas nuevas guardan el id del cliente. Las antiguas solo guardaban el nombre:
    para no perder su mora se comparan por nombre normalizado (sin tildes, mayúsculas ni espacios de más)."""
    if venta.cliente_id is not None:
        return venta.cliente_id == cliente.id
    return normalizar_nombre(venta.cliente) == normalizar_nombre(cliente.nombre)


class RegistrarVentaCredito(CasoVentaBase):
    """RF-06: venta a crédito con plan de cuotas (estado inicial PENDIENTE) para un cliente registrado.
    Exige los datos completos del cliente y su garante, y no otorga un crédito nuevo a un cliente
    con una cuota en mora."""

    def ejecutar(
        self, vendedor: str, cliente_id: int, lineas: list[tuple[int, int]], n_cuotas: int
    ) -> Venta:
        cliente = self._cliente(cliente_id)
        cliente.validar_para_credito()  # CU-001 (3a): cliente y garante completos

        ventas_previas = [v for v in self._ventas.listar(tipo=TipoVenta.CREDITO) if _es_del_cliente(v, cliente)]
        if any(v.tiene_mora for v in ventas_previas):
            raise ClienteEnMora(
                f"'{cliente.nombre}' tiene una cuota en mora en otra venta; "
                "no se puede otorgar un nuevo crédito hasta regularizar."
            )
        venta = Venta(vendedor=vendedor, tipo=TipoVenta.CREDITO)
        venta.asignar_cliente(cliente)
        return self._registrar(venta, lineas, completar=lambda v: v.generar_plan(n_cuotas))
