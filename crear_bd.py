# ==========================================================
#  crear_bd.py  ->  Crea la base de datos y carga datos iniciales
#  Se puede ejecutar varias veces: no borra ni duplica nada.
# ==========================================================
import os
import random
from datetime import datetime, timedelta
from getpass import getpass
from pathlib import Path

from werkzeug.security import generate_password_hash

from modelos import bd, hora

# Las 3 áreas y sus carreras (TSU)
AREAS = {
    'Tecnologías de la Información': ['Desarrollo de Software Multiplataforma',
                                      'Infraestructura de Redes Digitales',
                                      'Entornos Virtuales y Negocios Digitales',
                                      'Diseño y Animación Digital'],
    'Industrial': ['Procesos Productivos', 'Instalaciones Eléctricas', 'Automatización'],
    'Económico-Administrativa': ['Gestión del Capital Humano', 'Contaduría', 'Mercadotecnia', 'Turismo'],
}
# Carreras que ya no existen: sus usuarios pasan a CARRERA_POR_DEFECTO
CARRERAS_QUITADAS = ['Biblioteca', 'Docencia']
CARRERA_POR_DEFECTO = 'Desarrollo de Software Multiplataforma'
# Nombres de ejemplo anteriores -> nombre nuevo (así no se pierden los usuarios)
NOMBRES_ANTERIORES = {
    'Desarrollo de Software': 'Desarrollo de Software Multiplataforma',
    'Redes y Telecomunicaciones': 'Infraestructura de Redes Digitales',
    'Procesos Industriales': 'Procesos Productivos',
    'Mantenimiento Industrial': 'Instalaciones Eléctricas',
    'Administración': 'Gestión del Capital Humano',
}
TIPOS = ['Estudiante', 'Docente', 'Administrativo']
NOMBRES = ['Ana López', 'Luis Pérez', 'María Gómez', 'Carlos Ruiz', 'Sofía Torres', 'Diego Ramírez',
           'Elena Cruz', 'Jorge Silva', 'Paula Mendoza', 'Iván Castro', 'Laura Ortiz', 'Hugo Vargas']


def crear_tablas():
    """Ejecuta el script .sql que crea las tablas."""
    script = (Path(__file__).parent / 'base_datos' / 'DB_ControlAcceso.sql').read_text(encoding='utf-8')
    con = bd.conectar()
    con.executescript(script)
    con.close()


def pedir_contrasena():
    """La contraseña del administrador no se escribe en el código."""
    clave = os.getenv('CA_ADMIN_PASSWORD') or getpass('Contraseña nueva para admin (8 a 30 caracteres): ')
    if not 8 <= len(clave) <= 30:
        raise SystemExit('La contraseña debe tener de 8 a 30 caracteres. Vuelve a ejecutar crear_bd.py')
    return clave


def vacia(cur, tabla):
    cur.execute('SELECT COUNT(*) FROM ' + tabla)
    return cur.fetchone()[0] == 0


def buscar_id(cur, tabla, columna, nombre):
    cur.execute('SELECT ' + columna + ' FROM ' + tabla + ' WHERE nombre = ?', (nombre,))
    fila = cur.fetchone()
    return fila[0] if fila else None


def siguiente_id(cur, tabla, columna):
    cur.execute('SELECT COALESCE(MAX(' + columna + '), 0) + 1 FROM ' + tabla)
    return cur.fetchone()[0]


def actualizar_carreras(cur):
    """Deja las áreas y carreras iguales a AREAS, sin borrar usuarios."""
    for anterior, nuevo in NOMBRES_ANTERIORES.items():
        cur.execute('UPDATE Carrera SET nombre = ? WHERE nombre = ?', (nuevo, anterior))
    # La antigua área "Administración" cambia de nombre
    if buscar_id(cur, 'Area', 'id_area', 'Económico-Administrativa') is None:
        cur.execute('UPDATE Area SET nombre = ? WHERE nombre = ?', ('Económico-Administrativa', 'Administración'))
    for area, carreras in AREAS.items():
        id_area = buscar_id(cur, 'Area', 'id_area', area)
        if id_area is None:
            id_area = siguiente_id(cur, 'Area', 'id_area')
            cur.execute('INSERT INTO Area (id_area, nombre) VALUES (?, ?)', (id_area, area))
        for carrera in carreras:
            if buscar_id(cur, 'Carrera', 'id_carrera', carrera) is None:
                cur.execute('INSERT INTO Carrera (id_carrera, nombre, id_area) VALUES (?, ?, ?)',
                            (siguiente_id(cur, 'Carrera', 'id_carrera'), carrera, id_area))
            else:
                cur.execute('UPDATE Carrera SET id_area = ? WHERE nombre = ?', (id_area, carrera))

    # Quitar las carreras y áreas que sobran
    destino = buscar_id(cur, 'Carrera', 'id_carrera', CARRERA_POR_DEFECTO)
    for nombre in CARRERAS_QUITADAS:
        id_carrera = buscar_id(cur, 'Carrera', 'id_carrera', nombre)
        if id_carrera is not None:
            if not vacia(cur, 'Usuario WHERE id_carrera = %d' % id_carrera):
                cur.execute('UPDATE Usuario SET id_carrera = ? WHERE id_carrera = ?', (destino, id_carrera))
            cur.execute('DELETE FROM Carrera WHERE id_carrera = ?', (id_carrera,))
    cur.execute('SELECT nombre FROM Area')
    for area in [f[0] for f in cur.fetchall()]:
        if area not in AREAS:
            id_area = buscar_id(cur, 'Area', 'id_area', area)
            if vacia(cur, 'Carrera WHERE id_area = %d' % id_area):
                cur.execute('DELETE FROM Area WHERE id_area = ?', (id_area,))


def cargar_datos():
    con = bd.conectar()
    cur = con.cursor()

    actualizar_carreras(cur)

    if vacia(cur, 'TipoUsuario'):
        for i, tipo in enumerate(TIPOS, start=1):
            cur.execute('INSERT INTO TipoUsuario (id_tipo, nombre) VALUES (?, ?)', (i, tipo))

    if vacia(cur, 'Administrador'):
        cur.execute('INSERT INTO Administrador (usuario, contrasena) VALUES (?, ?)',
                    ('admin', generate_password_hash(pedir_contrasena())))

    # Datos de ejemplo: 12 usuarios y accesos de los últimos 14 días
    if vacia(cur, 'Usuario'):
        random.seed(1)
        matriculas = []
        for i, nombre in enumerate(NOMBRES):
            matricula = str(2023000001 + i)
            matriculas.append(matricula)
            cur.execute('INSERT INTO Usuario (matricula, nombre, id_tipo, id_carrera, correo, telefono) '
                        'VALUES (?, ?, ?, ?, ?, ?)',
                        (matricula, nombre, 1, i % 11 + 1, matricula + '@utng.edu.mx', '4611000' + str(100 + i)))
        for dias_atras in range(13, 0, -1):
            fecha = (hora.hoy() - timedelta(days=dias_atras)).isoformat()
            for _ in range(random.randint(4, 9)):
                entrada = datetime(2000, 1, 1, random.randint(8, 18), random.randint(0, 59))
                salida = entrada + timedelta(minutes=random.randint(25, 170))
                cur.execute('INSERT INTO Acceso (matricula, fecha, hora_entrada, hora_salida) VALUES (?, ?, ?, ?)',
                            (random.choice(matriculas), fecha,
                             entrada.strftime('%H:%M:%S'), salida.strftime('%H:%M:%S')))
    # Solo los estudiantes tienen carrera
    cur.execute("UPDATE Usuario SET id_carrera = NULL WHERE id_tipo IN "
                "(SELECT id_tipo FROM TipoUsuario WHERE nombre <> 'Estudiante')")
    con.commit()
    con.close()


if __name__ == '__main__':
    crear_tablas()
    cargar_datos()
    print('Base de datos lista en', bd.ARCHIVO)
