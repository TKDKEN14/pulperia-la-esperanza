"""Abonos: el cuaderno de fiados. Lo que debe cada cliente lo calcula vista_saldo_clientes."""
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

import basedatos as bd
from formato import a_decimal, a_entero, lempiras
from sesion import requiere_sesion, usuario_actual

bp = Blueprint("abonos", __name__)


def datos_abonos():
    deudores = bd.consultar("""
        SELECT id_cliente, nombre, limite_credito, total_fiado, total_abonado, saldo_pendiente
        FROM vista_saldo_clientes
        WHERE saldo_pendiente > 0
        ORDER BY saldo_pendiente DESC
    """)
    historial = bd.consultar("""
        SELECT a.id_abono, a.fecha, c.nombre AS cliente, a.monto, u.nombre_completo AS registrado_por
        FROM abono a
        JOIN cliente c ON c.id_cliente = a.id_cliente
        JOIN usuario u ON u.id_usuario = a.id_usuario
        ORDER BY a.id_abono DESC
    """)
    return deudores, historial


@bp.get("/abonos")
@requiere_sesion
def cuaderno():
    deudores, historial = datos_abonos()
    form = {"cliente": a_entero(request.args.get("cliente")), "monto": "", "fecha": bd.hoy()}
    return render_template("abonos.html", menu="abonos", deudores=deudores, historial=historial,
                           form=form, hoy=bd.hoy())


@bp.post("/abonos")
@requiere_sesion
def registrar():
    deudores, historial = datos_abonos()
    form = {"cliente": a_entero(request.form.get("cliente")), "monto": request.form.get("monto", ""),
            "fecha": request.form.get("fecha", "")}

    def fallar(mensaje):
        return render_template("abonos.html", menu="abonos", deudores=deudores, historial=historial,
                               form=form, hoy=bd.hoy(), error=mensaje), 400

    cliente = next((d for d in deudores if d["id_cliente"] == form["cliente"]), None)
    if cliente is None:
        return fallar("Elija un cliente que tenga saldo pendiente.")
    monto = a_decimal(form["monto"])
    if monto is None or monto <= 0:
        return fallar("El monto del abono tiene que ser mayor que cero.")
    if monto > cliente["saldo_pendiente"]:
        return fallar(f"El abono no puede ser mayor que lo que debe {cliente['nombre']} "
                      f"({lempiras(cliente['saldo_pendiente'])}).")
    try:
        fecha = datetime.strptime(form["fecha"], "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return fallar("La fecha no es válida.")
    if fecha > bd.hoy():
        return fallar("La fecha no puede ser mayor que la fecha de hoy.")

    try:
        bd.ejecutar("""
            INSERT INTO abono (id_usuario, id_cliente, fecha, monto)
            VALUES (%(usuario)s, %(cliente)s, CAST(%(fecha)s AS DATE), %(monto)s)
        """, {"usuario": usuario_actual()["id"], "cliente": cliente["id_cliente"], "fecha": fecha, "monto": monto})
    except Exception as e:  # noqa: BLE001
        return fallar(bd.mensaje_error(e))

    flash(f"Abono de {lempiras(monto)} registrado. {cliente['nombre']} ahora debe "
          f"{lempiras(cliente['saldo_pendiente'] - monto)}.", "ok")
    return redirect(url_for("abonos.cuaderno"))
