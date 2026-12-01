"""Productos. La existencia no se escribe a mano: la cambian las compras y las ventas (triggers)."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import basedatos as bd
from formato import a_decimal, a_entero
from sesion import requiere_sesion, solo_admin

bp = Blueprint("productos", __name__)

UNIDADES = ["Unidad", "Libra", "Litro", "Paquete"]


@bp.get("/productos")
@requiere_sesion
def lista():
    productos = bd.consultar("""
        SELECT p.id_producto, p.nombre, c.nombre AS categoria, p.unidad_medida, p.precio_compra,
               p.precio_venta, p.existencia, p.existencia_minima, p.estado
        FROM producto p
        JOIN categoria c ON c.id_categoria = p.id_categoria
        ORDER BY p.nombre
    """)
    return render_template("productos.html", menu="productos", productos=productos)


def categorias():
    return bd.consultar("SELECT id_categoria, nombre FROM categoria ORDER BY nombre")


@bp.get("/productos/nuevo")
@solo_admin
def nuevo():
    form = {"id": 0, "nombre": "", "id_categoria": 0, "unidad": "Unidad", "precio_compra": "",
            "precio_venta": "", "existencia_minima": "0", "estado": "Activo", "existencia": 0}
    return render_template("producto_form.html", menu="productos", form=form,
                           categorias=categorias(), unidades=UNIDADES)


@bp.get("/productos/<int:id_producto>/editar")
@solo_admin
def editar(id_producto):
    p = bd.uno("""
        SELECT id_producto, nombre, id_categoria, unidad_medida, precio_compra, precio_venta,
               existencia, existencia_minima, estado
        FROM producto
        WHERE id_producto = %(id)s
    """, {"id": id_producto})
    if not p:
        abort(404)
    form = {"id": p["id_producto"], "nombre": p["nombre"], "id_categoria": p["id_categoria"],
            "unidad": p["unidad_medida"], "precio_compra": f"{p['precio_compra']:.2f}",
            "precio_venta": f"{p['precio_venta']:.2f}", "existencia_minima": str(p["existencia_minima"]),
            "estado": p["estado"], "existencia": p["existencia"]}
    return render_template("producto_form.html", menu="productos", form=form,
                           categorias=categorias(), unidades=UNIDADES)


@bp.post("/productos/guardar")
@solo_admin
def guardar():
    """INSERT si es nuevo, UPDATE si ya existe. Las reglas las revisa SQL Server con CHECK."""
    form = {k: request.form.get(k, "").strip() for k in
            ("nombre", "unidad", "precio_compra", "precio_venta", "existencia_minima", "estado")}
    form["id"] = a_entero(request.form.get("id"))
    form["id_categoria"] = a_entero(request.form.get("id_categoria"))
    form["existencia"] = a_entero(request.form.get("existencia"))

    def fallar(mensaje):
        return render_template("producto_form.html", menu="productos", form=form, categorias=categorias(),
                               unidades=UNIDADES, error=mensaje), 400

    if not form["nombre"] or not form["id_categoria"]:
        return fallar("Escriba el nombre y elija la categoría.")
    compra, venta = a_decimal(form["precio_compra"]), a_decimal(form["precio_venta"])
    minima = a_entero(form["existencia_minima"], None)
    if compra is None or venta is None or minima is None:
        return fallar("Revise los precios y la existencia mínima: tienen que ser números.")

    parametros = {"id": form["id"], "categoria": form["id_categoria"], "nombre": form["nombre"],
                  "unidad": form["unidad"], "compra": compra, "venta": venta, "minima": minima,
                  "estado": form["estado"]}
    try:
        if form["id"] == 0:
            bd.ejecutar("""
                INSERT INTO producto (id_categoria, nombre, unidad_medida, precio_compra, precio_venta,
                                      existencia_minima, estado)
                VALUES (%(categoria)s, %(nombre)s, %(unidad)s, %(compra)s, %(venta)s, %(minima)s, %(estado)s)
            """, parametros)
        else:
            bd.ejecutar("""
                UPDATE producto
                SET id_categoria = %(categoria)s, nombre = %(nombre)s, unidad_medida = %(unidad)s,
                    precio_compra = %(compra)s, precio_venta = %(venta)s,
                    existencia_minima = %(minima)s, estado = %(estado)s
                WHERE id_producto = %(id)s
            """, parametros)
    except Exception as e:  # noqa: BLE001
        return fallar(bd.mensaje_error(e))
    flash(f"Producto {form['nombre']} guardado.", "ok")
    return redirect(url_for("productos.lista"))
