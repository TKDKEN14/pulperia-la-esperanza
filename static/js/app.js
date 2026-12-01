// Ayudas que usan todas las páginas: avisos, filtros de tablas, confirmaciones y menú en el celular.
(function () {
  'use strict';

  // Avisos flotantes: se cierran solos después de 6 segundos o con la X.
  function cerrarDespues(aviso) {
    setTimeout(function () { aviso.remove(); }, 6000);
  }
  document.querySelectorAll('[data-aviso]').forEach(cerrarDespues);
  document.addEventListener('click', function (e) {
    var boton = e.target.closest('[data-cerrar]');
    if (boton) boton.closest('[data-aviso]').remove();
  });

  // Mostrar un aviso desde JavaScript (lo usan la caja y la compra).
  window.mostrarAviso = function (texto, tipo) {
    var contenedor = document.getElementById('avisos');
    var aviso = document.createElement('div');
    aviso.className = 'aviso' + (tipo === 'error' ? ' error' : '');
    aviso.setAttribute('data-aviso', '');
    var ns = 'http://www.w3.org/2000/svg';
    var icono = document.createElementNS(ns, 'svg');
    icono.setAttribute('class', 'icono');
    icono.setAttribute('aria-hidden', 'true');
    var uso = document.createElementNS(ns, 'use');
    uso.setAttribute('href', '/static/iconos.svg#' + (tipo === 'error' ? 'circle-alert' : 'circle-check'));
    icono.appendChild(uso);
    aviso.appendChild(icono);
    var mensaje = document.createElement('div');
    mensaje.textContent = texto;
    aviso.appendChild(mensaje);
    contenedor.appendChild(aviso);
    cerrarDespues(aviso);
  };

  // Formato de dinero: 1234.5 -> L 1,234.50
  window.lempiras = function (valor) {
    var n = Number(valor) || 0;
    return (n < 0 ? '-' : '') + 'L ' + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  };

  // Filtro de tablas: escribe y se ocultan las filas que no coinciden.
  document.querySelectorAll('[data-filtrar]').forEach(function (entrada) {
    var tabla = document.querySelector(entrada.getAttribute('data-filtrar'));
    if (!tabla) return;
    entrada.addEventListener('input', function () {
      var texto = entrada.value.trim().toLowerCase();
      tabla.querySelectorAll('tbody tr').forEach(function (fila) {
        fila.hidden = texto !== '' && fila.textContent.toLowerCase().indexOf(texto) === -1;
      });
    });
  });

  // Confirmación antes de eliminar.
  document.querySelectorAll('form[data-confirmar]').forEach(function (formulario) {
    formulario.addEventListener('submit', function (e) {
      if (!window.confirm(formulario.getAttribute('data-confirmar'))) e.preventDefault();
    });
  });

  // Menú en el celular.
  var botonMenu = document.querySelector('[data-menu]');
  if (botonMenu) {
    botonMenu.addEventListener('click', function () {
      var lateral = document.getElementById('lateral');
      var abierta = lateral.classList.toggle('abierta');
      botonMenu.setAttribute('aria-expanded', abierta ? 'true' : 'false');
    });
  }
})();
