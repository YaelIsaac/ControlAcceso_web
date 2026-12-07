# ==========================================================
#  reportes.py  ->  Cálculo de los 8 reportes y la gráfica
#  Cada función regresa (columnas, filas) para mostrar la tabla.
# ==========================================================
from modelos import datos

# Nombre y descripción de cada reporte (para el menú de reportes)
LISTA_REPORTES = {
    'fecha': ('Reporte por rango de fecha', 'Accesos entre un rango de fechas'),
    'dia': ('Reporte por día', 'Accesos registrados en un día específico'),
    'usuario': ('Reporte por usuario', 'Historial de accesos de un usuario'),
    'frecuentes': ('Usuarios frecuentes', '10 usuarios con mayor número de accesos'),
    'area': ('Reporte por área', 'Accesos por área académica'),
    'carrera': ('Reporte por carrera', 'Accesos por carrera'),
    'horario': ('Horarios de mayor uso', 'Horarios con mayor número de accesos'),
    'permanencia': ('Tiempo de permanencia', 'Promedio del tiempo de permanencia'),
}

COLUMNAS_DETALLE = ['Matrícula', 'Nombre', 'Fecha', 'Entrada', 'Salida', 'Área', 'Carrera', 'Tiempo']


# ---------- Funciones auxiliares ----------
def contar(claves):
    """Cuenta cuántas veces aparece cada elemento de una lista."""
    conteo = {}
    for c in claves:
        conteo[c] = conteo.get(c, 0) + 1
    return conteo


def por_total(par):
    return par[1]


def ordenar_de_mayor_a_menor(conteo):
    return sorted(conteo.items(), key=por_total, reverse=True)


def fila_detalle(a):
    u = datos.usuarios()[a['matricula']]
    return [a['matricula'], u['nombre'], a['fecha'], a['entrada'], a['salida'] or '—',
            datos.area_de_carrera(u['carrera']), u['carrera'] or '—',
            datos.formato_tiempo(datos.tiempo_permanencia(a))]


# ---------- Los 8 reportes ----------
def por_fecha(desde, hasta):
    filas = []
    for a in datos.accesos():
        if desde <= a['fecha'] <= hasta:
            filas.append(fila_detalle(a))
    return COLUMNAS_DETALLE, filas


def por_dia(dia):
    return por_fecha(dia, dia)


def por_usuario(matricula):
    lista = []
    for a in datos.accesos():
        if a['matricula'] == matricula:
            lista.append(a)
    filas = []
    for a in lista:
        filas.append([a['fecha'], a['entrada'], a['salida'] or '—', datos.formato_tiempo(datos.tiempo_permanencia(a))])
    # Última fila con el resumen
    filas.append(['Total de visitas: %d' % len(lista), '', '',
                  'Promedio: ' + datos.formato_tiempo(datos.promedio_permanencia(lista))])
    return ['Fecha', 'Entrada', 'Salida', 'Tiempo'], filas


def usuarios_frecuentes():
    claves = [a['matricula'] for a in datos.accesos()]
    filas = []
    for matricula, total in ordenar_de_mayor_a_menor(contar(claves))[:10]:
        filas.append([matricula, datos.usuarios()[matricula]['nombre'], total])
    return ['Matrícula', 'Nombre', 'Accesos'], filas


def por_area():
    claves = [datos.area_de_carrera(datos.usuarios()[a['matricula']]['carrera']) for a in datos.accesos()]
    return ['Área', 'Accesos'], [list(par) for par in ordenar_de_mayor_a_menor(contar(claves))]


def por_carrera():
    claves = [datos.usuarios()[a['matricula']]['carrera'] for a in datos.accesos()]
    claves = [c for c in claves if c]          # solo estudiantes
    return ['Carrera', 'Accesos'], [list(par) for par in ordenar_de_mayor_a_menor(contar(claves))]


def horarios_de_mayor_uso():
    claves = [a['entrada'][:2] for a in datos.accesos()]  # solo la hora: '14'
    conteo = contar(claves)
    filas = []
    for hora in sorted(conteo):
        filas.append([hora + ':00 a ' + hora + ':59', conteo[hora]])
    return ['Hora de entrada', 'Accesos'], filas


def tiempo_de_permanencia():
    por_usuario_dict = {}
    for a in datos.accesos():
        por_usuario_dict.setdefault(a['matricula'], []).append(a)
    filas = []
    for matricula, lista in por_usuario_dict.items():
        filas.append([matricula, datos.usuarios()[matricula]['nombre'], len(lista),
                      datos.formato_tiempo(datos.promedio_permanencia(lista))])
    return ['Matrícula', 'Nombre', 'Visitas', 'Tiempo promedio'], filas


# ---------- Datos para la gráfica de barras ----------
def carreras_por_area(desde, hasta):
    """{área: [[carrera, total], ...]} con todas las carreras, aunque tengan 0 accesos."""
    totales = dict(datos_grafica('carrera', desde, hasta))
    grupos = {}
    for area, carreras in datos.areas().items():
        grupos[area] = [[carrera, totales.get(carrera, 0)] for carrera in carreras]
    return grupos


def datos_grafica(tipo, desde, hasta):
    """Regresa [[etiqueta, total], ...] de los accesos en el rango de fechas."""
    claves = []
    for a in datos.accesos():
        if desde <= a['fecha'] <= hasta:
            if tipo == 'dia':
                claves.append(a['fecha'])
            elif tipo == 'hora':
                claves.append(a['entrada'][:2] + ':00')
            elif datos.usuarios()[a['matricula']]['carrera']:      # solo cuentan estudiantes
                claves.append(datos.usuarios()[a['matricula']]['carrera'])
    conteo = contar(claves)
    if tipo == 'carrera':
        return [list(par) for par in ordenar_de_mayor_a_menor(conteo)]
    return [[k, conteo[k]] for k in sorted(conteo)]
