from datetime import datetime, time, timedelta

from flask import Blueprint, current_app, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from ..extensions import db
from ..models import Cliente, DetalleVenta, Producto, Usuario, Venta
from ..utils import ahora

bp = Blueprint("main", __name__)

NOMBRES_DIA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


@bp.route("/")
@login_required
def inicio():
    """Panel principal con estadísticas. El vendedor solo ve sus propias ventas."""
    es_vendedor = current_user.rol.nombre == "Vendedor"
    hoy = ahora().date()
    desde_hoy = datetime.combine(hoy, time.min)
    desde_mes = datetime.combine(hoy.replace(day=1), time.min)
    desde_7 = datetime.combine(hoy - timedelta(days=6), time.min)

    pagadas = Venta.query.filter(Venta.estado == "Pagada")
    if es_vendedor:
        pagadas = pagadas.filter(Venta.usuario_id == current_user.id)

    def suma(q):
        return float(q.with_entities(func.coalesce(func.sum(Venta.total), 0)).scalar())

    stats = {
        "ventas_hoy": pagadas.filter(Venta.fecha >= desde_hoy).count(),
        "total_hoy": suma(pagadas.filter(Venta.fecha >= desde_hoy)),
        "ventas_mes": pagadas.filter(Venta.fecha >= desde_mes).count(),
        "total_mes": suma(pagadas.filter(Venta.fecha >= desde_mes)),
        "clientes": Cliente.query.filter_by(activo=True).count(),
        "productos": Producto.query.filter_by(activo=True).count(),
    }

    # Ventas de los últimos 7 días
    por_dia = {hoy - timedelta(days=i): 0.0 for i in range(6, -1, -1)}
    for v in pagadas.filter(Venta.fecha >= desde_7).all():
        por_dia[v.fecha.date()] += float(v.total)
    grafico = {"etiquetas": [f"{NOMBRES_DIA[d.weekday()]} {d.day}" for d in por_dia],
               "valores": [round(x, 2) for x in por_dia.values()]}

    # Productos más vendidos
    q_top = (db.session.query(Producto.descripcion, func.sum(DetalleVenta.cantidad))
             .join(DetalleVenta, DetalleVenta.producto_id == Producto.id)
             .join(Venta, Venta.id == DetalleVenta.venta_id)
             .filter(Venta.estado == "Pagada"))
    if es_vendedor:
        q_top = q_top.filter(Venta.usuario_id == current_user.id)
    top = q_top.group_by(Producto.id, Producto.descripcion) \
               .order_by(func.sum(DetalleVenta.cantidad).desc()).limit(5).all()

    # Ventas por vendedor del mes (solo administración)
    por_vendedor = []
    if not es_vendedor:
        por_vendedor = (db.session.query(Usuario.nombre, func.count(Venta.id),
                                         func.sum(Venta.total))
                        .join(Venta, Venta.usuario_id == Usuario.id)
                        .filter(Venta.estado == "Pagada", Venta.fecha >= desde_mes)
                        .group_by(Usuario.id, Usuario.nombre)
                        .order_by(func.sum(Venta.total).desc()).all())

    stock_bajo = (Producto.query.filter(Producto.activo.is_(True),
                                        Producto.existencia <= current_app.config["STOCK_MINIMO"])
                  .order_by(Producto.existencia).limit(8).all())
    ultimas = pagadas.order_by(Venta.fecha.desc()).limit(5).all()

    return render_template("inicio.html", stats=stats, grafico=grafico, top=top,
                           por_vendedor=por_vendedor, stock_bajo=stock_bajo,
                           ultimas=ultimas, es_vendedor=es_vendedor)
