from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager
from .utils import ahora


class Rol(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(30), unique=True, nullable=False)

    usuarios = db.relationship("Usuario", back_populates="rol")


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(100), unique=True, nullable=False)
    usuario = db.Column(db.String(30), unique=True, nullable=False)
    clave_hash = db.Column(db.String(255), nullable=False)
    rol_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    creado = db.Column(db.DateTime, default=ahora)

    rol = db.relationship("Rol", back_populates="usuarios")
    ventas = db.relationship("Venta", back_populates="vendedor")

    def set_clave(self, clave):
        self.clave_hash = generate_password_hash(clave)

    def check_clave(self, clave):
        return check_password_hash(self.clave_hash, clave)

    @property
    def is_active(self):
        return bool(self.activo)


@login_manager.user_loader
def cargar_usuario(user_id):
    return db.session.get(Usuario, int(user_id))


class Cliente(db.Model):
    __tablename__ = "clientes"
    id = db.Column(db.Integer, primary_key=True)
    nit = db.Column(db.String(20), nullable=False, index=True)
    nombre = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(200))
    activo = db.Column(db.Boolean, default=True, nullable=False)

    ventas = db.relationship("Venta", back_populates="cliente")


class Proveedor(db.Model):
    __tablename__ = "proveedores"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    contacto = db.Column(db.String(100))
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(200))
    fecha = db.Column(db.DateTime, default=ahora)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    productos = db.relationship("Producto", back_populates="proveedor")


class Producto(db.Model):
    __tablename__ = "productos"
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    descripcion = db.Column(db.String(150), nullable=False)
    proveedor_id = db.Column(db.Integer, db.ForeignKey("proveedores.id"), nullable=False)
    precio = db.Column(db.Numeric(12, 2), nullable=False)
    existencia = db.Column(db.Integer, default=0, nullable=False)
    foto = db.Column(db.String(200))
    fecha = db.Column(db.DateTime, default=ahora)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    proveedor = db.relationship("Proveedor", back_populates="productos")
    detalles = db.relationship("DetalleVenta", back_populates="producto")


class Venta(db.Model):
    __tablename__ = "ventas"
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, default=ahora, nullable=False, index=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    estado = db.Column(db.String(10), default="Pagada", nullable=False)
    subtotal = db.Column(db.Numeric(12, 2), default=0, nullable=False)
    iva_porcentaje = db.Column(db.Numeric(5, 2), default=0, nullable=False)
    iva = db.Column(db.Numeric(12, 2), default=0, nullable=False)
    total = db.Column(db.Numeric(12, 2), default=0, nullable=False)

    cliente = db.relationship("Cliente", back_populates="ventas")
    vendedor = db.relationship("Usuario", back_populates="ventas")
    detalles = db.relationship("DetalleVenta", back_populates="venta",
                               cascade="all, delete-orphan")


class DetalleVenta(db.Model):
    __tablename__ = "detalle_ventas"
    id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey("ventas.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Numeric(12, 2), nullable=False)

    venta = db.relationship("Venta", back_populates="detalles")
    producto = db.relationship("Producto", back_populates="detalles")

    @property
    def precio_total(self):
        return self.precio_unitario * self.cantidad


class Empresa(db.Model):
    __tablename__ = "empresa"
    id = db.Column(db.Integer, primary_key=True)
    nit = db.Column(db.String(20), nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    razon_social = db.Column(db.String(100))
    telefono = db.Column(db.String(20))
    correo = db.Column(db.String(100))
    direccion = db.Column(db.String(200))
    iva = db.Column(db.Numeric(5, 2), default=13, nullable=False)