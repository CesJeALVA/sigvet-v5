from typing import Callable, Optional

from domain.entities.producto import Accesorio, Celular, Componente, Laptop, Producto
from domain.exceptions import CategoriaDesconocida
from domain.value_objects.categoria import Categoria


class ProductoFactory:
    """Patrón Factory (+ OCP): agregar una categoría nueva = registrar una clase,
    sin tocar los casos de uso."""

    _registro: dict[Categoria, Callable[..., Producto]] = {
        Categoria.COMPONENTE: Componente,
        Categoria.LAPTOP: Laptop,
        Categoria.ACCESORIO: Accesorio,
        Categoria.CELULAR: Celular,
    }

    @classmethod
    def registrar(cls, categoria: Categoria, constructor: Callable[..., Producto]) -> None:
        cls._registro[categoria] = constructor

    @classmethod
    def crear(
        cls,
        categoria: Categoria | str,
        nombre: str,
        precio: float,
        stock: int,
        stock_minimo: int = 0,
        atributos: Optional[dict] = None,
        caracteristicas: str = "",
        imagen: Optional[str] = None,
    ) -> Producto:
        try:
            categoria = Categoria(categoria)
        except ValueError:
            raise CategoriaDesconocida(f"Categoría desconocida: {categoria}")

        producto = cls._registro[categoria](
            nombre=nombre, precio=precio, stock=stock, stock_minimo=stock_minimo,
            atributos=atributos or {}, caracteristicas=caracteristicas.strip(), imagen=imagen,
        )
        producto.validar()
        return producto

    @classmethod
    def reconstruir(
        cls,
        categoria: Categoria | str,
        id: int,
        nombre: str,
        precio: float,
        stock: int,
        stock_minimo: int,
        atributos: Optional[dict] = None,
        caracteristicas: str = "",
        imagen: Optional[str] = None,
    ) -> Producto:
        """Rehidrata un producto ya persistido (sin revalidar reglas de alta)."""
        return cls._registro[Categoria(categoria)](
            id=id, nombre=nombre, precio=precio, stock=stock, stock_minimo=stock_minimo,
            atributos=atributos or {}, caracteristicas=caracteristicas, imagen=imagen,
        )
