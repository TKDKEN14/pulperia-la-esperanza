"""Categorías de productos (solo el Administrador)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

import basedatos as bd
from formato import a_entero
from sesion import solo_admin

bp = Blueprint("categorias", __name__)


def lista_categorias():
    return bd.consultar("""
        SELECT c.id_categoria, c.nombre, ISNULL(c.descripcion, '') AS descripcion,
               COUNT(p.id_producto) AS productos
        FROM categoria c
        LEFT JOIN producto p ON p.id_categoria = c.id_categoria
        GROUP BY c.id_categoria, c.nombre, c.descripcion
        ORDER BY c.nombre
    """)


@bp.get("/categorias")
@solo_admin
def lista():
    categorias = lista_categorias()
    editar = a_entero(request.args.get("editar"))
    form = next((c for c in categorias if c["id_categoria"] == editar),
                {"id_categoria": 0, "nombre": "", "descripcion": ""})
    return render_template("categorias.html", menu="categorias", categorias=categorias, form=form)


@bp.post("/categorias/guardar")
@solo_admin
def guardar():
    form = {"id_categoria": a_entero(request.form.get("id")), "nombre": request.form.get("nombre", "").strip(),
            "descripcion": request.form.get("descripcion", "").strip()}

    def fallar(mensaje):
        return render_template("categorias.html", menu="categorias", categorias=lista_categorias(),
                               form=form, error=mensaje), 400

    if not form["nombre"]:
        return fallar("Escriba el nombre de la categoría.")
    parametros = {"id": form["id_categoria"], "nombre": form["nombre"], "descripcion": form["descripcion"] or None}
    try:
        if form["id_categoria"] == 0:
            bd.ejecutar("INSERT INTO categoria (nombre, descripcion) VALUES (%(nombre)s, %(descripcion)s)", parametros)
        else:
            bd.ejecutar("""
                UPDATE categoria SET nombre = %(nombre)s, descripcion = %(descripcion)s
                WHERE id_categoria = %(id)s
            """, parametros)
    except Exception as e:  # noqa: BLE001
        return fallar(bd.mensaje_error(e))
    flash(f"Categoría {form['nombre']} guardada.", "ok")
    return redirect(url_for("categorias.lista"))


@bp.post("/categorias/eliminar")
@solo_admin
def eliminar():
    """Si la categoría tiene productos, la llave foránea de SQL Server no deja borrarla."""
    try:
        bd.ejecutar("DELETE FROM categoria WHERE id_categoria = %(id)s", {"id": a_entero(request.form.get("id"))})
    except Exception as e:  # noqa: BLE001
        flash(bd.mensaje_error(e), "error")
        return redirect(url_for("categorias.lista"))
    flash("Categoría eliminada.", "ok")
    return redirect(url_for("categorias.lista"))
