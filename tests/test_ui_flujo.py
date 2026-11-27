"""Flujo de punta a punta por la interfaz: encargado → vendedor → administrador."""
import asyncio

from nicegui import ui
from nicegui.testing import User


async def entrar(user: User, usuario: str, clave: str):
    await user.open("/login")
    user.find("Usuario").type(usuario)
    user.find("Contraseña").type(clave)
    user.find("Entrar").click()
    await user.should_see("Salir")   # espera a que termine la navegación posterior al login


def filas(user: User) -> list[dict]:
    """Filas de todas las tablas de la pantalla (los datos de ui.table viajan como propiedades, no como texto)."""
    return [fila for tabla in user.find(kind=ui.table).elements for fila in tabla.rows]


async def salir(user: User):
    user.find("Salir").click()
    await user.should_see("Entrar")


async def elegir(user: User, etiqueta_select: str, opcion: str):
    """Abre un select (por su etiqueta) y elige una opción por su texto exacto.
    La pausa deja que NiceGUI procese el refresco de la pantalla tras el cambio."""
    user.find(kind=ui.select, content=etiqueta_select).click()
    user.find(opcion).click()
    await asyncio.sleep(0.1)


async def test_flujo_completo(user: User):
    # ---------- Encargado: registra productos (RF-01, RF-04) ----------
    await entrar(user, "encargado", "encargado123")
    await user.open("/productos/nuevo")
    user.find("Nombre").type("Mouse Logitech")
    user.find("Precio (Bs)").type("80")
    user.find("Stock inicial").clear().type("5")
    user.find("Stock mínimo").clear().type("4")
    user.find("Guardar producto").click()
    assert user.notify.contains("Producto registrado.")

    await elegir(user, "Categoría", "Celular")
    user.find("Nombre").clear().type("Galaxy A15")
    user.find("Precio (Bs)").clear().type("1800")
    user.find("Stock inicial").clear().type("1")
    user.find("Guardar producto").click()
    assert user.notify.contains("Producto registrado.")

    user.find("Nombre").clear().type("Sin precio")                 # falta el precio: no se registra
    user.find("Guardar producto").click()
    assert user.notify.contains("Complete nombre y precio.")

    await user.open("/catalogo")
    await user.should_see("Catálogo de productos")  # el catálogo se muestra como tarjetas, no como tabla
    await user.should_see("Mouse Logitech")
    await user.should_see("Galaxy A15")
    await salir(user)

    # ---------- Vendedor: contado y crédito (RF-05, RF-06, RF-07) ----------
    await entrar(user, "vendedor", "vendedor123")
    # Toda venta se registra a nombre de un cliente: primero se registra al cliente (el garante solo es para crédito).
    await user.open("/clientes")
    user.find("Guardar cliente").click()                       # vacío: se rechaza y se pide completar
    assert user.notify.contains("Datos incompletos del cliente o garante")
    user.find("Nombre del cliente").type("Juan Pérez")
    user.find("Documento de identidad (CI)").type("1234567")
    user.find("Teléfono del cliente").type("70000000")
    user.find("Nombre del garante").type("Pedro Pérez")
    user.find("Teléfono del garante").type("71111111")
    user.find("Guardar cliente").click()
    assert user.notify.contains("Cliente registrado.")

    await user.open("/ventas/nueva")
    await elegir(user, "Producto", "Mouse Logitech · Bs 80.00 · stock 5")
    user.find("Cantidad").clear().type("2")
    user.find("Agregar").click()
    await user.should_see("2 × Mouse Logitech")
    user.find("Confirmar venta").click()                       # sin cliente: no se puede registrar
    assert user.notify.contains("Elija un cliente registrado")
    await elegir(user, "Cliente", "Juan Pérez · CI 1234567")
    user.find("Confirmar venta").click()
    assert user.notify.contains("registrada por Bs 160.00")
    await user.should_see("Factura F-000001")                  # la factura se genera al registrar la venta
    await user.should_see("Descargar PDF")

    await user.open("/ventas/nueva")
    await elegir(user, "Producto", "Galaxy A15 · Bs 1,800.00 · stock 1")
    user.find("Cantidad").clear().type("1")
    user.find("Agregar").click()
    user.find("Crédito").click()
    await elegir(user, "Cliente", "Juan Pérez · CI 1234567")
    await user.should_see("Garante: Pedro Pérez")
    user.find("Número de cuotas (2 a 24)").clear().type("2")

    # Cotización previa: 1800 a 2 meses con 2% mensual simple = 1872 (72 de interés).
    # Las celdas de ui.table viajan como datos, no como texto -> se leen con filas(), no con should_see.
    user.find("Cotizar plazos").click()
    cotizacion_2_meses = next(f for f in filas(user) if f.get("plazo") == "2 meses")
    assert cotizacion_2_meses == {"plazo": "2 meses", "cuota": "Bs 936.00", "total": "Bs 1,872.00", "interes": "Bs 72.00"}

    user.find("Confirmar venta").click()
    assert user.notify.contains("registrada por Bs 1,872.00")
    await user.should_see("Factura F-000002")                   # factura de la venta a crédito, con su plan de pagos
    await user.should_see("Total a pagar")
    await user.should_see("Garante: Pedro Pérez")

    await user.open("/ventas/creditos")
    await user.should_see("Juan Pérez")
    user.find("Cobrar cuota 1").click()
    assert user.notify.contains("Cuota 1 cobrada.")
    await salir(user)

    # ---------- Encargado: stock bajo (RF-08) ----------
    await entrar(user, "encargado", "encargado123")
    await user.open("/stock-bajo")
    await user.should_see("Alertas de stock bajo")
    nombres = {f["nombre"] for f in filas(user)}
    assert "Mouse Logitech" in nombres             # quedan 3, mínimo 4
    assert "Galaxy A15" in nombres                 # el celular también se repone: quedó en 0
    await salir(user)

    # ---------- Administrador: dashboard y usuarios (RF-09, RF-10) ----------
    await entrar(user, "admin", "admin123")
    # Total: 160 (mouse contado) + 1872 (celular a crédito, con interés) = 2032
    await user.should_see("Bs 2,032.00")            # monto total vendido
    await user.should_see("Bs 936.00")              # saldo por cobrar (1872 - cuota 1 de 936 ya cobrada)
    assert {f["vendedor"] for f in filas(user) if "vendedor" in f} == {"vendedor"}   # historial de ventas

    await user.open("/usuarios")
    user.find(kind=ui.input, content="Usuario").type("maria")   # "Usuario" también aparece en el menú
    user.find(kind=ui.input, content="Nombre").type("María Quispe")
    user.find(kind=ui.input, content="Contraseña").type("clave123")
    user.find("Crear").click()
    assert user.notify.contains("Usuario creado.")
    await asyncio.sleep(0.1)                       # deja que la tabla se refresque
    assert "María Quispe" in {f["nombre"] for f in filas(user)}
    await salir(user)

    await entrar(user, "maria", "clave123")        # el usuario nuevo ya puede entrar (rol vendedor)
    await user.should_see("Nueva venta")
    await user.should_not_see("Usuarios")


async def test_venta_con_stock_insuficiente_avisa(user: User):
    await entrar(user, "encargado", "encargado123")
    await user.open("/productos/nuevo")
    user.find("Nombre").type("Cable HDMI")
    user.find("Precio (Bs)").type("20")
    user.find("Stock inicial").clear().type("2")
    user.find("Guardar producto").click()
    await salir(user)

    await entrar(user, "vendedor", "vendedor123")
    await user.open("/clientes")
    user.find("Nombre del cliente").type("Ana Mamani")
    user.find("Documento de identidad (CI)").type("7654321")
    user.find("Teléfono del cliente").type("70000000")
    user.find("Guardar cliente").click()                       # al contado alcanza sin garante
    assert user.notify.contains("Cliente registrado.")
    await user.open("/ventas/nueva")
    await elegir(user, "Producto", "Cable HDMI · Bs 20.00 · stock 2")
    user.find("Cantidad").clear().type("5")
    user.find("Agregar").click()
    await elegir(user, "Cliente", "Ana Mamani · CI 7654321")
    user.find("Confirmar venta").click()
    assert user.notify.contains("Stock insuficiente")


async def test_armado_de_pc_por_ui(user: User):
    await entrar(user, "encargado", "encargado123")
    await user.open("/productos/nuevo")
    await elegir(user, "Categoría", "Componente")
    await elegir(user, "Tipo de componente", "Procesador")
    user.find("Nombre").type("Ryzen 5")
    user.find("Precio (Bs)").type("1200")
    user.find("Stock inicial").clear().type("3")
    user.find("Socket").type("AM4")
    user.find("Guardar producto").click()
    assert user.notify.contains("Producto registrado.")

    await elegir(user, "Tipo de componente", "Placa madre")
    user.find("Nombre").clear().type("Z790")
    user.find("Precio (Bs)").type("1500")
    user.find("Stock inicial").clear().type("3")
    user.find("Socket").clear().type("LGA1700")
    user.find("Guardar producto").click()
    assert user.notify.messages.count("Producto registrado.") == 2

    await user.open("/compatibilidad")
    await elegir(user, "Procesador", "Ryzen 5 · Bs 1,200.00")
    await elegir(user, "Placa madre", "Z790 · Bs 1,500.00")
    user.find("Verificar compatibilidad").click()
    await user.should_see("Hay incompatibilidades")
    await user.should_see("Faltan por elegir")                  # memoria, disco, fuente y gabinete todavía sin elegir


async def test_admin_edita_precio_caracteristicas_de_un_producto(user: User):
    await entrar(user, "encargado", "encargado123")
    await user.open("/productos/nuevo")
    user.find("Nombre").type("Monitor Samsung")
    user.find("Precio (Bs)").type("900")
    user.find("Stock inicial").clear().type("4")
    user.find("Guardar producto").click()
    assert user.notify.contains("Producto registrado.")
    await salir(user)

    await entrar(user, "admin", "admin123")
    await user.open("/productos/1/editar")
    await user.should_see("Editar: Monitor Samsung")
    user.find("Precio (Bs)").clear().type("850")
    user.find("Características (opcional)").type("Full HD 24 pulgadas")
    user.find("Guardar cambios").click()
    assert user.notify.contains("Producto actualizado.")
    await user.should_see("Bs 850.00")                          # el catálogo ya muestra el nuevo precio
    await user.should_see("Full HD 24 pulgadas")


async def test_producto_con_caracteristicas_aparece_en_el_catalogo(user: User):
    await entrar(user, "encargado", "encargado123")
    await user.open("/productos/nuevo")
    user.find("Nombre").type("Teclado Redragon")
    user.find("Precio (Bs)").type("320")
    user.find("Stock inicial").clear().type("5")
    user.find("Características (opcional)").type("Switches azules")
    user.find("Guardar producto").click()
    assert user.notify.contains("Producto registrado.")

    await user.open("/catalogo")
    await user.should_see("Teclado Redragon")
    await user.should_see("Switches azules")
