"""Pruebas de la interfaz NiceGUI (simulación de usuario, sin navegador)."""
from nicegui import ui
from nicegui.testing import User


async def entrar(user: User, usuario: str, clave: str):
    await user.open("/login")
    user.find("Usuario").type(usuario)
    user.find("Contraseña").type(clave)
    user.find("Entrar").click()


async def test_login_incorrecto_y_correcto(user: User):
    await entrar(user, "admin", "mala")
    assert user.notify.contains("Usuario o contraseña incorrectos.")
    user.find("Contraseña").clear().type("admin123")
    user.find("Entrar").click()
    await user.should_see("Panel de control")


async def test_sin_sesion_redirige_al_login(user: User):
    await user.open("/dashboard")
    await user.should_see("Entrar")


async def test_menu_y_acceso_por_rol(user: User):
    # Vendedor: ve ventas, cobranza y clientes, no administración.
    await entrar(user, "vendedor", "vendedor123")
    await user.should_see("Nueva venta")
    await user.should_see("Cobranza")
    await user.should_not_see("Usuarios")
    await user.should_not_see("Dashboard")
    await user.should_not_see("Nuevo producto")
    await user.should_see("Clientes")
    await user.should_see("Armar PC")
    # Aunque escriba la URL a mano, el guardia lo detiene (RF-10).
    await user.open("/usuarios")
    await user.should_see("Acceso denegado")
    await user.open("/dashboard")
    await user.should_see("Acceso denegado")
    await user.open("/productos/nuevo")
    await user.should_see("Acceso denegado")
    await user.open("/productos/1/editar")            # editar el catálogo es solo del administrador
    await user.should_see("Acceso denegado")


async def test_encargado_no_puede_vender_ni_ver_dashboard(user: User):
    await entrar(user, "encargado", "encargado123")
    await user.should_see("Alertas de stock bajo")
    await user.should_see("Nuevo producto")
    await user.should_not_see("Nueva venta")
    await user.open("/ventas/nueva")
    await user.should_see("Acceso denegado")
    await user.open("/dashboard")
    await user.should_see("Acceso denegado")
    await user.open("/productos/1/editar")
    await user.should_see("Acceso denegado")


async def test_admin_ve_dashboard_y_usuarios_pero_no_vende(user: User):
    await entrar(user, "admin", "admin123")
    await user.should_see("Panel de control")
    await user.should_see("Usuarios")
    await user.open("/ventas/nueva")
    await user.should_see("Acceso denegado")


async def test_cerrar_sesion(user: User):
    await entrar(user, "admin", "admin123")
    await user.should_see("Panel de control")
    user.find("Salir").click()
    await user.should_see("Entrar")
    await user.open("/dashboard")
    await user.should_see("Entrar")
