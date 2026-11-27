import os

from nicegui import ui

from bootstrap import Servicios
from ui.layout import INICIO_POR_ROL, aplicar_tema, ejecutar_seguro
from ui.sesion import iniciar_sesion, rol_actual, usuario_actual

# Cuentas de la demostración (ver bootstrap.USUARIOS_DEMO). Para ocultarlas: SIGVET_MOSTRAR_DEMO=0
CUENTAS_DEMO = [("vendedor", "vendedor123"), ("encargado", "encargado123"), ("admin", "admin123")]

VENTAJAS = [
    ("inventory_2", "Catálogo con fotos y características de cada producto"),
    ("point_of_sale", "Ventas al contado y a crédito con cotizador de cuotas"),
    ("developer_board", "Armado de PC con verificación de compatibilidad de todas las piezas"),
    ("receipt_long", "Factura en PDF de cada venta, con los datos del cliente y del producto"),
    ("lock", "Acceso diferenciado por rol: vendedor, encargado y administrador"),
]


def registrar(s: Servicios) -> None:
    @ui.page("/")
    def inicio():
        if usuario_actual() is None:
            ui.navigate.to("/login")
        else:
            ui.navigate.to(INICIO_POR_ROL[rol_actual()])

    @ui.page("/login")
    def login():
        aplicar_tema()
        if usuario_actual() is not None:
            ui.navigate.to("/")
            return
        ui.query(".nicegui-content").classes("p-0 gap-0")

        def entrar():
            usuario = ejecutar_seguro(lambda: s.autenticar.ejecutar(usuario_in.value or "", clave_in.value or ""))
            if usuario:
                iniciar_sesion(usuario)
                ui.navigate.to("/")

        def rellenar(u: str, c: str):
            usuario_in.set_value(u)
            clave_in.set_value(c)

        with ui.row().classes("w-full no-wrap items-stretch gap-0").style("min-height:100vh"):
            # Panel izquierdo (solo en pantallas anchas)
            with ui.column().classes("sg-hero sg-lado w-1/2 justify-center text-white gap-6").style("padding:56px"):
                ui.icon("devices", size="64px")
                ui.label("SIGVET").classes("text-6xl font-extrabold tracking-tight")
                ui.label("Gestión de inventario, ventas y armado de PC").classes("text-xl opacity-90")
                with ui.column().classes("gap-3 mt-4"):
                    for icono, texto in VENTAJAS:
                        with ui.row().classes("items-center gap-3 no-wrap"):
                            with ui.element("div").classes("sg-kpi-icono").style("background:rgba(255,255,255,.18)"):
                                ui.icon(icono)
                            ui.label(texto).classes("opacity-95")
                ui.label("Análisis y Diseño de Sistemas").classes("text-sm opacity-60 mt-8")

            # Formulario
            with ui.column().classes("w-full md:w-1/2 items-center justify-center p-6"):
                with ui.card().props("flat").classes("sg-card w-96 gap-3 p-8").style("max-width:100%"):
                    ui.label("Bienvenido").classes("text-3xl font-bold text-slate-800")
                    ui.label("Ingresa con tu cuenta para continuar").classes("text-sm text-slate-500 -mt-2")
                    usuario_in = ui.input("Usuario").props("outlined").classes("w-full")
                    usuario_in.on("keydown.enter", entrar)
                    with usuario_in.add_slot("prepend"):
                        ui.icon("person")
                    clave_in = ui.input("Contraseña", password=True, password_toggle_button=True) \
                        .props("outlined").classes("w-full")
                    clave_in.on("keydown.enter", entrar)
                    with clave_in.add_slot("prepend"):
                        ui.icon("lock")
                    ui.button("Entrar", icon="login", on_click=entrar).props("no-caps size=lg unelevated").classes("w-full")

                    if os.environ.get("SIGVET_MOSTRAR_DEMO", "1") == "1":
                        ui.separator()
                        ui.label("Cuentas de demostración (clic para autocompletar)").classes("text-xs text-slate-400")
                        with ui.row().classes("gap-2"):
                            for u, c in CUENTAS_DEMO:
                                ui.button(u, on_click=lambda u=u, c=c: rellenar(u, c)) \
                                    .props("outline no-caps dense size=sm color=primary")
