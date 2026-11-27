from nicegui import ui

from bootstrap import Servicios
from domain.entities.cliente import CAMPOS_OBLIGATORIOS
from domain.exceptions import ClienteInvalido, ErrorDominio
from domain.permisos import Permiso
from ui.layout import encabezado_pagina, requiere, tabla, tarjeta, vacio


def registrar(s: Servicios) -> None:
    # ---------------- clientes (toda venta se registra a nombre de un cliente) y garantes (crédito) ----------------
    @ui.page("/clientes")
    @requiere(Permiso.GESTIONAR_CLIENTES)
    def clientes():
        encabezado_pagina("Clientes", "Registra al cliente antes de venderle; el garante solo se pide para vender a crédito", "groups")

        @ui.refreshable
        def lista():
            registrados = s.listar_clientes.ejecutar(buscar.value)
            if not registrados:
                with tarjeta("w-full"):
                    vacio("groups", "No hay clientes registrados." if not buscar.value else "Sin resultados.")
                return
            tabla(
                [{"name": k, "label": t, "field": k, "align": "left"} for k, t in [
                    ("nombre", "Cliente"), ("documento", "Documento"), ("telefono", "Teléfono"),
                    ("garante", "Garante"), ("garante_telefono", "Tel. garante")]],
                [{"id": c.id, "nombre": c.nombre, "documento": c.documento, "telefono": c.telefono,
                  "garante": c.garante_nombre or "—", "garante_telefono": c.garante_telefono or "—"} for c in registrados],
                "id",
            )

        campos = {}   # nombre del campo -> ui.input (para marcar en rojo los que faltan)

        def marcar_faltantes(faltan: tuple[str, ...]) -> None:
            for nombre, entrada in campos.items():
                if nombre in faltan:
                    entrada.props('error error-message="Obligatorio"')
                else:
                    entrada.props(remove="error error-message")
                entrada.update()

        def guardar():
            valores = {nombre: (entrada.value or "") for nombre, entrada in campos.items()}
            try:
                s.registrar_cliente.ejecutar(**valores)
            except ClienteInvalido as e:
                marcar_faltantes(e.campos)                 # CU-001 (3a): los campos vacíos se resaltan en rojo
                ui.notify(str(e), type="negative")
                return
            except ErrorDominio as e:
                marcar_faltantes(())
                ui.notify(str(e), type="negative")
                return
            marcar_faltantes(())
            for entrada in campos.values():
                entrada.value = ""
            ui.notify("Cliente registrado.", type="positive")
            lista.refresh()

        with tarjeta("w-full"):
            ui.label("Nuevo cliente").classes("text-lg font-semibold text-slate-700")
            with ui.row().classes("items-start gap-4 w-full"):
                with ui.column().classes("gap-2 flex-1").style("min-width:260px"):
                    ui.label("Cliente").classes("text-sm font-semibold text-slate-500")
                    for nombre in ("nombre", "documento", "telefono"):
                        campos[nombre] = ui.input(CAMPOS_OBLIGATORIOS[nombre]).props("outlined dense").classes("w-full")
                with ui.column().classes("gap-2 flex-1").style("min-width:260px"):
                    ui.label("Garante (obligatorio solo para vender a crédito)").classes("text-sm font-semibold text-slate-500")
                    for nombre in ("garante_nombre", "garante_telefono"):
                        campos[nombre] = ui.input(CAMPOS_OBLIGATORIOS[nombre]).props("outlined dense").classes("w-full")
            ui.button("Guardar cliente", icon="person_add", on_click=guardar).props("no-caps unelevated")

        buscar = ui.input("Buscar por nombre o documento", on_change=lambda _: lista.refresh()) \
            .props("outlined dense clearable").classes("w-80")
        lista()
