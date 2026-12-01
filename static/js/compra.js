// Registrar una compra: se elige el proveedor, se agregan los productos que entraron
// y se manda todo a Python (/compras/registrar), que lo guarda en SQL Server.
(function () {
  'use strict';
  var pantalla = document.getElementById('compra');
  var datos = JSON.parse(document.getElementById('datos-compra').textContent);
  var $ = function (id) { return document.getElementById(id); };
  var productoPor = {};
  datos.productos.forEach(function (p) { productoPor[p.id] = p; });
  var lineas = [];   // [{id, cantidad, precio}]

  function productosDelProveedor() {
    var categorias = datos.categorias_de[$('proveedor').value] || [];
    return datos.productos.filter(function (p) { return categorias.indexOf(p.id_categoria) !== -1; });
  }

  function pintarEtiquetas() {
    var cont = $('etiquetas');
    cont.textContent = '';
    var aviso = $('aviso-proveedor');
    if (!$('proveedor').value) {
      aviso.textContent = 'Elija un proveedor para ver sus productos.';
      aviso.hidden = false;
      return;
    }
    var lista = productosDelProveedor();
    aviso.hidden = lista.length > 0;
    aviso.textContent = 'Este proveedor no tiene categorías con productos activos. Edítelo en Proveedores y marque lo que surte.';
    lista.forEach(function (p) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'etiqueta-precio';
      b.innerHTML = '<span class="nombre"></span><span class="unidad"></span><span class="precio"></span><span class="quedan"></span>';
      b.querySelector('.nombre').textContent = p.nombre;
      b.querySelector('.unidad').textContent = p.categoria + ', por ' + p.unidad.toLowerCase();
      b.querySelector('.precio').textContent = window.lempiras(p.precio);
      b.querySelector('.quedan').textContent = 'Hay ' + p.existencia + ' en la pulpería';
      b.setAttribute('aria-label', 'Agregar ' + p.nombre + ' a la compra');
      b.addEventListener('click', function () { agregar(p.id); });
      cont.appendChild(b);
    });
  }

  function agregar(id) {
    var linea = lineas.find(function (l) { return l.id === id; });
    if (linea) linea.cantidad += 1;
    else lineas.push({ id: id, cantidad: 1, precio: productoPor[id].precio.toFixed(2) });
    $('error-compra').hidden = true;
    pintarLineas();
  }

  function total() {
    return lineas.reduce(function (s, l) { return s + (Number(l.precio) || 0) * (Number(l.cantidad) || 0); }, 0);
  }

  function pintarLineas() {
    var lista = $('lineas');
    lista.textContent = '';
    lineas.forEach(function (l) {
      var p = productoPor[l.id];
      var li = document.createElement('li');
      li.innerHTML = '<span class="producto"></span><span class="subtotal"></span>' +
        '<span class="detalle"><label>Cant. <input type="number" min="1" step="1" class="control cantidad-compra"></label> ' +
        '<label>a L <input type="number" min="0.01" step="0.01" class="control precio-compra"></label></span>' +
        '<button type="button" class="enlace peligro" style="grid-column:2;justify-self:end">Quitar</button>';
      li.querySelector('.producto').textContent = p.nombre;
      li.querySelector('.subtotal').textContent = window.lempiras((Number(l.precio) || 0) * (Number(l.cantidad) || 0));
      var cantidad = li.querySelector('.cantidad-compra');
      var precio = li.querySelector('.precio-compra');
      cantidad.value = l.cantidad;
      precio.value = l.precio;
      cantidad.setAttribute('aria-label', 'Cantidad de ' + p.nombre);
      precio.setAttribute('aria-label', 'Precio de compra de ' + p.nombre);
      cantidad.addEventListener('input', function () { l.cantidad = cantidad.value; refrescar(li, l); });
      precio.addEventListener('input', function () { l.precio = precio.value; refrescar(li, l); });
      li.querySelector('button').addEventListener('click', function () {
        lineas = lineas.filter(function (x) { return x !== l; });
        pintarLineas();
      });
      lista.appendChild(li);
    });
    $('cuenta-vacia').hidden = lineas.length > 0;
    $('cantidad-articulos').textContent = lineas.length + (lineas.length === 1 ? ' producto' : ' productos');
    $('total').textContent = window.lempiras(total());
  }

  function refrescar(li, l) {
    li.querySelector('.subtotal').textContent = window.lempiras((Number(l.precio) || 0) * (Number(l.cantidad) || 0));
    $('total').textContent = window.lempiras(total());
  }

  $('proveedor').addEventListener('change', function () {
    // Al cambiar de proveedor se quitan los productos que ese proveedor no surte.
    var permitidos = productosDelProveedor().map(function (p) { return p.id; });
    lineas = lineas.filter(function (l) { return permitidos.indexOf(l.id) !== -1; });
    pintarEtiquetas();
    pintarLineas();
  });

  $('registrar').addEventListener('click', function () {
    var boton = this;
    var error = $('error-compra');
    error.hidden = true;
    if (!$('proveedor').value) { error.textContent = 'Elija el proveedor.'; error.hidden = false; return; }
    if (!lineas.length) { error.textContent = 'Agregue al menos un producto a la compra.'; error.hidden = false; return; }
    var pedido = {
      proveedor: Number($('proveedor').value),
      fecha: $('fecha').value,
      lineas: lineas.map(function (l) { return { producto: l.id, cantidad: l.cantidad, precio: l.precio }; })
    };
    boton.disabled = true;
    fetch(pantalla.getAttribute('data-url'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(pedido)
    }).then(function (r) { return r.json(); }).then(function (respuesta) {
      if (respuesta.ok) {
        $('total').classList.add('sello');
        window.mostrarAviso(respuesta.mensaje);
        setTimeout(function () { window.location = respuesta.url; }, 600);
      } else {
        error.textContent = respuesta.error;
        error.hidden = false;
        boton.disabled = false;
      }
    }).catch(function () {
      error.textContent = 'No se pudo comunicar con el servidor. Revise la conexión y vuelva a intentar.';
      error.hidden = false;
      boton.disabled = false;
    });
  });

  pintarEtiquetas();
  pintarLineas();
})();
