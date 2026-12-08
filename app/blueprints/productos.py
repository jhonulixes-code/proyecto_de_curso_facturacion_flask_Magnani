from decimal import Decimal, InvalidOperation

from flask import (Blueprint, current_app, flash, jsonify, redirect,
                   render_template, request, url_for)
from flask_login import login_required

from ..extensions import db
from ..models import Producto, Proveedor
from ..utils import borrar_foto, guardar_foto, q2, roles_required

bp = Blueprint("productos", __name__, url_prefix="/productos")
PERMITIDOS = ("Administrador", "Supervisor")


@bp.route("/")
@login_required
def lista():
    q = request.args.get("q", "").strip()
    consulta = Producto.query.filter_by(activo=True)
    if q:
        patron = f"%{q}%"
        consulta = consulta.filter(db.or_(Producto.descripcion.ilike(patron),
                                          Producto.codigo.ilike(patron)))
    pag = consulta.order_by(Producto.id.desc()).paginate(
        page=request.args.get("page", 1, type=int),
        per_page=current_app.config["POR_PAGINA"], error_out=False)
    return render_template("productos/lista.html", pag=pag, q=q)


def _siguiente_codigo():
    ultimo = Producto.query.order_by(Producto.id.desc()).first()
    num = (ultimo.id + 1) if ultimo else 1
    while Producto.query.filter_by(codigo=str(num)).first():
        num += 1
    return str(num)


def _guardar(obj=None):
    f = request.form
    desc = f.get("descripcion", "").strip()
    proveedor_id = f.get("proveedor_id", type=int)
    codigo = f.get("codigo", "").strip()
    try:
        precio = q2(Decimal(f.get("precio", "").replace(",", ".")))
        existencia = int(f.get("existencia", "0") or 0) if obj is None else obj.existencia
    except (InvalidOperation, ValueError):
        flash("Precio o cantidad inválidos.", "danger")
        return None

    if not (desc and proveedor_id) or precio < 0 or existencia < 0:
        flash("Complete los campos obligatorios con valores válidos.", "danger")
        return None

    if not codigo:
        codigo = obj.codigo if obj else _siguiente_codigo()

    repetido = Producto.query.filter_by(codigo=codigo)
    if obj:
        repetido = repetido.filter(Producto.id != obj.id)
    if repetido.first():
        flash("Ya existe un producto con ese código.", "danger")
        return None

    if obj is None:
        obj = Producto()
        db.session.add(obj)
    obj.codigo = codigo
    obj.descripcion = desc
    obj.proveedor_id = proveedor_id
    obj.precio = precio
    if obj.id is None:
        obj.existencia = existencia

    if f.get("quitar_foto") == "1" and obj.foto:
        borrar_foto(obj.foto)
        obj.foto = None

    archivo_foto = request.files.get("foto")
    if archivo_foto and archivo_foto.filename:
        foto = guardar_foto(archivo_foto)
        if not foto:
            flash("Formato de imagen no válido. Use PNG, JPG, JPEG o WEBP.", "danger")
            return None
        if obj.foto:
            borrar_foto(obj.foto)
        obj.foto = foto

    db.session.commit()
    return obj


def _contexto():
    return {"proveedores": Proveedor.query.filter_by(activo=True).order_by(Proveedor.nombre).all()}


@bp.route("/nuevo", methods=["GET", "POST"])
@roles_required(*PERMITIDOS)
def nuevo():
    ctx = _contexto()
    if not ctx["proveedores"]:
        flash("Primero debe registrar al menos un proveedor.", "warning")
    if request.method == "POST" and _guardar():
        flash("Producto guardado correctamente.", "success")
        return redirect(url_for("productos.nuevo"))
    return render_template("productos/form.html", obj=None, **_contexto())


@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@roles_required(*PERMITIDOS)
def editar(id):
    obj = db.get_or_404(Producto, id)
    if request.method == "POST" and _guardar(obj):
        flash("Producto actualizado correctamente.", "success")
        return redirect(url_for("productos.editar", id=obj.id))
    return render_template("productos/form.html", obj=obj, **_contexto())


@bp.route("/<int:id>/eliminar", methods=["POST"])
@roles_required(*PERMITIDOS)
def eliminar(id):
    obj = db.get_or_404(Producto, id)
    obj.activo = False
    db.session.commit()
    flash("Producto eliminado.", "success")
    return redirect(url_for("productos.lista"))


@bp.route("/<int:id>/agregar-stock", methods=["POST"])
@roles_required(*PERMITIDOS)
def agregar_stock(id):
    obj = db.get_or_404(Producto, id)
    d = request.get_json(silent=True) or request.form
    try:
        cantidad = int(d.get("cantidad", 0))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Cantidad inválida."), 400
    if cantidad <= 0:
        return jsonify(ok=False, error="La cantidad debe ser mayor a cero."), 400

    precio_raw = str(d.get("precio", "")).strip()
    if precio_raw:
        try:
            nuevo_precio = q2(Decimal(precio_raw.replace(",", ".")))
            if nuevo_precio < 0:
                raise InvalidOperation
            obj.precio = nuevo_precio
        except InvalidOperation:
            return jsonify(ok=False, error="Precio inválido."), 400

    obj.existencia += cantidad
    db.session.commit()
    return jsonify(
        ok=True,
        id=obj.id,
        existencia=obj.existencia,
        precio=f"{float(obj.precio):.2f}",
    )


@bp.route("/api/codigo/<codigo>")
@login_required
def api_por_codigo(codigo):
    p = Producto.query.filter_by(codigo=codigo, activo=True).first()
    if not p:
        return jsonify(ok=False), 404
    return jsonify(ok=True, id=p.id, codigo=p.codigo, descripcion=p.descripcion,
                   precio=float(p.precio), existencia=p.existencia)