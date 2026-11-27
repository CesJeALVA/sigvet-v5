"""Raíz de composición: único lugar donde se conectan puertos con adaptadores."""
import os
from dataclasses import dataclass

from sqlalchemy import inspect, text
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, create_engine

from application.use_cases.actualizar_producto import ActualizarProducto
from application.use_cases.clientes import ListarClientes, RegistrarCliente
from application.use_cases.consultar_catalogo import ConsultarCatalogo
from application.use_cases.consultar_stock_bajo import ConsultarStockBajo
from application.use_cases.consultar_ventas import ConsultarVentas
from application.use_cases.generar_factura import GenerarFactura
from application.use_cases.obtener_comprobante import ObtenerComprobante
from application.use_cases.obtener_dashboard import ObtenerDashboard
from application.use_cases.registrar_pago_cuota import RegistrarPagoCuota
from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_contado import RegistrarVentaContado
from application.use_cases.registrar_venta_credito import RegistrarVentaCredito
from application.use_cases.usuarios import Autenticar, ListarUsuarios, RegistrarUsuario
from application.use_cases.verificar_compatibilidad import VerificarCompatibilidad
from domain.entities.tienda import DatosTienda
from infrastructure.adapters.factura_pdf import FacturaPDF
from infrastructure.adapters.hasheador_pbkdf2 import HasheadorPBKDF2
from infrastructure.persistence import models  # noqa: F401  (registra las tablas)
from infrastructure.persistence.repositorios_sqlite import (
    RepositorioClientesSQLite,
    RepositorioProductosSQLite,
    RepositorioUsuariosSQLite,
    RepositorioVentasSQLite,
)

# Usuarios iniciales de demostración (se crean solo si la tabla está vacía).
USUARIOS_DEMO = [
    ("admin", "admin123", "administrador", "Administrador"),
    ("encargado", "encargado123", "encargado", "Encargado de inventario"),
    ("vendedor", "vendedor123", "vendedor", "Vendedor"),
]

# `create_all` no agrega columnas a una tabla que ya existe: si la base es de una versión anterior,
# se las agrega aquí para no perder los datos. tabla -> {columna: definición SQL}
COLUMNAS_NUEVAS = {
    "productos": {
        "caracteristicas": "VARCHAR NOT NULL DEFAULT ''",
        "imagen": "VARCHAR",
    },
    "ventas": {
        "cliente_id": "INTEGER",
        "cliente_documento": "VARCHAR NOT NULL DEFAULT ''",
        "cliente_telefono": "VARCHAR NOT NULL DEFAULT ''",
        "garante_nombre": "VARCHAR NOT NULL DEFAULT ''",
        "garante_telefono": "VARCHAR NOT NULL DEFAULT ''",
    },
    "items_venta": {
        "nombre": "VARCHAR NOT NULL DEFAULT ''",
        "categoria": "VARCHAR NOT NULL DEFAULT ''",
        "caracteristicas": "VARCHAR NOT NULL DEFAULT ''",
    },
}


def _migrar_columnas(engine) -> None:
    inspector = inspect(engine)
    with engine.begin() as conexion:
        for tabla, columnas in COLUMNAS_NUEVAS.items():
            existentes = {c["name"] for c in inspector.get_columns(tabla)}
            for columna, definicion in columnas.items():
                if columna not in existentes:
                    conexion.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}"))


def datos_tienda_desde_entorno() -> DatosTienda:
    """Datos que salen en la factura. Se cambian con variables de entorno (ver README)."""
    por_defecto = DatosTienda()
    return DatosTienda(
        nombre=os.environ.get("SIGVET_TIENDA_NOMBRE", por_defecto.nombre),
        nit=os.environ.get("SIGVET_TIENDA_NIT", ""),
        direccion=os.environ.get("SIGVET_TIENDA_DIRECCION", ""),
        telefono=os.environ.get("SIGVET_TIENDA_TELEFONO", ""),
    )


@dataclass
class Servicios:
    registrar_producto: RegistrarProducto
    actualizar_producto: ActualizarProducto
    consultar_catalogo: ConsultarCatalogo
    verificar_compatibilidad: VerificarCompatibilidad
    registrar_venta_contado: RegistrarVentaContado
    registrar_venta_credito: RegistrarVentaCredito
    registrar_pago_cuota: RegistrarPagoCuota
    consultar_stock_bajo: ConsultarStockBajo
    consultar_ventas: ConsultarVentas
    obtener_dashboard: ObtenerDashboard
    autenticar: Autenticar
    registrar_usuario: RegistrarUsuario
    listar_usuarios: ListarUsuarios
    registrar_cliente: RegistrarCliente
    listar_clientes: ListarClientes
    obtener_comprobante: ObtenerComprobante
    generar_factura: GenerarFactura


def crear_servicios(
    db_url: str = "sqlite:///sigvet.db",
    sembrar_usuarios: bool = True,
    tienda: DatosTienda | None = None,
) -> Servicios:
    opciones = {"connect_args": {"check_same_thread": False}}
    if db_url in ("sqlite://", "sqlite:///:memory:"):
        opciones["poolclass"] = StaticPool  # una sola conexión compartida para la BD en memoria
    engine = create_engine(db_url, **opciones)
    SQLModel.metadata.create_all(engine)
    _migrar_columnas(engine)

    repo_productos = RepositorioProductosSQLite(engine)
    repo_ventas = RepositorioVentasSQLite(engine)
    repo_usuarios = RepositorioUsuariosSQLite(engine)
    repo_clientes = RepositorioClientesSQLite(engine)
    hasheador = HasheadorPBKDF2()
    obtener_comprobante = ObtenerComprobante(repo_ventas, repo_productos, repo_clientes)

    servicios = Servicios(
        registrar_producto=RegistrarProducto(repo_productos),
        actualizar_producto=ActualizarProducto(repo_productos),
        consultar_catalogo=ConsultarCatalogo(repo_productos),
        verificar_compatibilidad=VerificarCompatibilidad(repo_productos),
        registrar_venta_contado=RegistrarVentaContado(repo_productos, repo_ventas, repo_clientes),
        registrar_venta_credito=RegistrarVentaCredito(repo_productos, repo_ventas, repo_clientes),
        registrar_pago_cuota=RegistrarPagoCuota(repo_ventas),
        consultar_stock_bajo=ConsultarStockBajo(repo_productos),
        consultar_ventas=ConsultarVentas(repo_ventas),
        obtener_dashboard=ObtenerDashboard(repo_productos, repo_ventas),
        autenticar=Autenticar(repo_usuarios, hasheador),
        registrar_usuario=RegistrarUsuario(repo_usuarios, hasheador),
        listar_usuarios=ListarUsuarios(repo_usuarios),
        registrar_cliente=RegistrarCliente(repo_clientes),
        listar_clientes=ListarClientes(repo_clientes),
        obtener_comprobante=obtener_comprobante,
        generar_factura=GenerarFactura(obtener_comprobante, FacturaPDF(), tienda or datos_tienda_desde_entorno()),
    )

    if sembrar_usuarios and not servicios.listar_usuarios.ejecutar():
        for username, contrasena, rol, nombre in USUARIOS_DEMO:
            servicios.registrar_usuario.ejecutar(username, contrasena, rol, nombre)
    return servicios
