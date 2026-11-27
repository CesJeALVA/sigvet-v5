from datetime import date
from typing import Optional

from pydantic import NaiveDatetime
from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class ProductoDB(SQLModel, table=True):
    __tablename__ = "productos"

    id: Optional[int] = Field(default=None, primary_key=True)
    categoria: str
    nombre: str
    precio: float
    stock: int
    stock_minimo: int = 0
    atributos: dict = Field(default_factory=dict, sa_column=Column(JSON))
    caracteristicas: str = ""
    imagen: Optional[str] = None


class VentaDB(SQLModel, table=True):
    __tablename__ = "ventas"

    id: Optional[int] = Field(default=None, primary_key=True)
    vendedor: str
    tipo: str
    fecha: NaiveDatetime
    total: float
    cliente: str = ""
    cliente_id: Optional[int] = Field(default=None, index=True)
    cliente_documento: str = ""
    cliente_telefono: str = ""
    garante_nombre: str = ""
    garante_telefono: str = ""


class ItemVentaDB(SQLModel, table=True):
    __tablename__ = "items_venta"

    id: Optional[int] = Field(default=None, primary_key=True)
    venta_id: int = Field(foreign_key="ventas.id")
    producto_id: int = Field(foreign_key="productos.id")
    cantidad: int
    precio_unitario: float
    nombre: str = ""
    categoria: str = ""
    caracteristicas: str = ""


class CuotaDB(SQLModel, table=True):
    __tablename__ = "cuotas"

    id: Optional[int] = Field(default=None, primary_key=True)
    venta_id: int = Field(foreign_key="ventas.id", index=True)
    numero: int
    monto: float
    vencimiento: date
    estado: str = "pendiente"
    fecha_pago: Optional[NaiveDatetime] = None


class UsuarioDB(SQLModel, table=True):
    __tablename__ = "usuarios"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    rol: str
    password_hash: str
    nombre: str = ""
    activo: bool = True


class ClienteDB(SQLModel, table=True):
    __tablename__ = "clientes"

    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str
    documento: str = Field(unique=True, index=True)
    telefono: str
    garante_nombre: str
    garante_telefono: str
