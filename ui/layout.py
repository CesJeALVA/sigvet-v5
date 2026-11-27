"""Tema visual (4 paletas, cambiables en vivo), menú lateral por rol (RF-10) y componentes reutilizables."""
import functools
import os
import unicodedata
from typing import Callable, Optional

from nicegui import ui

from domain.entities.producto import Producto
from domain.entities.usuario import Rol
from domain.exceptions import ErrorDominio
from domain.permisos import Permiso, tiene_permiso
from domain.value_objects.categoria import Categoria
from domain.value_objects.componentes import MULTIOPCIONES, LISTA, NUMERO, OPCIONES, SI_NO, TIPOS_COMPONENTE
from ui.imagenes import url_imagen
from ui.sesion import app_storage, cerrar_sesion, rol_actual, usuario_actual

RUTA_ILUSTRACIONES = "/assets"   # ilustraciones SVG incluidas en el proyecto (ui/static)

# (etiqueta, ruta, permiso necesario para verla, icono)
MENU = [
    ("Catálogo", "/catalogo", Permiso.CONSULTAR_CATALOGO, "storefront"),
    ("Nuevo producto", "/productos/nuevo", Permiso.REGISTRAR_PRODUCTO, "add_box"),
    ("Armar PC", "/compatibilidad", Permiso.ARMAR_PC, "developer_board"),
    ("Nueva venta", "/ventas/nueva", Permiso.REGISTRAR_VENTA, "point_of_sale"),
    ("Cobranza", "/ventas/creditos", Permiso.COBRAR_CUOTA, "request_quote"),
    ("Clientes", "/clientes", Permiso.GESTIONAR_CLIENTES, "groups"),
    ("Stock bajo", "/stock-bajo", Permiso.VER_STOCK_BAJO, "inventory"),
    ("Dashboard", "/dashboard", Permiso.VER_DASHBOARD, "insights"),
    ("Usuarios", "/usuarios", Permiso.GESTIONAR_USUARIOS, "manage_accounts"),
]

# Pantalla de inicio según el rol (interfaces diferenciadas).
INICIO_POR_ROL = {
    Rol.VENDEDOR: "/ventas/nueva",
    Rol.ENCARGADO: "/stock-bajo",
    Rol.ADMIN: "/dashboard",
}

# Paletas: a-b-c forman el degradado; "lado" es el fondo del menú lateral.
TEMAS = {
    "indigo":    {"nombre": "Índigo",    "a": "#312e81", "b": "#4338ca", "c": "#0ea5e9", "lado": "#0f172a",
                  "primary": "#4338CA", "secondary": "#0EA5E9", "accent": "#F59E0B", "fondo": "#f1f5f9"},
    "esmeralda": {"nombre": "Esmeralda", "a": "#064e3b", "b": "#059669", "c": "#2dd4bf", "lado": "#052e22",
                  "primary": "#059669", "secondary": "#14B8A6", "accent": "#F59E0B", "fondo": "#f0f7f4"},
    "noche":     {"nombre": "Noche",     "a": "#1e1b4b", "b": "#7c3aed", "c": "#ec4899", "lado": "#14111f",
                  "primary": "#7C3AED", "secondary": "#EC4899", "accent": "#F59E0B", "fondo": "#f4f2fa"},
    "carbon":    {"nombre": "Carbón",    "a": "#1c1917", "b": "#ea580c", "c": "#f59e0b", "lado": "#1c1917",
                  "primary": "#EA580C", "secondary": "#F59E0B", "accent": "#0EA5E9", "fondo": "#f5f5f4"},
}
TEMA_POR_DEFECTO = os.environ.get("SIGVET_TEMA", "indigo")

CSS = """
:root { --sg-a:%(a)s; --sg-b:%(b)s; --sg-c:%(c)s; --sg-lado:%(lado)s; }
body { font-family: 'Inter','Segoe UI',system-ui,-apple-system,Roboto,sans-serif; }
.sg-header { background: linear-gradient(90deg,var(--sg-a) 0%%,var(--sg-b) 55%%,var(--sg-c) 100%%) !important; }
.sg-drawer, .sg-drawer .q-drawer__content { background:var(--sg-lado) !important; }
.sg-nav { color:#cbd5e1 !important; border-radius:12px; padding:6px 12px; }
.sg-nav:hover { background:rgba(148,163,184,.15) !important; color:#fff !important; }
.sg-nav-activo { background:linear-gradient(90deg,var(--sg-b),var(--sg-c)) !important; color:#fff !important;
                 box-shadow:0 8px 18px -8px var(--sg-b); }
.sg-card { border-radius:18px !important; border:1px solid #e2e8f0; box-shadow:0 1px 3px rgba(15,23,42,.05) !important; background:#fff; }
.sg-icono { width:48px; height:48px; border-radius:15px; display:flex; align-items:center; justify-content:center;
            background:linear-gradient(135deg,var(--sg-b),var(--sg-c)); color:#fff; font-size:25px;
            box-shadow:0 10px 20px -10px var(--sg-b); }
.sg-prod { border-radius:20px !important; overflow:hidden; border:1px solid #e2e8f0; background:#fff; cursor:pointer;
           transition:transform .2s ease, box-shadow .2s ease; }
.sg-prod:hover { transform:translateY(-5px); box-shadow:0 22px 34px -14px var(--sg-b) !important; }
.sg-prod:hover .sg-prod-img img { transform:scale(1.06); }
.sg-prod-img { background:linear-gradient(180deg,#f8fafc,#e2e8f0); overflow:hidden; }
.sg-prod-img img { transition:transform .35s ease; }
.sg-chip { font-size:11px; padding:2px 9px; border-radius:999px; background:#f1f5f9; color:#475569; white-space:nowrap; }
.sg-clamp2 { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
.sg-kpi-icono { width:40px; height:40px; border-radius:13px; display:flex; align-items:center; justify-content:center; font-size:21px; }
.sg-tono-indigo { background:#e0e7ff; color:#4338ca; } .sg-tono-sky { background:#e0f2fe; color:#0369a1; }
.sg-tono-emerald { background:#d1fae5; color:#047857; } .sg-tono-amber { background:#fef3c7; color:#b45309; }
.sg-tono-rose { background:#ffe4e6; color:#be123c; } .sg-tono-pink { background:#fce7f3; color:#be185d; }
.sg-tono-teal { background:#ccfbf1; color:#0f766e; } .sg-tono-slate { background:#e2e8f0; color:#334155; }
.sg-hero { background:radial-gradient(circle at 15%% 15%%,rgba(255,255,255,.18),transparent 40%%),
           linear-gradient(135deg,var(--sg-a) 0%%,var(--sg-b) 55%%,var(--sg-c) 100%%); }
.sg-hero-kpi { background:linear-gradient(135deg,var(--sg-a),var(--sg-b) 60%%,var(--sg-c)); color:#fff; border:none;
               box-shadow:0 22px 40px -20px var(--sg-b) !important; }
.sg-tabla { border-radius:16px; border:1px solid #e2e8f0; }
@media print { .q-header, .q-drawer, .no-imprimir { display:none !important; } }
.sg-tabla thead th { font-weight:700; color:#475569; background:#f8fafc; }
.sg-lado { display:none !important; } .sg-ancho { display:none !important; }
@media (min-width:768px) { .sg-lado { display:flex !important; } }
@media (min-width:600px) { .sg-ancho { display:flex !important; } }
.sg-barra { height:10px; border-radius:999px; background:#e2e8f0; overflow:hidden; }
.sg-barra > div { height:100%%; border-radius:999px; background:linear-gradient(90deg,var(--sg-b),var(--sg-c)); }
.sg-dona { border-radius:50%%; position:relative; }
.sg-dona::after { content:''; position:absolute; inset:22%%; background:#fff; border-radius:50%%; }
.sg-pill { border-radius:999px !important; }
.sg-alerta { border-radius:14px; padding:10px 14px; }
@keyframes sg-aparece { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:none; } }
.sg-anim { animation: sg-aparece .35s ease both; }
"""

# Icono y color de cada categoría (insignias de las tarjetas).
ESTILO_CATEGORIA = {
    Categoria.COMPONENTE: ("memory", "indigo"),
    Categoria.LAPTOP: ("laptop_mac", "sky"),
    Categoria.ACCESORIO: ("headphones", "teal"),
    Categoria.CELULAR: ("smartphone", "pink"),
}

_ILUSTRACIONES = {"laptop", "celular", "mouse", "auriculares", "teclado", "procesador", "placa_madre", "ram"}


# ------------------------------------------------------------------ utilidades
def menu_permitido(rol) -> list[tuple[str, str]]:
    return [(txt, ruta) for txt, ruta, permiso, _ in MENU if tiene_permiso(rol, permiso)]


def tema_actual() -> dict:
    clave = app_storage().get("tema", TEMA_POR_DEFECTO)
    return TEMAS.get(clave, TEMAS["indigo"])


def aplicar_tema() -> None:
    """Se llama dentro de cada página (no en el ámbito global: NiceGUI lo trataría como modo script)."""
    t = tema_actual()
    ui.colors(primary=t["primary"], secondary=t["secondary"], accent=t["accent"],
              positive="#10B981", negative="#EF4444", warning="#F59E0B", info="#0EA5E9")
    ui.add_head_html(
        '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">'
    )
    ui.add_head_html(f"<style>{CSS % t}</style>")
    ui.query("body").style(f"background:{t['fondo']}")


def cambiar_tema(clave: str) -> None:
    app_storage()["tema"] = clave
    ui.run_javascript("location.reload()")


def bs(monto: float) -> str:
    return f"Bs {monto:,.2f}"


def ejecutar_seguro(accion: Callable, exito: Optional[str] = None):
    """Ejecuta un caso de uso; si falla una regla de negocio, avisa al usuario en vez de romper la pantalla."""
    try:
        resultado = accion()
    except ErrorDominio as e:
        ui.notify(str(e), type="negative")
        return None
    if exito:
        ui.notify(exito, type="positive")
    return resultado


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


# ------------------------------------------------------------------ datos visuales de un producto
def imagen_producto(p: Producto) -> str:
    """Foto subida por el encargado o, si no hay, una ilustración según la categoría."""
    if p.imagen:
        return url_imagen(p.imagen)
    if p.categoria is Categoria.CELULAR:
        clave = "celular"
    elif p.categoria is Categoria.LAPTOP:
        clave = "laptop"
    elif p.categoria is Categoria.COMPONENTE:
        clave = (p.atributos or {}).get("tipo", "")
    else:
        nombre = _sin_tildes(p.nombre)
        clave = next((k for k, pistas in (
            ("mouse", ("mouse", "raton")),
            ("teclado", ("teclado", "keyboard")),
            ("auriculares", ("auricular", "audifono", "headset", "headphone")),
        ) if any(x in nombre for x in pistas)), "")
    return f"{RUTA_ILUSTRACIONES}/{clave if clave in _ILUSTRACIONES else 'generico'}.svg"


def _valor_especificacion(campo, valor) -> str | None:
    """Texto legible de una especificación técnica (None si no hay nada que mostrar)."""
    if valor in (None, "", [], False):
        return None
    if campo.tipo == SI_NO:
        return campo.etiqueta
    if campo.clave == "socket":
        return f"Socket {valor}"
    if campo.clave == "tipo_memoria":
        return f"Memoria {valor}"
    if campo.tipo in (MULTIOPCIONES, LISTA):
        valor = ", ".join(valor) if isinstance(valor, (list, tuple)) else valor
    elif campo.tipo == NUMERO:
        valor = f"{float(valor):g}"
    return f"{campo.etiqueta}: {valor}"


def caracteristicas(p: Producto) -> list[str]:
    """Características escritas por quien registró el producto (una por línea o separadas por coma)
    + las especificaciones técnicas de los componentes (socket, memoria, consumo, medidas...)."""
    lista: list[str] = []
    for linea in (p.caracteristicas or "").splitlines():
        partes = [x.strip() for x in linea.split(",")] if "," in linea and len(linea) > 40 else [linea.strip()]
        lista += [x for x in partes if x]
    atributos = p.atributos or {}
    tipo = TIPOS_COMPONENTE.get(atributos.get("tipo", ""))
    if tipo:
        for campo in tipo.campos:
            texto = _valor_especificacion(campo, atributos.get(campo.clave))
            if texto:
                lista.append(texto)
    return lista


def estado_stock(p: Producto) -> tuple[str, str]:
    if p.stock <= 0:
        return "Agotado", "negative"
    if p.stock_bajo:
        return "Stock bajo", "warning"
    return "Disponible", "positive"


# ------------------------------------------------------------------ componentes
def encabezado_pagina(titulo: str, subtitulo: str = "", icono: str = "dashboard") -> None:
    with ui.row().classes("items-center gap-4 w-full no-wrap sg-anim"):
        with ui.element("div").classes("sg-icono"):
            ui.icon(icono)
        with ui.column().classes("gap-0"):
            ui.label(titulo).classes("text-2xl font-extrabold text-slate-800")
            if subtitulo:
                ui.label(subtitulo).classes("text-sm text-slate-500")


def tarjeta(clases: str = "") -> ui.card:
    return ui.card().props("flat").classes(f"sg-card gap-3 {clases}")


def vacio(icono: str, texto: str) -> None:
    with ui.column().classes("items-center w-full py-10 gap-2"):
        ui.icon(icono, size="48px").classes("text-slate-300")
        ui.label(texto).classes("text-slate-500")


def kpi(titulo: str, valor: str, icono: str, tono: str = "indigo", nota: str = "") -> None:
    with ui.card().props("flat").classes("sg-card flex-1 gap-1 sg-anim").style("min-width:210px"):
        with ui.row().classes("items-center justify-between w-full no-wrap"):
            ui.label(titulo).classes("text-sm text-slate-500")
            with ui.element("div").classes(f"sg-kpi-icono sg-tono-{tono}"):
                ui.icon(icono)
        ui.label(valor).classes("text-2xl font-extrabold text-slate-800")
        if nota:
            ui.label(nota).classes("text-xs text-slate-400")


def kpi_principal(titulo: str, valor: str, nota: str = "") -> None:
    """Tarjeta grande con el degradado del tema (la cifra más importante del panel)."""
    with ui.card().props("flat").classes("sg-card sg-hero-kpi gap-1 sg-anim").style("min-width:300px; flex:1.4"):
        ui.label(titulo).classes("text-sm opacity-80")
        ui.label(valor).classes("text-4xl font-extrabold")
        if nota:
            ui.label(nota).classes("text-sm opacity-80")


def dona(partes: list[tuple[str, float, str]]) -> None:
    """Gráfico de dona con CSS puro: partes = [(etiqueta, valor, color)]."""
    total = sum(v for _, v, _ in partes)
    if total <= 0:
        ui.label("Aún no hay ventas.").classes("text-slate-400")
        return
    acumulado, tramos = 0.0, []
    for _, v, color in partes:
        inicio = acumulado / total * 100
        acumulado += v
        tramos.append(f"{color} {inicio:.2f}% {acumulado / total * 100:.2f}%")
    with ui.row().classes("items-center gap-6 no-wrap"):
        ui.element("div").classes("sg-dona").style(
            f"width:150px; height:150px; background:conic-gradient({', '.join(tramos)})")
        with ui.column().classes("gap-2"):
            for etiqueta, v, color in partes:
                with ui.row().classes("items-center gap-2 no-wrap"):
                    ui.element("div").style(f"width:12px; height:12px; border-radius:4px; background:{color}")
                    ui.label(f"{etiqueta} · {v / total * 100:.0f} %").classes("text-sm text-slate-600")


def barras(datos: list[tuple[str, float]], formato: Callable[[float], str] = str) -> None:
    """Gráfico de barras horizontales hecho solo con HTML/CSS (sin librerías extra)."""
    if not datos:
        ui.label("Aún no hay datos.").classes("text-slate-400")
        return
    maximo = max(v for _, v in datos) or 1
    with ui.column().classes("w-full gap-3"):
        for etiqueta, valor in datos:
            with ui.column().classes("w-full gap-1"):
                with ui.row().classes("w-full justify-between no-wrap"):
                    ui.label(etiqueta).classes("text-sm text-slate-700")
                    ui.label(formato(valor)).classes("text-sm font-semibold text-slate-800")
                with ui.element("div").classes("sg-barra w-full"):
                    ui.element("div").style(f"width:{max(4, valor / maximo * 100):.0f}%")


def tabla(columnas: list[dict], filas: list[dict], row_key: str) -> ui.table:
    return ui.table(columns=columnas, rows=filas, row_key=row_key).props("flat").classes("sg-tabla w-full")


def tarjeta_producto(p: Producto, al_abrir: Optional[Callable[[Producto], None]] = None) -> None:
    """Tarjeta del catálogo: foto, categoría, estado de stock, precio y primeras características."""
    icono, tono = ESTILO_CATEGORIA[p.categoria]
    texto_estado, color_estado = estado_stock(p)
    with ui.card().props("flat").classes("sg-prod sg-anim p-0 gap-0").style("width:260px") as t:
        with ui.element("div").classes("sg-prod-img relative w-full"):
            ui.image(imagen_producto(p)).props("fit=contain ratio=1.333").classes("w-full")
            ui.badge(texto_estado, color=color_estado).classes("absolute").style("top:10px; right:10px")
            with ui.element("div").classes(f"sg-kpi-icono sg-tono-{tono} absolute").style("top:10px; left:10px"):
                ui.icon(icono)
        with ui.column().classes("p-4 gap-2 w-full"):
            ui.label(p.nombre).classes("font-semibold text-slate-800 sg-clamp2").style("min-height:2.6em")
            ui.label(bs(p.precio)).classes("text-xl font-extrabold text-primary")
            with ui.row().classes("gap-1"):
                for c in caracteristicas(p)[:3]:
                    ui.label(c).classes("sg-chip")
            ui.label(f"{p.stock} en inventario").classes("text-xs text-slate-400")
    if al_abrir:
        t.on("click", lambda _=None, prod=p: al_abrir(prod))


def dialogo_detalle(puede_editar: bool = False) -> Callable[[Producto], None]:
    """Ventana emergente reutilizable con la ficha completa del producto.
    Con `puede_editar` (administrador) agrega el botón que lleva a la edición del producto."""
    with ui.dialog() as ventana, ui.card().props("flat").classes("p-0 gap-0").style("width:760px; max-width:95vw"):
        contenido = ui.row().classes("w-full no-wrap gap-0 items-stretch")

    def mostrar(p: Producto) -> None:
        contenido.clear()
        texto_estado, color_estado = estado_stock(p)
        with contenido:
            with ui.element("div").classes("sg-prod-img").style("width:46%; min-width:230px"):
                ui.image(imagen_producto(p)).props("fit=contain").classes("w-full h-full")
            with ui.column().classes("p-6 gap-3 flex-1"):
                with ui.row().classes("items-center gap-2"):
                    ui.badge(p.categoria.value.capitalize(), color="primary")
                    ui.badge(texto_estado, color=color_estado)
                ui.label(p.nombre).classes("text-xl font-extrabold text-slate-800")
                ui.label(bs(p.precio)).classes("text-3xl font-extrabold text-primary")
                ui.label("Características").classes("text-sm font-semibold text-slate-600 mt-2")
                lista = caracteristicas(p)
                if lista:
                    for c in lista:
                        with ui.row().classes("items-center gap-2 no-wrap"):
                            ui.icon("check_circle", size="18px").classes("text-positive")
                            ui.label(c).classes("text-sm text-slate-700")
                else:
                    ui.label("Sin características registradas.").classes("text-sm text-slate-400")
                ui.label(f"Stock: {p.stock} · mínimo {p.stock_minimo}").classes("text-xs text-slate-400 mt-2")
                with ui.row().classes("self-end gap-2"):
                    if puede_editar:
                        ui.button("Editar producto", icon="edit",
                                  on_click=lambda pid=p.id: ui.navigate.to(f"/productos/{pid}/editar")) \
                            .props("no-caps unelevated")
                    ui.button("Cerrar", on_click=ventana.close).props("flat no-caps")
        ventana.open()

    return mostrar


# ------------------------------------------------------------------ estructura de página
def _encabezado(usuario: dict, rol, permiso: Optional[Permiso]) -> None:
    activo = next((ruta for _, ruta, p, _ in MENU if p == permiso), None)

    drawer = ui.left_drawer(value=True, bordered=False).props("width=250 breakpoint=900").classes("sg-drawer p-3")
    with drawer:
        with ui.row().classes("items-center gap-3 px-2 py-3 no-wrap"):
            with ui.element("div").classes("sg-icono").style("width:40px; height:40px; font-size:22px"):
                ui.icon("devices")
            with ui.column().classes("gap-0"):
                ui.label("SIGVET").classes("text-white text-lg font-extrabold tracking-wide")
                ui.label("Tienda de tecnología").classes("text-xs text-slate-400")
        ui.separator().classes("opacity-20 my-2")
        for texto, ruta, permiso_menu, icono_menu in MENU:
            if not tiene_permiso(rol, permiso_menu):
                continue
            clase = "sg-nav w-full" + (" sg-nav-activo" if ruta == activo else "")
            ui.button(texto, icon=icono_menu, on_click=lambda r=ruta: ui.navigate.to(r)) \
                .props("flat no-caps align=left").classes(clase)

    with ui.header(elevated=False).classes("sg-header items-center px-4 py-2 gap-3 text-white"):
        ui.button(icon="menu", on_click=drawer.toggle).props("flat round dense color=white")
        ui.label("SIGVET").classes("text-lg font-bold")
        ui.space()
        with ui.button(icon="palette").props("flat round dense color=white").tooltip("Cambiar tema"):
            with ui.menu():
                for clave, t in TEMAS.items():
                    ui.menu_item(t["nombre"], lambda c=clave: cambiar_tema(c))
        with ui.element("div").classes("sg-kpi-icono").style(
                "width:36px; height:36px; border-radius:50%; background:#fff; color:var(--sg-b)"):
            ui.label(usuario["nombre"][:1].upper()).classes("font-extrabold")
        with ui.column().classes("gap-0 sg-ancho"):
            ui.label(usuario["nombre"]).classes("text-sm font-semibold leading-tight")
            ui.label(rol.value).classes("text-xs opacity-80 leading-tight")

        def salir():
            cerrar_sesion()
            ui.navigate.to("/login")

        ui.button("Salir", icon="logout", on_click=salir).props("flat no-caps dense color=white")


def requiere(permiso: Optional[Permiso]):
    """Decorador de páginas: exige sesión y, si se indica, un permiso concreto."""

    def decorador(pagina: Callable):
        @functools.wraps(pagina)
        def envoltura(*args, **kwargs):
            aplicar_tema()
            usuario, rol = usuario_actual(), rol_actual()
            if usuario is None:
                ui.navigate.to("/login")
                return
            _encabezado(usuario, rol, permiso)
            if permiso is not None and not tiene_permiso(rol, permiso):
                with ui.column().classes("w-full items-center p-10 gap-2"):
                    ui.icon("lock", size="56px").classes("text-negative")
                    ui.label("Acceso denegado").classes("text-2xl font-bold text-negative")
                    ui.label("Tu rol no tiene permiso para ver esta pantalla.").classes("text-slate-500")
                return
            with ui.column().classes("w-full max-w-6xl mx-auto p-2 md:p-4 gap-5"):
                pagina(*args, **kwargs)

        return envoltura

    return decorador
