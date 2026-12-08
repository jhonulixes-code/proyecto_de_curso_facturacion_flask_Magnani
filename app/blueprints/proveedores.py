from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from ..extensions import db
from ..models import Proveedor
from ..utils import roles_required

bp = Blueprint("proveedores", __name__, url_prefix="/proveedores")
PERMITIDOS = ("Administrador", "Supervisor")


@bp.route("/")
@roles_required(*PERMITIDOS)
def lista():
    q = request.args.get("q", "").strip()
    consulta = Proveedor.query.filter_by(activo=True)
    if q:
        patron = f"%{q}%"
        consulta = consulta.filter(db.or_(Proveedor.nombre.ilike(patron),
                                          Proveedor.contacto.ilike(patron)))
    pag = consulta.order_by(Proveedor.id).paginate(
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["POR_PAGINA"], error_out=False)
    return render_template("proveedores/lista.html", pag=pag, q=q)


def _guardar(obj=None):
    f = request.form
    nombre = f.get("nombre", "").strip()
    if not nombre:
        flash("El nombre del proveedor es obligatorio.", "danger")
        return None
    if obj is None:
        obj = Proveedor()
        db.session.add(obj)
    obj.nombre = nombre
    obj.contacto = f.get("contacto", "").strip()
    obj.telefono = f.get("telefono", "").strip()
    obj.direccion = f.get("direccion", "").strip()
    db.session.commit()
    return obj


@bp.route("/nuevo", methods=["GET", "POST"])
@roles_required(*PERMITIDOS)
def nuevo():
    if request.method == "POST" and _guardar():
        flash("Proveedor guardado correctamente.", "success")
        return redirect(url_for("proveedores.lista"))
    return render_template("proveedores/form.html", obj=None)


@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@roles_required(*PERMITIDOS)
def editar(id):
    obj = db.get_or_404(Proveedor, id)
    if request.method == "POST" and _guardar(obj):
        flash("Proveedor actualizado correctamente.", "success")
        return redirect(url_for("proveedores.lista"))
    return render_template("proveedores/form.html", obj=obj)


@bp.route("/<int:id>/eliminar", methods=["POST"])
@roles_required(*PERMITIDOS)
def eliminar(id):
    obj = db.get_or_404(Proveedor, id)
    obj.activo = False
    db.session.commit()
    flash("Proveedor eliminado.", "success")
    return redirect(url_for("proveedores.lista"))
