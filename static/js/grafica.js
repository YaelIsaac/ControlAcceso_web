// ==========================================================
//  grafica.js  ->  Dibuja la gráfica de barras con <canvas>
//  Los datos llegan desde Flask en el atributo data-puntos
// ==========================================================
var lienzo = document.getElementById('grafica');

if (lienzo) {
  var puntos = JSON.parse(lienzo.dataset.puntos);   // [[etiqueta, total], ...]
  var tipo = lienzo.dataset.tipo;
  var ctx = lienzo.getContext('2d');
  var ancho = lienzo.width, alto = lienzo.height;
  var estilos = getComputedStyle(document.documentElement);    // para respetar el modo oscuro

  ctx.font = '13px Segoe UI, sans-serif';

  if (puntos.length === 0) {
    ctx.fillStyle = estilos.getPropertyValue('--bs-secondary-color');
    ctx.fillText('Sin datos en el rango seleccionado.', 20, 30);
  } else {
    // El valor más alto sirve para calcular la altura de cada barra
    var maximo = 0;
    puntos.forEach(function (p) { if (p[1] > maximo) maximo = p[1]; });
    var anchoBarra = (ancho - 70) / puntos.length;

    puntos.forEach(function (p, i) {
      var etiqueta = p[0], total = p[1];
      var altura = (alto - 90) * total / maximo;
      var x = 50 + i * anchoBarra;

      // Barra
      ctx.fillStyle = '#3b82f6';
      ctx.fillRect(x + 4, alto - 50 - altura, anchoBarra - 8, altura);

      // Número arriba de la barra
      ctx.fillStyle = estilos.getPropertyValue('--bs-body-color');
      ctx.textAlign = 'center';
      ctx.fillText(total, x + anchoBarra / 2, alto - 56 - altura);

      // Etiqueta abajo (se acorta si es muy larga)
      if (tipo === 'dia') etiqueta = etiqueta.slice(5);                  // quita el año
      if (etiqueta.length > 16) etiqueta = etiqueta.slice(0, 15) + '…';
      ctx.fillText(etiqueta, x + anchoBarra / 2, alto - 34);
    });

    // Ejes
    ctx.strokeStyle = estilos.getPropertyValue('--bs-border-color');
    ctx.beginPath();
    ctx.moveTo(45, 10);
    ctx.lineTo(45, alto - 50);
    ctx.lineTo(ancho - 10, alto - 50);
    ctx.stroke();
  }
}
