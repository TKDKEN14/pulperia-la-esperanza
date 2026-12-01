// Gráficos de barras dibujados con SVG, sin librerías.
// Uso en la página: <div class="grafico" data-grafico="columnas|barras" data-dinero="1">
//                     <script type="application/json">[{"etiqueta": "...", "valor": 123, "detalle": "..."}]</script>
//                   </div>
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';

  function crear(nombre, atributos, padre) {
    var el = document.createElementNS(NS, nombre);
    Object.keys(atributos || {}).forEach(function (k) { el.setAttribute(k, atributos[k]); });
    if (padre) padre.appendChild(el);
    return el;
  }

  // Escala "redonda" para el eje: 0, 50, 100, 150...
  function maximoRedondo(maximo) {
    if (maximo <= 0) return 1;
    var potencia = Math.pow(10, Math.floor(Math.log10(maximo)));
    var pasos = [1, 2, 2.5, 5, 10];
    for (var i = 0; i < pasos.length; i++) {
      if (pasos[i] * potencia >= maximo) return pasos[i] * potencia;
    }
    return 10 * potencia;
  }

  function textoValor(valor, dinero) {
    if (dinero) return window.lempiras(valor);
    return Number(valor).toLocaleString('en-US');
  }

  function textoEje(valor, dinero) {
    var t = valor >= 10000 ? (valor / 1000).toLocaleString('en-US') + 'K' : valor.toLocaleString('en-US');
    return dinero ? 'L ' + t : t;
  }

  // Barra con la punta redondeada (4px) y la base recta.
  function rutaColumna(x, y, ancho, alto) {
    var r = Math.min(4, ancho / 2, alto);
    return 'M' + x + ',' + (y + alto) + 'V' + (y + r) + 'Q' + x + ',' + y + ' ' + (x + r) + ',' + y +
      'H' + (x + ancho - r) + 'Q' + (x + ancho) + ',' + y + ' ' + (x + ancho) + ',' + (y + r) + 'V' + (y + alto) + 'Z';
  }
  function rutaBarra(x, y, largo, grueso) {
    var r = Math.min(4, grueso / 2, largo);
    return 'M' + x + ',' + y + 'H' + (x + largo - r) + 'Q' + (x + largo) + ',' + y + ' ' + (x + largo) + ',' + (y + r) +
      'V' + (y + grueso - r) + 'Q' + (x + largo) + ',' + (y + grueso) + ' ' + (x + largo - r) + ',' + (y + grueso) + 'H' + x + 'Z';
  }

  function prepararGlobo(contenedor) {
    var globo = document.createElement('div');
    globo.className = 'globo';
    globo.hidden = true;
    var fuerte = document.createElement('strong');
    var suave = document.createElement('span');
    globo.appendChild(fuerte);
    globo.appendChild(suave);
    contenedor.appendChild(globo);
    return {
      mostrar: function (valor, etiqueta, x, y) {
        fuerte.textContent = valor;
        suave.textContent = etiqueta;
        globo.style.left = x + 'px';
        globo.style.top = y + 'px';
        globo.hidden = false;
      },
      ocultar: function () { globo.hidden = true; }
    };
  }

  // Zona invisible (más grande que la barra) que muestra el globo con el mouse o el teclado.
  function conGlobo(grupo, zona, globo, valor, etiqueta, puntoX, puntoY) {
    zona.setAttribute('tabindex', '0');
    zona.setAttribute('role', 'img');
    zona.setAttribute('aria-label', etiqueta + ': ' + valor);
    function entrar() { grupo.classList.add('activa'); globo.mostrar(valor, etiqueta, puntoX, puntoY); }
    function salir() { grupo.classList.remove('activa'); globo.ocultar(); }
    zona.addEventListener('pointerenter', entrar);
    zona.addEventListener('pointerleave', salir);
    zona.addEventListener('focus', entrar);
    zona.addEventListener('blur', salir);
  }

  function columnas(contenedor, datos, dinero) {
    var ancho = Math.max(contenedor.clientWidth, 280);
    var alto = 250;
    var m = { arriba: 16, derecha: 8, abajo: 30, izquierda: dinero ? 64 : 40 };
    var areaAncho = ancho - m.izquierda - m.derecha;
    var areaAlto = alto - m.arriba - m.abajo;
    var maximo = maximoRedondo(Math.max.apply(null, datos.map(function (d) { return d.valor; })));
    var svg = crear('svg', { viewBox: '0 0 ' + ancho + ' ' + alto, height: alto, role: 'group',
      'aria-label': contenedor.getAttribute('aria-label') || 'Gráfico' });

    var rejilla = crear('g', { 'class': 'rejilla' }, svg);
    var eje = crear('g', { 'class': 'eje' }, svg);
    for (var i = 0; i <= 4; i++) {
      var valorEje = maximo * i / 4;
      var y = m.arriba + areaAlto - areaAlto * i / 4;
      if (i > 0) crear('line', { x1: m.izquierda, x2: ancho - m.derecha, y1: y, y2: y }, rejilla);
      var t = crear('text', { x: m.izquierda - 8, y: y + 4, 'text-anchor': 'end' }, eje);
      t.textContent = textoEje(valorEje, dinero);
    }
    crear('line', { 'class': 'base', x1: m.izquierda, x2: ancho - m.derecha, y1: m.arriba + areaAlto, y2: m.arriba + areaAlto }, svg);

    var banda = areaAncho / datos.length;
    var grueso = Math.min(24, banda * 0.6);
    var cadaCuanto = Math.ceil(datos.length / Math.max(1, Math.floor(areaAncho / 56)));
    var etiquetasX = crear('g', { 'class': 'etiquetas-x' }, svg);
    var globo = prepararGlobo(contenedor);

    datos.forEach(function (d, i) {
      var centro = m.izquierda + banda * i + banda / 2;
      var altoBarra = Math.max(0, areaAlto * d.valor / maximo);
      var grupo = crear('g', {}, svg);
      crear('path', { 'class': 'marca', d: rutaColumna(centro - grueso / 2, m.arriba + areaAlto - altoBarra, grueso, altoBarra) }, grupo);
      var zona = crear('rect', { 'class': 'zona', x: centro - banda / 2, y: m.arriba, width: banda, height: areaAlto }, grupo);
      conGlobo(grupo, zona, globo, textoValor(d.valor, dinero), d.etiqueta + (d.detalle ? ', ' + d.detalle : ''),
        centro, m.arriba + areaAlto - altoBarra);
      if (i % cadaCuanto === 0) {
        var tx = crear('text', { x: centro, y: alto - 8, 'text-anchor': 'middle' }, etiquetasX);
        tx.textContent = d.etiqueta;
      }
    });
    return svg;
  }

  function barras(contenedor, datos, dinero) {
    var ancho = Math.max(contenedor.clientWidth, 280);
    var fila = 38, grueso = 20;
    var anchoEtiqueta = Math.min(190, ancho * 0.36);
    var anchoValor = dinero ? 96 : 52;
    var alto = datos.length * fila + 8;
    var areaAncho = ancho - anchoEtiqueta - anchoValor - 12;
    var maximo = Math.max.apply(null, datos.map(function (d) { return d.valor; })) || 1;
    var svg = crear('svg', { viewBox: '0 0 ' + ancho + ' ' + alto, height: alto, role: 'group',
      'aria-label': contenedor.getAttribute('aria-label') || 'Gráfico' });
    var rotulos = crear('g', { 'class': 'rotulos' }, svg);
    crear('line', { 'class': 'base', x1: anchoEtiqueta, x2: anchoEtiqueta, y1: 0, y2: alto - 4 }, svg);
    var globo = prepararGlobo(contenedor);

    datos.forEach(function (d, i) {
      var y = i * fila + (fila - grueso) / 2;
      var largo = Math.max(2, areaAncho * d.valor / maximo);
      var nombre = crear('text', { x: anchoEtiqueta - 10, y: y + grueso / 2 + 5, 'text-anchor': 'end' }, rotulos);
      nombre.textContent = d.etiqueta.length > 26 ? d.etiqueta.slice(0, 25) + '…' : d.etiqueta;
      var grupo = crear('g', {}, svg);
      crear('path', { 'class': 'marca', d: rutaBarra(anchoEtiqueta, y, largo, grueso) }, grupo);
      var valor = crear('text', { 'class': 'valor-barra', x: anchoEtiqueta + largo + 8, y: y + grueso / 2 + 5 }, grupo);
      valor.textContent = textoValor(d.valor, dinero);
      var zona = crear('rect', { 'class': 'zona', x: 0, y: i * fila, width: ancho, height: fila }, grupo);
      conGlobo(grupo, zona, globo, textoValor(d.valor, dinero), d.etiqueta, anchoEtiqueta + largo / 2, y);
    });
    return svg;
  }

  function dibujar(contenedor) {
    var fuente = contenedor.querySelector('script[type="application/json"]');
    if (!fuente) return;
    var datos = JSON.parse(fuente.textContent);
    if (!datos.length) return;
    var dinero = contenedor.getAttribute('data-dinero') === '1';
    var anterior = contenedor.querySelector('svg');
    if (anterior) anterior.remove();
    contenedor.querySelectorAll('.globo').forEach(function (g) { g.remove(); });
    var tipo = contenedor.getAttribute('data-grafico');
    var svg = tipo === 'barras' ? barras(contenedor, datos, dinero) : columnas(contenedor, datos, dinero);
    contenedor.insertBefore(svg, contenedor.firstChild);
  }

  var graficos = document.querySelectorAll('[data-grafico]');
  graficos.forEach(dibujar);
  var espera;
  window.addEventListener('resize', function () {
    clearTimeout(espera);
    espera = setTimeout(function () { graficos.forEach(dibujar); }, 150);
  });
})();
