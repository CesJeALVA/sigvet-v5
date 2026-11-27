from typing import Optional

from domain.entities.producto import Producto
from domain.exceptions import ProductoNoEncontrado
from domain.ports.repositorios import IRepositorioProductos


class ActualizarProducto:
    """Edición del catálogo (administrador): precio, características, imagen, stock y especificaciones.

    Las ventas ya hechas no cambian: cada una guarda una copia de lo que se vendió."""

    def __init__(self, repo: IRepositorioProductos):
        self._repo = repo

    def ejecutar(
        self,
        producto_id: int,
        nombre: str,
        precio: float,
        stock: int,
        stock_minimo: int = 0,
        atributos: Optional[dict] = None,
        caracteristicas: str = "",
        imagen: Optional[str] = None,
    ) -> Producto:
        producto = self._repo.obtener(producto_id)
        if producto is None:
            raise ProductoNoEncontrado(f"No existe el producto {producto_id}.")
        producto.actualizar(nombre, precio, stock, stock_minimo, atributos, caracteristicas, imagen)
        return self._repo.guardar(producto)
