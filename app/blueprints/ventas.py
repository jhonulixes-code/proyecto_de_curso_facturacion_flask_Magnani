from datetime import datetime, time, timedelta

from flask import (Blueprint, abort, current_app, flash, jsonify, redirect,
                   render_template, request, send_file, url_for)
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Empresa, Producto, Venta
from ..pdf import generar_factura_pdf
from ..services import VentaError, anular_venta, crear_venta
from ..utils import roles_required

bp = Blueprint("ventas", __name__, url_prefix="/ventas")


def _fecha(texto):
    try:
        return datetime.strptime(texto, "%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def _venta_visible(id):
    """El vendedor solo puede ver sus propias ventas."""
    v = db.get_or_404(Venta, id)
    if current_user.rol.nombre == "Vendedor" and v.usuario_id != current_user.id:
        abort(403)
    return v


@bp.route("/")
@login_required
def lista():
    consulta = Venta.query
    if current_user.rol.nombre == "Vendedor":
        consulta = consulta.filter(Venta.usuario_id == current_user.id)

    numero = request.args.get("numero", type=int)
    desde, hasta = _fecha(request.args.get("desde")), _fecha(request.args.get("hasta"))
    if numero:
        consulta = consulta.filter(Venta.id == numero)
    if desde:
        consulta = consulta.filter(Venta.fecha >= datetime.combine(desde, time.min))
    if hasta:
        consulta = consulta.filter(Venta.fecha < datetime.combine(hasta, time.min) + timedelta(days=1))

    pag = consulta.order_by(Venta.fecha.desc()).paginate(
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["POR_PAGINA"], error_out=False)
    return render_template("ventas/lista.html", pag=pag)


@bp.route("/nueva")
@login_required
def nueva():
    productos = Producto.query.filter_by(activo=True).order_by(Producto.codigo).all()
    iva = float(Empresa.query.first().iva)
    return render_template("ventas/nueva.html", productos=productos, iva=iva)


@bp.route("/nueva", methods=["POST"])
@login_required
def guardar():
    datos = request.get_json(silent=True) or {}
    try:
        venta = crear_venta(datos.get("cliente_id"), current_user.id, datos.get("items", []))
    except VentaError as e:
        return jsonify(ok=False, error=str(e)), 400
    return jsonify(ok=True, id=venta.id, pdf=url_for("ventas.pdf", id=venta.id),
                   lista=url_for("ventas.lista"))


@bp.route("/<int:id>/pdf")
@login_required
def pdf(id):
    venta = _venta_visible(id)
    archivo = generar_factura_pdf(venta, Empresa.query.first())
    return send_file(archivo, mimetype="application/pdf", download_name=f"factura_{venta.id}.pdf")


@bp.route("/<int:id>/anular", methods=["POST"])
@roles_required("Administrador", "Supervisor")
def anular(id):
    venta = db.get_or_404(Venta, id)
    try:
        anular_venta(venta)
        flash(f"Venta No. {venta.id} anulada. El stock fue devuelto al inventario.", "success")
    except VentaError as e:
        flash(str(e), "danger")
    return redirect(request.referrer or url_for("ventas.lista"))
