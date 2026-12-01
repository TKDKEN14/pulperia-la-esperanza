"""Proveedores y las categorías que surte cada uno (tabla proveedor_categoria)."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import basedatos as bd
from formato import a_entero
from sesion import solo_admin

bp = Blueprint("proveedores", __name__)


@bp.get("/proveedores")
@solo_admin
def lista():
    proveedores = bd.consultar("""
        SELECT id_proveedor, nombre, ISNULL(telefono, '') AS telefono, ISNULL(direccion, '') AS direccion, estado
        FROM proveedor
        ORDER BY nombre
    """)
    surte = bd.consultar("""
        SELECT pc.id_proveedor, c.nombre
        FROM proveedor_categoria pc
        JOIN categoria c ON c.id_categoria = pc.id_categoria
        ORDER BY c.nombre
    """)
    for p in proveedores:
        p["categorias"] = [s["nombre"] for s in surte if s["id_proveedor"] == p["id_proveedor"]]
    return render_template("proveedores.html", menu="proveedores", proveedores=proveedores)


def casillas(marcadas):
    return [{"id": c["id_categoria"], "nombre": c["nombre"], "marcada": c["id_categoria"] in marcadas}
            for c in bd.consultar("SELECT id_categoria, nombre FROM categoria ORDER BY nombre")]


@bp.get("/proveedores/nuevo")
@solo_admin
def nuevo():
    form = {"id": 0, "nombre": "", "telefono": "", "direccion": "", "estado": "Activo"}
    return render_template("proveedor_form.html", menu="proveedores", form=form, categorias=casillas(set()))


@bp.get("/proveedores/<int:id_proveedor>/editar")
@solo_admin
def editar(id_proveedor):
    p = bd.uno("""
        SELECT id_proveedor AS id, nombre, ISNULL(telefono, '') AS telefono,
               ISNULL(direccion, '') AS direccion, estado
        FROM proveedor
        WHERE id_proveedor = %(id)s
    """, {"id": id_proveedor})
    if not p:
        abort(404)
    marcadas = {f["id_categoria"] for f in bd.consultar(
        "SELECT id_categoria FROM proveedor_categoria WHERE id_proveedor = %(id)s", {"id": id_proveedor})}
    return render_template("proveedor_form.html", menu="proveedores", form=p, categorias=casillas(marcadas))


@bp.post("/proveedores/guardar")
@solo_admin
def guardar():
    """Guarda el proveedor y sus categorías en una transacción."""
    form = {"id": a_entero(request.form.get("id")), "nombre": request.form.get("nombre", "").strip(),
            "telefono": request.form.get("telefono", "").strip(),
            "direccion": request.form.get("direccion", "").strip(), "estado": request.form.get("estado", "Activo")}
    marcadas = {a_entero(c) for c in request.form.getlist("categorias") if a_entero(c) > 0}

    def fallar(mensaje):
        return render_template("proveedor_form.html", menu="proveedores", form=form,
                               categorias=casillas(marcadas), error=mensaje), 400

    if not form["nombre"]:
        return fallar("Escriba el nombre del proveedor.")
    parametros = {"id": form["id"], "nombre": form["nombre"], "telefono": form["telefono"] or None,
                  "direccion": form["direccion"] or None, "estado": form["estado"]}
    try:
        with bd.transaccion() as cursor:
            if form["id"] == 0:
                fila = bd.en_cursor(cursor, """
                    INSERT INTO proveedor (nombre, telefono, direccion, estado)
                    VALUES (%(nombre)s, %(telefono)s, %(direccion)s, %(estado)s);
                    SELECT CAST(SCOPE_IDENTITY() AS INT) AS id_proveedor;
                """, parametros)
                id_proveedor = fila["id_proveedor"]
            else:
                bd.en_cursor(cursor, """
                    UPDATE proveedor
                    SET nombre = %(nombre)s, telefono = %(telefono)s, direccion = %(direccion)s, estado = %(estado)s
                    WHERE id_proveedor = %(id)s
                """, parametros)
                id_proveedor = form["id"]
            # Se borran las categorías anteriores y se guardan las marcadas.
            bd.en_cursor(cursor, "DELETE FROM proveedor_categoria WHERE id_proveedor = %(id)s", {"id": id_proveedor})
            for categoria in sorted(marcadas):
                bd.en_cursor(cursor, """
                    INSERT INTO proveedor_categoria (id_proveedor, id_categoria) VALUES (%(proveedor)s, %(categoria)s)
                """, {"proveedor": id_proveedor, "categoria": categoria})
    except Exception as e:  # noqa: BLE001
        return fallar(bd.mensaje_error(e))
    flash(f"Proveedor {form['nombre']} guardado.", "ok")
    return redirect(url_for("proveedores.lista"))
