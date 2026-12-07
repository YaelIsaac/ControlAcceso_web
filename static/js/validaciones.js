// ==========================================================
//  validaciones.js  ->  Validación de formularios en el navegador
//  (Flask vuelve a validar en el servidor, por seguridad)
// ==========================================================

// 1. Mostrar u ocultar la contraseña del login
var ojo = document.getElementById('ojo');
if (ojo) {
  ojo.addEventListener('click', function () {
    var campo = document.getElementById('pass');
    campo.type = (campo.type === 'password') ? 'text' : 'password';
  });
}

// 2. Mensaje en español según el tipo de error del campo
function mensajeDeError(campo) {
  if (campo.validity.valueMissing) return 'Este campo es obligatorio.';
  if (campo.validity.patternMismatch) return campo.title || 'El formato no es válido.';
  if (campo.validity.typeMismatch) return 'Escribe un valor válido.';
  if (campo.validity.tooShort) return 'Debe tener al menos ' + campo.minLength + ' caracteres.';
  return '';
}

// 3. Revisar cada formulario que tenga el atributo data-validar al enviarlo
//    Se usan las clases de Bootstrap: is-invalid (rojo) e is-valid (verde)
function revisarCampo(campo) {
  var texto = '';
  var valido = campo.checkValidity();
  if (!valido) texto = mensajeDeError(campo);

  campo.classList.toggle('is-invalid', !valido);
  campo.classList.toggle('is-valid', valido && campo.value !== '');

  var etiquetaError = campo.parentElement.querySelector('.invalid-feedback');
  if (etiquetaError) etiquetaError.textContent = texto;
  return valido;
}

var formularios = document.querySelectorAll('form[data-validar]');
formularios.forEach(function (form) {
  // Validación en vivo: al salir de un campo ya se muestra si está mal
  form.querySelectorAll('input:not([type=hidden]), select').forEach(function (campo) {
    campo.addEventListener('blur', function () { revisarCampo(campo); });
  });

  form.addEventListener('submit', function (evento) {
    var todoBien = true;

    form.querySelectorAll('input:not([type=hidden]), select').forEach(function (campo) {
      if (!revisarCampo(campo)) todoBien = false;
    });

    // Las fechas: la inicial no puede ser mayor que la final
    var desde = form.querySelector('[name=desde]');
    var hasta = form.querySelector('[name=hasta]');
    if (desde && hasta && desde.value > hasta.value) {
      alert('La fecha inicial no puede ser mayor que la final.');
      todoBien = false;
    }

    if (!todoBien) evento.preventDefault();   // no enviar el formulario
  });
});

// 4. En el formulario de usuario: la carrera depende del área elegida
var formUsuario = document.querySelector('form[data-areas]');
if (formUsuario) {
  var AREAS = JSON.parse(formUsuario.dataset.areas);   // {área: [carreras]}
  var selectArea = document.getElementById('area');
  var selectCarrera = document.getElementById('carrera');

  function llenarCarreras() {
    var carreras = AREAS[selectArea.value];
    var carreraGuardada = selectArea.dataset.carrera;   // carrera actual (al editar)
    selectCarrera.innerHTML = '';
    carreras.forEach(function (c) {
      var opcion = document.createElement('option');
      opcion.textContent = c;
      if (c === carreraGuardada) opcion.selected = true;
      selectCarrera.appendChild(opcion);
    });
    selectArea.dataset.carrera = '';
  }

  selectArea.addEventListener('change', llenarCarreras);
  llenarCarreras();

  // Si no es estudiante se ocultan (y no se envían) el área y la carrera
  var selectTipo = document.getElementById('tipo');
  function mostrarCarrera() {
    var sinCarrera = selectTipo.value !== 'Estudiante';
    formUsuario.querySelectorAll('.solo-carrera').forEach(function (caja) {
      caja.classList.toggle('d-none', sinCarrera);
      caja.querySelector('select').disabled = sinCarrera;
    });
  }
  selectTipo.addEventListener('change', mostrarCarrera);
  mostrarCarrera();
}
