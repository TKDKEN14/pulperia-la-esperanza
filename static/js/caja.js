// La caja: se arma la cuenta en el navegador y al final se manda a Python (/ventas/registrar),
// que la guarda en SQL Server dentro de una transacción.
(function () {
  'use strict';
  var caja = document.getElementById('caja');
  var datos = JSON.parse(document.getElementById('datos-caja').textContent);
  var productoPor = {};
  datos.productos.forEach(function (p) { productoPor[p.id] = p; });

  var cuenta = [];          // [{id, cantidad}] en el orden en que se agregaron
  var categoria = 'Todas';
  var busqueda = '';

  var $ = function (id) { return document.getElementById(id); };
  var icono = function (nombre) {
    return '<svg class="icono" aria-hidden="true"><use href="/static/iconos.svg#' + nombre + '"></use></svg>';
  };

  // ---------- Filtro por categoría ----------
  var categorias = ['Todas'];
  datos.productos.forEach(function (p) { if (categorias.indexOf(p.categoria) === -1) categorias.push(p.categoria); });
  categorias.forEach(function (c) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = c;
    b.setAttribute('aria-pressed', c === categoria ? 'true' : 'false');
    b.addEventListener('click', function () {
      categoria = c;
      $('categorias').querySelectorAll('button').forEach(function (x) {
        x.setAttribute('aria-pressed', x.textContent === c ? 'true' : 'false');
      });
      pintarEtiquetas();
    });
    $('categorias').appendChild(b);
  });
  $('buscar-producto').addEventListener('input', function (e) { busqueda = e.target.value.trim().toLowerCase(); pintarEtiquetas(); });

  // ---------- Etiquetas de precio ----------
  function cantidadEnCuenta(id) {
    var linea = cuenta.find(function (l) { return l.id === id; });
    return linea ? linea.cantidad : 0;
  }

  function pintarEtiquetas() {
    var cont = $('etiquetas');
    cont.textContent = '';
    var visibles = datos.productos.filter(function (p) {
      return (categoria === 'Todas' || p.categoria === categoria) && p.nombre.toLowerCase().indexOf(busqueda) !== -1;
    });
    $('sin-productos').hidden = visibles.length > 0;
    visibles.forEach(function (p) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'etiqueta-precio';
      var poco = p.existencia <= p.minima;
      b.innerHTML = '<span class="nombre"></span><span class="unidad"></span><span class="precio"></span><span class="quedan"></span>';
      b.querySelector('.nombre').textContent = p.nombre;
      b.querySelector('.unidad').textContent = p.categoria + ', por ' + p.unidad.toLowerCase();
      b.querySelector('.precio').textContent = window.lempiras(p.precio);
      var quedan = b.querySelector('.quedan');
      quedan.textContent = 'Quedan ' + p.existencia;
      if (poco) quedan.classList.add('poco');
      var enCuenta = cantidadEnCuenta(p.id);
      if (enCuenta) {
        var marca = document.createElement('span');
        marca.className = 'en-cuenta';
        marca.textContent = enCuenta;
        b.appendChild(marca);
      }
      b.setAttribute('aria-label', 'Agregar ' + p.nombre + ', ' + window.lempiras(p.precio) + (enCuenta ? ', van ' + enCuenta : ''));
      b.addEventListener('click', function () { agregar(p.id, 1); });
      cont.appendChild(b);
    });
  }

  // ---------- La cuenta ----------
  function agregar(id, cambio) {
    var linea = cuenta.find(function (l) { return l.id === id; });
    if (!linea) {
      if (cambio <= 0) return;
      linea = { id: id, cantidad: 0 };
      cuenta.push(linea);
    }
    linea.cantidad += cambio;
    if (linea.cantidad <= 0) cuenta = cuenta.filter(function (l) { return l.id !== id; });
    $('error-venta').hidden = true;
    pintarCuenta();
    pintarEtiquetas();
  }

  function total() {
    return cuenta.reduce(function (suma, l) { return suma + productoPor[l.id].precio * l.cantidad; }, 0);
  }

  function pintarCuenta() {
    var lista = $('lineas');
    lista.textContent = '';
    var articulos = 0;
    cuenta.forEach(function (l) {
      var p = productoPor[l.id];
      articulos += l.cantidad;
      var li = document.createElement('li');
      li.innerHTML = '<span class="producto"></span><span class="subtotal"></span>' +
        '<span class="detalle"></span>' +
        '<span class="paso"><button type="button" data-menos>' + icono('minus') + '</button><output></output>' +
        '<button type="button" data-mas>' + icono('plus') + '</button></span>';
      li.querySelector('.producto').textContent = p.nombre;
      li.querySelector('.subtotal').textContent = window.lempiras(p.precio * l.cantidad);
      li.querySelector('.detalle').textContent = window.lempiras(p.precio) + ' c/u';
      li.querySelector('output').textContent = l.cantidad;
      li.querySelector('[data-menos]').setAttribute('aria-label', 'Quitar uno de ' + p.nombre);
      li.querySelector('[data-mas]').setAttribute('aria-label', 'Agregar uno de ' + p.nombre);
      li.querySelector('[data-menos]').addEventListener('click', function () { agregar(l.id, -1); });
      li.querySelector('[data-mas]').addEventListener('click', function () { agregar(l.id, 1); });
      if (l.cantidad > p.existencia) {
        var aviso = document.createElement('span');
        aviso.className = 'advertencia';
        aviso.textContent = 'Solo hay ' + p.existencia + '. SQL Server no va a dejar guardar esta venta.';
        li.appendChild(aviso);
      }
      lista.appendChild(li);
    });
    $('cuenta-vacia').hidden = cuenta.length > 0;
    $('cantidad-articulos').textContent = articulos + (articulos === 1 ? ' artículo' : ' artículos');
    $('total').textContent = window.lempiras(total());
    pintarSaldo();
  }

  // ---------- Método de pago y cliente ----------
  datos.metodos.forEach(function (m, i) {
    var label = document.createElement('label');
    label.innerHTML = '<input type="radio" name="metodo"><span></span>';
    var input = label.querySelector('input');
    input.value = m.id;
    input.checked = i === 0;
    label.querySelector('span').textContent = m.nombre;
    input.addEventListener('change', revisarMetodo);
    $('metodos').appendChild(label);
  });
  datos.clientes.forEach(function (c) {
    var op = document.createElement('option');
    op.value = c.id;
    op.textContent = c.nombre;
    $('cliente').appendChild(op);
  });
  $('cliente').addEventListener('change', pintarSaldo);

  function metodoElegido() {
    var marcado = document.querySelector('input[name="metodo"]:checked');
    var id = marcado ? Number(marcado.value) : 0;
    return datos.metodos.find(function (m) { return m.id === id; });
  }

  function revisarMetodo() {
    var m = metodoElegido();
    $('bloque-cliente').hidden = !(m && m.nombre === 'Crédito');
    pintarSaldo();
  }

  function pintarSaldo() {
    var id = Number($('cliente').value);
    var c = datos.clientes.find(function (x) { return x.id === id; });
    var texto = '';
    if (c) {
      var despues = c.saldo + total();
      texto = 'Debe ' + window.lempiras(c.saldo) + ' de un límite de ' + window.lempiras(c.limite) +
        '. Con esta venta quedaría debiendo ' + window.lempiras(despues) + '.';
    } else {
      texto = 'Sin cliente, SQL Server rechaza la venta al crédito (trigger).';
    }
    $('saldo-cliente').textContent = texto;
  }

  // ---------- Registrar ----------
  $('registrar').addEventListener('click', function () {
    var boton = this;
    var error = $('error-venta');
    error.hidden = true;
    if (!cuenta.length) {
      error.textContent = 'Agregue al menos un producto a la cuenta.';
      error.hidden = false;
      return;
    }
    var m = metodoElegido();
    var pedido = {
      metodo: m ? m.id : 0,
      cliente: m && m.nombre === 'Crédito' && $('cliente').value ? Number($('cliente').value) : null,
      lineas: cuenta.map(function (l) { return { producto: l.id, cantidad: l.cantidad }; })
    };
    boton.disabled = true;
    fetch(caja.getAttribute('data-url'), {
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
  pintarCuenta();
  revisarMetodo();
})();
