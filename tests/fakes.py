from typing import Optional

from domain.entities.cliente import Cliente
from domain.entities.producto import Producto
from domain.entities.venta import Venta
from domain.ports.repositorios import IRepositorioClientes, IRepositorioProductos, IRepositorioVentas
from domain.value_objects.categoria import Categoria


class RepoProductosEnMemoria(IRepositorioProductos):
    def __init__(self):
        self.datos: dict[int, Producto] = {}
        self._sig = 1

    def guardar(self, producto):
        if producto.id is None:
            producto.id = self._sig
            self._sig += 1
        self.datos[producto.id] = producto
        return producto

    def obtener(self, producto_id):
        return self.datos.get(producto_id)

    def listar(self, categoria: Optional[Categoria] = None, solo_disponibles=False, texto=""):
        res = list(self.datos.values())
        if categoria:
            res = [p for p in res if p.categoria == categoria]
        if solo_disponibles:
            res = [p for p in res if p.stock > 0]
        if texto:
            res = [p for p in res if texto.lower() in p.nombre.lower()]
        return res


class RepoVentasEnMemoria(IRepositorioVentas):
    def __init__(self):
        self.ventas: list[Venta] = []

    def guardar(self, venta):
        if venta.id is None:
            venta.id = len(self.ventas) + 1
            self.ventas.append(venta)
        return venta

    def obtener(self, venta_id):
        return next((v for v in self.ventas if v.id == venta_id), None)

    def listar(self, vendedor=None, desde=None, hasta=None, tipo=None, cliente=None):
        res = list(self.ventas)
        if vendedor:
            res = [v for v in res if v.vendedor == vendedor]
        if desde:
            res = [v for v in res if v.fecha.date() >= desde]
        if hasta:
            res = [v for v in res if v.fecha.date() <= hasta]
        if tipo:
            res = [v for v in res if v.tipo == tipo]
        if cliente:
            res = [v for v in res if v.cliente.lower() == cliente.lower()]
        return res


class RepoClientesEnMemoria(IRepositorioClientes):
    def __init__(self):
        self.datos: dict[int, Cliente] = {}
        self._sig = 1

    def guardar(self, cliente):
        if cliente.id is None:
            cliente.id = self._sig
            self._sig += 1
        self.datos[cliente.id] = cliente
        return cliente

    def obtener(self, cliente_id):
        return self.datos.get(cliente_id)

    def obtener_por_documento(self, documento):
        return next((c for c in self.datos.values() if c.documento == documento), None)

    def listar(self, texto=""):
        res = list(self.datos.values())
        if texto:
            res = [c for c in res if texto.lower() in c.nombre.lower() or texto.lower() in c.documento.lower()]
        return res
