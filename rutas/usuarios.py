"""Usuarios del sistema (solo el Administrador). Las contraseñas se guardan cifradas con SHA2_256."""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

import basedatos as bd
from formato import a_entero
from sesion import solo_admin, usuario_actual

bp = Blueprint("usuarios", __name__)


@bp.get("/usuarios")
@solo_admin
def lista():
    usuarios = bd.consultar("""
        SELECT id_usuario, nombre_completo, nombre_usuario, rol, estado
        FROM usuario
        ORDER BY nombre_completo
    """)
    return render_template("usuarios.html", menu="usuarios", usuarios=usuarios)


@bp.get("/usuarios/nuevo")
@solo_admin
def nuevo():
    form = {"id": 0, "nombre": "", "usuario": "", "rol": "Dependiente", "estado": "Activo"}
    return render_template("usuario_form.html", menu="usuarios", form=form)


@bp.get("/usuarios/<int:id_usuario>/editar")
@solo_admin
def editar(id_usuario):
    u = bd.uno("""
        SELECT id_usuario AS id, nombre_completo AS nombre, nombre_usuario AS usuario, rol, estado
        FROM usuario
        WHERE id_usuario = %(id)s
    """, {"id": id_usuario})
    if not u:
        abort(404)
    return render_template("usuario_form.html", menu="usuarios", form=u)


@bp.post("/usuarios/guardar")
@solo_admin
def guardar():
    """Crea o modifica un usuario. Al editar, si la contraseña se deja vacía, se conserva la anterior."""
    form = {"id": a_entero(request.form.get("id")), "nombre": request.form.get("nombre", "").strip(),
            "usuario": request.form.get("usuario", "").strip(), "rol": request.form.get("rol", "Dependiente"),
            "estado": request.form.get("estado", "Activo")}
    clave = request.form.get("clave", "")

    def fallar(mensaje):
        return render_template("usuario_form.html", menu="usuarios", form=form, error=mensaje), 400

    if not form["nombre"] or not form["usuario"]:
        return fallar("Escriba el nombre completo y el nombre de usuario.")
    if (form["id"] == 0 or clave) and len(clave) < 4:
        return fallar("La contraseña tiene que tener al menos 4 caracteres.")
    yo = usuario_actual()
    if form["id"] == yo["id"] and (form["estado"] != "Activo" or form["rol"] != "Administrador"):
        return fallar("No se puede desactivar ni quitarle el rol de Administrador al usuario con el que inició sesión.")

    parametros = {"id": form["id"], "nombre": form["nombre"], "usuario": form["usuario"], "rol": form["rol"],
                  "estado": form["estado"], "clave": clave}
    cifrar = "CONVERT(VARCHAR(64), HASHBYTES('SHA2_256', CAST(%(clave)s AS VARCHAR(100))), 2)"
    try:
        if form["id"] == 0:
            bd.ejecutar(f"""
                INSERT INTO usuario (nombre_completo, rol, nombre_usuario, contrasena, estado)
                VALUES (%(nombre)s, %(rol)s, %(usuario)s, {cifrar}, %(estado)s)
            """, parametros)
        elif not clave:
            bd.ejecutar("""
                UPDATE usuario
                SET nombre_completo = %(nombre)s, rol = %(rol)s, nombre_usuario = %(usuario)s, estado = %(estado)s
                WHERE id_usuario = %(id)s
            """, parametros)
        else:
            bd.ejecutar(f"""
                UPDATE usuario
                SET nombre_completo = %(nombre)s, rol = %(rol)s, nombre_usuario = %(usuario)s, estado = %(estado)s,
                    contrasena = {cifrar}
                WHERE id_usuario = %(id)s
            """, parametros)
    except Exception as e:  # noqa: BLE001
        return fallar(bd.mensaje_error(e))
    if form["id"] == yo["id"]:
        session["usuario"] = {**yo, "nombre": form["nombre"], "usuario": form["usuario"]}
    flash(f"Usuario {form['usuario']} guardado.", "ok")
    return redirect(url_for("usuarios.lista"))
