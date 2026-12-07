# ==========================================================
#  datos.py  ->  Consultas a la base de datos y funciones de apoyo
# ==========================================================
from modelos import bd, hora


# ---------- Catálogos ----------
def areas():
    """{área: [carreras]}"""
    resultado = {}
    for f in bd.consultar('SELECT a.nombre AS area, c.nombre AS carrera FROM Area a '
                          'JOIN Carrera c ON c.id_area = a.id_area ORDER BY a.id_area, c.id_carrera'):
        resultado.setdefault(f['area'], []).append(f['carrera'])
    return resultado


def tipos():
    return [f['nombre'] for f in bd.consultar('SELECT nombre FROM TipoUsuario ORDER BY id_tipo')]


def todas_las_carreras():
    """Regresa una lista con todas las carreras de todas las áreas."""
    lista = []
    for carreras in areas().values():
        lista = lista + carreras
    return lista


def area_de_carrera(carrera):
    """Busca a qué área pertenece una carrera."""
    for area, carreras in areas().items():
        if carrera in carreras:
            return area
    return '—'


# ---------- Usuarios y accesos ----------
def usuarios():
    """Diccionario de usuarios: la llave es la matrícula."""
    filas = bd.consultar("SELECT u.matricula, u.nombre, t.nombre AS tipo, COALESCE(c.nombre, '') AS carrera, "
                         'u.correo, u.telefono FROM Usuario u '
                         'JOIN TipoUsuario t ON t.id_tipo = u.id_tipo '
                         'LEFT JOIN Carrera c ON c.id_carrera = u.id_carrera ORDER BY u.matricula')
    return {u['matricula']: u for u in filas}


def accesos():
    """Lista de accesos (fecha y horas como texto)."""
    return bd.consultar('SELECT id_acceso, matricula, fecha, hora_entrada AS entrada, '
                        'hora_salida AS salida FROM Acceso ORDER BY id_acceso')


def guardar_usuario(u, es_nuevo):
    id_tipo = bd.consultar('SELECT id_tipo FROM TipoUsuario WHERE nombre = ?', (u['tipo'],))[0]['id_tipo']
    id_carrera = None      # los docentes no tienen carrera
    if u['carrera']:
        id_carrera = bd.consultar('SELECT id_carrera FROM Carrera WHERE nombre = ?', (u['carrera'],))[0]['id_carrera']
    valores = (u['nombre'], id_tipo, id_carrera, u['correo'], u['telefono'], u['matricula'])
    if es_nuevo:
        bd.ejecutar('INSERT INTO Usuario (nombre, id_tipo, id_carrera, correo, telefono, matricula) '
                    'VALUES (?, ?, ?, ?, ?, ?)', valores)
    else:
        bd.ejecutar('UPDATE Usuario SET nombre = ?, id_tipo = ?, id_carrera = ?, correo = ?, telefono = ? '
                    'WHERE matricula = ?', valores)


def eliminar_usuario(matricula):
    """Borra al usuario y su historial de accesos (todo o nada)."""
    cur = bd.conexion().cursor()
    cur.execute('DELETE FROM Acceso WHERE matricula = ?', (matricula,))
    bd.ejecutar('DELETE FROM Usuario WHERE matricula = ?', (matricula,))


def buscar_admin(usuario):
    filas = bd.consultar('SELECT usuario, contrasena FROM Administrador WHERE usuario = ?', (usuario,))
    return filas[0] if filas else None


# ---------- Funciones de tiempo ----------
def segundos(hora):
    """Convierte '14:30:00' a segundos."""
    h, m, s = hora.split(':')
    return int(h) * 3600 + int(m) * 60 + int(s)


def formato_tiempo(seg):
    """Convierte segundos a texto como '1h 25m'."""
    if seg is None:
        return '—'
    return '%dh %02dm' % (seg // 3600, seg % 3600 // 60)


def tiempo_permanencia(acceso):
    """Segundos que estuvo dentro (None si todavía no sale)."""
    if acceso['salida'] is None:
        return None
    return segundos(acceso['salida']) - segundos(acceso['entrada'])


def promedio_permanencia(lista):
    """Promedio de permanencia de una lista de accesos."""
    tiempos = []
    for a in lista:
        t = tiempo_permanencia(a)
        if t is not None:
            tiempos.append(t)
    if len(tiempos) == 0:
        return None
    return sum(tiempos) / len(tiempos)


# ---------- Consultas de accesos ----------
def hora_de_orden(acceso):
    return acceso['fecha'] + acceso['entrada']


def accesos_recientes(cantidad):
    """Los últimos accesos, del más nuevo al más viejo."""
    return sorted(accesos(), key=hora_de_orden, reverse=True)[:cantidad]


def personas_dentro():
    total = 0
    for a in accesos():
        if a['salida'] is None:
            total += 1
    return total


def entradas_de_hoy():
    total = 0
    for a in accesos():
        if a['fecha'] == hora.hoy().isoformat():
            total += 1
    return total


def salidas_de_hoy():
    total = 0
    for a in accesos():
        if a['fecha'] == hora.hoy().isoformat() and a['salida'] is not None:
            total += 1
    return total


def acceso_abierto(matricula):
    """Busca una entrada sin salida de esa matrícula (o None)."""
    for a in reversed(accesos()):
        if a['matricula'] == matricula and a['salida'] is None:
            return a
    return None


def registrar_acceso(matricula, tipo):
    """Registra una 'entrada' o una 'salida'. Regresa (correcto, mensaje)."""
    matricula = matricula.strip()
    lista = usuarios()
    if matricula not in lista:
        return False, 'La matrícula no está registrada.'
    nombre = lista[matricula]['nombre']
    abierto = acceso_abierto(matricula)
    ahora = hora.ahora().strftime('%H:%M:%S')

    if tipo == 'entrada':
        if abierto is not None:
            return False, nombre + ' ya tiene una entrada abierta.'
        bd.ejecutar('INSERT INTO Acceso (matricula, fecha, hora_entrada) VALUES (?, ?, ?)',
                    (matricula, hora.hoy().isoformat(), ahora))
        return True, 'Entrada registrada: ' + nombre

    if abierto is None:
        return False, nombre + ' no tiene una entrada abierta.'
    bd.ejecutar('UPDATE Acceso SET hora_salida = ? WHERE id_acceso = ?', (ahora, abierto['id_acceso']))
    return True, 'Salida registrada: ' + nombre
