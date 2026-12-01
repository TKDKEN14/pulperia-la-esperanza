"""Reportes: las mismas 8 consultas del final del script SQL, ejecutadas en vivo."""
from flask import Blueprint, render_template, request

import basedatos as bd
from formato import a_entero, fecha, lempiras, mes, numero
from sesion import requiere_sesion

bp = Blueprint("reportes", __name__)

# Cada reporte: su consulta, sus columnas (título y tipo) y, si aplica, qué columnas van en el gráfico.
REPORTES = [
    {"numero": 1, "nombre": "Productos por reponer",
     "descripcion": "Productos activos que ya llegaron a su existencia mínima (vista_productos_por_reponer).",
     "sql": """SELECT nombre, existencia, existencia_minima
FROM vista_productos_por_reponer
ORDER BY nombre;""",
     "columnas": [("nombre", "Producto", "texto"), ("existencia", "Existencia", "entero"),
                  ("existencia_minima", "Existencia mínima", "entero")]},
    {"numero": 2, "nombre": "Ventas por día", "totales": True,
     "descripcion": "Cantidad de ventas y total vendido de cada día (usa vista_ventas).",
     "sql": """SELECT CAST(fecha_hora AS DATE) AS dia,
       COUNT(*)                 AS cantidad_ventas,
       SUM(total)               AS total_vendido
FROM vista_ventas
GROUP BY CAST(fecha_hora AS DATE)
ORDER BY dia;""",
     "columnas": [("dia", "Día", "fecha"), ("cantidad_ventas", "Ventas", "entero"),
                  ("total_vendido", "Total vendido", "dinero")],
     "grafico": {"tipo": "columnas", "etiqueta": "dia", "valor": "total_vendido", "titulo": "Total vendido por día"}},
    {"numero": 3, "nombre": "Ventas por mes", "totales": True,
     "descripcion": "Cantidad de ventas y total vendido de cada mes.",
     "sql": """SELECT YEAR(fecha_hora)  AS anio,
       MONTH(fecha_hora) AS mes,
       COUNT(*)          AS cantidad_ventas,
       SUM(total)        AS total_vendido
FROM vista_ventas
GROUP BY YEAR(fecha_hora), MONTH(fecha_hora)
ORDER BY anio, mes;""",
     "columnas": [("anio", "Año", "anio"), ("mes", "Mes", "mes"), ("cantidad_ventas", "Ventas", "entero"),
                  ("total_vendido", "Total vendido", "dinero")]},
    {"numero": 4, "nombre": "Los 5 productos más vendidos",
     "descripcion": "Productos con más unidades vendidas.",
     "sql": """SELECT TOP 5
       p.nombre,
       SUM(dv.cantidad)                      AS unidades_vendidas,
       SUM(dv.cantidad * dv.precio_unitario) AS total_vendido
FROM detalle_venta dv
JOIN producto p ON p.id_producto = dv.id_producto
GROUP BY p.id_producto, p.nombre
ORDER BY unidades_vendidas DESC;""",
     "columnas": [("nombre", "Producto", "texto"), ("unidades_vendidas", "Unidades vendidas", "entero"),
                  ("total_vendido", "Total vendido", "dinero")],
     "grafico": {"tipo": "barras", "etiqueta": "nombre", "valor": "unidades_vendidas",
                 "titulo": "Unidades vendidas", "entero": True}},
    {"numero": 5, "nombre": "Clientes con saldo pendiente", "totales": True,
     "descripcion": "Lo que se le fió a cada cliente, lo que ha abonado y lo que debe (vista_saldo_clientes).",
     "sql": """SELECT nombre, limite_credito, total_fiado, total_abonado, saldo_pendiente
FROM vista_saldo_clientes
WHERE saldo_pendiente > 0
ORDER BY saldo_pendiente DESC;""",
     "columnas": [("nombre", "Cliente", "texto"), ("limite_credito", "Límite de crédito", "dinero"),
                  ("total_fiado", "Total fiado", "dinero"), ("total_abonado", "Total abonado", "dinero"),
                  ("saldo_pendiente", "Saldo pendiente", "dinero")],
     "sumar": ["saldo_pendiente"],
     "grafico": {"tipo": "barras", "etiqueta": "nombre", "valor": "saldo_pendiente", "titulo": "Saldo pendiente"}},
    {"numero": 6, "nombre": "Compras por proveedor", "totales": True,
     "descripcion": "Cuántas compras se le han hecho a cada proveedor y por cuánto (vista_compras).",
     "sql": """SELECT proveedor,
       COUNT(*)   AS cantidad_compras,
       SUM(total) AS total_comprado
FROM vista_compras
GROUP BY proveedor
ORDER BY total_comprado DESC;""",
     "columnas": [("proveedor", "Proveedor", "texto"), ("cantidad_compras", "Compras", "entero"),
                  ("total_comprado", "Total comprado", "dinero")],
     "grafico": {"tipo": "barras", "etiqueta": "proveedor", "valor": "total_comprado", "titulo": "Total comprado"}},
    {"numero": 7, "nombre": "Detalle de una venta (factura)", "pide_venta": True, "totales": True,
     "descripcion": "Productos de una venta con su subtotal. El subtotal no se guarda: se calcula.",
     "sql": """SELECT p.nombre                         AS producto,
       dv.cantidad,
       dv.precio_unitario,
       dv.cantidad * dv.precio_unitario AS subtotal
FROM detalle_venta dv
JOIN producto p ON p.id_producto = dv.id_producto
WHERE dv.id_venta = %(venta)s;""",
     "columnas": [("producto", "Producto", "texto"), ("cantidad", "Cantidad", "entero"),
                  ("precio_unitario", "Precio unitario", "dinero"), ("subtotal", "Subtotal", "dinero")],
     "sumar": ["subtotal"]},
    {"numero": 8, "nombre": "Categorías que surte cada proveedor",
     "descripcion": "Usa la tabla proveedor_categoria, que se creó al normalizar.",
     "sql": """SELECT pr.nombre AS proveedor,
       c.nombre  AS categoria
FROM proveedor_categoria pc
JOIN proveedor pr ON pr.id_proveedor = pc.id_proveedor
JOIN categoria c  ON c.id_categoria = pc.id_categoria
ORDER BY pr.nombre, c.nombre;""",
     "columnas": [("proveedor", "Proveedor", "texto"), ("categoria", "Categoría", "texto")]},
]


def mostrar(valor, tipo):
    if valor is None:
        return "—"
    if tipo == "dinero":
        return lempiras(valor)
    if tipo == "entero":
        return numero(valor)
    if tipo == "fecha":
        return fecha(valor)
    if tipo == "mes":
        return mes(valor).capitalize()
    return str(valor)


@bp.get("/reportes")
@requiere_sesion
def ver():
    n = a_entero(request.args.get("n"), 1)
    reporte = REPORTES[n - 1] if 1 <= n <= len(REPORTES) else REPORTES[0]

    parametros, ventas, venta = None, [], None
    if reporte.get("pide_venta"):
        ventas = bd.consultar("""
            SELECT id_venta, fecha_hora, cliente, total FROM vista_ventas ORDER BY id_venta DESC
        """)
        venta = a_entero(request.args.get("venta"), 2)
        parametros = {"venta": venta}

    filas = bd.consultar(reporte["sql"], parametros)
    tabla = [[{"texto": mostrar(f[col], tipo), "numero": tipo in ("dinero", "entero")}
              for col, _titulo, tipo in reporte["columnas"]] for f in filas]

    total = None
    if reporte.get("totales") and filas:
        sumar = reporte.get("sumar") or [c for c, _t, tipo in reporte["columnas"] if tipo in ("dinero", "entero")]
        total = []
        for i, (col, _titulo, tipo) in enumerate(reporte["columnas"]):
            if i == 0:
                texto = "Total"
            elif col in sumar:
                texto = mostrar(sum(f[col] for f in filas), tipo)
            else:
                texto = ""
            total.append({"texto": texto, "numero": i > 0})

    grafico = None
    if reporte.get("grafico") and filas:
        g = reporte["grafico"]
        tipo_etiqueta = next(t for c, _ti, t in reporte["columnas"] if c == g["etiqueta"])
        grafico = {
            "tipo": g["tipo"], "titulo": g["titulo"], "entero": g.get("entero", False),
            "datos": [{"etiqueta": mostrar(f[g["etiqueta"]], tipo_etiqueta), "valor": float(f[g["valor"]])}
                      for f in filas],
        }

    return render_template("reportes.html", menu="reportes", reportes=REPORTES, reporte=reporte,
                           tabla=tabla, total=total, grafico=grafico, ventas=ventas, venta=venta)
