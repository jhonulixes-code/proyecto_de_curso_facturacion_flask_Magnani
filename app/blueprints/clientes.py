from flask import (Blueprint, current_app, flash, jsonify, redirect,
                   render_template, request, url_for)
from flask_login import login_required

from ..extensions import db
from ..models import Cliente
from ..utils import roles_required

bp = Blueprint("clientes", __name__, url_prefix="/clientes")


@bp.route("/")
@login_required
def lista():
    q = request.args.get("q", "").strip()
    consulta = Cliente.query.filter_by(activo=True)
    if q:
        patron = f"%{q}%"
        consulta = consulta.filter(db.or_(Cliente.nombre.ilike(patron), Cliente.nit.ilike(patron)))
    pag = consulta.order_by(Cliente.id).paginate(
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["POR_PAGINA"], error_out=False)
    return render_template("clientes/lista.html", pag=pag, q=q)


def _guardar(obj=None):
    f = request.form
    nit, nombre = f.get("nit", "").strip(), f.get("nombre", "").strip()
    if not (nit and nombre):
        flash("El NIT y el nombre son obligatorios.", "danger")
        return None
    if obj is None:
        obj = Cliente()
        db.session.add(obj)
    obj.nit, obj.nombre = nit, nombre
    obj.telefono, obj.direccion = f.get("telefono", "").strip(), f.get("direccion", "").strip()
    db.session.commit()
    return obj


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    if request.method == "POST" and _guardar():
        flash("Cliente guardado correctamente.", "success")
        return redirect(url_for("clientes.lista"))
    return render_template("clientes/form.html", obj=None)


@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
def editar(id):
    obj = db.get_or_404(Cliente, id)
    if request.method == "POST" and _guardar(obj):
        flash("Cliente actualizado correctamente.", "success")
        return redirect(url_for("clientes.lista"))
    return render_template("clientes/form.html", obj=obj)


@bp.route("/<int:id>/eliminar", methods=["POST"])
@roles_required("Administrador", "Supervisor")
def eliminar(id):
    obj = db.get_or_404(Cliente, id)
    if obj.nit == "C/F":
        flash("El cliente «Consumidor final» no puede eliminarse.", "danger")
    else:
        obj.activo = False
        db.session.commit()
        flash("Cliente eliminado.", "success")
    return redirect(url_for("clientes.lista"))


# ---- API usada por la pantalla de Nueva venta ----
@bp.route("/api/nit/<nit>")
@login_required
def api_por_nit(nit):
    c = Cliente.query.filter_by(nit=nit, activo=True).first()
    if not c:
        return jsonify(ok=False), 404
    return jsonify(ok=True, id=c.id, nit=c.nit, nombre=c.nombre,
                   telefono=c.telefono or "", direccion=c.direccion or "")


@bp.route("/api/crear", methods=["POST"])
@login_required
def api_crear():
    d = request.get_json(silent=True) or {}
    nit, nombre = str(d.get("nit", "")).strip(), str(d.get("nombre", "")).strip()
    if not (nit and nombre):
        return jsonify(ok=False, error="El NIT y el nombre son obligatorios."), 400
    c = Cliente(nit=nit, nombre=nombre, telefono=str(d.get("telefono", "")).strip(),
                direccion=str(d.get("direccion", "")).strip())
    db.session.add(c)
    db.session.commit()
    return jsonify(ok=True, id=c.id, nit=c.nit, nombre=c.nombre,
                   telefono=c.telefono, direccion=c.direccion)
