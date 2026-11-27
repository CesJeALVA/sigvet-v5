"""Prueba de integración: casos de uso + repositorios SQLite reales."""
from datetime import date, timedelta

import pytest

from bootstrap import crear_servicios
from domain.entities.venta import ItemVenta, TipoVenta, Venta
from domain.exceptions import ClienteDuplicado, ClienteEnMora, ClienteInvalido, StockInsuficiente


@pytest.fixture
def s():
    return crear_servicios("sqlite://")  # base en memoria


def nuevo_cliente(s, nombre="Juan Pérez", documento="1234567"):
    return s.registrar_cliente.ejecutar(nombre, documento, "70000000", f"Garante de {nombre}", "71111111")


def cliente_sin_garante(s, nombre="Luis Soto", documento="555"):
    return s.registrar_cliente.ejecutar(nombre, documento, "70000000")


def test_flujo_completo(s):
    mouse = s.registrar_producto.ejecutar("accesorio", "Mouse Logitech", 80, 5, stock_minimo=1)
    cel = s.registrar_producto.ejecutar("celular", "Galaxy A15", 1800, 1)

    assert {p.nombre for p in s.consultar_catalogo.ejecutar()} == {"Mouse Logitech", "Galaxy A15"}
    assert [p.nombre for p in s.consultar_catalogo.ejecutar(categoria="celular")] == ["Galaxy A15"]
    assert [p.nombre for p in s.consultar_catalogo.ejecutar(texto="logi")] == ["Mouse Logitech"]

    venta = s.registrar_venta_contado.ejecutar("ana", cliente_sin_garante(s).id, [(mouse.id, 2), (cel.id, 1)])
    assert venta.id is not None and venta.total == 2 * 80 + 1800

    disponibles = [p.nombre for p in s.consultar_catalogo.ejecutar(solo_disponibles=True)]
    assert disponibles == ["Mouse Logitech"]  # el celular se agotó
    with pytest.raises(StockInsuficiente):
        s.registrar_venta_contado.ejecutar("ana", cliente_sin_garante(s, "Otro", "556").id, [(mouse.id, 4)])


def test_compatibilidad_persistida(s):
    cpu = s.registrar_producto.ejecutar("componente", "Ryzen 5", 1200, 3, atributos={"tipo": "procesador", "socket": "AM4"})
    placa = s.registrar_producto.ejecutar("componente", "Z790", 1500, 3, atributos={"tipo": "placa_madre", "socket": "LGA1700", "tipo_memoria": "DDR5"})
    r = s.verificar_compatibilidad.ejecutar([cpu.id, placa.id])
    assert not r.compatible


def test_credito_pagos_y_dashboard_en_sqlite(s):
    # Precio 1000, 3 cuotas: total con interés = 1000 * (1 + 0.02*3) = 1060.
    laptop = s.registrar_producto.ejecutar("laptop", "HP", 1000, 3, stock_minimo=1)
    venta = s.registrar_venta_credito.ejecutar("vendedor", nuevo_cliente(s).id, [(laptop.id, 1)], n_cuotas=3)
    assert venta.id and len(venta.cuotas) == 3 and venta.monto_financiado == 1060.0

    s.registrar_pago_cuota.ejecutar(venta.id, 1)
    guardada = s.consultar_ventas.ejecutar(tipo="credito")[0]      # releída desde SQLite
    assert guardada.cliente == "Juan Pérez" and guardada.cliente_id and guardada.estado.value == "EN_PAGO"
    assert guardada.cuotas[0].estado.value == "pagada" and guardada.cuotas[0].fecha_pago is not None
    assert len(s.consultar_ventas.ejecutar(solo_pendientes=True)) == 1

    d = s.obtener_dashboard.ejecutar()
    assert d.cantidad_ventas == 1 and d.monto_credito == 1060.0
    assert d.saldo_por_cobrar == pytest.approx(1060.0 - guardada.cuotas[0].monto)
    assert d.top_productos == [("HP", 1)]


def test_usuarios_demo_sembrados_y_login(s):
    assert {u.username for u in s.listar_usuarios.ejecutar()} == {"admin", "encargado", "vendedor"}
    assert s.autenticar.ejecutar("admin", "admin123").rol.value == "administrador"
    s.registrar_usuario.ejecutar("nuevo", "clave123", "vendedor")
    assert s.autenticar.ejecutar("nuevo", "clave123").username == "nuevo"


def test_caracteristicas_e_imagen_se_persisten_en_sqlite(s):
    s.registrar_producto.ejecutar(
        "laptop", "HP Pavilion", 4500, 2,
        caracteristicas="Core i5, 8GB RAM, 512GB SSD", imagen="hp_pavilion.jpg",
    )
    guardado = s.consultar_catalogo.ejecutar(texto="HP")[0]
    assert guardado.caracteristicas == "Core i5, 8GB RAM, 512GB SSD"
    assert guardado.imagen == "hp_pavilion.jpg"


def test_stock_bajo_en_sqlite(s):
    s.registrar_producto.ejecutar("accesorio", "Mouse", 50, 2, stock_minimo=5)
    assert [p.nombre for p in s.consultar_stock_bajo.ejecutar()] == ["Mouse"]


def test_mora_bloquea_nuevo_credito_via_sqlite(s):
    laptop = s.registrar_producto.ejecutar("laptop", "HP", 1000, 5)
    juan = nuevo_cliente(s)
    venta = s.registrar_venta_credito.ejecutar("vendedor", juan.id, [(laptop.id, 1)], n_cuotas=2)
    assert s.obtener_dashboard.ejecutar().creditos_en_mora == 0  # la cuota todavía no vence

    # Simula el paso del tiempo: fuerza el vencimiento de la cuota 1 al pasado y lo persiste.
    venta.cuotas[0].vencimiento = date.today() - timedelta(days=5)
    s.consultar_ventas._ventas.guardar(venta)

    d = s.obtener_dashboard.ejecutar()
    assert d.creditos_en_mora == 1 and d.monto_en_mora == venta.cuotas[0].monto

    with pytest.raises(ClienteEnMora):
        s.registrar_venta_credito.ejecutar("vendedor", juan.id, [(laptop.id, 1)], n_cuotas=2)


def test_venta_antigua_sin_cliente_id_sigue_bloqueando_por_nombre_sqlite(s):
    """Una venta de la versión anterior (solo con nombre) conserva su mora; `_` y `%` no actúan como comodines."""
    laptop = s.registrar_producto.ejecutar("laptop", "HP", 1000, 5)
    antigua = Venta(vendedor="ana", tipo=TipoVenta.CREDITO, cliente="Marco Rojas")
    antigua.items.append(ItemVenta(laptop.id, 1, 1000))
    antigua.generar_plan(2)
    antigua.cuotas[0].vencimiento = date.today() - timedelta(days=10)
    s.registrar_pago_cuota._ventas.guardar(antigua)

    otros = [nuevo_cliente(s, n, f"90{i}") for i, n in enumerate(["Marco_Rojas", "Marc%", "%"])]
    for otro in otros:
        assert s.registrar_venta_credito.ejecutar("ana", otro.id, [(laptop.id, 1)], 2).id is not None
    marco = nuevo_cliente(s, "márco  ROJAS", "777")
    with pytest.raises(ClienteEnMora):
        s.registrar_venta_credito.ejecutar("ana", marco.id, [(laptop.id, 1)], 2)


def test_clientes_en_sqlite(s):
    ana = nuevo_cliente(s, "Ana Mamani", "7654321 cb")
    assert ana.id and ana.documento == "7654321CB"                       # documento normalizado
    with pytest.raises(ClienteDuplicado):
        nuevo_cliente(s, "Otra Ana", "7654321CB")                        # el CI es único
    assert s.registrar_cliente.ejecutar("Luis", "555", "7000").garante_nombre == ""   # el garante es opcional
    with pytest.raises(ClienteInvalido):
        s.registrar_cliente.ejecutar("Sin teléfono", "556", "")
    assert [c.nombre for c in s.listar_clientes.ejecutar("mamani")] == ["Ana Mamani"]
    assert [c.nombre for c in s.listar_clientes.ejecutar("76543")] == ["Ana Mamani"]


def test_venta_guarda_cliente_y_producto_y_resiste_cambios_del_catalogo(s):
    mouse = s.registrar_producto.ejecutar("accesorio", "Mouse", 80, 5, caracteristicas="Inalámbrico")
    juan = nuevo_cliente(s)
    venta = s.registrar_venta_contado.ejecutar("ana", juan.id, [(mouse.id, 2)])

    s.actualizar_producto.ejecutar(mouse.id, "Mouse Gamer", 150, 3, 0, {}, "RGB", None)   # el admin edita el catálogo
    c = s.obtener_comprobante.ejecutar(venta.id)                                           # releída desde SQLite
    assert (c.cliente, c.cliente_documento, c.cliente_telefono) == ("Juan Pérez", "1234567", "70000000")
    assert [(i.nombre, i.categoria, i.caracteristicas, i.precio_unitario) for i in c.items] == [
        ("Mouse", "accesorio", "Inalámbrico", 80)]
    assert c.total == 160 and c.numero_factura == f"F-{venta.id:06d}"
    assert s.consultar_catalogo.obtener(mouse.id).precio == 150


def test_comprobante_de_credito_y_factura_pdf_en_sqlite(s):
    cel = s.registrar_producto.ejecutar("celular", "Galaxy A15", 1800, 2)
    juan = nuevo_cliente(s)
    venta = s.registrar_venta_credito.ejecutar("vendedor", juan.id, [(cel.id, 1)], n_cuotas=2)

    c = s.obtener_comprobante.ejecutar(venta.id)
    assert c.id == venta.id and c.garante_nombre == "Garante de Juan Pérez" and len(c.cuotas) == 2
    assert s.generar_factura.ejecutar(venta.id).startswith(b"%PDF")


def test_credito_exige_garante_pero_el_contado_no(s):
    mouse = s.registrar_producto.ejecutar("accesorio", "Mouse", 80, 5)
    luis = cliente_sin_garante(s)
    assert s.registrar_venta_contado.ejecutar("ana", luis.id, [(mouse.id, 1)]).id is not None
    with pytest.raises(ClienteInvalido):
        s.registrar_venta_credito.ejecutar("ana", luis.id, [(mouse.id, 1)], n_cuotas=2)


def test_edicion_de_componente_persiste_especificaciones(s):
    cpu = s.registrar_producto.ejecutar("componente", "Ryzen", 1200, 3, atributos={"tipo": "procesador", "socket": "AM4"})
    s.actualizar_producto.ejecutar(cpu.id, "Ryzen 5", 1300, 3, 1, {"tipo": "procesador", "socket": "AM5", "consumo_w": 105}, "", None)
    g = s.consultar_catalogo.obtener(cpu.id)
    assert g.precio == 1300 and g.atributos == {"tipo": "procesador", "socket": "AM5", "consumo_w": 105}
