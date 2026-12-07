-- Base de datos del Sistema de Control de Acceso - Biblioteca UTNG (SQLite)
-- Mismo modelo relacional de la version con SQL Server.
-- Se puede ejecutar varias veces: no borra datos.
CREATE TABLE IF NOT EXISTS Area (
    id_area INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS Carrera (
    id_carrera INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    id_area INTEGER NOT NULL REFERENCES Area(id_area)
);
CREATE TABLE IF NOT EXISTS TipoUsuario (
    id_tipo INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS Usuario (
    matricula TEXT PRIMARY KEY CHECK (length(matricula) = 10 AND matricula NOT GLOB '*[^0-9]*'),
    nombre TEXT NOT NULL,
    id_tipo INTEGER NOT NULL REFERENCES TipoUsuario(id_tipo),
    id_carrera INTEGER REFERENCES Carrera(id_carrera),   -- solo la llevan los estudiantes
    correo TEXT NOT NULL,
    telefono TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS Acceso (
    id_acceso INTEGER PRIMARY KEY AUTOINCREMENT,
    matricula TEXT NOT NULL REFERENCES Usuario(matricula),
    fecha TEXT NOT NULL,          -- AAAA-MM-DD
    hora_entrada TEXT NOT NULL,   -- HH:MM:SS
    hora_salida TEXT
);
-- No se permiten dos entradas abiertas de la misma persona
CREATE UNIQUE INDEX IF NOT EXISTS UX_Acceso_abierto ON Acceso(matricula) WHERE hora_salida IS NULL;
CREATE TABLE IF NOT EXISTS Administrador (
    id_admin INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT NOT NULL UNIQUE,
    contrasena TEXT NOT NULL      -- se guarda cifrada (hash)
);
