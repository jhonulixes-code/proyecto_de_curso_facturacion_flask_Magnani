
from .extensions import db
from .models import Cliente, Empresa, Rol, Usuario


def sembrar_si_vacio():
    if Rol.query.first():
        return

    roles = {n: Rol(nombre=n) for n in ("Administrador", "Supervisor", "Vendedor")}
    db.session.add_all(roles.values())

    admin = Usuario(
        nombre="Magnani Cahuana Juan Ulises",
        correo="josh.ulixes@gmail.com",
        usuario="admin",
        rol=roles["Administrador"],
    )
    admin.set_clave("admin123")
    db.session.add(admin)

    db.session.add(Empresa(
        nit="8041",
        nombre="Sistema de Venta y Facturacion",
        razon_social="Ventas y más",
        telefono="73525612",
        correo="info@empresa.com",
        direccion="La Paz - El Alto, Bolivia",
        iva=12,
    ))

    db.session.add(Cliente(
        nit="C/F",
        nombre="CF",
        telefono="0",
        direccion="Ciudad",
    ))

    db.session.commit()