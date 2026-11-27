"""Factura de una venta: comprobante en pantalla y PDF."""
import pytest

from application.use_cases.generar_factura import GenerarFactura
from application.use_cases.obtener_comprobante import ObtenerComprobante
from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_contado import RegistrarVentaContado
from application.use_cases.registrar_venta_credito import RegistrarVentaCredito
from domain.entities.tienda import DatosTienda
from domain.entities.venta import ItemVenta, TipoVenta, Venta
from domain.exceptions import VentaInvalida
from infrastructure.adapters.factura_pdf import FacturaPDF
from tests.fakes import RepoClientesEnMemoria, RepoProductosEnMemoria, RepoVentasEnMemoria
from tests.helpers import fabrica_clientes


@pytest.fixture
def m():
    productos, ventas, clientes = RepoProductosEnMemoria(), RepoVentasEnMemoria(), RepoClientesEnMemoria()
    comprobante = ObtenerComprobante(ventas, productos, clientes)
    return dict(
        productos=productos, ventas=ventas, clientes=clientes, cli=fabrica_clientes(clientes),
        alta=RegistrarProducto(productos),
        contado=RegistrarVentaContado(productos, ventas, clientes),
        credito=RegistrarVentaCredito(productos, ventas, clientes),
        comprobante=comprobante,
        factura=GenerarFactura(comprobante, FacturaPDF(), DatosTienda(nombre="Mi Tienda", nit="123456")),
    )


def test_comprobante_de_venta_al_contado(m):
    mouse = m["alta"].ejecutar("accesorio", "Mouse", 80, 5, caracteristicas="Inalámbrico")
    venta = m["contado"].ejecutar("ana", m["cli"]("Juan Pérez"), [(mouse.id, 2)])
    c = m["comprobante"].ejecutar(venta.id)
    assert [(i.nombre, i.cantidad, i.precio_unitario, i.subtotal, i.caracteristicas) for i in c.items] == [
        ("Mouse", 2, 80, 160, "Inalámbrico")]
    assert c.total == 160 and c.cliente == "Juan Pérez" and c.cliente_documento


def test_comprobante_de_credito_incluye_cliente_garante_y_plan(m):
    cel = m["alta"].ejecutar("celular", "Galaxy A15", 1800, 2)
    venta = m["credito"].ejecutar("ana", m["cli"]("Juan Pérez"), [(cel.id, 1)], n_cuotas=2)
    c = m["comprobante"].ejecutar(venta.id)
    assert c.cliente == "Juan Pérez" and c.garante_nombre == "Garante de Juan Pérez"
    assert len(c.cuotas) == 2 and c.total_a_pagar == 1872


def test_comprobante_de_venta_inexistente(m):
    with pytest.raises(VentaInvalida):
        m["comprobante"].ejecutar(99)


def test_una_venta_antigua_se_completa_con_el_catalogo_y_los_clientes(m):
    """Las ventas de versiones anteriores no traían copia de los datos: se muestran con lo que hay hoy."""
    mouse = m["alta"].ejecutar("accesorio", "Mouse", 80, 5, caracteristicas="Inalámbrico")
    juan = m["clientes"].obtener(m["cli"]("Juan Pérez"))
    antigua = Venta(vendedor="ana", tipo=TipoVenta.CONTADO, cliente="Juan Pérez", cliente_id=juan.id)
    antigua.items.append(ItemVenta(mouse.id, 1, 80))
    m["ventas"].guardar(antigua)
    c = m["comprobante"].ejecutar(antigua.id)
    assert c.items[0].nombre == "Mouse" and c.items[0].caracteristicas == "Inalámbrico"
    assert c.cliente_documento == juan.documento


def test_la_factura_en_pdf(m):
    cel = m["alta"].ejecutar("celular", "Galaxy A15 ñandú", 1800, 2, caracteristicas="128 GB\n<b>5000</b> mAh & más")
    contado = m["contado"].ejecutar("ana", m["cli"]("José Núñez"), [(cel.id, 1)])
    credito = m["credito"].ejecutar("ana", m["cli"]("María Quispe"), [(cel.id, 1)], n_cuotas=3)
    for venta in (contado, credito):
        pdf = m["factura"].ejecutar(venta.id)
        assert pdf.startswith(b"%PDF") and len(pdf) > 1500


def test_numero_de_factura(m):
    mouse = m["alta"].ejecutar("accesorio", "Mouse", 80, 5)
    venta = m["contado"].ejecutar("ana", m["cli"]("Juan"), [(mouse.id, 1)])
    assert venta.numero_factura == "F-000001"
    assert Venta(vendedor="x", tipo=TipoVenta.CONTADO).numero_factura == "F-------"
