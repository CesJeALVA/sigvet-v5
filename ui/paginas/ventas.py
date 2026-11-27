from nicegui import ui

from bootstrap import Servicios
from domain.entities.venta import ItemVenta, TipoVenta, Venta
from domain.exceptions import ErrorDominio
from domain.permisos import Permiso
from ui.factura import abrir_factura, contenido_factura, descargar_pdf
from ui.layout import (
    bs, caracteristicas, ejecutar_seguro, encabezado_pagina, estado_stock, imagen_producto,
    requiere, tabla, tarjeta, vacio,
)
from ui.sesion import usuario_actual

PLAZOS_COTIZACION = [2, 3, 6, 12, 18, 24]


def registrar(s: Servicios) -> None:
    @ui.page("/ventas/{venta_id}/factura")
    @requiere(Permiso.VER_FACTURA)
    def factura(venta_id: int):
        try:
            v = s.obtener_comprobante.ejecutar(venta_id)
        except ErrorDominio as e:
            with tarjeta("w-full"):
                vacio("receipt_long", str(e))
            return
        with tarjeta("w-full"):
            contenido_factura(v)
        with ui.row().classes("no-imprimir gap-2"):
            ui.button("Descargar PDF", icon="picture_as_pdf", on_click=lambda: descargar_pdf(s, venta_id)) \
                .props("no-caps unelevated")
            ui.button("Imprimir", icon="print", on_click=lambda: ui.run_javascript("window.print()")) \
                .props("no-caps flat")
            ui.button("Nueva venta", icon="point_of_sale", on_click=lambda: ui.navigate.to("/ventas/nueva")) \
                .props("flat no-caps")

    # ---------------- RF-05 / RF-06 / RF-07: nueva venta ----------------
    @ui.page("/ventas/nueva")
    @requiere(Permiso.REGISTRAR_VENTA)
    def nueva_venta():
        encabezado_pagina("Nueva venta", "Arma el carrito y elige contado o crédito", "point_of_sale")
        carrito: dict[int, int] = {}          # producto_id -> cantidad
        modo = {"credito": False}             # forma de pago elegida (la usa el resumen del cliente)
        fichas: dict[int, object] = {}        # producto_id -> producto (para mostrar foto, precio y características)

        def producto_actual():
            return fichas.get(producto.value) if producto.value is not None else None

        def opciones_clientes() -> dict:
            return {c.id: f"{c.nombre} · CI {c.documento}" for c in s.listar_clientes.ejecutar()}

        @ui.refreshable
        def datos_garante():
            c = next((c for c in s.listar_clientes.ejecutar() if c.id == cliente.value), None)
            if c is None:
                ui.label("Elija un cliente registrado (o regístrelo en Clientes).").classes("text-sm text-slate-500")
                return
            ui.label(f"CI {c.documento} · Tel. {c.telefono}").classes("text-sm text-slate-600")
            if modo["credito"]:
                if c.tiene_garante:
                    ui.label(f"Garante: {c.garante_nombre} · Tel. {c.garante_telefono}").classes("text-sm text-slate-600")
                else:
                    ui.label("Este cliente no tiene garante registrado: se necesita para vender a crédito.") \
                        .classes("text-sm text-negative")

        def opciones() -> dict:
            disponibles = s.consultar_catalogo.ejecutar(solo_disponibles=True)
            fichas.clear()
            fichas.update({p.id: p for p in disponibles})
            return {p.id: f"{p.nombre} · {bs(p.precio)} · stock {p.stock}" for p in disponibles}

        @ui.refreshable
        def vista_previa():
            p = fichas.get(producto.value) if producto.value is not None else None
            if p is None:
                vacio("touch_app", "Elige un producto para ver su foto y características.")
                return
            texto_estado, color_estado = estado_stock(p)
            with ui.row().classes("w-full gap-4 no-wrap items-center"):
                ui.image(imagen_producto(p)).props("fit=contain ratio=1.333").classes("rounded-lg bg-slate-100") \
                    .style("width:190px; min-width:190px")
                with ui.column().classes("gap-1"):
                    ui.badge(texto_estado, color=color_estado)
                    ui.label(p.nombre).classes("text-lg font-semibold text-slate-800")
                    ui.label(bs(p.precio)).classes("text-2xl font-bold text-primary")
                    for c in caracteristicas(p)[:4]:
                        with ui.row().classes("items-center gap-1 no-wrap"):
                            ui.icon("check_circle", size="16px").classes("text-positive")
                            ui.label(c).classes("text-sm text-slate-600")

        @ui.refreshable
        def detalle():
            if not carrito:
                vacio("shopping_cart", "El carrito está vacío.")
                return
            total = 0.0
            for pid, cant in list(carrito.items()):
                p = fichas.get(pid)
                nombre, precio = (p.nombre, p.precio) if p else (f"#{pid}", 0.0)
                total += cant * precio
                with ui.row().classes("items-center gap-3 w-full no-wrap"):
                    if p:
                        ui.image(imagen_producto(p)).props("fit=contain").classes("rounded-lg bg-slate-100") \
                            .style("width:56px; height:42px")
                    ui.label(f"{cant} × {nombre}").classes("flex-grow")
                    ui.label(bs(cant * precio)).classes("font-semibold")
                    ui.button(icon="delete", on_click=lambda p=pid: quitar(p)).props("flat dense round color=negative")
            ui.separator()
            ui.label(f"Total: {bs(total)}").classes("text-xl font-bold text-slate-800 self-end")

        def agregar():
            if producto.value is None or not cantidad.value:
                ui.notify("Elija un producto y una cantidad.", type="warning")
                return
            carrito[producto.value] = carrito.get(producto.value, 0) + int(cantidad.value)
            detalle.refresh()

        def quitar(pid):
            carrito.pop(pid, None)
            detalle.refresh()

        def cambiar_tipo(_=None):
            modo["credito"] = tipo.value == "Crédito"
            datos_credito.set_visibility(modo["credito"])
            datos_garante.refresh()
            cotizacion.clear()

        def cotizar():
            cotizacion.clear()
            if not carrito:
                ui.notify("Agregue al menos un producto antes de cotizar.", type="warning")
                return
            venta_simulada = Venta(vendedor="", tipo=TipoVenta.CREDITO)
            for pid, cant in carrito.items():
                p = fichas.get(pid)
                venta_simulada.items.append(ItemVenta(pid, cant, p.precio if p else 0.0))
            filas = [
                {"plazo": f"{c.n_cuotas} meses", "cuota": bs(c.monto_cuota),
                 "total": bs(c.total_a_pagar), "interes": bs(c.interes_total)}
                for c in venta_simulada.cotizar_plazos(PLAZOS_COTIZACION)
            ]
            with cotizacion:
                ui.label("Cotización a crédito (2% mensual, interés simple)").classes("text-sm text-slate-500")
                tabla(
                    [{"name": k, "label": t, "field": k, "align": "right" if k != "plazo" else "left"}
                     for k, t in [("plazo", "Plazo"), ("cuota", "Cuota"), ("total", "Total a pagar"), ("interes", "Interés")]],
                    filas, "plazo",
                )

        def confirmar():
            lineas = list(carrito.items())
            vendedor = usuario_actual()["username"]
            if tipo.value == "Contado":
                venta = ejecutar_seguro(lambda: s.registrar_venta_contado.ejecutar(vendedor, cliente.value or 0, lineas))
            else:
                venta = ejecutar_seguro(lambda: s.registrar_venta_credito.ejecutar(
                    vendedor, cliente.value or 0, lineas, int(n_cuotas.value or 0)))
            if venta:
                ui.notify(f"Venta #{venta.id} registrada por {bs(venta.total_a_pagar)}.", type="positive")
                carrito.clear()
                producto.set_options(opciones(), value=None)
                cliente.set_value(None)
                cotizacion.clear()
                detalle.refresh()
                vista_previa.refresh()
                abrir_factura(s, venta.id)             # la factura se genera al registrar la venta

        with ui.row().classes("w-full gap-5 items-start"):
            # Columna izquierda: elegir producto y carrito
            with ui.column().classes("flex-1 gap-5").style("min-width:320px"):
                with tarjeta("w-full"):
                    with ui.row().classes("items-end gap-3 w-full no-wrap"):
                        producto = ui.select(opciones(), label="Producto", on_change=lambda _: vista_previa.refresh()) \
                            .props("outlined dense").classes("flex-grow")
                        cantidad = ui.number("Cantidad", value=1, min=1, precision=0).props("outlined dense") \
                            .classes("w-28")
                        ui.button("Agregar", icon="add_shopping_cart", on_click=agregar).props("no-caps unelevated")
                    vista_previa()
                with tarjeta("w-full"):
                    ui.label("Carrito").classes("text-lg font-semibold text-slate-700")
                    detalle()

            # Columna derecha: forma de pago
            with ui.column().classes("gap-5").style("width:380px; max-width:100%"):
                with tarjeta("w-full"):
                    ui.label("Cliente").classes("text-lg font-semibold text-slate-700")
                    with ui.row().classes("items-center w-full no-wrap gap-1"):
                        cliente = ui.select(opciones_clientes(), label="Cliente", with_input=True,
                                            on_change=lambda _: datos_garante.refresh()) \
                            .props("outlined dense").classes("flex-grow")
                        ui.button(icon="refresh", on_click=lambda: cliente.set_options(opciones_clientes())) \
                            .props("flat dense round").tooltip("Actualizar la lista de clientes")
                    datos_garante()
                    ui.link("Registrar cliente nuevo", "/clientes", new_tab=True).classes("text-sm")
                with tarjeta("w-full"):
                    ui.label("Forma de pago").classes("text-lg font-semibold text-slate-700")
                    tipo = ui.radio(["Contado", "Crédito"], value="Contado", on_change=cambiar_tipo).props("inline")
                    datos_credito = ui.column().classes("w-full gap-2")
                    with datos_credito:
                        n_cuotas = ui.number("Número de cuotas (2 a 24)", value=3, min=2, max=24, precision=0) \
                            .props("outlined dense").classes("w-full")
                        ui.button("Cotizar plazos", icon="calculate", on_click=cotizar).props("outline no-caps")
                    datos_credito.set_visibility(False)
                    cotizacion = ui.column().classes("w-full")
                    ui.button("Confirmar venta", icon="check_circle", on_click=confirmar) \
                        .props("no-caps unelevated size=lg color=positive").classes("w-full")

    # ---------------- RF-06: cobranza de cuotas ----------------
    @ui.page("/ventas/creditos")
    @requiere(Permiso.COBRAR_CUOTA)
    def cobranza():
        encabezado_pagina("Créditos pendientes de cobro", "Cobra la siguiente cuota de cada cliente", "request_quote")

        def cobrar(venta_id: int, numero: int):
            if ejecutar_seguro(lambda: s.registrar_pago_cuota.ejecutar(venta_id, numero), f"Cuota {numero} cobrada."):
                lista.refresh()

        @ui.refreshable
        def lista():
            ventas = s.consultar_ventas.ejecutar(tipo="credito", solo_pendientes=True)
            if not ventas:
                with tarjeta("w-full"):
                    vacio("task_alt", "No hay créditos pendientes.")
                return
            with ui.row().classes("gap-5 w-full items-start"):
                for v in ventas:
                    proxima = next(c for c in v.cuotas if c.estado.value == "pendiente")
                    pagadas = sum(1 for c in v.cuotas if c.estado.value == "pagada")
                    with tarjeta("flex-1").style("min-width:320px; max-width:520px"):
                        with ui.row().classes("items-center justify-between w-full no-wrap"):
                            with ui.row().classes("items-center gap-3 no-wrap"):
                                with ui.element("div").classes("sg-kpi-icono sg-tono-indigo"):
                                    ui.label((v.cliente or "?")[:1].upper()).classes("font-bold")
                                ui.label(f"Venta #{v.id} · {v.cliente}").classes("text-lg font-bold text-slate-800")
                            ui.badge(v.estado.value, color="primary")
                        ui.label(f"Total {bs(v.total_a_pagar)} · Saldo {bs(v.saldo_pendiente)} · Vendedor: {v.vendedor}") \
                            .classes("text-sm text-slate-600")
                        ui.linear_progress(value=pagadas / len(v.cuotas), size="10px", show_value=False).props("rounded")
                        ui.label(f"Cuotas pagadas: {pagadas} de {len(v.cuotas)}").classes("text-sm text-slate-500")
                        if proxima.en_mora():
                            with ui.row().classes("items-center gap-2"):
                                ui.icon("warning", size="20px").classes("text-negative")
                                ui.label(f"⚠ EN MORA hace {proxima.dias_mora()} día(s)").classes("text-negative font-bold")
                        ui.button(
                            f"Cobrar cuota {proxima.numero} ({bs(proxima.monto)}) · vence {proxima.vencimiento:%d/%m/%Y}",
                            icon="payments",
                            on_click=lambda vid=v.id, n=proxima.numero: cobrar(vid, n),
                        ).props("no-caps unelevated")

        lista()
