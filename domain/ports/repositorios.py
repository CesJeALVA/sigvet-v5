from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from domain.entities.cliente import Cliente
from domain.entities.producto import Producto
from domain.entities.usuario import Usuario
from domain.entities.venta import TipoVenta, Venta
from domain.value_objects.categoria import Categoria


class IRepositorioProductos(ABC):
    @abstractmethod
    def guardar(self, producto: Producto) -> Producto:
        """Inserta si `producto.id` es None; si no, actualiza (edición del catálogo, descuento de stock)."""

    @abstractmethod
    def obtener(self, producto_id: int) -> Optional[Producto]: ...

    @abstractmethod
    def listar(
        self,
        categoria: Optional[Categoria] = None,
        solo_disponibles: bool = False,
        texto: str = "",
    ) -> list[Producto]: ...


class IRepositorioVentas(ABC):
    @abstractmethod
    def guardar(self, venta: Venta) -> Venta:
        """Inserta si `venta.id` es None; si no, actualiza (p. ej. pago de cuotas)."""

    @abstractmethod
    def obtener(self, venta_id: int) -> Optional[Venta]: ...

    @abstractmethod
    def listar(
        self,
        vendedor: Optional[str] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
        tipo: Optional[TipoVenta] = None,
        cliente: Optional[str] = None,
    ) -> list[Venta]: ...


class IRepositorioUsuarios(ABC):
    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario: ...

    @abstractmethod
    def obtener_por_username(self, username: str) -> Optional[Usuario]: ...

    @abstractmethod
    def listar(self) -> list[Usuario]: ...


class IRepositorioClientes(ABC):
    @abstractmethod
    def guardar(self, cliente: Cliente) -> Cliente: ...

    @abstractmethod
    def obtener(self, cliente_id: int) -> Optional[Cliente]: ...

    @abstractmethod
    def obtener_por_documento(self, documento: str) -> Optional[Cliente]:
        """`documento` ya viene normalizado (ver `normalizar_documento`)."""

    @abstractmethod
    def listar(self, texto: str = "") -> list[Cliente]: ...
