"""Ventas: la caja (nueva venta), la lista de ventas y el comprobante."""
from flask import Blueprint, abort, jsonify, render_template, request, url_for

import basedatos as bd
from formato import a_entero, lempiras
from sesion import requiere_sesion, usuario_actual

bp = Blueprint("ventas", __name__)


@bp.get("/ventas")
@requiere_sesion
def lista():
    ventas = bd.consultar("""
        SELECT id_venta, fecha_hora, metodo_pago, cliente, registrada_por, total
        FROM vista_ventas
        ORDER BY id_venta DESC
    """)
    return render_template("ventas.html", menu="ventas", ventas=ventas)


def datos_caja():
    """Productos que se pueden vender, métodos de pago y clientes activos con su saldo."""
    productos = bd.consultar("""
        SELECT p.id_producto, p.nombre, p.unidad_medida, p.precio_venta, p.existencia,
               p.existencia_minima, c.nombre AS categoria
        FROM producto p
        JOIN categoria c ON c.id_categoria = p.id_categoria
        WHERE p.estado = 'Activo' AND p.existencia > 0
        ORDER BY p.nombre
    """)
    metodos = bd.consultar("SELECT id_metodo_pago, nombre FROM metodo_pago ORDER BY id_metodo_pago")
    clientes = bd.consultar("""
        SELECT c.id_cliente, c.nombre, c.limite_credito, s.saldo_pendiente
        FROM cliente c
        JOIN vista_saldo_clientes s ON s.id_cliente = c.id_cliente
        WHERE c.estado = 'Activo'
        ORDER BY c.nombre
    """)
    return productos, metodos, clientes


@bp.get("/ventas/nueva")
@requiere_sesion
def caja():
    productos, metodos, clientes = datos_caja()
    # Lo que necesita el JavaScript de la caja (caja.js).
    datos = {
        "productos": [{"id": p["id_producto"], "nombre": p["nombre"], "unidad": p["unidad_medida"],
                       "precio": float(p["precio_venta"]), "existencia": p["existencia"],
                       "minima": p["existencia_minima"], "categoria": p["categoria"]} for p in productos],
        "metodos": [{"id": m["id_metodo_pago"], "nombre": m["nombre"]} for m in metodos],
        "clientes": [{"id": c["id_cliente"], "nombre": c["nombre"], "limite": float(c["limite_credito"]),
                      "saldo": float(c["saldo_pendiente"])} for c in clientes],
    }
    return render_template("venta_nueva.html", menu="ventas", datos=datos)


@bp.post("/ventas/registrar")
@requiere_sesion
def registrar():
    """Recibe la venta desde la caja (JSON) y la guarda en una transacción.

    Las reglas importantes las revisa SQL Server con triggers:
    - trg_venta_credito_con_cliente: una venta al crédito necesita cliente.
    - trg_venta_resta_existencia: no deja vender más de lo que hay y baja la existencia.
    """
    pedido = request.get_json(silent=True) or {}
    metodo = a_entero(pedido.get("metodo"))
    cliente = a_entero(pedido.get("cliente")) or None

    # 1. Juntar las líneas (si un producto se repite, se suman las cantidades).
    cantidades = {}
    for linea in pedido.get("lineas") or []:
        producto = a_entero(linea.get("producto"))
        cantidad = a_entero(linea.get("cantidad"))
        if producto <= 0:
            continue
        if cantidad <= 0:
            return error("La cantidad de cada producto tiene que ser un número entero mayor que cero.")
        cantidades[producto] = cantidades.get(producto, 0) + cantidad
    if not cantidades:
        return error("Agregue al menos un producto a la venta.")

    try:
        productos, metodos, clientes = datos_caja()
        precios = {p["id_producto"]: p["precio_venta"] for p in productos}
        if any(p not in precios for p in cantidades):
            return error("Uno de los productos ya no está disponible. Recargue la página.")
        total = sum(precios[p] * c for p, c in cantidades.items())

        # 2. Método de pago y, si es al crédito, el límite del cliente.
        nombre_metodo = next((m["nombre"] for m in metodos if m["id_metodo_pago"] == metodo), None)
        if nombre_metodo is None:
            return error("Elija el método de pago.")
        if nombre_metodo != "Crédito":
            cliente = None  # el cliente solo se guarda en ventas al crédito
        elif cliente:
            datos = next((c for c in clientes if c["id_cliente"] == cliente), None)
            if datos is None:
                return error("El cliente elegido no está activo.")
            if datos["saldo_pendiente"] + total > datos["limite_credito"]:
                return error(
                    f"No se le puede fiar a {datos['nombre']}: ya debe {lempiras(datos['saldo_pendiente'])} "
                    f"y con esta venta de {lempiras(total)} pasaría su límite de {lempiras(datos['limite_credito'])}.")

        # 3. Guardar todo en una transacción: si algo falla, no se guarda nada.
        with bd.transaccion() as cursor:
            fila = bd.en_cursor(cursor, """
                INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario, fecha_hora)
                VALUES (%(cliente)s, %(metodo)s, %(usuario)s, CONVERT(DATETIME, %(fecha)s, 126));
                SELECT CAST(SCOPE_IDENTITY() AS INT) AS id_venta;
            """, {"cliente": cliente, "metodo": metodo, "usuario": usuario_actual()["id"],
                  "fecha": bd.ahora().strftime("%Y-%m-%dT%H:%M:%S")})
            id_venta = fila["id_venta"]
            for producto, cantidad in cantidades.items():
                # El precio se toma del producto en este momento (precio_venta).
                bd.en_cursor(cursor, """
                    INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario)
                    SELECT %(venta)s, id_producto, %(cantidad)s, precio_venta
                    FROM producto
                    WHERE id_producto = %(producto)s
                """, {"venta": id_venta, "producto": producto, "cantidad": cantidad})
    except Exception as e:  # noqa: BLE001
        return error(bd.mensaje_error(e))

    return jsonify(ok=True, id=id_venta, url=url_for("ventas.comprobante", id_venta=id_venta),
                   mensaje=f"Venta #{id_venta} registrada")


def error(mensaje):
    return jsonify(ok=False, error=mensaje), 400


@bp.get("/ventas/<int:id_venta>")
@requiere_sesion
def comprobante(id_venta):
    venta = bd.uno("""
        SELECT id_venta, fecha_hora, metodo_pago, cliente, registrada_por, total
        FROM vista_ventas
        WHERE id_venta = %(id)s
    """, {"id": id_venta})
    if not venta:
        abort(404)
    lineas = bd.consultar("""
        SELECT p.nombre, p.unidad_medida, dv.cantidad, dv.precio_unitario,
               dv.cantidad * dv.precio_unitario AS subtotal
        FROM detalle_venta dv
        JOIN producto p ON p.id_producto = dv.id_producto
        WHERE dv.id_venta = %(id)s
        ORDER BY dv.id_detalle_venta
    """, {"id": id_venta})
    return render_template("comprobante.html", menu="ventas", tipo="venta", doc=venta, lineas=lineas)
