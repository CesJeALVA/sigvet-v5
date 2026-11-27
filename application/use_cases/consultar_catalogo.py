from typing import Optional

from domain.entities.producto import Producto
from domain.exceptions import ProductoNoEncontrado
from domain.ports.repositorios import IRepositorioProductos
from domain.value_objects.categoria import Categoria


class ConsultarCatalogo:
    """RF-02: listado con filtros por categoría, disponibilidad y texto."""

    def __init__(self, repo: IRepositorioProductos):
        self._repo = repo

    def ejecutar(
        self,
        categoria: Optional[str] = None,
        solo_disponibles: bool = False,
        texto: str = "",
    ) -> list[Producto]:
        cat = Categoria(categoria) if categoria else None
        return self._repo.listar(cat, solo_disponibles, texto.strip())

    def obtener(self, producto_id: int) -> Producto:
        producto = self._repo.obtener(producto_id)
        if producto is None:
            raise ProductoNoEncontrado(f"No existe el producto {producto_id}.")
        return producto
