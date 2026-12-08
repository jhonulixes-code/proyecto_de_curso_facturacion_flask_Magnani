from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..extensions import db
from ..models import Rol, Usuario
from ..utils import roles_required

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@bp.route("/")
@roles_required("Administrador")
def lista():
    q = request.args.get("q", "").strip()
    consulta = Usuario.query.filter_by(activo=True)
    if q:
        patron = f"%{q}%"
        consulta = consulta.filter(db.or_(Usuario.nombre.ilike(patron),
                                          Usuario.usuario.ilike(patron),
                                          Usuario.correo.ilike(patron)))
    pag = consulta.order_by(Usuario.id).paginate(
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["POR_PAGINA"], error_out=False)
    return render_template("usuarios/lista.html", pag=pag, q=q)


def _guardar(usuario=None):
    f = request.form
    nombre, correo = f.get("nombre", "").strip(), f.get("correo", "").strip()
    user, clave = f.get("usuario", "").strip(), f.get("clave", "")
    rol_id = f.get("rol_id", type=int)
    nuevo = usuario is None

    if not (nombre and correo and user and rol_id) or (nuevo and not clave):
        flash("Complete todos los campos obligatorios.", "danger")
        return None
    if len(clave) and len(clave) < 6:
        flash("La clave debe tener al menos 6 caracteres.", "danger")
        return None
    repetido = Usuario.query.filter(db.or_(Usuario.usuario == user, Usuario.correo == correo))
    if usuario:
        repetido = repetido.filter(Usuario.id != usuario.id)
    if repetido.first():
        flash("El usuario o el correo ya existen.", "danger")
        return None

    if nuevo:
        usuario = Usuario()
        db.session.add(usuario)
    usuario.nombre, usuario.correo, usuario.usuario, usuario.rol_id = nombre, correo, user, rol_id
    if clave:
        usuario.set_clave(clave)
    db.session.commit()
    return usuario


@bp.route("/nuevo", methods=["GET", "POST"])
@roles_required("Administrador")
def nuevo():
    if request.method == "POST" and _guardar():
        flash("Usuario creado correctamente.", "success")
        return redirect(url_for("usuarios.lista"))
    return render_template("usuarios/form.html", obj=None, roles=Rol.query.all())


@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@roles_required("Administrador")
def editar(id):
    obj = db.get_or_404(Usuario, id)
    if request.method == "POST" and _guardar(obj):
        flash("Usuario actualizado correctamente.", "success")
        return redirect(url_for("usuarios.lista"))
    return render_template("usuarios/form.html", obj=obj, roles=Rol.query.all())


@bp.route("/<int:id>/eliminar", methods=["POST"])
@roles_required("Administrador")
def eliminar(id):
    obj = db.get_or_404(Usuario, id)
    if obj.id == current_user.id:
        flash("No puede eliminar su propio usuario.", "danger")
    else:
        obj.activo = False  # baja lógica: conserva el historial de ventas
        db.session.commit()
        flash("Usuario eliminado.", "success")
    return redirect(url_for("usuarios.lista"))
