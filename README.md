# Sistema de Facturación — Flask (TEM-742 · Proyecto de curso II-2026)

Aplicación empresarial monolítica con **Python + Flask** y patrón **Application Factory**.
Módulos: Login, Usuarios (roles), Clientes, Proveedores, Productos, Ventas (factura en PDF) y Configuración.

## Ejecutar en local
```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python run.py                  # abre http://127.0.0.1:5000
```
La primera vez se crean las tablas y datos de ejemplo automáticamente (SQLite: `facturacion.db`).

| Usuario | Clave | Rol |
|---|---|---|
| admin | admin123 | Administrador |
| julio | super123 | Supervisor |
| carlos / marta | vende123 | Vendedor |

> Cambie estas claves en producción (Configuración → Cambiar contraseña).

## Roles y permisos
| Módulo | Administrador | Supervisor | Vendedor |
|---|:-:|:-:|:-:|
| Panel con estadísticas | todo | todo | solo sus ventas |
| Usuarios | ✔ | – | – |
| Clientes | ✔ (CRUD) | ✔ (CRUD) | crear/editar |
| Proveedores | ✔ | ✔ | – |
| Productos | ✔ (CRUD) | ✔ (CRUD) | solo ver |
| Ventas / factura PDF | ✔ + anular | ✔ + anular | las suyas |
| Datos de la empresa / IVA | ✔ | solo ver | solo ver |

## Estructura (Application Factory)
```
run.py                 # punto de entrada
config.py              # Config / TestingConfig
app/__init__.py        # create_app(): extensiones, blueprints, CSRF, errores
app/extensions.py      # db, login_manager
app/models.py          # 9 tablas
app/services.py        # lógica de ventas (stock, IVA, anulación)
app/pdf.py             # factura PDF (ReportLab)
app/seed.py            # datos iniciales y de demostración
app/blueprints/        # auth, main, usuarios, clientes, proveedores, productos, ventas, configuracion
app/templates/         # Bootstrap 5
```

## Modelo de datos (9 tablas)
`roles` 1—N `usuarios` 1—N `ventas` N—1 `clientes` · `ventas` 1—N `detalle_ventas` N—1 `productos`
· `proveedores` 1—N `productos` N—1 `categorias` · `empresa` (datos de facturación e IVA).

## Cumplimiento de los requisitos del docente
1. Patrón Application Factory → `app/__init__.py::create_app`
2. Autenticación con roles → Flask-Login + decorador `roles_required`
3. Panel administrativo con métricas → `/` (tarjetas, gráfico 7 días, top productos, stock bajo, ventas por vendedor)
4. BD relacional normalizada, ≥ 8 tablas → 9 tablas con claves foráneas
5. CRUD en todos los módulos → usuarios, clientes, proveedores, productos (+ ventas con anulación)
6. Interfaz Bootstrap 5 + Bootstrap Icons + Chart.js
7. Repositorio público en GitHub → ver pasos abajo
8. Despliegue → Render (`render.yaml` y `Procfile` incluidos)

## Subir a GitHub
```bash
git init && git add . && git commit -m "Sistema de facturación Flask"
git branch -M main
git remote add origin https://github.com/USUARIO/sistema-facturacion.git
git push -u origin main
```

## Desplegar en Render
1. Render → **New → Blueprint** → elija el repositorio (usa `render.yaml`: servicio web + PostgreSQL).
2. Render define `DATABASE_URL` y `SECRET_KEY`; las tablas y datos de ejemplo se crean al primer arranque.
3. Copie la URL pública para la entrega.
> El plan gratuito de PostgreSQL en Render caduca; si se vence, cree otra base y actualice `DATABASE_URL`.
> Las fotos de productos se guardan en disco y se pierden al redeplegar en el plan gratuito.

## Notas de diseño
- Los precios incluyen IVA (como en el sistema original): la factura desglosa subtotal e IVA del total.
- Las eliminaciones son **bajas lógicas** (`activo = False`) para no romper el historial de ventas.
- Anular una venta devuelve las existencias al inventario.
- Protección CSRF en formularios y peticiones fetch; contraseñas con hash (Werkzeug).
