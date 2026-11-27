from domain.entities.venta import Venta
from domain.exceptions import VentaInvalida
from domain.ports.repositorios import IRepositorioClientes, IRepositorioProductos, IRepositorioVentas


class ObtenerComprobante:
    """Arma la factura de una venta: la venta con todos los datos del cliente y de cada producto.

    Las ventas nuevas ya traen esos datos copiados. Las de versiones anteriores no: en ese caso se completan
    con lo que hoy hay en el catálogo y en la lista de clientes (solo para mostrarlas, no se guarda nada)."""

    def __init__(
        self,
        repo_ventas: IRepositorioVentas,
        repo_productos: IRepositorioProductos,
        repo_clientes: IRepositorioClientes,
    ):
        self._ventas = repo_ventas
        self._productos = repo_productos
        self._clientes = repo_clientes

    def ejecutar(self, venta_id: int) -> Venta:
        venta = self._ventas.obtener(venta_id)
        if venta is None:
            raise VentaInvalida(f"No existe la venta {venta_id}.")

        for item in venta.items:
            if not item.nombre:
                producto = self._productos.obtener(item.producto_id)
                item.nombre = producto.nombre if producto else f"Producto #{item.producto_id}"
                if producto:
                    item.categoria = producto.categoria.value
                    item.caracteristicas = producto.caracteristicas

        if venta.cliente_id is not None and not venta.cliente_documento:
            cliente = self._clientes.obtener(venta.cliente_id)
            if cliente:
                venta.asignar_cliente(cliente)
        return venta
