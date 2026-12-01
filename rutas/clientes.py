"""Clientes. El saldo de cada uno lo calcula la vista vista_saldo_clientes."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import basedatos as bd
from formato import a_decimal, a_entero
from sesion import requiere_sesion

bp = Blueprint("clientes", __name__)


@bp.get("/clientes")
@requiere_sesion
def lista():
    clientes = bd.consultar("""
        SELECT c.id_cliente, c.nombre, ISNULL(c.telefono, '') AS telefono, ISNULL(c.direccion, '') AS direccion,
               c.limite_credito, s.saldo_pendiente, c.estado
        FROM cliente c
        JOIN vista_saldo_clientes s ON s.id_cliente = c.id_cliente
        ORDER BY c.nombre
    """)
    return render_template("clientes.html", menu="clientes", clientes=clientes)


@bp.get("/clientes/nuevo")
@requiere_sesion
def nuevo():
    form = {"id": 0, "nombre": "", "telefono": "", "direccion": "", "limite": "0.00", "estado": "Activo",
            "saldo": None}
    return render_template("cliente_form.html", menu="clientes", form=form)


@bp.get("/clientes/<int:id_cliente>/editar")
@requiere_sesion
def editar(id_cliente):
    c = bd.uno("""
        SELECT c.id_cliente, c.nombre, ISNULL(c.telefono, '') AS telefono, ISNULL(c.direccion, '') AS direccion,
               c.limite_credito, c.estado, s.saldo_pendiente
        FROM cliente c
        JOIN vista_saldo_clientes s ON s.id_cliente = c.id_cliente
        WHERE c.id_cliente = %(id)s
    """, {"id": id_cliente})
    if not c:
        abort(404)
    form = {"id": c["id_cliente"], "nombre": c["nombre"], "telefono": c["telefono"], "direccion": c["direccion"],
            "limite": f"{c['limite_credito']:.2f}", "estado": c["estado"], "saldo": c["saldo_pendiente"]}
    return render_template("cliente_form.html", menu="clientes", form=form)


@bp.post("/clientes/guardar")
@requiere_sesion
def guardar():
    form = {"id": a_entero(request.form.get("id")), "nombre": request.form.get("nombre", "").strip(),
            "telefono": request.form.get("telefono", "").strip(), "direccion": request.form.get("direccion", "").strip(),
            "limite": request.form.get("limite", "").strip(), "estado": request.form.get("estado", "Activo"),
            "saldo": None}

    def fallar(mensaje):
        return render_template("cliente_form.html", menu="clientes", form=form, error=mensaje), 400

    if not form["nombre"]:
        return fallar("Escriba el nombre del cliente.")
    limite = a_decimal(form["limite"])
    if limite is None:
        return fallar("El límite de crédito tiene que ser un número.")
    parametros = {"id": form["id"], "nombre": form["nombre"], "telefono": form["telefono"] or None,
                  "direccion": form["direccion"] or None, "limite": limite, "estado": form["estado"]}
    try:
        if form["id"] == 0:
            bd.ejecutar("""
                INSERT INTO cliente (nombre, telefono, direccion, limite_credito, estado)
                VALUES (%(nombre)s, %(telefono)s, %(direccion)s, %(limite)s, %(estado)s)
            """, parametros)
        else:
            bd.ejecutar("""
                UPDATE cliente
                SET nombre = %(nombre)s, telefono = %(telefono)s, direccion = %(direccion)s,
                    limite_credito = %(limite)s, estado = %(estado)s
                WHERE id_cliente = %(id)s
            """, parametros)
    except Exception as e:  # noqa: BLE001
        return fallar(bd.mensaje_error(e))
    flash(f"Cliente {form['nombre']} guardado.", "ok")
    return redirect(url_for("clientes.lista"))
