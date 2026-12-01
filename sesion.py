"""Inicio de sesión y permisos por rol (Administrador o Dependiente)."""
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import basedatos as bd

bp = Blueprint("sesion", __name__)


def usuario_actual():
    return session.get("usuario")


def es_admin():
    u = usuario_actual()
    return bool(u) and u["rol"] == "Administrador"


def requiere_sesion(pagina):
    """La página solo se ve si alguien inició sesión."""
    @wraps(pagina)
    def envoltura(*args, **kwargs):
        if not usuario_actual():
            return redirect(url_for("sesion.login"))
        return pagina(*args, **kwargs)
    return envoltura


def solo_admin(pagina):
    """La página solo la puede usar el Administrador."""
    @wraps(pagina)
    @requiere_sesion
    def envoltura(*args, **kwargs):
        if not es_admin():
            return render_template("error.html", titulo="Sin permiso",
                                   mensaje="Esta parte del sistema solo la puede usar el Administrador."), 403
        return pagina(*args, **kwargs)
    return envoltura


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if usuario_actual():
            return redirect(url_for("inicio.panel"))
        return render_template("login.html")

    nombre_usuario = request.form.get("usuario", "").strip()
    clave = request.form.get("clave", "")
    try:
        # La contraseña se cifra con SHA2_256 y se compara con la guardada (también cifrada).
        fila = bd.uno("""
            SELECT id_usuario, nombre_completo, rol, nombre_usuario
            FROM usuario
            WHERE nombre_usuario = %(usuario)s
              AND contrasena = CONVERT(VARCHAR(64), HASHBYTES('SHA2_256', CAST(%(clave)s AS VARCHAR(100))), 2)
              AND estado = 'Activo'
        """, {"usuario": nombre_usuario, "clave": clave})
    except Exception as e:  # noqa: BLE001
        return render_template("login.html", error=bd.mensaje_error(e), usuario=nombre_usuario)
    if not fila:
        return render_template("login.html", usuario=nombre_usuario,
                               error="Usuario o contraseña incorrectos, o el usuario está inactivo.")
    session.clear()
    session["usuario"] = {
        "id": fila["id_usuario"],
        "nombre": fila["nombre_completo"],
        "rol": fila["rol"],
        "usuario": fila["nombre_usuario"],
    }
    flash(f"Bienvenido(a), {fila['nombre_completo']}.", "ok")
    return redirect(url_for("inicio.panel"))


@bp.get("/salir")
def salir():
    session.clear()
    return redirect(url_for("sesion.login"))
