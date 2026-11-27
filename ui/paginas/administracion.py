from datetime import date

from nicegui import ui

from bootstrap import Servicios
from domain.entities.usuario import Rol
from domain.permisos import Permiso
from ui.factura import abrir_factura
from ui.layout import (
    bs, barras, dona, ejecutar_seguro, encabezado_pagina, kpi, kpi_principal, requiere, tabla, tarjeta,
    tema_actual,
)


def _fecha(texto):
    try:
        return date.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def _alerta(icono: str, texto: str, fondo: str, color: str) -> None:
    with ui.row().classes("sg-alerta items-center gap-3 w-full no-wrap").style(f"background:{fondo}; color:{color}"):
        ui.icon(icono, size="22px")
        ui.label(texto).classes("font-medium")


def registrar(s: Servicios) -> None:
    # ---------------- RF-09: dashboard + historial ----------------
    @ui.page("/dashboard")
    @requiere(Permiso.VER_DASHBOARD)
    def dashboard():
        encabezado_pagina("Panel de control", "Resumen del negocio: ventas, cobranza, mora e inventario", "insights")
        d = s.obtener_dashboard.ejecutar()

        with ui.row().classes("gap-4 w-full"):
            kpi_principal("Monto total vendido", bs(d.monto_total), f"{d.cantidad_ventas} ventas registradas")
            kpi("Ventas registradas", str(d.cantidad_ventas), "receipt_long", "indigo")
            kpi("Saldo por cobrar", bs(d.saldo_por_cobrar), "account_balance_wallet", "sky")
        with ui.row().classes("gap-4 w-full"):
            kpi("Ventas al contado", bs(d.monto_contado), "paid", "emerald")
            kpi("Ventas a crédito", bs(d.monto_credito), "credit_score", "teal")
            kpi("Créditos pendientes", str(d.creditos_pendientes), "hourglass_top", "amber")

        # Semáforo: lo que requiere atención ahora mismo.
        with tarjeta("w-full"):
            ui.label("Alertas").classes("text-lg font-semibold text-slate-700")
            hay = False
            if d.creditos_en_mora:
                hay = True
                _alerta("warning", f"Créditos en mora: {d.creditos_en_mora} · Monto en mora {bs(d.monto_en_mora)}",
                        "#ffe4e6", "#be123c")
            if d.productos_stock_bajo:
                hay = True
                _alerta("inventory", f"Productos con stock bajo: {d.productos_stock_bajo}", "#fef3c7", "#b45309")
            if not hay:
                _alerta("task_alt", "Todo en orden: sin mora y sin stock bajo.", "#d1fae5", "#047857")

        with ui.row().classes("gap-5 w-full items-stretch"):
            with tarjeta("flex-1").style("min-width:300px"):
                ui.label("Contado vs. crédito").classes("text-lg font-semibold text-slate-700")
                dona([("Contado", d.monto_contado, "#10b981"), ("Crédito", d.monto_credito, tema_actual()["b"])])
            with tarjeta("flex-1").style("min-width:300px"):
                ui.label("Productos más vendidos").classes("text-lg font-semibold text-slate-700")
                barras([(n, u) for n, u in d.top_productos], lambda v: f"{int(v)} u.")
            with tarjeta("flex-1").style("min-width:300px"):
                ui.label("Ventas por vendedor").classes("text-lg font-semibold text-slate-700")
                barras([(v, m) for v, m in d.ventas_por_vendedor], bs)

        with ui.row().classes("items-center gap-2 mt-2"):
            ui.icon("history", size="26px").classes("text-primary")
            ui.label("Historial de ventas").classes("text-xl font-semibold text-slate-700")
        f = {"vendedor": "", "desde": "", "hasta": "", "tipo": None}

        @ui.refreshable
        def historial():
            ventas = s.consultar_ventas.ejecutar(
                vendedor=(f["vendedor"] or "").strip().lower() or None,
                desde=_fecha(f["desde"]), hasta=_fecha(f["hasta"]), tipo=f["tipo"],
            )
            filas = [
                {"id": v.id, "fecha": f"{v.fecha:%d/%m/%Y %H:%M}", "vendedor": v.vendedor, "tipo": v.tipo.value,
                 "cliente": v.cliente or "—", "documento": v.cliente_documento or "—",
                 "total": bs(v.total_a_pagar), "estado": v.estado.value}
                for v in ventas
            ]
            t = tabla(
                [{"name": k, "label": t, "field": k, "align": "left"} for k, t in
                 [("id", "N°"), ("fecha", "Fecha"), ("vendedor", "Vendedor"), ("tipo", "Tipo"),
                  ("cliente", "Cliente"), ("documento", "CI"), ("total", "Total"), ("estado", "Estado"),
                  ("factura", "Factura")]],
                filas, "id",
            )
            t.add_slot("body-cell-factura", """
                <q-td :props="props">
                  <q-btn flat dense round color="primary" icon="receipt_long"
                         @click="() => $parent.$emit('ver', props.row.id)" />
                </q-td>""")
            t.on("ver", lambda e: abrir_factura(s, e.args))
            if not filas:
                ui.label("No hay ventas para ese filtro.").classes("text-slate-400")

        def poner(clave):
            def _(e):
                f[clave] = e.value
                historial.refresh()
            return _

        with tarjeta("w-full"):
            with ui.row().classes("items-end gap-4"):
                ui.input("Vendedor", on_change=poner("vendedor")).props("outlined dense").classes("w-40")
                ui.input("Desde", on_change=poner("desde")).props("type=date outlined dense").classes("w-44")
                ui.input("Hasta", on_change=poner("hasta")).props("type=date outlined dense").classes("w-44")
                ui.select({None: "Todos", "contado": "Contado", "credito": "Crédito"}, value=None, label="Tipo",
                          on_change=poner("tipo")).props("outlined dense").classes("w-40")
        historial()

    # ---------------- RF-10: gestión de usuarios ----------------
    @ui.page("/usuarios")
    @requiere(Permiso.GESTIONAR_USUARIOS)
    def usuarios():
        encabezado_pagina("Usuarios y roles", "Cuentas del sistema y permisos de cada rol", "manage_accounts")

        @ui.refreshable
        def lista():
            tabla(
                [{"name": k, "label": t, "field": k, "align": "left"} for k, t in
                 [("username", "Usuario"), ("nombre", "Nombre"), ("rol", "Rol")]],
                [{"username": u.username, "nombre": u.nombre, "rol": u.rol.value} for u in s.listar_usuarios.ejecutar()],
                "username",
            )

        def crear():
            u = ejecutar_seguro(
                lambda: s.registrar_usuario.ejecutar(username.value or "", clave.value or "", rol.value, nombre.value or ""),
                exito="Usuario creado.",
            )
            if u:
                username.value = nombre.value = clave.value = ""
                lista.refresh()

        with tarjeta("w-full"):
            ui.label("Nuevo usuario").classes("text-lg font-semibold text-slate-700")
            with ui.row().classes("items-end gap-4"):
                username = ui.input("Usuario").props("outlined dense").classes("w-40")
                nombre = ui.input("Nombre").props("outlined dense").classes("w-48")
                clave = ui.input("Contraseña", password=True, password_toggle_button=True) \
                    .props("outlined dense").classes("w-40")
                rol = ui.select({r.value: r.value.capitalize() for r in Rol}, value=Rol.VENDEDOR.value, label="Rol") \
                    .props("outlined dense").classes("w-40")
                ui.button("Crear", icon="person_add", on_click=crear).props("no-caps unelevated")
        lista()
