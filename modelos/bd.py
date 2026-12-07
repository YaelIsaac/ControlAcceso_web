# ==========================================================
#  bd.py  ->  Conexión con SQLite (versión publicada en internet)
# ==========================================================
import sqlite3
from pathlib import Path

from flask import g

# La base de datos es un archivo dentro de la carpeta del proyecto
ARCHIVO = Path(__file__).resolve().parent.parent / 'control_acceso.db'


def conectar():
    con = sqlite3.connect(ARCHIVO, timeout=10)
    con.execute('PRAGMA foreign_keys = ON')    # SQLite las trae apagadas
    return con


def conexion():
    """Una sola conexión por petición."""
    if 'db' not in g:
        g.db = conectar()
    return g.db


def cerrar(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def consultar(sql, params=()):
    """SELECT: regresa una lista de diccionarios (se recuerda durante la petición)."""
    memoria = g.setdefault('memoria', {})
    clave = (sql, tuple(params))
    if clave not in memoria:
        cur = conexion().cursor()
        cur.execute(sql, params)
        columnas = [c[0] for c in cur.description]
        memoria[clave] = [dict(zip(columnas, fila)) for fila in cur.fetchall()]
    # Copias, para que cambiar un resultado no altere lo recordado
    return [dict(fila) for fila in memoria[clave]]


def ejecutar(sql, params=()):
    """INSERT / UPDATE: guarda los cambios."""
    cur = conexion().cursor()
    cur.execute(sql, params)
    conexion().commit()
    g.pop('memoria', None)   # los datos cambiaron
