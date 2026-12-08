import os

basedir = os.path.abspath(os.path.dirname(__file__))


def _database_uri():
    uri = os.environ.get("DATABASE_URL", "sqlite:///" + os.path.join(basedir, "facturacion.db"))
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)
    return uri


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cambiar-esta-clave-en-produccion")
    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(basedir, "app", "static", "uploads")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024 * 1024  # Hasta 8 GB permitidos
    POR_PAGINA = 10
    STOCK_MINIMO = 5
    AUTO_INIT = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"