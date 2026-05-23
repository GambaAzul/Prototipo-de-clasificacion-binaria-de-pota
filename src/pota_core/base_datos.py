import sqlite3
from contextlib import contextmanager
from .rutas import BASE_DATOS

ESQUEMA = """
CREATE TABLE IF NOT EXISTS jornadas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_embarcacion TEXT NOT NULL,
    tonelaje_maximo REAL NOT NULL,
    toneladas_efectivas REAL NOT NULL,
    fecha TEXT NOT NULL,
    modo TEXT NOT NULL DEFAULT 'normal',
    estado TEXT NOT NULL DEFAULT 'activa',
    hora_inicio TEXT NOT NULL,
    hora_fin TEXT
);

CREATE TABLE IF NOT EXISTS registros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jornada_id INTEGER NOT NULL,
    fecha_hora TEXT NOT NULL,
    origen TEXT NOT NULL,
    ruta_imagen TEXT,
    clase_sistema TEXT,
    confianza REAL,
    clase_final TEXT,
    estado_revision TEXT NOT NULL,
    incidencia TEXT,
    destino_operativo TEXT,
    duracion_segundos REAL,
    tiempo_manual_segundos REAL,
    metodo_manual TEXT,
    gold_standard TEXT,
    experto_1 TEXT,
    experto_2 TEXT,
    experto_3 TEXT,
    FOREIGN KEY(jornada_id) REFERENCES jornadas(id)
);

CREATE TABLE IF NOT EXISTS eventos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_hora TEXT NOT NULL,
    tipo TEXT NOT NULL,
    detalle TEXT
);
"""

@contextmanager
def conexion():
    con = sqlite3.connect(BASE_DATOS)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()

def inicializar_base_datos():
    with conexion() as con:
        con.executescript(ESQUEMA)
        columnas = [fila[1] for fila in con.execute("PRAGMA table_info(registros)").fetchall()]
        if "tiempo_manual_segundos" not in columnas:
            con.execute("ALTER TABLE registros ADD COLUMN tiempo_manual_segundos REAL")
        for columna in ["experto_1", "experto_2", "experto_3"]:
            if columna not in columnas:
                con.execute(f"ALTER TABLE registros ADD COLUMN {columna} TEXT")

def filas_a_diccionarios(filas):
    return [dict(fila) for fila in filas]
