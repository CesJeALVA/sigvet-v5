"""Estado de mora derivado de la fecha de vencimiento (no se marca a mano)."""
from datetime import date, timedelta

import pytest

from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_credito import RegistrarVentaCredito
from domain.entities.cliente import Cliente
from domain.entities.venta import ItemVenta, TipoVenta, Venta
from domain.exceptions import ClienteEnMora
from domain.value_objects.nombre_cliente import normalizar_nombre
from tests.fakes import RepoClientesEnMemoria, RepoProductosEnMemoria, RepoVentasEnMemoria
from tests.helpers import fabrica_clientes


@pytest.fixture
def mundo():
    productos, ventas = RepoProductosEnMemoria(), RepoVentasEnMemoria()
    clientes = RepoClientesEnMemoria()
    alta = RegistrarProducto(productos)
    credito = RegistrarVentaCredito(productos, ventas, clientes)
    laptop = alta.ejecutar("laptop", "HP", 1000, 5)
    return dict(
        productos=productos, ventas=ventas, credito=credito, laptop=laptop,
        clientes=clientes, cli=fabrica_clientes(clientes),
    )


def _vencer(mundo, venta, dias=10):
    """Simula el paso del tiempo cambiando la fecha de vencimiento de la cuota 1."""
    venta.cuotas[0].vencimiento = date.today() - timedelta(days=dias)
    mundo["ventas"].guardar(venta)


def test_cuota_no_vencida_no_esta_en_mora(mundo):
    v = mundo["credito"].ejecutar("ana", mundo["cli"]("Juan"), [(mundo["laptop"].id, 1)], n_cuotas=2)
    assert not v.cuotas[0].en_mora() and not v.tiene_mora


def test_cuota_vencida_sin_pagar_esta_en_mora(mundo):
    v = mundo["credito"].ejecutar("ana", mundo["cli"]("Juan"), [(mundo["laptop"].id, 1)], n_cuotas=2)
    en_el_futuro = v.cuotas[0].vencimiento + timedelta(days=5)
    assert v.cuotas[0].en_mora(hoy=en_el_futuro)
    assert v.cuotas[0].dias_mora(hoy=en_el_futuro) == 5


def test_cuota_pagada_nunca_esta_en_mora(mundo):
    v = mundo["credito"].ejecutar("ana", mundo["cli"]("Juan"), [(mundo["laptop"].id, 1)], n_cuotas=2)
    v.cuotas[0].estado = v.cuotas[0].estado.PAGADA
    lejos = v.cuotas[0].vencimiento + timedelta(days=100)
    assert not v.cuotas[0].en_mora(hoy=lejos)


def test_cliente_con_mora_no_puede_recibir_credito_nuevo(mundo):
    juan = mundo["cli"]("Juan Pérez")
    v1 = mundo["credito"].ejecutar("ana", juan, [(mundo["laptop"].id, 1)], n_cuotas=2)
    _vencer(mundo, v1)

    with pytest.raises(ClienteEnMora):
        mundo["credito"].ejecutar("ana", juan, [(mundo["laptop"].id, 1)], n_cuotas=3)
    assert mundo["productos"].obtener(mundo["laptop"].id).stock == 4  # la venta rechazada no descontó stock


def test_otro_cliente_sin_mora_si_puede(mundo):
    v1 = mundo["credito"].ejecutar("ana", mundo["cli"]("Juan Pérez"), [(mundo["laptop"].id, 1)], n_cuotas=2)
    _vencer(mundo, v1)

    v2 = mundo["credito"].ejecutar("ana", mundo["cli"]("María Quispe"), [(mundo["laptop"].id, 1)], n_cuotas=2)
    assert v2.id is not None


def test_la_mora_es_del_cliente_no_del_nombre(mundo):
    """Dos personas con el mismo nombre pero distinto CI son clientes distintos."""
    juan_a = mundo["clientes"].guardar(Cliente("Juan Pérez", "111", "70000000", "Garante A", "71111111"))
    juan_b = mundo["clientes"].guardar(Cliente("Juan Pérez", "222", "70000000", "Garante B", "72222222"))
    v1 = mundo["credito"].ejecutar("ana", juan_a.id, [(mundo["laptop"].id, 1)], n_cuotas=2)
    _vencer(mundo, v1)

    with pytest.raises(ClienteEnMora):
        mundo["credito"].ejecutar("ana", juan_a.id, [(mundo["laptop"].id, 1)], n_cuotas=2)
    assert mundo["credito"].ejecutar("ana", juan_b.id, [(mundo["laptop"].id, 1)], n_cuotas=2).id is not None


@pytest.mark.parametrize("nombre", ["juan perez", "JUAN PÉREZ", "  Juan   Pérez ", "Juan Perez"])
def test_venta_antigua_sin_cliente_id_sigue_bloqueando_por_nombre(mundo, nombre):
    """Las ventas de una versión anterior solo guardaban el nombre: su mora no se pierde."""
    antigua = Venta(vendedor="ana", tipo=TipoVenta.CREDITO, cliente="Juan Pérez")
    antigua.items.append(ItemVenta(mundo["laptop"].id, 1, 1000))
    antigua.generar_plan(2)
    mundo["ventas"].guardar(antigua)
    _vencer(mundo, antigua)

    cliente = mundo["clientes"].guardar(Cliente(nombre, "999", "70000000", "Garante", "71111111"))
    with pytest.raises(ClienteEnMora):
        mundo["credito"].ejecutar("ana", cliente.id, [(mundo["laptop"].id, 1)], n_cuotas=2)


def test_normalizar_nombre():
    assert normalizar_nombre("  José   PÉREZ ") == "jose perez"
