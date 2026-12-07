# ==========================================================
#  Sistema de Control de Acceso - Biblioteca UTNG
#  app.py  ->  Arranca la aplicación y une las partes del MVC
#     Modelo:      modelos/
#     Vista:       templates/ y static/
#     Controlador: controladores/
#  Para ejecutar:   python crear_bd.py  y luego  python app.py
# ==========================================================
import os
import secrets
import sqlite3
from pathlib import Path

from flask import Flask
from flask_wtf.csrf import CSRFProtect

from controladores.web import web
from modelos import bd

app = Flask(__name__)
# Clave para session y flash: se guarda en un archivo que NO se sube a GitHub
ARCHIVO_CLAVE = Path(__file__).resolve().parent / '.secret_key'
if not ARCHIVO_CLAVE.exists():
    ARCHIVO_CLAVE.write_text(secrets.token_hex(32))
app.secret_key = os.getenv('CA_SECRET_KEY') or ARCHIVO_CLAVE.read_text().strip()
CSRFProtect(app)                        # protege los formularios POST
app.teardown_appcontext(bd.cerrar)      # cierra la conexión al terminar cada petición
app.register_blueprint(web)             # rutas del controlador


@app.errorhandler(sqlite3.Error)
def error_base(error):
    app.logger.exception('Error de base de datos')
    return 'No se pudo usar la base de datos. Revisa que hayas ejecutado crear_bd.py.', 503


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
