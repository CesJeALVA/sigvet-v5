"""Factura en pantalla (ventana emergente y página imprimible) y descarga del PDF."""
from nicegui import ui

from bootstrap import Servicios
from domain.entities.venta import TipoVenta, Venta
from domain.exceptions import ErrorDominio
from ui.facturas import publicar_pdf
from ui.layout import bs, tabla


def contenido_factura(v: Venta) -> None:
    es_credito = v.tipo is TipoVenta.CREDITO
    ui.label(f"Factura {v.numero_factura}").classes("text-xl font-extrabold text-slate-800")
    ui.label(f"{v.fecha:%d/%m/%Y %H:%M} · Vendedor: {v.vendedor} · "
             f"{'Crédito' if es_credito else 'Contado'}").classes("text-sm text-slate-500")
    ui.label(f"Cliente: {v.cliente} · CI {v.cliente_documento or '—'} · Tel. {v.cliente_telefono or '—'}") \
        .classes("text-slate-700")
    if es_credito:
        ui.label(f"Garante: {v.garante_nombre or '—'} · Tel. {v.garante_telefono or '—'}").classes("text-slate-700")
    tabla(
        [{"name": k, "label": t, "field": k, "align": "left" if k == "producto" else "right"}
         for k, t in [("producto", "Producto"), ("cantidad", "Cant."), ("precio", "P. unitario"), ("subtotal", "Subtotal")]],
        [{"n": i, "producto": it.nombre + (f" — {' · '.join(x for x in it.caracteristicas.splitlines() if x.strip())}"
                                             if it.caracteristicas.strip() else ""),
          "cantidad": it.cantidad, "precio": bs(it.precio_unitario), "subtotal": bs(it.subtotal)}
         for i, it in enumerate(v.items)],
        "n",
    )
    if es_credito:
        ui.label(f"Precio {bs(v.total)} · Interés (2% mensual) {bs(v.total_a_pagar - v.total)}") \
            .classes("text-sm text-slate-600 self-end")
        ui.label(f"Total a pagar: {bs(v.total_a_pagar)}").classes("text-xl font-bold text-slate-800 self-end")
        tabla(
            [{"name": k, "label": t, "field": k, "align": "left"}
             for k, t in [("numero", "Cuota"), ("vence", "Vencimiento"), ("monto", "Monto"), ("estado", "Estado")]],
            [{"numero": q.numero, "vence": f"{q.vencimiento:%d/%m/%Y}", "monto": bs(q.monto), "estado": q.estado.value}
             for q in v.cuotas],
            "numero",
        )
    else:
        ui.label(f"Total: {bs(v.total)}").classes("text-xl font-bold text-slate-800 self-end")


def descargar_pdf(s: Servicios, venta_id: int) -> None:
    """Genera el PDF de la factura y lo abre en otra pestaña (desde ahí se descarga o se imprime)."""
    try:
        pdf = s.generar_factura.ejecutar(venta_id)
    except ErrorDominio as e:
        ui.notify(str(e), type="negative")
        return
    ui.navigate.to(publicar_pdf(venta_id, pdf), new_tab=True)


def abrir_factura(s: Servicios, venta_id: int) -> None:
    """Ventana emergente con la factura de una venta."""
    try:
        v = s.obtener_comprobante.ejecutar(venta_id)
    except ErrorDominio as e:
        ui.notify(str(e), type="negative")
        return
    with ui.dialog() as dialogo, ui.card().classes("w-full").style("max-width:760px"):
        contenido_factura(v)
        with ui.row().classes("self-end gap-2"):
            ui.button("Descargar PDF", icon="picture_as_pdf", on_click=lambda: descargar_pdf(s, venta_id)) \
                .props("unelevated no-caps")
            ui.button("Abrir para imprimir", icon="print",
                      on_click=lambda: ui.navigate.to(f"/ventas/{venta_id}/factura", new_tab=True)).props("flat no-caps")
            ui.button("Cerrar", on_click=dialogo.close).props("flat no-caps")
    dialogo.open()
