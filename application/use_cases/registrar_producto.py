from typing import Optional

from domain.entities.producto import Producto
from domain.factories.producto_factory import ProductoFactory
from domain.ports.repositorios import IRepositorioProductos


class RegistrarProducto:
    """RF-01: alta de productos de cualquier categoría (con foto y características opcionales)."""

    def __init__(self, repo: IRepositorioProductos):
        self._repo = repo

    def ejecutar(
        self,
        categoria: str,
        nombre: str,
        precio: float,
        stock: int,
        stock_minimo: int = 0,
        atributos: Optional[dict] = None,
        caracteristicas: str = "",
        imagen: Optional[str] = None,
    ) -> Producto:
        producto = ProductoFactory.crear(
            categoria, nombre, precio, stock, stock_minimo, atributos, caracteristicas, imagen
        )
        return self._repo.guardar(producto)
