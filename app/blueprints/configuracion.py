from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Empresa
from ..utils import roles_required

bp = Blueprint("configuracion", __name__, url_prefix="/configuracion")


@bp.route("/")
@login_required
def index():
    return render_template("configuracion/index.html", empresa=Empresa.query.first())


@bp.route("/clave", methods=["POST"])
@login_required
def cambiar_clave():
    actual = request.form.get("actual", "")
    nueva, confirmar = request.form.get("nueva", ""), request.form.get("confirmar", "")
    if not current_user.check_clave(actual):
        flash("La contraseña actual es incorrecta.", "danger")
    elif len(nueva) < 6:
        flash("La nueva contraseña debe tener al menos 6 caracteres.", "danger")
    elif nueva != confirmar:
        flash("La confirmación no coincide con la nueva contraseña.", "danger")
    else:
        current_user.set_clave(nueva)
        db.session.commit()
        flash("Contraseña actualizada correctamente.", "success")
    return redirect(url_for("configuracion.index"))


@bp.route("/empresa", methods=["POST"])
@roles_required("Administrador")
def guardar_empresa():
    e = Empresa.query.first()
    f = request.form
    try:
        iva = Decimal(f.get("iva", "0").replace(",", "."))
        if not (0 <= iva <= 100):
            raise InvalidOperation
    except InvalidOperation:
        flash("El IVA debe ser un número entre 0 y 100.", "danger")
        return redirect(url_for("configuracion.index"))
    if not (f.get("nit", "").strip() and f.get("nombre", "").strip()):
        flash("El NIT y el nombre de la empresa son obligatorios.", "danger")
        return redirect(url_for("configuracion.index"))
    e.nit, e.nombre = f["nit"].strip(), f["nombre"].strip()
    e.razon_social, e.telefono = f.get("razon_social", "").strip(), f.get("telefono", "").strip()
    e.correo, e.direccion, e.iva = f.get("correo", "").strip(), f.get("direccion", "").strip(), iva
    db.session.commit()
    flash("Datos actualizados correctamente.", "success")
    return redirect(url_for("configuracion.index"))
