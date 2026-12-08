import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps

from flask import abort, current_app
from flask_login import current_user
from werkzeug.utils import secure_filename

from .extensions import login_manager

BOLIVIA = timezone(timedelta(hours=-4))
EXTENSIONES_FOTO = {"png", "jpg", "jpeg", "webp", "gif", "bmp"}


def ahora():
    """Hora actual de Bolivia (UTC-4), sin zona horaria para guardar en BD."""
    return datetime.now(BOLIVIA).replace(tzinfo=None)


def q2(valor):
    return Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def roles_required(*roles):
    """Restringe una vista a los roles indicados."""
    def decorador(f):
        @wraps(f)
        def envoltura(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.rol.nombre not in roles:
                abort(403)
            return f(*args, **kwargs)
        return envoltura
    return decorador


def guardar_foto(archivo):
    """Guarda la foto subida y devuelve el nombre de archivo (o None)."""
    if not archivo or not archivo.filename:
        return None
    ext = archivo.filename.rsplit(".", 1)[-1].lower() if "." in archivo.filename else ""
    if ext not in EXTENSIONES_FOTO:
        return None
    nombre = f"{uuid.uuid4().hex}_{secure_filename(archivo.filename)}"
    ruta = os.path.join(current_app.config["UPLOAD_FOLDER"], nombre)
    archivo.save(ruta)
    return nombre


def borrar_foto(nombre):
    """Elimina el archivo físico de una foto si existe."""
    if not nombre:
        return
    ruta = os.path.join(current_app.config["UPLOAD_FOLDER"], nombre)
    if os.path.isfile(ruta):
        try:
            os.remove(ruta)
        except OSError:
            pass