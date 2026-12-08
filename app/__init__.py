import os
import secrets

from flask import Flask, abort, render_template, request, session

from config import Config
from .extensions import db, login_manager


def create_app(config_class=Config):
    """Application Factory: construye y configura la aplicación."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Extensiones
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Inicie sesión para continuar."
    login_manager.login_message_category = "warning"

    # Modelos (necesario para crear tablas y para el user_loader)
    from . import models  # noqa: F401

    # Blueprints (un módulo por cada parte del sistema)
    from .blueprints import (auth, clientes, configuracion, main, productos,
                             proveedores, usuarios, ventas)
    for modulo in (auth, main, usuarios, clientes, proveedores, productos,
                   ventas, configuracion):
        app.register_blueprint(modulo.bp)

    # Protección CSRF sencilla para todas las peticiones POST
    @app.before_request
    def proteger_csrf():
        if request.method == "POST" and not app.config.get("TESTING"):
            enviado = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
            if not enviado or enviado != session.get("_csrf"):
                abort(400)

    @app.context_processor
    def variables_globales():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return {"csrf_token": session["_csrf"],
                "stock_minimo": app.config["STOCK_MINIMO"]}

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def error(e):
        return render_template("error.html", e=e), e.code

    # Crear tablas y datos de ejemplo si la base está vacía
    if app.config.get("AUTO_INIT", True):
        with app.app_context():
            from .seed import sembrar_si_vacio
            db.create_all()
            sembrar_si_vacio()

    return app
