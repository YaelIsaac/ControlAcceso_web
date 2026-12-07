# ==========================================================
#  controladores/web.py  ->  CONTROLADOR (rutas y validaciones)
# ==========================================================
import re
from datetime import timedelta

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash

from modelos import datos, hora, reportes

web = Blueprint('web', __name__)


def hay_sesion():
    """True si el usuario ya inició sesión."""
    return session.get('login') is True


@web.app_context_processor
def variables_para_todas_las_plantillas():
    """Estas variables están disponibles en todos los HTML."""
    return {'USUARIOS': datos.usuarios() if hay_sesion() else {},
            'area_de_carrera': datos.area_de_carrera,
            'tiempo_formato': datos.formato_tiempo,
            'oscuro': session.get('oscuro', False)}


# ---------------------- LOGIN ----------------------
@web.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form.get('usuario', '').strip()
        password = request.form.get('password', '')
        # Se compara con el administrador guardado en la base de datos
        admin = datos.buscar_admin(usuario)
        if admin and check_password_hash(admin['contrasena'], password):
            session['login'] = True
            return redirect(url_for('web.inicio'))
        flash('Usuario o contraseña incorrectos.', 'error')
    return render_template('login.html')


@web.route('/salir')
def salir():
    session.pop('login', None)
    return redirect(url_for('web.login'))


# ---------------------- INICIO ----------------------
@web.route('/inicio')
def inicio():
    if not hay_sesion():
        return redirect(url_for('web.login'))
    return render_template('inicio.html', activa='inicio',
                           total_usuarios=len(datos.usuarios()),
                           entradas_hoy=datos.entradas_de_hoy(),
                           dentro=datos.personas_dentro(),
                           lista=datos.accesos_recientes(20))


# ---------------------- ACCESOS ----------------------
@web.route('/accesos', methods=['GET', 'POST'])
def accesos():
    if not hay_sesion():
        return redirect(url_for('web.login'))

    if request.method == 'POST':
        matricula = request.form.get('matricula', '')
        tipo = request.form.get('tipo', 'entrada')
        # El lector del encabezado manda 'auto': si está dentro sale, si no entra
        if tipo == 'auto':
            if datos.acceso_abierto(matricula.strip()) is not None:
                tipo = 'salida'
            else:
                tipo = 'entrada'
        correcto, mensaje = datos.registrar_acceso(matricula, tipo)
        flash(mensaje, 'ok' if correcto else 'error')
        return redirect(request.referrer or url_for('web.accesos'))

    return render_template('accesos.html', activa='accesos',
                           dentro=datos.personas_dentro(),
                           entradas_hoy=datos.entradas_de_hoy(),
                           salidas_hoy=datos.salidas_de_hoy(),
                           lista=datos.accesos_recientes(100))


# ---------------------- USUARIOS ----------------------
@web.route('/usuarios')
def usuarios():
    if not hay_sesion():
        return redirect(url_for('web.login'))
    texto = request.args.get('q', '').lower()          # texto del buscador
    lista = []
    for u in datos.usuarios().values():
        if texto in (u['matricula'] + u['nombre']).lower():
            lista.append(u)
    return render_template('usuarios.html', activa='usuarios', lista=lista, q=texto)


def validar_usuario(u, es_nuevo):
    """Revisa los datos del formulario. Regresa una lista de errores."""
    errores = []
    if not re.fullmatch(r'\d{10}', u['matricula']):
        errores.append('La matrícula debe tener 10 dígitos.')
    elif es_nuevo and u['matricula'] in datos.usuarios():
        errores.append('Esa matrícula ya existe.')
    if not 3 <= len(u['nombre']) <= 60:
        errores.append('El nombre debe tener de 3 a 60 caracteres.')
    if u['tipo'] not in datos.tipos():
        errores.append('Tipo de usuario no válido.')
    if u['tipo'] == 'Estudiante' and u['carrera'] not in datos.todas_las_carreras():
        errores.append('Selecciona una carrera.')
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', u['correo']) or len(u['correo']) > 80:
        errores.append('El correo no es válido.')
    if not re.fullmatch(r'\d{10}', u['telefono']):
        errores.append('El teléfono debe tener 10 dígitos.')
    return errores


def pantalla_usuario(usuario, es_nuevo):
    """Muestra el formulario y guarda al enviarlo (sirve para nuevo y editar)."""
    if request.method == 'POST':
        # Al editar, la matrícula es la de la dirección (no se puede cambiar)
        matricula = request.form.get('matricula', '').strip() if es_nuevo else usuario['matricula']
        usuario = {'matricula': matricula,
                   'nombre': request.form.get('nombre', '').strip(),
                   'tipo': request.form.get('tipo', ''),
                   'carrera': request.form.get('carrera', ''),
                   'correo': request.form.get('correo', '').strip(),
                   'telefono': request.form.get('telefono', '').strip()}
        if usuario['tipo'] != 'Estudiante':
            usuario['carrera'] = ''          # solo los estudiantes tienen área y carrera
        errores = validar_usuario(usuario, es_nuevo)
        if len(errores) == 0:
            datos.guardar_usuario(usuario, es_nuevo)
            flash('Usuario guardado correctamente.', 'ok')
            return redirect(url_for('web.usuarios'))
        for e in errores:
            flash(e, 'error')
    return render_template('usuario_form.html', activa='usuarios', u=usuario,
                           es_nuevo=es_nuevo, TIPOS=datos.tipos(), AREAS=datos.areas())


@web.route('/usuarios/nuevo', methods=['GET', 'POST'])
def usuario_nuevo():
    if not hay_sesion():
        return redirect(url_for('web.login'))
    vacio = {'matricula': '', 'nombre': '', 'tipo': 'Estudiante', 'carrera': 'Desarrollo de Software Multiplataforma',
             'correo': '', 'telefono': ''}
    return pantalla_usuario(vacio, True)


@web.route('/usuarios/<matricula>/editar', methods=['GET', 'POST'])
def usuario_editar(matricula):
    if not hay_sesion():
        return redirect(url_for('web.login'))
    lista = datos.usuarios()
    if matricula not in lista:
        return redirect(url_for('web.usuarios'))
    return pantalla_usuario(lista[matricula], False)


@web.route('/usuarios/<matricula>/eliminar', methods=['POST'])
def usuario_eliminar(matricula):
    if not hay_sesion():
        return redirect(url_for('web.login'))
    if matricula in datos.usuarios():
        datos.eliminar_usuario(matricula)
        flash('Usuario eliminado.', 'ok')
    return redirect(url_for('web.usuarios'))


# ---------------------- REPORTES ----------------------
@web.route('/reportes')
def menu_reportes():
    if not hay_sesion():
        return redirect(url_for('web.login'))
    return render_template('reportes.html', activa='reportes', REPORTES=reportes.LISTA_REPORTES)


@web.route('/reportes/<tipo>')
def reporte(tipo):
    if not hay_sesion():
        return redirect(url_for('web.login'))
    if tipo not in reportes.LISTA_REPORTES:
        return redirect(url_for('web.menu_reportes'))

    # Filtros que llegan por la URL (con valores por defecto)
    hoy = hora.hoy().isoformat()
    hace_7 = (hora.hoy() - timedelta(days=7)).isoformat()
    desde = request.args.get('desde', hace_7)
    hasta = request.args.get('hasta', hoy)
    dia = request.args.get('dia', hoy)
    matricula = request.args.get('matricula', next(iter(datos.usuarios()), ''))

    if tipo == 'fecha':
        columnas, filas = reportes.por_fecha(desde, hasta)
    elif tipo == 'dia':
        columnas, filas = reportes.por_dia(dia)
    elif tipo == 'usuario':
        columnas, filas = reportes.por_usuario(matricula)
    elif tipo == 'frecuentes':
        columnas, filas = reportes.usuarios_frecuentes()
    elif tipo == 'area':
        columnas, filas = reportes.por_area()
    elif tipo == 'carrera':
        columnas, filas = reportes.por_carrera()
    elif tipo == 'horario':
        columnas, filas = reportes.horarios_de_mayor_uso()
    else:
        columnas, filas = reportes.tiempo_de_permanencia()

    return render_template('reporte.html', activa='reportes', tipo=tipo,
                           titulo=reportes.LISTA_REPORTES[tipo][0], columnas=columnas, filas=filas,
                           desde=desde, hasta=hasta, dia=dia, matricula=matricula)


# ---------------------- ESTADÍSTICAS ----------------------
@web.route('/estadisticas')
def estadisticas():
    if not hay_sesion():
        return redirect(url_for('web.login'))
    hoy = hora.hoy()
    tipo = request.args.get('tipo', 'dia')
    desde = request.args.get('desde', (hoy - timedelta(days=13)).isoformat())
    hasta = request.args.get('hasta', hoy.isoformat())
    if desde > hasta:
        flash('La fecha inicial no puede ser mayor que la final.', 'error')
        desde, hasta = hasta, desde
    return render_template('estadisticas.html', activa='estadisticas', tipo=tipo, desde=desde,
                           hasta=hasta, puntos=reportes.datos_grafica(tipo, desde, hasta),
                           grupos=reportes.carreras_por_area(desde, hasta) if tipo == 'carrera' else {})


# ---------------------- CONFIGURACIÓN ----------------------
@web.route('/configuracion', methods=['GET', 'POST'])
def configuracion():
    if not hay_sesion():
        return redirect(url_for('web.login'))
    if request.method == 'POST':
        session['oscuro'] = (request.form.get('modo') == 'oscuro')
        return redirect(url_for('web.configuracion'))
    return render_template('configuracion.html', activa='configuracion')
