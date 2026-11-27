from datetime import date, datetime, time
from typing import Optional

from sqlmodel import Session, select

from domain.entities.cliente import Cliente
from domain.entities.producto import Producto
from domain.entities.usuario import Rol, Usuario
from domain.entities.venta import Cuota, EstadoCuota, ItemVenta, TipoVenta, Venta
from domain.factories.producto_factory import ProductoFactory
from domain.ports.repositorios import (
    IRepositorioClientes, IRepositorioProductos, IRepositorioUsuarios, IRepositorioVentas,
)
from domain.value_objects.categoria import Categoria
from infrastructure.persistence.models import (
    ClienteDB, CuotaDB, ItemVentaDB, ProductoDB, UsuarioDB, VentaDB,
)


def _a_entidad(fila: ProductoDB) -> Producto:
    return ProductoFactory.reconstruir(
        categoria=fila.categoria, id=fila.id, nombre=fila.nombre, precio=fila.precio,
        stock=fila.stock, stock_minimo=fila.stock_minimo,
        atributos=fila.atributos,
        caracteristicas=fila.caracteristicas, imagen=fila.imagen,
    )


class RepositorioProductosSQLite(IRepositorioProductos):
    def __init__(self, engine):
        self._engine = engine

    def guardar(self, producto: Producto) -> Producto:
        with Session(self._engine) as s:
            fila = s.get(ProductoDB, producto.id) if producto.id else ProductoDB(
                categoria="", nombre="", precio=0, stock=0
            )
            fila.categoria = producto.categoria.value
            fila.nombre = producto.nombre
            fila.precio = producto.precio
            fila.stock = producto.stock
            fila.stock_minimo = producto.stock_minimo
            fila.atributos = producto.atributos
            fila.caracteristicas = producto.caracteristicas
            fila.imagen = producto.imagen
            s.add(fila)
            s.commit()
            s.refresh(fila)
            return _a_entidad(fila)

    def obtener(self, producto_id: int) -> Optional[Producto]:
        with Session(self._engine) as s:
            fila = s.get(ProductoDB, producto_id)
            return _a_entidad(fila) if fila else None

    def listar(
        self,
        categoria: Optional[Categoria] = None,
        solo_disponibles: bool = False,
        texto: str = "",
    ) -> list[Producto]:
        consulta = select(ProductoDB)
        if categoria:
            consulta = consulta.where(ProductoDB.categoria == categoria.value)
        if solo_disponibles:
            consulta = consulta.where(ProductoDB.stock > 0)
        if texto:
            consulta = consulta.where(ProductoDB.nombre.ilike(f"%{texto}%"))
        with Session(self._engine) as s:
            return [_a_entidad(f) for f in s.exec(consulta.order_by(ProductoDB.nombre)).all()]


class RepositorioVentasSQLite(IRepositorioVentas):
    def __init__(self, engine):
        self._engine = engine

    def guardar(self, venta: Venta) -> Venta:
        with Session(self._engine) as s:
            if venta.id is None:
                fila = VentaDB(
                    vendedor=venta.vendedor, tipo=venta.tipo.value, fecha=venta.fecha,
                    total=venta.total, cliente=venta.cliente, cliente_id=venta.cliente_id,
                    cliente_documento=venta.cliente_documento, cliente_telefono=venta.cliente_telefono,
                    garante_nombre=venta.garante_nombre, garante_telefono=venta.garante_telefono,
                )
                s.add(fila)
                s.flush()
                for item in venta.items:
                    s.add(ItemVentaDB(
                        venta_id=fila.id, producto_id=item.producto_id,
                        cantidad=item.cantidad, precio_unitario=item.precio_unitario,
                        nombre=item.nombre, categoria=item.categoria, caracteristicas=item.caracteristicas,
                    ))
                for c in venta.cuotas:
                    s.add(CuotaDB(
                        venta_id=fila.id, numero=c.numero, monto=c.monto,
                        vencimiento=c.vencimiento, estado=c.estado.value, fecha_pago=c.fecha_pago,
                    ))
                s.commit()
                venta.id = fila.id
                return venta

            # Actualización: lo único mutable de una venta ya registrada son sus cuotas.
            filas = {
                c.numero: c
                for c in s.exec(select(CuotaDB).where(CuotaDB.venta_id == venta.id)).all()
            }
            for c in venta.cuotas:
                fila = filas[c.numero]
                fila.estado = c.estado.value
                fila.fecha_pago = c.fecha_pago
                fila.vencimiento = c.vencimiento
                fila.monto = c.monto
                s.add(fila)
            s.commit()
            return venta

    def obtener(self, venta_id: int) -> Optional[Venta]:
        with Session(self._engine) as s:
            fila = s.get(VentaDB, venta_id)
            return self._a_entidad(s, fila) if fila else None

    def listar(
        self,
        vendedor: Optional[str] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
        tipo: Optional[TipoVenta] = None,
        cliente: Optional[str] = None,
    ) -> list[Venta]:
        consulta = select(VentaDB)
        if vendedor:
            consulta = consulta.where(VentaDB.vendedor == vendedor)
        if desde:
            consulta = consulta.where(VentaDB.fecha >= datetime.combine(desde, time.min))
        if hasta:
            consulta = consulta.where(VentaDB.fecha <= datetime.combine(hasta, time.max))
        if tipo:
            consulta = consulta.where(VentaDB.tipo == tipo.value)
        if cliente:
            consulta = consulta.where(VentaDB.cliente.ilike(cliente))
        with Session(self._engine) as s:
            filas = s.exec(consulta.order_by(VentaDB.fecha.desc(), VentaDB.id.desc())).all()
            return [self._a_entidad(s, f) for f in filas]

    @staticmethod
    def _a_entidad(s: Session, fila: VentaDB) -> Venta:
        items = s.exec(select(ItemVentaDB).where(ItemVentaDB.venta_id == fila.id)).all()
        cuotas = s.exec(
            select(CuotaDB).where(CuotaDB.venta_id == fila.id).order_by(CuotaDB.numero)
        ).all()
        return Venta(
            id=fila.id, vendedor=fila.vendedor, tipo=TipoVenta(fila.tipo), fecha=fila.fecha,
            cliente=fila.cliente, cliente_id=fila.cliente_id,
            cliente_documento=fila.cliente_documento, cliente_telefono=fila.cliente_telefono,
            garante_nombre=fila.garante_nombre, garante_telefono=fila.garante_telefono,
            items=[
                ItemVenta(i.producto_id, i.cantidad, i.precio_unitario, i.nombre, i.categoria, i.caracteristicas)
                for i in items
            ],
            cuotas=[
                Cuota(c.numero, c.monto, c.vencimiento, EstadoCuota(c.estado), c.fecha_pago)
                for c in cuotas
            ],
        )


class RepositorioUsuariosSQLite(IRepositorioUsuarios):
    def __init__(self, engine):
        self._engine = engine

    @staticmethod
    def _a_entidad(f: UsuarioDB) -> Usuario:
        return Usuario(
            id=f.id, username=f.username, rol=Rol(f.rol), password_hash=f.password_hash,
            nombre=f.nombre, activo=f.activo,
        )

    def guardar(self, usuario: Usuario) -> Usuario:
        with Session(self._engine) as s:
            fila = s.get(UsuarioDB, usuario.id) if usuario.id else UsuarioDB(
                username="", rol="", password_hash=""
            )
            fila.username = usuario.username
            fila.rol = usuario.rol.value
            fila.password_hash = usuario.password_hash
            fila.nombre = usuario.nombre
            fila.activo = usuario.activo
            s.add(fila)
            s.commit()
            s.refresh(fila)
            return self._a_entidad(fila)

    def obtener_por_username(self, username: str) -> Optional[Usuario]:
        with Session(self._engine) as s:
            fila = s.exec(select(UsuarioDB).where(UsuarioDB.username == username)).first()
            return self._a_entidad(fila) if fila else None

    def listar(self) -> list[Usuario]:
        with Session(self._engine) as s:
            return [self._a_entidad(f) for f in s.exec(select(UsuarioDB).order_by(UsuarioDB.username)).all()]


def _cliente_a_entidad(f: ClienteDB) -> Cliente:
    return Cliente(
        id=f.id, nombre=f.nombre, documento=f.documento, telefono=f.telefono,
        garante_nombre=f.garante_nombre, garante_telefono=f.garante_telefono,
    )


class RepositorioClientesSQLite(IRepositorioClientes):
    def __init__(self, engine):
        self._engine = engine

    def guardar(self, cliente: Cliente) -> Cliente:
        with Session(self._engine) as s:
            fila = s.get(ClienteDB, cliente.id) if cliente.id else ClienteDB(
                nombre="", documento="", telefono="", garante_nombre="", garante_telefono=""
            )
            fila.nombre, fila.documento, fila.telefono = cliente.nombre, cliente.documento, cliente.telefono
            fila.garante_nombre, fila.garante_telefono = cliente.garante_nombre, cliente.garante_telefono
            s.add(fila)
            s.commit()
            s.refresh(fila)
            cliente.id = fila.id
            return cliente

    def obtener(self, cliente_id: int) -> Optional[Cliente]:
        with Session(self._engine) as s:
            fila = s.get(ClienteDB, cliente_id)
            return _cliente_a_entidad(fila) if fila else None

    def obtener_por_documento(self, documento: str) -> Optional[Cliente]:
        with Session(self._engine) as s:
            fila = s.exec(select(ClienteDB).where(ClienteDB.documento == documento)).first()
            return _cliente_a_entidad(fila) if fila else None

    def listar(self, texto: str = "") -> list[Cliente]:
        consulta = select(ClienteDB)
        if texto:
            consulta = consulta.where(
                ClienteDB.nombre.ilike(f"%{texto}%") | ClienteDB.documento.ilike(f"%{texto}%")
            )
        with Session(self._engine) as s:
            return [_cliente_a_entidad(f) for f in s.exec(consulta.order_by(ClienteDB.nombre)).all()]
