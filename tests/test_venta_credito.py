from datetime import datetime

import pytest

from application.use_cases.registrar_pago_cuota import RegistrarPagoCuota
from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_credito import RegistrarVentaCredito
from domain.entities.venta import EstadoCuota, EstadoVenta, TipoVenta
from domain.entities.cliente import Cliente
from domain.exceptions import (
    ClienteInvalido, ClienteNoEncontrado, CuotaInvalida, StockInsuficiente, VentaInvalida,
)
from tests.fakes import RepoClientesEnMemoria, RepoProductosEnMemoria, RepoVentasEnMemoria
from tests.helpers import fabrica_clientes


def cid(credito, nombre: str) -> int:
    """Id de un cliente de prueba (con garante completo) registrado en el repositorio del caso de uso."""
    return fabrica_clientes(credito._clientes)(nombre)


@pytest.fixture
def escenario():
    productos, ventas = RepoProductosEnMemoria(), RepoVentasEnMemoria()
    laptop = RegistrarProducto(productos).ejecutar("laptop", "HP", 1000, 3, caracteristicas="Core i5")
    credito = RegistrarVentaCredito(productos, ventas, RepoClientesEnMemoria())
    pago = RegistrarPagoCuota(ventas)
    return credito, pago, productos, ventas, laptop


def test_plan_de_cuotas_aplica_interes_simple_y_arranca_pendiente(escenario):
    # Precio 1000, 3 cuotas: interés simple 2% mensual sobre el precio original => 1000 * (1 + 0.02*3) = 1060
    credito, _, productos, _, laptop = escenario
    v = credito.ejecutar("ana", cid(credito, "Juan Pérez"), [(laptop.id, 1)], n_cuotas=3)
    assert v.tipo is TipoVenta.CREDITO and v.estado is EstadoVenta.PENDIENTE
    assert [c.numero for c in v.cuotas] == [1, 2, 3]
    assert sum(c.monto for c in v.cuotas) == pytest.approx(1060.0)
    assert v.cuotas[0].monto == 353.33 and v.cuotas[2].monto == 353.34  # la última absorbe el redondeo
    assert v.saldo_pendiente == 1060.0
    assert v.monto_financiado == 1060.0
    assert productos.obtener(laptop.id).stock == 2  # el crédito también descuenta stock


def test_cotizar_plazos_no_persiste_nada(escenario):
    credito, _, productos, ventas, laptop = escenario
    from domain.entities.venta import Venta

    simulada = Venta(vendedor="ana", tipo=TipoVenta.CREDITO)
    simulada.items.append(__import__("domain.entities.venta", fromlist=["ItemVenta"]).ItemVenta(laptop.id, 1, laptop.precio))
    cotizaciones = simulada.cotizar_plazos([3, 6, 12])
    assert [c.n_cuotas for c in cotizaciones] == [3, 6, 12]
    assert cotizaciones[0].interes_total == 60.0 and cotizaciones[0].total_a_pagar == 1060.0
    assert cotizaciones[1].interes_total == 120.0 and cotizaciones[1].total_a_pagar == 1120.0
    assert cotizaciones[2].interes_total == 240.0 and cotizaciones[2].total_a_pagar == 1240.0
    assert cotizaciones[2].monto_cuota == round(1240.0 / 12, 2)
    assert productos.obtener(laptop.id).stock == 3 and ventas.ventas == []  # no se tocó nada


@pytest.mark.parametrize("n", [0, 1, 25])
def test_numero_de_cuotas_fuera_de_rango(escenario, n):
    credito, _, productos, ventas, laptop = escenario
    with pytest.raises(VentaInvalida):
        credito.ejecutar("ana", cid(credito, "Juan"), [(laptop.id, 1)], n_cuotas=n)
    assert productos.obtener(laptop.id).stock == 3 and ventas.ventas == []


def test_requiere_un_cliente_registrado(escenario):
    credito, _, productos, _, laptop = escenario
    with pytest.raises(ClienteNoEncontrado):
        credito.ejecutar("ana", 999, [(laptop.id, 1)], n_cuotas=3)
    assert productos.obtener(laptop.id).stock == 3


def test_cliente_sin_garante_no_recibe_credito(escenario):
    credito, _, productos, _, laptop = escenario
    sin_garante = credito._clientes.guardar(Cliente("Luis", "555", "70000000", "", ""))
    with pytest.raises(ClienteInvalido) as error:
        credito.ejecutar("ana", sin_garante.id, [(laptop.id, 1)], n_cuotas=3)
    assert set(error.value.campos) == {"garante_nombre", "garante_telefono"}
    assert productos.obtener(laptop.id).stock == 3


def test_la_venta_guarda_el_cliente_el_garante_y_el_producto(escenario):
    credito, _, _, _, laptop = escenario
    v = credito.ejecutar("ana", cid(credito, "Juan Pérez"), [(laptop.id, 1)], n_cuotas=2)
    assert v.cliente == "Juan Pérez" and v.cliente_id is not None
    assert v.cliente_documento and v.cliente_telefono == "70000000"
    assert (v.garante_nombre, v.garante_telefono) == ("Garante de Juan Pérez", "71111111")
    assert (v.items[0].nombre, v.items[0].caracteristicas) == ("HP", "Core i5")


def test_stock_insuficiente_en_credito(escenario):
    credito, _, _, _, laptop = escenario
    with pytest.raises(StockInsuficiente):
        credito.ejecutar("ana", cid(credito, "Juan"), [(laptop.id, 9)], n_cuotas=3)


def test_pagos_cambian_el_estado_en_orden(escenario):
    # Precio 1000, 2 cuotas: total con interés = 1000 * (1 + 0.02*2) = 1040 -> 520 c/u
    credito, pago, _, _, laptop = escenario
    v = credito.ejecutar("ana", cid(credito, "Juan"), [(laptop.id, 1)], n_cuotas=2)

    with pytest.raises(CuotaInvalida):          # no se puede saltar la cuota 1
        pago.ejecutar(v.id, 2)

    v = pago.ejecutar(v.id, 1)
    assert v.estado is EstadoVenta.EN_PAGO and v.saldo_pendiente == 520.0
    assert v.cuotas[0].estado is EstadoCuota.PAGADA and isinstance(v.cuotas[0].fecha_pago, datetime)

    with pytest.raises(CuotaInvalida):          # ya pagada
        pago.ejecutar(v.id, 1)

    v = pago.ejecutar(v.id, 2)
    assert v.estado is EstadoVenta.PAGADA and v.saldo_pendiente == 0


def test_pago_de_cuota_inexistente_o_venta_inexistente(escenario):
    credito, pago, _, _, laptop = escenario
    v = credito.ejecutar("ana", cid(credito, "Juan"), [(laptop.id, 1)], n_cuotas=2)
    with pytest.raises(CuotaInvalida):
        pago.ejecutar(v.id, 9)
    with pytest.raises(VentaInvalida):
        pago.ejecutar(999, 1)
