from dataclasses import dataclass, field
from typing import Optional

from domain.exceptions import DatosProductoInvalidos, StockInsuficiente
from domain.value_objects.categoria import Categoria
from domain.value_objects.componentes import TIPOS_COMPONENTE


@dataclass
class Producto:
    """Entidad base. Cada categoría especializa sus reglas en `validar`."""

    nombre: str
    precio: float
    stock: int
    stock_minimo: int = 0
    atributos: dict = field(default_factory=dict)
    caracteristicas: str = ""
    imagen: Optional[str] = None  # ruta relativa del archivo, p. ej. "<uuid>.jpg"
    id: Optional[int] = None
    categoria: Categoria = field(init=False)

    def validar(self) -> None:
        if not self.nombre.strip():
            raise DatosProductoInvalidos("El nombre es obligatorio.")
        if self.precio <= 0:
            raise DatosProductoInvalidos("El precio debe ser mayor a 0.")
        if self.stock < 0 or self.stock_minimo < 0:
            raise DatosProductoInvalidos("Stock y stock mínimo no pueden ser negativos.")

    def actualizar(
        self,
        nombre: str,
        precio: float,
        stock: int,
        stock_minimo: int,
        atributos: Optional[dict],
        caracteristicas: str,
        imagen: Optional[str],
    ) -> None:
        """Modifica los datos del producto (la categoría no cambia). Si los nuevos datos no son válidos,
        el producto queda como estaba."""
        anterior = (self.nombre, self.precio, self.stock, self.stock_minimo, self.atributos,
                    self.caracteristicas, self.imagen)
        self.nombre, self.precio, self.stock, self.stock_minimo = nombre.strip(), precio, stock, stock_minimo
        self.atributos = dict(atributos or {})
        self.caracteristicas, self.imagen = (caracteristicas or "").strip(), imagen
        try:
            self.validar()
        except DatosProductoInvalidos:
            (self.nombre, self.precio, self.stock, self.stock_minimo, self.atributos,
             self.caracteristicas, self.imagen) = anterior
            raise

    @property
    def stock_bajo(self) -> bool:
        return self.stock <= self.stock_minimo

    @property
    def urgencia(self) -> int:
        """Menor valor = más urgente de reponer."""
        return self.stock - self.stock_minimo

    def verificar_stock(self, cantidad: int) -> None:
        if cantidad > self.stock:
            raise StockInsuficiente(
                f"Stock insuficiente de '{self.nombre}': disponible {self.stock}, solicitado {cantidad}."
            )

    def descontar_stock(self, cantidad: int) -> None:
        self.verificar_stock(cantidad)
        self.stock -= cantidad


@dataclass
class Componente(Producto):
    categoria: Categoria = field(init=False, default=Categoria.COMPONENTE)

    @property
    def tipo(self) -> str:
        return self.atributos.get("tipo", "")

    def validar(self) -> None:
        super().validar()
        if self.tipo not in TIPOS_COMPONENTE:
            validos = ", ".join(TIPOS_COMPONENTE)
            raise DatosProductoInvalidos(f"El componente requiere el atributo 'tipo' ({validos}).")


@dataclass
class Laptop(Producto):
    categoria: Categoria = field(init=False, default=Categoria.LAPTOP)


@dataclass
class Accesorio(Producto):
    categoria: Categoria = field(init=False, default=Categoria.ACCESORIO)


@dataclass
class Celular(Producto):
    categoria: Categoria = field(init=False, default=Categoria.CELULAR)
