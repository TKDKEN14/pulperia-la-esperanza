"""Compras a proveedores (solo el Administrador)."""
from datetime import datetime

from flask import Blueprint, abort, jsonify, render_template, request, url_for

import basedatos as bd
from formato import a_decimal, a_entero
from sesion import solo_admin, usuario_actual

bp = Blueprint("compras", __name__)


@bp.get("/compras")
@solo_admin
def lista():
    compras = bd.consultar("""
        SELECT id_compra, fecha, proveedor, registrada_por, total
        FROM vista_compras
        ORDER BY id_compra DESC
    """)
    return render_template("compras.html", menu="compras", compras=compras)


def datos_compra():
    proveedores = bd.consultar("""
        SELECT id_proveedor, nombre FROM proveedor WHERE estado = 'Activo' ORDER BY nombre
    """)
    productos = bd.consultar("""
        SELECT p.id_producto, p.nombre, p.unidad_medida, p.precio_compra, p.existencia,
               p.id_categoria, c.nombre AS categoria
        FROM producto p
        JOIN categoria c ON c.id_categoria = p.id_categoria
        WHERE p.estado = 'Activo'
        ORDER BY p.nombre
    """)
    surte = bd.consultar("SELECT id_proveedor, id_categoria FROM proveedor_categoria")
    return proveedores, productos, surte


@bp.get("/compras/nueva")
@solo_admin
def nueva():
    proveedores, productos, surte = datos_compra()
    categorias_de = {}
    for fila in surte:
        categorias_de.setdefault(str(fila["id_proveedor"]), []).append(fila["id_categoria"])
    datos = {
        "proveedores": [{"id": p["id_proveedor"], "nombre": p["nombre"]} for p in proveedores],
        "productos": [{"id": p["id_producto"], "nombre": p["nombre"], "unidad": p["unidad_medida"],
                       "precio": float(p["precio_compra"]), "existencia": p["existencia"],
                       "categoria": p["categoria"], "id_categoria": p["id_categoria"]} for p in productos],
        "categorias_de": categorias_de,
        "hoy": bd.hoy(),
    }
    return render_template("compra_nueva.html", menu="compras", datos=datos)


@bp.post("/compras/registrar")
@solo_admin
def registrar():
    """Guarda la compra y su detalle en una transacción.

    trg_compra_solo_admin revisa que quien registra sea Administrador y
    trg_compra_suma_existencia sube la existencia de cada producto.
    """
    pedido = request.get_json(silent=True) or {}
    proveedor = a_entero(pedido.get("proveedor"))
    fecha = str(pedido.get("fecha") or "").strip()
    try:
        fecha_ok = datetime.strptime(fecha, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return error("La fecha no es válida.")
    if fecha_ok > bd.hoy():
        return error("La fecha no puede ser mayor que la fecha de hoy.")

    try:
        proveedores, productos, surte = datos_compra()
        if proveedor not in {p["id_proveedor"] for p in proveedores}:
            return error("Elija un proveedor activo.")
        categorias = {s["id_categoria"] for s in surte if s["id_proveedor"] == proveedor}
        permitidos = {p["id_producto"] for p in productos if p["id_categoria"] in categorias}

        lineas, vistos = [], set()
        for linea in pedido.get("lineas") or []:
            producto = a_entero(linea.get("producto"))
            cantidad = a_entero(linea.get("cantidad"))
            precio = a_decimal(linea.get("precio"))
            if producto not in permitidos:
                return error("Ese producto no es de las categorías que surte el proveedor.")
            if producto in vistos:
                return error("Un producto no se puede repetir en la misma compra.")
            if cantidad <= 0:
                return error("La cantidad de cada producto tiene que ser un número entero mayor que cero.")
            if precio is None or precio <= 0:
                return error("El precio de cada producto tiene que ser mayor que cero.")
            vistos.add(producto)
            lineas.append((producto, cantidad, precio))
        if not lineas:
            return error("Agregue al menos un producto a la compra.")

        with bd.transaccion() as cursor:
            fila = bd.en_cursor(cursor, """
                INSERT INTO compra (id_proveedor, id_usuario, fecha)
                VALUES (%(proveedor)s, %(usuario)s, CAST(%(fecha)s AS DATE));
                SELECT CAST(SCOPE_IDENTITY() AS INT) AS id_compra;
            """, {"proveedor": proveedor, "usuario": usuario_actual()["id"], "fecha": fecha_ok})
            id_compra = fila["id_compra"]
            for producto, cantidad, precio in lineas:
                bd.en_cursor(cursor, """
                    INSERT INTO detalle_compra (id_compra, id_producto, cantidad, precio_unitario)
                    VALUES (%(compra)s, %(producto)s, %(cantidad)s, %(precio)s)
                """, {"compra": id_compra, "producto": producto, "cantidad": cantidad, "precio": precio})
    except Exception as e:  # noqa: BLE001
        return error(bd.mensaje_error(e))

    return jsonify(ok=True, id=id_compra, url=url_for("compras.comprobante", id_compra=id_compra),
                   mensaje=f"Compra #{id_compra} registrada")


def error(mensaje):
    return jsonify(ok=False, error=mensaje), 400


@bp.get("/compras/<int:id_compra>")
@solo_admin
def comprobante(id_compra):
    compra = bd.uno("""
        SELECT id_compra, fecha, proveedor, registrada_por, total
        FROM vista_compras
        WHERE id_compra = %(id)s
    """, {"id": id_compra})
    if not compra:
        abort(404)
    lineas = bd.consultar("""
        SELECT p.nombre, p.unidad_medida, dc.cantidad, dc.precio_unitario,
               dc.cantidad * dc.precio_unitario AS subtotal
        FROM detalle_compra dc
        JOIN producto p ON p.id_producto = dc.id_producto
        WHERE dc.id_compra = %(id)s
        ORDER BY dc.id_detalle_compra
    """, {"id": id_compra})
    return render_template("comprobante.html", menu="compras", tipo="compra", doc=compra, lineas=lineas)
