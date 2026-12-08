"""Lógica de negocio de ventas (separada de las rutas)."""
from decimal import Decimal

from .extensions import db
from .models import Cliente, DetalleVenta, Empresa, Producto, Venta
from .utils import ahora, q2


class VentaError(Exception):
    pass


def crear_venta(cliente_id, usuario_id, items, fecha=None):
    """Registra una venta y descuenta el inventario.

    items: lista de dicts {"producto_id": int, "cantidad": int}
    Los precios de producto ya incluyen IVA: el IVA se desglosa del total.
    """
    try:
        if not items:
            raise VentaError("Agregue al menos un producto a la venta.")
        cliente = db.session.get(Cliente, cliente_id)
        if not cliente or not cliente.activo:
            raise VentaError("Seleccione un cliente válido.")
        empresa = Empresa.query.first()
        porcentaje = Decimal(empresa.iva) if empresa else Decimal("13")

        # Une líneas repetidas del mismo producto
        agrupado = {}
        for it in items:
            try:
                pid, cant = int(it["producto_id"]), int(it["cantidad"])
            except (KeyError, TypeError, ValueError):
                raise VentaError("Datos de producto inválidos.")
            if cant <= 0:
                raise VentaError("La cantidad debe ser mayor a cero.")
            agrupado[pid] = agrupado.get(pid, 0) + cant

        venta = Venta(cliente_id=cliente.id, usuario_id=usuario_id,
                      fecha=fecha or ahora(), estado="Pagada",
                      iva_porcentaje=porcentaje)
        total = Decimal("0")
        for pid, cant in agrupado.items():
            p = db.session.get(Producto, pid)
            if not p or not p.activo:
                raise VentaError("Uno de los productos ya no está disponible.")
            if cant > p.existencia:
                raise VentaError(
                    f"Stock insuficiente de «{p.descripcion}» (disponible: {p.existencia}).")
            p.existencia -= cant
            venta.detalles.append(DetalleVenta(producto=p, cantidad=cant,
                                               precio_unitario=p.precio))
            total += p.precio * cant

        venta.total = q2(total)
        venta.subtotal = q2(total / (1 + porcentaje / 100))
        venta.iva = venta.total - venta.subtotal
        db.session.add(venta)
        db.session.commit()
        return venta
    except VentaError:
        db.session.rollback()
        raise


def anular_venta(venta):
    """Marca la venta como anulada y devuelve las existencias al inventario."""
    if venta.estado == "Anulada":
        raise VentaError("La venta ya está anulada.")
    for d in venta.detalles:
        d.producto.existencia += d.cantidad
    venta.estado = "Anulada"
    db.session.commit()
