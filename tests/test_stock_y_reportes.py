from datetime import date, timedelta

import pytest

from application.use_cases.consultar_stock_bajo import ConsultarStockBajo
from application.use_cases.consultar_ventas import ConsultarVentas
from application.use_cases.obtener_dashboard import ObtenerDashboard
from application.use_cases.registrar_pago_cuota import RegistrarPagoCuota
from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_contado import RegistrarVentaContado
from application.use_cases.registrar_venta_credito import RegistrarVentaCredito
from tests.fakes import RepoClientesEnMemoria, RepoProductosEnMemoria, RepoVentasEnMemoria
from tests.helpers import fabrica_clientes


@pytest.fixture
def mundo():
    productos, ventas, clientes = RepoProductosEnMemoria(), RepoVentasEnMemoria(), RepoClientesEnMemoria()
    alta = RegistrarProducto(productos)
    return dict(
        cli=fabrica_clientes(clientes), productos=productos, ventas=ventas, alta=alta,
        contado=RegistrarVentaContado(productos, ventas, clientes),
        credito=RegistrarVentaCredito(productos, ventas, clientes),
        pago=RegistrarPagoCuota(ventas),
    )


def test_stock_bajo_ordenado_por_urgencia(mundo):
    alta = mundo["alta"]
    ok = alta.ejecutar("accesorio", "Teclado", 100, 20, stock_minimo=5)           # no es bajo
    poco = alta.ejecutar("accesorio", "Mouse", 50, 3, stock_minimo=5)              # urgencia -2
    agotado = alta.ejecutar("accesorio", "Cable", 10, 0, stock_minimo=5)           # urgencia -5
    limite = alta.ejecutar("accesorio", "Hub", 80, 5, stock_minimo=5)              # urgencia 0
    cel = alta.ejecutar("celular", "Galaxy", 2000, 5, stock_minimo=2)              # 5 > 2: no es bajo

    nombres = [p.nombre for p in ConsultarStockBajo(mundo["productos"]).ejecutar()]
    assert nombres == ["Cable", "Mouse", "Hub"]  # sin Teclado ni el celular
    mundo["contado"].ejecutar("ana", mundo["cli"]("Juan"), [(cel.id, 4)])           # vender celulares baja su stock...
    nombres = [p.nombre for p in ConsultarStockBajo(mundo["productos"]).ejecutar()]
    assert nombres == ["Cable", "Mouse", "Galaxy", "Hub"]                          # ...y también genera la alerta


def test_consultar_ventas_filtros(mundo):
    alta = mundo["alta"]
    p = alta.ejecutar("accesorio", "Mouse", 50, 50)
    mundo["contado"].ejecutar("ana", mundo["cli"]("Cliente"), [(p.id, 1)])
    mundo["credito"].ejecutar("beto", mundo["cli"]("Cliente"), [(p.id, 2)], n_cuotas=2)
    consulta = ConsultarVentas(mundo["ventas"])

    assert len(consulta.ejecutar()) == 2
    assert [v.vendedor for v in consulta.ejecutar(vendedor="ana")] == ["ana"]
    assert [v.vendedor for v in consulta.ejecutar(tipo="credito")] == ["beto"]
    hoy = date.today()
    assert len(consulta.ejecutar(desde=hoy, hasta=hoy)) == 2
    assert consulta.ejecutar(desde=hoy + timedelta(days=1)) == []
    assert [v.vendedor for v in consulta.ejecutar(solo_pendientes=True)] == ["beto"]


def test_dashboard(mundo):
    # Crédito: 1000 a 2 cuotas con 2% mensual simple = 1040 (520 por cuota).
    alta = mundo["alta"]
    mouse = alta.ejecutar("accesorio", "Mouse", 50, 100, stock_minimo=1)
    laptop = alta.ejecutar("laptop", "HP", 1000, 10, stock_minimo=2)
    mundo["contado"].ejecutar("ana", mundo["cli"]("Cliente"), [(mouse.id, 4)])        # 200 contado
    v = mundo["credito"].ejecutar("beto", mundo["cli"]("Cliente"), [(laptop.id, 1)], n_cuotas=2)    # 1040 crédito
    mundo["pago"].ejecutar(v.id, 1)                                                    # quedan 520

    d = ObtenerDashboard(mundo["productos"], mundo["ventas"]).ejecutar()
    assert d.cantidad_ventas == 2
    assert (d.monto_total, d.monto_contado, d.monto_credito) == (1240.0, 200.0, 1040.0)
    assert d.creditos_pendientes == 1 and d.saldo_por_cobrar == 520.0
    assert d.top_productos[0] == ("Mouse", 4)
    assert d.ventas_por_vendedor[0] == ("beto", 1040.0)
    assert d.productos_stock_bajo == 0


def test_dashboard_vacio(mundo):
    d = ObtenerDashboard(mundo["productos"], mundo["ventas"]).ejecutar()
    assert d.cantidad_ventas == 0 and d.monto_total == 0 and d.top_productos == []
