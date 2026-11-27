import pytest

from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_contado import RegistrarVentaContado
from domain.exceptions import ClienteInvalido, ClienteNoEncontrado, ProductoNoEncontrado, StockInsuficiente, VentaInvalida
from tests.fakes import RepoClientesEnMemoria, RepoProductosEnMemoria, RepoVentasEnMemoria
from tests.helpers import fabrica_clientes


@pytest.fixture
def escenario():
    productos, ventas, clientes = RepoProductosEnMemoria(), RepoVentasEnMemoria(), RepoClientesEnMemoria()
    alta = RegistrarProducto(productos)
    mouse = alta.ejecutar("accesorio", "Mouse", 50, 10, stock_minimo=2, caracteristicas="Inalámbrico")
    laptop = alta.ejecutar("laptop", "HP", 5000, 2)
    cel = alta.ejecutar("celular", "Galaxy", 2500, 3)
    venta = RegistrarVentaContado(productos, ventas, clientes)
    return venta, productos, ventas, fabrica_clientes(clientes)("Juan Pérez"), clientes, mouse, laptop, cel


def test_venta_descuenta_stock_y_calcula_total(escenario):
    venta, productos, ventas, juan, _, mouse, laptop, _ = escenario
    v = venta.ejecutar("ana", juan, [(mouse.id, 3), (laptop.id, 1)])
    assert v.total == 3 * 50 + 5000
    assert productos.obtener(mouse.id).stock == 7
    assert productos.obtener(laptop.id).stock == 1
    assert len(ventas.ventas) == 1 and v.vendedor == "ana"


def test_la_venta_guarda_los_datos_del_cliente(escenario):
    venta, _, _, juan, clientes, mouse, _, _ = escenario
    v = venta.ejecutar("ana", juan, [(mouse.id, 1)])
    c = clientes.obtener(juan)
    assert (v.cliente, v.cliente_id, v.cliente_documento, v.cliente_telefono) == (c.nombre, c.id, c.documento, c.telefono)
    assert v.numero_factura == "F-000001"


def test_la_venta_guarda_los_datos_de_cada_producto(escenario):
    venta, _, _, juan, _, mouse, laptop, _ = escenario
    v = venta.ejecutar("ana", juan, [(mouse.id, 2), (laptop.id, 1)])
    m, l = v.items
    assert (m.nombre, m.categoria, m.caracteristicas, m.cantidad, m.precio_unitario, m.subtotal) == (
        "Mouse", "accesorio", "Inalámbrico", 2, 50, 100)
    assert (l.nombre, l.categoria, l.precio_unitario) == ("HP", "laptop", 5000)


def test_el_celular_se_vende_por_unidades_sin_imei(escenario):
    venta, productos, _, juan, _, _, _, cel = escenario
    venta.ejecutar("ana", juan, [(cel.id, 2)])
    assert productos.obtener(cel.id).stock == 1


def test_la_venta_exige_un_cliente_registrado(escenario):
    venta, productos, ventas, _, _, mouse, _, _ = escenario
    with pytest.raises(ClienteNoEncontrado):
        venta.ejecutar("ana", 999, [(mouse.id, 1)])
    with pytest.raises(ClienteNoEncontrado):
        venta.ejecutar("ana", 0, [(mouse.id, 1)])
    assert productos.obtener(mouse.id).stock == 10 and ventas.ventas == []


def test_cliente_con_datos_incompletos_no_puede_comprar(escenario):
    from domain.entities.cliente import Cliente
    venta, productos, _, _, clientes, mouse, _, _ = escenario
    incompleto = clientes.guardar(Cliente("Luis", "555", "", "", ""))
    with pytest.raises(ClienteInvalido):
        venta.ejecutar("ana", incompleto.id, [(mouse.id, 1)])
    assert productos.obtener(mouse.id).stock == 10


def test_al_contado_no_se_exige_garante(escenario):
    from domain.entities.cliente import Cliente
    venta, _, _, _, clientes, mouse, _, _ = escenario
    sin_garante = clientes.guardar(Cliente("Luis", "555", "70000000"))
    assert venta.ejecutar("ana", sin_garante.id, [(mouse.id, 1)]).id is not None


def test_stock_insuficiente_no_modifica_nada(escenario):
    venta, productos, ventas, juan, _, mouse, laptop, _ = escenario
    with pytest.raises(StockInsuficiente):
        venta.ejecutar("ana", juan, [(mouse.id, 2), (laptop.id, 5)])
    assert productos.obtener(mouse.id).stock == 10  # la 1.ª línea no se aplicó
    assert ventas.ventas == []


def test_validaciones_basicas(escenario):
    venta, _, _, juan, _, mouse, _, _ = escenario
    with pytest.raises(ProductoNoEncontrado):
        venta.ejecutar("ana", juan, [(999, 1)])
    with pytest.raises(VentaInvalida):
        venta.ejecutar("ana", juan, [(mouse.id, 0)])
    with pytest.raises(VentaInvalida):
        venta.ejecutar("ana", juan, [])


def test_lineas_repetidas_se_agrupan_para_validar_stock(escenario):
    venta, productos, _, juan, _, mouse, _, _ = escenario
    with pytest.raises(StockInsuficiente):
        venta.ejecutar("ana", juan, [(mouse.id, 6), (mouse.id, 6)])  # 12 > 10
    assert productos.obtener(mouse.id).stock == 10
