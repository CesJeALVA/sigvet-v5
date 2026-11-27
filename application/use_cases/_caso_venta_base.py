from typing import Callable, Optional

from domain.entities.cliente import Cliente
from domain.entities.venta import ItemVenta, Venta
from domain.exceptions import ClienteNoEncontrado, ProductoNoEncontrado, VentaInvalida
from domain.ports.repositorios import IRepositorioClientes, IRepositorioProductos, IRepositorioVentas


class CasoVentaBase:
    """Lógica común de RF-05 y RF-06: valida cliente y stock, deja que cada tipo de venta
    complete la suya (p. ej. el plan de cuotas) y recién entonces persiste.

    Toda venta queda registrada con los datos completos del cliente y de cada producto vendido."""

    def __init__(
        self,
        repo_productos: IRepositorioProductos,
        repo_ventas: IRepositorioVentas,
        repo_clientes: IRepositorioClientes,
    ):
        self._productos = repo_productos
        self._ventas = repo_ventas
        self._clientes = repo_clientes

    def _cliente(self, cliente_id: int) -> Cliente:
        cliente = self._clientes.obtener(cliente_id) if cliente_id else None
        if cliente is None:
            raise ClienteNoEncontrado("Elija un cliente registrado para registrar la venta.")
        cliente.validar()
        return cliente

    def _registrar(
        self,
        venta: Venta,
        lineas: list[tuple[int, int]],
        completar: Optional[Callable[[Venta], None]] = None,
    ) -> Venta:
        # Agrupa líneas repetidas del mismo producto para validar el stock total.
        pedido: dict[int, int] = {}
        for producto_id, cantidad in lineas:
            if cantidad <= 0:
                raise VentaInvalida("Las cantidades deben ser mayores a 0.")
            pedido[producto_id] = pedido.get(producto_id, 0) + cantidad

        afectados = []

        # 1) Validar TODO sin modificar nada.
        for producto_id, cantidad in pedido.items():
            producto = self._productos.obtener(producto_id)
            if producto is None:
                raise ProductoNoEncontrado(f"No existe el producto {producto_id}.")
            producto.verificar_stock(cantidad)  # lanza StockInsuficiente
            afectados.append((producto, cantidad))
            venta.items.append(ItemVenta(
                producto_id, cantidad, producto.precio,
                nombre=producto.nombre, categoria=producto.categoria.value,
                caracteristicas=producto.caracteristicas,
            ))

        if completar:
            completar(venta)
        venta.validar()

        # 2) Aplicar cambios y persistir.
        for producto, cantidad in afectados:
            producto.descontar_stock(cantidad)
            self._productos.guardar(producto)
        return self._ventas.guardar(venta)
