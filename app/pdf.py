"""Generación de la factura en PDF con ReportLab."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AZUL = colors.HexColor("#0b3a66")
VERDE = colors.HexColor("#0f7a63")
GRIS = colors.HexColor("#eef1f4")


def _bs(valor):
    return f"{float(valor):,.2f}"


def generar_factura_pdf(venta, empresa):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title=f"Factura {venta.id}")
    estilos = getSampleStyleSheet()
    centro = ParagraphStyle("c", parent=estilos["Normal"], alignment=1, fontSize=9, leading=13)
    titulo = ParagraphStyle("t", parent=estilos["Title"], fontSize=18, textColor=AZUL, spaceAfter=2)
    blanco = ParagraphStyle("b", parent=estilos["Normal"], textColor=colors.white,
                            fontName="Helvetica-Bold", alignment=1)

    # Encabezado: empresa + datos de factura
    e = lambda t: escape(str(t or ""))  # evita que &, < o > rompan el marcado
    empresa_txt = [Paragraph(e(empresa.nombre), titulo),
                   Paragraph(f"{e(empresa.razon_social)}<br/>{e(empresa.direccion)}<br/>"
                             f"NIT: {e(empresa.nit)}<br/>Teléfono: {e(empresa.telefono)}<br/>"
                             f"Email: {e(empresa.correo)}", centro)]
    factura_txt = [Paragraph("FACTURA", ParagraphStyle("f", parent=blanco, textColor=AZUL, fontSize=14)), Spacer(1, 4),
                   Paragraph(f"<b>No. Factura:</b> {venta.id}<br/>"
                             f"<b>Fecha:</b> {venta.fecha:%d/%m/%Y}<br/>"
                             f"<b>Hora:</b> {venta.fecha:%H:%M:%S}<br/>"
                             f"<b>Vendedor:</b> {e(venta.vendedor.nombre)}<br/>"
                             f"<b>Estado:</b> {venta.estado}", estilos["Normal"])]
    cab = Table([[empresa_txt, factura_txt]], colWidths=[11 * cm, 6.5 * cm])
    cab.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("BOX", (1, 0), (1, 0), 1, AZUL),
                             ("BACKGROUND", (1, 0), (1, 0), GRIS)]))

    # Cliente
    c = venta.cliente
    cli = Table([[Paragraph("CLIENTE", blanco), "", "", ""],
                 ["NIT:", c.nit, "Teléfono:", c.telefono or ""],
                 ["Nombre:", c.nombre, "Dirección:", c.direccion or ""]],
                colWidths=[2.2 * cm, 6.3 * cm, 2.5 * cm, 6.5 * cm])
    cli.setStyle(TableStyle([("SPAN", (0, 0), (-1, 0)), ("BACKGROUND", (0, 0), (-1, 0), AZUL),
                             ("BOX", (0, 0), (-1, -1), 1, AZUL), ("FONTSIZE", (0, 1), (-1, -1), 9),
                             ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                             ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold")]))

    # Detalle
    filas = [["Cant.", "Descripción", "Precio unit.", "Precio total"]]
    for d in venta.detalles:
        filas.append([d.cantidad, d.producto.descripcion, _bs(d.precio_unitario), _bs(d.precio_total)])
    detalle = Table(filas, colWidths=[1.8 * cm, 9.2 * cm, 3.2 * cm, 3.3 * cm], repeatRows=1)
    estilo = [("BACKGROUND", (0, 0), (-1, 0), VERDE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
              ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
              ("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("ALIGN", (0, 0), (0, -1), "CENTER")]
    for i in range(1, len(filas)):
        if i % 2 == 0:
            estilo.append(("BACKGROUND", (0, i), (-1, i), GRIS))
    detalle.setStyle(TableStyle(estilo))

    tot = Table([["SUBTOTAL Bs.", _bs(venta.subtotal)],
                 [f"IVA ({float(venta.iva_porcentaje):.2f} %)", _bs(venta.iva)],
                 ["TOTAL Bs.", _bs(venta.total)]], colWidths=[4 * cm, 3.3 * cm], hAlign="RIGHT")
    tot.setStyle(TableStyle([("ALIGN", (1, 0), (1, -1), "RIGHT"),
                             ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                             ("FONTSIZE", (0, 0), (-1, -1), 10),
                             ("LINEABOVE", (0, 2), (-1, 2), 1, AZUL)]))

    elementos = [cab, Spacer(1, 14), cli, Spacer(1, 14), detalle, Spacer(1, 8), tot,
                 Spacer(1, 24), Paragraph("Gracias por su compra.", centro)]
    if venta.estado == "Anulada":
        elementos.insert(1, Paragraph("<font color='red'><b>*** FACTURA ANULADA ***</b></font>", centro))
    doc.build(elementos)
    buffer.seek(0)
    return buffer
