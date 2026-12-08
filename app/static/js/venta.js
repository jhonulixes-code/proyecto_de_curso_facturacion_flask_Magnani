// Pantalla "Nueva venta": búsqueda de cliente/producto y armado del detalle.
(() => {
    const $ = (id) => document.getElementById(id);
    let cliente = null;       // {id, nit, nombre, ...}
    let producto = null;      // producto buscado actualmente
    let items = [];           // [{id, codigo, descripcion, precio, existencia, cantidad}]
  
    const fmt = (n) => Number(n).toFixed(2);
    const mostrarError = (t) => { $('msg').textContent = t; $('msg').classList.toggle('d-none', !t); };
  
    const pedir = async (url, opciones = {}) => {
      const r = await fetch(url, { ...opciones, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': CSRF } });
      return { ok: r.ok, datos: await r.json().catch(() => ({})) };
    };
  
    // ---- Cliente ----
    function fijarCliente(c) {
      cliente = c;
      $('nit').value = c ? c.nit : '';
      $('cli_nombre').value = c ? c.nombre : '';
      $('cli_tel').value = c ? c.telefono : '';
      $('cli_dir').value = c ? c.direccion : '';
      $('cli_msg').textContent = '';
    }
    async function buscarCliente() {
      const nit = $('nit').value.trim();
      if (!nit) return;
      const { ok, datos } = await pedir('/clientes/api/nit/' + encodeURIComponent(nit));
      if (ok) fijarCliente(datos);
      else { fijarCliente(null); $('nit').value = nit; $('cli_msg').textContent = 'Cliente no encontrado. Use «Nuevo cliente».'; }
    }
    $('nit').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); buscarCliente(); } });
    $('nit').addEventListener('change', buscarCliente);
  
    $('btnGuardarCliente').addEventListener('click', async () => {
      const cuerpo = { nit: $('n_nit').value, nombre: $('n_nombre').value, telefono: $('n_tel').value, direccion: $('n_dir').value };
      const { ok, datos } = await pedir('/clientes/api/crear', { method: 'POST', body: JSON.stringify(cuerpo) });
      if (!ok) { $('n_msg').textContent = datos.error || 'No se pudo guardar el cliente.'; return; }
      fijarCliente(datos);
      bootstrap.Modal.getInstance($('modalCliente')).hide();
      ['n_nit', 'n_nombre', 'n_tel', 'n_dir'].forEach((i) => $(i).value = '');
      $('n_msg').textContent = '';
    });
  
    // ---- Producto ----
    function limpiarProducto() {
      producto = null;
      $('codigo').value = ''; $('p_desc').textContent = '-'; $('p_exist').textContent = '-';
      $('p_precio').textContent = '0.00'; $('p_total').textContent = '0.00';
      $('p_cant').value = 1; $('p_cant').disabled = true; $('btnAgregar').disabled = true;
    }
    async function buscarProducto() {
      const codigo = $('codigo').value.trim();
      if (!codigo) return;
      const { ok, datos } = await pedir('/productos/api/codigo/' + encodeURIComponent(codigo));
      if (!ok) { limpiarProducto(); mostrarError('Producto no encontrado.'); return; }
      mostrarError('');
      producto = datos;
      $('p_desc').textContent = datos.descripcion; $('p_exist').textContent = datos.existencia;
      $('p_precio').textContent = fmt(datos.precio);
      $('p_cant').disabled = datos.existencia < 1; $('btnAgregar').disabled = datos.existencia < 1;
      actualizarLinea();
      $('p_cant').focus();
    }
    function actualizarLinea() {
      if (producto) $('p_total').textContent = fmt(producto.precio * (parseInt($('p_cant').value) || 0));
    }
    $('codigo').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); buscarProducto(); } });
    $('codigo').addEventListener('change', buscarProducto);
    $('p_cant').addEventListener('input', actualizarLinea);
    $('p_cant').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); agregar(); } });
    $('btnAgregar').addEventListener('click', agregar);
  
    function agregar() {
      if (!producto) return;
      const cant = parseInt($('p_cant').value);
      if (!cant || cant < 1) { mostrarError('La cantidad debe ser mayor a cero.'); return; }
      const existente = items.find((i) => i.id === producto.id);
      const total = (existente ? existente.cantidad : 0) + cant;
      if (total > producto.existencia) { mostrarError('Stock insuficiente. Disponible: ' + producto.existencia); return; }
      mostrarError('');
      if (existente) existente.cantidad = total; else items.push({ ...producto, cantidad: cant });
      limpiarProducto(); dibujar(); $('codigo').focus();
    }
  
    // ---- Detalle y totales ----
    function dibujar() {
      $('detalle').innerHTML = items.map((i, n) => `
        <tr><td>${i.codigo}</td><td>${i.descripcion}</td><td>${i.existencia}</td><td>${i.cantidad}</td>
        <td class="text-end">${fmt(i.precio)}</td><td class="text-end">${fmt(i.precio * i.cantidad)}</td>
        <td><button class="btn btn-sm btn-danger" data-n="${n}"><i class="bi bi-trash"></i></button></td></tr>`).join('');
      const total = items.reduce((s, i) => s + i.precio * i.cantidad, 0);
      const subtotal = total / (1 + IVA / 100);
      $('t_sub').textContent = fmt(subtotal); $('t_iva').textContent = fmt(total - subtotal); $('t_total').textContent = fmt(total);
    }
    $('detalle').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-n]');
      if (b) { items.splice(parseInt(b.dataset.n), 1); dibujar(); }
    });
  
    // ---- Acciones ----
    $('btnAnular').addEventListener('click', () => {
      if (items.length && !confirm('¿Descartar esta venta?')) return;
      items = []; fijarCliente(null); limpiarProducto(); dibujar(); mostrarError('');
    });
    $('btnProcesar').addEventListener('click', async () => {
      if (!cliente) { mostrarError('Seleccione un cliente (busque por NIT).'); return; }
      if (!items.length) { mostrarError('Agregue al menos un producto.'); return; }
      $('btnProcesar').disabled = true;
      const cuerpo = { cliente_id: cliente.id, items: items.map((i) => ({ producto_id: i.id, cantidad: i.cantidad })) };
      const { ok, datos } = await pedir('/ventas/nueva', { method: 'POST', body: JSON.stringify(cuerpo) });
      if (!ok) { mostrarError(datos.error || 'No se pudo registrar la venta.'); $('btnProcesar').disabled = false; return; }
      window.open(datos.pdf, '_blank');     // abre la factura en PDF
      window.location.href = datos.lista;   // y vuelve a la lista de ventas
    });
  
    limpiarProducto(); dibujar();
  })();
  