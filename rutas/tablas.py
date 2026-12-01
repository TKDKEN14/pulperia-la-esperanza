"""La base de datos por dentro: las 12 tablas, las vistas y los triggers (solo el Administrador)."""
from datetime import date, datetime
from decimal import Decimal

from flask import Blueprint, abort, render_template

import basedatos as bd
from sesion import solo_admin

bp = Blueprint("tablas", __name__)

# Solo se pueden ver estas tablas y vistas (así nadie puede meter otra consulta en la dirección).
GRUPOS = [
    ("Catálogo", ["categoria", "producto", "proveedor", "proveedor_categoria"]),
    ("Personas", ["usuario", "cliente"]),
    ("Movimientos", ["metodo_pago", "compra", "detalle_compra", "venta", "detalle_venta", "abono"]),
]
TABLAS = [t for _g, lista in GRUPOS for t in lista]
VISTAS = ["vista_ventas", "vista_compras", "vista_saldo_clientes", "vista_productos_por_reponer"]


def contar(nombre):
    return bd.uno(f"SELECT COUNT(*) AS filas FROM {nombre}")["filas"]


@bp.get("/base-de-datos")
@solo_admin
def resumen():
    info = bd.uno("SELECT CAST(SERVERPROPERTY('ServerName') AS VARCHAR(200)) AS servidor, DB_NAME() AS base")
    grupos = [(titulo, [{"nombre": t, "filas": contar(t)} for t in lista]) for titulo, lista in GRUPOS]
    vistas = [{"nombre": v, "filas": contar(v)} for v in VISTAS]
    triggers = bd.consultar("""
        SELECT t.name AS nombre, OBJECT_NAME(t.parent_id) AS tabla
        FROM sys.triggers t
        WHERE t.parent_class = 1
        ORDER BY t.name
    """)
    return render_template("tablas.html", menu="tablas", info=info, grupos=grupos, vistas=vistas,
                           triggers=triggers)


def texto(valor):
    if valor is None:
        return "NULL"
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, Decimal):
        return f"{valor:.2f}"
    return str(valor)


@bp.get("/base-de-datos/<nombre>")
@solo_admin
def tabla(nombre):
    if nombre not in TABLAS and nombre not in VISTAS:
        abort(404)
    estructura = bd.consultar("""
        SELECT COLUMN_NAME AS campo, DATA_TYPE AS tipo, CHARACTER_MAXIMUM_LENGTH AS largo,
               NUMERIC_PRECISION AS precision_num, NUMERIC_SCALE AS escala, IS_NULLABLE AS nulo
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = %(tabla)s
        ORDER BY ORDINAL_POSITION
    """, {"tabla": nombre})
    for c in estructura:
        if c["tipo"] in ("varchar", "nvarchar", "char"):
            c["tipo"] = f"{c['tipo']}({c['largo']})"
        elif c["tipo"] in ("decimal", "numeric"):
            c["tipo"] = f"{c['tipo']}({c['precision_num']},{c['escala']})"
    filas = bd.consultar(f"SELECT TOP 200 * FROM {nombre} ORDER BY 1")
    columnas = [c["campo"] for c in estructura]
    return render_template("tabla.html", menu="tablas", nombre=nombre, es_vista=nombre in VISTAS,
                           estructura=estructura, columnas=columnas,
                           filas=[[texto(f[c]) for c in columnas] for f in filas])
