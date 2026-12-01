"""Página de inicio: el resumen del día, sacado de las vistas de SQL Server."""
from flask import Blueprint, redirect, render_template, url_for

import basedatos as bd
from sesion import requiere_sesion, usuario_actual

bp = Blueprint("inicio", __name__)


@bp.get("/")
def raiz():
    return redirect(url_for("inicio.panel") if usuario_actual() else url_for("sesion.login"))


@bp.get("/inicio")
@requiere_sesion
def panel():
    ventas_hoy = bd.uno("""
        SELECT COUNT(*) AS cantidad, ISNULL(SUM(total), 0) AS total
        FROM vista_ventas
        WHERE CAST(fecha_hora AS DATE) = CAST(%(hoy)s AS DATE)
    """, {"hoy": bd.hoy()})
    ventas_todas = bd.uno("SELECT COUNT(*) AS cantidad, ISNULL(SUM(total), 0) AS total FROM vista_ventas")
    fiado = bd.uno("""
        SELECT COUNT(*) AS clientes, ISNULL(SUM(saldo_pendiente), 0) AS total
        FROM vista_saldo_clientes
        WHERE saldo_pendiente > 0
    """)
    por_reponer = bd.consultar("""
        SELECT nombre, existencia, existencia_minima
        FROM vista_productos_por_reponer
        ORDER BY nombre
    """)
    por_dia = bd.consultar("""
        SELECT CAST(fecha_hora AS DATE) AS dia, COUNT(*) AS ventas, SUM(total) AS total
        FROM vista_ventas
        GROUP BY CAST(fecha_hora AS DATE)
        ORDER BY dia
    """)
    ultimas = bd.consultar("""
        SELECT TOP 6 id_venta, fecha_hora, metodo_pago, cliente, total
        FROM vista_ventas
        ORDER BY id_venta DESC
    """)
    grafico = [
        {"etiqueta": f["dia"].strftime("%d/%m"), "valor": float(f["total"]),
         "detalle": f"{f['ventas']} venta(s)"}
        for f in por_dia[-14:]
    ]
    return render_template("inicio.html", menu="inicio", hoy=bd.ahora(), ventas_hoy=ventas_hoy,
                           ventas_todas=ventas_todas, fiado=fiado, por_reponer=por_reponer,
                           grafico=grafico, ultimas=ultimas)
