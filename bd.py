"""Conexión con SQL Server.

Los datos de conexión salen de variables de entorno (en Render se ponen en Environment).
En la computadora, si no hay variables, se usa SQL Server Express con la cuenta de Windows.
"""
import os

import pymssql

SERVIDOR = os.environ.get("BD_SERVIDOR", r"localhost\SQLEXPRESS")
BASE = os.environ.get("BD_NOMBRE", "pulperia_la_esperanza")
USUARIO = os.environ.get("BD_USUARIO") or None   # sin usuario = cuenta de Windows
CLAVE = os.environ.get("CLAVE_BD") or None


def conectar():
    return pymssql.connect(server=SERVIDOR, database=BASE, user=USUARIO, password=CLAVE,
                           tds_version="7.4", as_dict=True)


def consultar(sql, datos=None):
    """Ejecuta un SELECT y devuelve una lista de filas (cada fila es un diccionario)."""
    with conectar() as con:
        cursor = con.cursor()
        cursor.execute(sql, datos)
        return cursor.fetchall()


def ejecutar(sql, datos=None):
    """Ejecuta un INSERT, UPDATE o DELETE y guarda el cambio."""
    with conectar() as con:
        con.cursor().execute(sql, datos)
        con.commit()


def crear_tablas_si_faltan():
    """Si la base está vacía, crea las tablas con el script SQL."""
    if consultar("SELECT name FROM sys.tables WHERE name = 'categoria'"):
        return
    ruta = os.path.join(os.path.dirname(__file__), "sql", "pulperia_la_esperanza.sql")
    with open(ruta, encoding="utf-8") as archivo:
        script = archivo.read().replace("\r\n", "\n")
    # El script tiene 4 bloques separados por GO:
    # CREATE DATABASE, USE, las tablas con sus datos, y las consultas.
    tablas_y_datos = script.split("\nGO\n")[2]
    ejecutar(tablas_y_datos)
