"""Adaptador de factura en PDF (ReportLab). Implementa el puerto `IGeneradorFactura` del dominio."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from domain.entities.tienda import DatosTienda
from domain.entities.venta import TipoVenta, Venta
from domain.ports.facturas import IGeneradorFactura

AZUL = colors.HexColor("#312e81")
GRIS = colors.HexColor("#64748b")
GRIS_CLARO = colors.HexColor("#f1f5f9")
BORDE = colors.HexColor("#cbd5e1")


def bs(monto: float) -> str:
    return f"Bs {monto:,.2f}"


def _p(texto: str, estilo: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(texto), estilo)


class FacturaPDF(IGeneradorFactura):
    def generar(self, venta: Venta, tienda: DatosTienda) -> bytes:
        base = getSampleStyleSheet()["Normal"]
        normal = ParagraphStyle("n", parent=base, fontName="Helvetica", fontSize=9, leading=12)
        chico = ParagraphStyle("c", parent=normal, fontSize=7.5, leading=9.5, textColor=GRIS)
        negrita = ParagraphStyle("b", parent=normal, fontName="Helvetica-Bold")
        derecha = ParagraphStyle("d", parent=normal, alignment=2)
        derecha_neg = ParagraphStyle("dn", parent=derecha, fontName="Helvetica-Bold")
        titulo = ParagraphStyle("t", parent=normal, fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=AZUL)
        seccion = ParagraphStyle("s", parent=normal, fontName="Helvetica-Bold", fontSize=9, textColor=AZUL)
        pie = ParagraphStyle("p", parent=chico, alignment=1)

        es_credito = venta.tipo is TipoVenta.CREDITO
        historia: list = []

        # ---- Encabezado: tienda a la izquierda, número y fecha a la derecha
        datos_tienda = [_p(tienda.nombre, ParagraphStyle("tn", parent=negrita, fontSize=12, leading=15))]
        if tienda.nit:
            datos_tienda.append(_p(f"NIT: {tienda.nit}", normal))
        if tienda.direccion:
            datos_tienda.append(_p(tienda.direccion, normal))
        if tienda.telefono:
            datos_tienda.append(_p(f"Tel. {tienda.telefono}", normal))
        datos_factura = [
            _p("FACTURA", ParagraphStyle("tf", parent=titulo, alignment=2)),
            _p(f"N° {venta.numero_factura}", derecha_neg),
            _p(f"Fecha: {venta.fecha:%d/%m/%Y %H:%M}", derecha),
            _p(f"Atendido por: {venta.vendedor}", derecha),
            _p("Forma de pago: " + ("Crédito" if es_credito else "Contado"), derecha),
        ]
        cabecera = Table([[datos_tienda, datos_factura]], colWidths=[95 * mm, 85 * mm])
        cabecera.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, AZUL),
                                      ("BOTTOMPADDING", (0, 0), (-1, 0), 8)]))
        historia += [cabecera, Spacer(1, 8)]

        # ---- Cliente (y garante si es crédito)
        filas_cliente = [[_p("CLIENTE", seccion), ""],
                         [_p(f"Nombre: {venta.cliente}", normal), _p(f"CI: {venta.cliente_documento or '—'}", normal)],
                         [_p(f"Teléfono: {venta.cliente_telefono or '—'}", normal), ""]]
        if es_credito:
            filas_cliente += [[_p("GARANTE", seccion), ""],
                              [_p(f"Nombre: {venta.garante_nombre or '—'}", normal),
                               _p(f"Teléfono: {venta.garante_telefono or '—'}", normal)]]
        bloque = Table(filas_cliente, colWidths=[95 * mm, 85 * mm])
        bloque.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GRIS_CLARO), ("BOX", (0, 0), (-1, -1), 0.5, BORDE),
                                    ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
        historia += [bloque, Spacer(1, 10)]

        # ---- Detalle de productos (nombre + características + categoría)
        filas = [[_p("Producto", negrita), _p("Cant.", derecha_neg), _p("P. unitario", derecha_neg), _p("Subtotal", derecha_neg)]]
        for it in venta.items:
            detalle = [_p(it.nombre or f"Producto #{it.producto_id}", negrita)]
            extra = " · ".join(x for x in [it.categoria.capitalize() if it.categoria else ""] if x)
            if extra:
                detalle.append(_p(extra, chico))
            for linea in [x.strip() for x in it.caracteristicas.splitlines() if x.strip()][:6]:
                detalle.append(_p(f"• {linea}", chico))
            filas.append([detalle, _p(str(it.cantidad), derecha), _p(bs(it.precio_unitario), derecha),
                          _p(bs(it.subtotal), derecha)])
        tabla = Table(filas, colWidths=[93 * mm, 17 * mm, 35 * mm, 35 * mm], repeatRows=1)
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GRIS_CLARO), ("LINEBELOW", (0, 0), (-1, 0), 0.8, AZUL),
            ("LINEBELOW", (0, 1), (-1, -1), 0.3, BORDE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        historia += [tabla, Spacer(1, 8)]

        # ---- Totales
        totales = [[_p("Subtotal", derecha), _p(bs(venta.total), derecha)]]
        if es_credito:
            totales.append([_p("Interés (2 % mensual, simple)", derecha), _p(bs(venta.total_a_pagar - venta.total), derecha)])
        totales.append([_p("TOTAL A PAGAR", derecha_neg), _p(bs(venta.total_a_pagar), derecha_neg)])
        t_totales = Table(totales, colWidths=[145 * mm, 35 * mm], hAlign="RIGHT")
        t_totales.setStyle(TableStyle([("LINEABOVE", (0, -1), (-1, -1), 0.8, AZUL)]))
        historia.append(t_totales)

        # ---- Plan de pagos (crédito)
        if es_credito and venta.cuotas:
            historia += [Spacer(1, 12), _p("PLAN DE PAGOS", seccion), Spacer(1, 3)]
            plan = [[_p("Cuota", negrita), _p("Vencimiento", negrita), _p("Monto", derecha_neg), _p("Estado", negrita)]]
            for q in venta.cuotas:
                plan.append([_p(str(q.numero), normal), _p(f"{q.vencimiento:%d/%m/%Y}", normal),
                             _p(bs(q.monto), derecha), _p(q.estado.value.capitalize(), normal)])
            t_plan = Table(plan, colWidths=[25 * mm, 55 * mm, 50 * mm, 50 * mm], repeatRows=1)
            t_plan.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), GRIS_CLARO),
                                        ("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDE)]))
            historia.append(t_plan)

        historia += [Spacer(1, 18),
                     _p("Documento interno de SIGVET. No reemplaza la factura fiscal autorizada por el SIN.", pie),
                     _p("Gracias por su compra.", pie)]

        buffer = BytesIO()
        SimpleDocTemplate(
            buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
            title=f"Factura {venta.numero_factura}", author=tienda.nombre,
        ).build(historia)
        return buffer.getvalue()
