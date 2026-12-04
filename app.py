"""Pulpería La Esperanza: página web (Python + Flask) conectada a SQL Server.

Cada función de este archivo es una página. Hace la consulta en SQL Server
con bd.consultar() o bd.ejecutar() y muestra el resultado con un archivo de templates/.

En la computadora se corre con:  python app.py
En Render se corre con:          gunicorn app:app
"""
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

import pymssql
from flask import Flask, flash, redirect, render_template, request, session, url_for

import bd

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)

# Si la base está vacía, se crean las tablas (ver bd.py).
try:
    bd.crear_tablas_si_faltan()
except pymssql.Error as error:
    print("No se pudo preparar la base de datos:", error)


# ---------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------

def ahora():
    """Fecha y hora de Honduras (UTC-6)."""
    return datetime.now(timezone.utc) - timedelta(hours=6)


def numero(texto):
    """Convierte lo que escribió el usuario en número. Si no es número, devuelve None."""
    try:
        return Decimal(texto.strip())
    except (InvalidOperation, AttributeError):
        return None


def saldos_de_clientes():
    """Lo que debe cada cliente = lo fiado (ventas al crédito) - lo abonado."""
    fiado = bd.consultar("""
        SELECT v.id_cliente, SUM(d.cantidad * d.precio_unitario) AS total
        FROM venta v
        JOIN detalle_venta d ON d.id_venta = v.id_venta
        WHERE v.id_cliente IS NOT NULL
        GROUP BY v.id_cliente
    """)
    abonado = bd.consultar("SELECT id_cliente, SUM(monto) AS total FROM abono GROUP BY id_cliente")
    saldos = {}
    for fila in fiado:
        saldos[fila["id_cliente"]] = fila["total"]
    for fila in abonado:
        saldos[fila["id_cliente"]] = saldos.get(fila["id_cliente"], 0) - fila["total"]
    return saldos


@app.template_filter("lempiras")
def lempiras(valor):
    return f"L {valor or 0:,.2f}"


@app.template_filter("celda")
def celda(valor):
    """Para los reportes: el dinero con formato de lempiras."""
    return lempiras(valor) if isinstance(valor, Decimal) else valor


@app.errorhandler(pymssql.Error)
def error_de_base(error):
    return render_template("error.html", error=error), 500


# ---------------------------------------------------------------------
# Entrar y salir
# ---------------------------------------------------------------------

@app.before_request
def pedir_sesion():
    """Si nadie ha entrado, todas las páginas mandan a la de entrar."""
    if "usuario" not in session and request.endpoint not in ("entrar", "static"):
        return redirect(url_for("entrar"))


@app.route("/entrar", methods=["GET", "POST"])
def entrar():
    if request.method == "POST":
        filas = bd.consultar("""
            SELECT id_usuario, nombre_completo FROM usuario
            WHERE nombre_usuario = %(usuario)s AND contrasena = %(clave)s AND estado = 'Activo'
        """, {"usuario": request.form["usuario"], "clave": request.form["clave"]})
        if filas:
            session["usuario"] = filas[0]
            return redirect(url_for("ventas"))
        flash("Usuario o contraseña incorrectos.")
    return render_template("entrar.html")


@app.route("/salir")
def salir():
    session.clear()
    return redirect(url_for("entrar"))


# ---------------------------------------------------------------------
# Ventas (tablas venta, detalle_venta, metodo_pago, producto y cliente)
# ---------------------------------------------------------------------

@app.route("/")
@app.route("/ventas")
def ventas():
    lista = bd.consultar("""
        SELECT v.id_venta, v.fecha_hora, m.nombre AS metodo_pago, c.nombre AS cliente,
               SUM(d.cantidad * d.precio_unitario) AS total
        FROM venta v
        JOIN metodo_pago m   ON m.id_metodo_pago = v.id_metodo_pago
        LEFT JOIN cliente c  ON c.id_cliente = v.id_cliente
        JOIN detalle_venta d ON d.id_venta = v.id_venta
        GROUP BY v.id_venta, v.fecha_hora, m.nombre, c.nombre
        ORDER BY v.id_venta DESC
    """)
    return render_template("ventas.html", ventas=lista)


@app.route("/ventas/nueva", methods=["GET", "POST"])
def nueva_venta():
    productos = bd.consultar("SELECT * FROM producto WHERE estado = 'Activo' ORDER BY nombre")
    metodos = bd.consultar("SELECT * FROM metodo_pago")
    clientes = bd.consultar("SELECT * FROM cliente WHERE estado = 'Activo' ORDER BY nombre")

    if request.method == "POST":
        metodo = int(request.form["metodo"])
        cliente = request.form.get("cliente") or None
        lineas = []   # (producto, cantidad)
        for i in range(5):
            producto, cantidad = request.form.get(f"producto{i}"), request.form.get(f"cantidad{i}")
            if producto and cantidad:
                lineas.append((int(producto), int(cantidad)))

        # Reglas de la venta
        precios = {p["id_producto"]: p for p in productos}
        nombre_metodo = next(m["nombre"] for m in metodos if m["id_metodo_pago"] == metodo)
        total = sum(precios[p]["precio_venta"] * c for p, c in lineas)
        error = None
        if not lineas:
            error = "Agregue al menos un producto."
        elif any(c <= 0 for p, c in lineas):
            error = "Las cantidades tienen que ser mayores que cero."
        elif any(precios[p]["existencia"] < c for p, c in lineas):
            error = "No hay suficiente existencia de uno de los productos."
        elif nombre_metodo == "Crédito" and not cliente:
            error = "Una venta al crédito necesita un cliente."
        elif nombre_metodo == "Crédito":
            limite = next(c["limite_credito"] for c in clientes if c["id_cliente"] == int(cliente))
            if saldos_de_clientes().get(int(cliente), 0) + total > limite:
                error = "Con esta venta el cliente pasaría su límite de crédito."
        if nombre_metodo != "Crédito":
            cliente = None   # el cliente solo se guarda en las ventas al crédito
        if error:
            flash(error)
            return render_template("venta_nueva.html", productos=productos, metodos=metodos, clientes=clientes)

        # Guardar: la venta, su detalle y la nueva existencia. Si algo falla, no se guarda nada.
        with bd.conectar() as con:
            cursor = con.cursor()
            cursor.execute("""
                INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario, fecha_hora)
                VALUES (%(cliente)s, %(metodo)s, %(usuario)s, %(fecha)s);
                SELECT SCOPE_IDENTITY() AS id
            """, {"cliente": cliente, "metodo": metodo, "usuario": session["usuario"]["id_usuario"],
                  "fecha": ahora().strftime("%Y-%m-%dT%H:%M:%S")})
            id_venta = int(cursor.fetchone()["id"])
            for producto, cantidad in lineas:
                cursor.execute("""
                    INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario)
                    VALUES (%(venta)s, %(producto)s, %(cantidad)s, %(precio)s)
                """, {"venta": id_venta, "producto": producto, "cantidad": cantidad,
                      "precio": precios[producto]["precio_venta"]})
                cursor.execute("UPDATE producto SET existencia = existencia - %(cantidad)s "
                               "WHERE id_producto = %(producto)s", {"cantidad": cantidad, "producto": producto})
            con.commit()
        flash(f"Venta #{id_venta} guardada.")
        return redirect(url_for("ver_venta", id_venta=id_venta))

    return render_template("venta_nueva.html", productos=productos, metodos=metodos, clientes=clientes)


@app.route("/ventas/<int:id_venta>")
def ver_venta(id_venta):
    venta = bd.consultar("""
        SELECT v.id_venta, v.fecha_hora, m.nombre AS metodo_pago, c.nombre AS cliente,
               u.nombre_completo AS usuario
        FROM venta v
        JOIN metodo_pago m  ON m.id_metodo_pago = v.id_metodo_pago
        JOIN usuario u      ON u.id_usuario = v.id_usuario
        LEFT JOIN cliente c ON c.id_cliente = v.id_cliente
        WHERE v.id_venta = %(id)s
    """, {"id": id_venta})
    detalle = bd.consultar("""
        SELECT p.nombre, d.cantidad, d.precio_unitario, d.cantidad * d.precio_unitario AS subtotal
        FROM detalle_venta d
        JOIN producto p ON p.id_producto = d.id_producto
        WHERE d.id_venta = %(id)s
    """, {"id": id_venta})
    if not venta:
        return redirect(url_for("ventas"))
    return render_template("venta.html", venta=venta[0], detalle=detalle,
                           total=sum(d["subtotal"] for d in detalle))


# ---------------------------------------------------------------------
# Compras (tablas compra, detalle_compra, proveedor y producto)
# ---------------------------------------------------------------------

@app.route("/compras")
def compras():
    lista = bd.consultar("""
        SELECT co.id_compra, co.fecha, pr.nombre AS proveedor,
               SUM(d.cantidad * d.precio_unitario) AS total
        FROM compra co
        JOIN proveedor pr     ON pr.id_proveedor = co.id_proveedor
        JOIN detalle_compra d ON d.id_compra = co.id_compra
        GROUP BY co.id_compra, co.fecha, pr.nombre
        ORDER BY co.id_compra DESC
    """)
    return render_template("compras.html", compras=lista)


@app.route("/compras/nueva", methods=["GET", "POST"])
def nueva_compra():
    proveedores = bd.consultar("SELECT * FROM proveedor WHERE estado = 'Activo' ORDER BY nombre")
    productos = bd.consultar("SELECT * FROM producto ORDER BY nombre")

    if request.method == "POST":
        proveedor = int(request.form["proveedor"])
        lineas = []   # (producto, cantidad, precio)
        for i in range(5):
            producto = request.form.get(f"producto{i}")
            cantidad, precio = numero(request.form.get(f"cantidad{i}")), numero(request.form.get(f"precio{i}"))
            if producto and cantidad and precio:
                lineas.append((int(producto), int(cantidad), precio))

        if not lineas:
            flash("Agregue al menos un producto con su cantidad y su precio.")
        elif any(c <= 0 or p <= 0 for _, c, p in lineas):
            flash("La cantidad y el precio tienen que ser mayores que cero.")
        else:
            with bd.conectar() as con:
                cursor = con.cursor()
                cursor.execute("""
                    INSERT INTO compra (id_proveedor, id_usuario, fecha)
                    VALUES (%(proveedor)s, %(usuario)s, %(fecha)s);
                    SELECT SCOPE_IDENTITY() AS id
                """, {"proveedor": proveedor, "usuario": session["usuario"]["id_usuario"],
                      "fecha": ahora().strftime("%Y-%m-%d")})
                id_compra = int(cursor.fetchone()["id"])
                for producto, cantidad, precio in lineas:
                    cursor.execute("""
                        INSERT INTO detalle_compra (id_compra, id_producto, cantidad, precio_unitario)
                        VALUES (%(compra)s, %(producto)s, %(cantidad)s, %(precio)s)
                    """, {"compra": id_compra, "producto": producto, "cantidad": cantidad, "precio": precio})
                    cursor.execute("UPDATE producto SET existencia = existencia + %(cantidad)s "
                                   "WHERE id_producto = %(producto)s", {"cantidad": cantidad, "producto": producto})
                con.commit()
            flash(f"Compra #{id_compra} guardada. La existencia de los productos subió.")
            return redirect(url_for("compras"))

    return render_template("compra_nueva.html", proveedores=proveedores, productos=productos)


# ---------------------------------------------------------------------
# Abonos de los clientes (tabla abono)
# ---------------------------------------------------------------------

@app.route("/abonos", methods=["GET", "POST"])
def abonos():
    if request.method == "POST":
        cliente, monto = int(request.form["cliente"]), numero(request.form["monto"])
        debe = saldos_de_clientes().get(cliente, 0)
        if monto is None or monto <= 0:
            flash("El monto tiene que ser mayor que cero.")
        elif monto > debe:
            flash(f"El cliente solo debe {lempiras(debe)}.")
        else:
            bd.ejecutar("""
                INSERT INTO abono (id_usuario, id_cliente, fecha, monto)
                VALUES (%(usuario)s, %(cliente)s, %(fecha)s, %(monto)s)
            """, {"usuario": session["usuario"]["id_usuario"], "cliente": cliente,
                  "fecha": ahora().strftime("%Y-%m-%d"), "monto": monto})
            flash("Abono guardado.")
        return redirect(url_for("abonos"))

    lista = bd.consultar("""
        SELECT a.id_abono, a.fecha, c.nombre AS cliente, a.monto
        FROM abono a
        JOIN cliente c ON c.id_cliente = a.id_cliente
        ORDER BY a.id_abono DESC
    """)
    clientes = bd.consultar("SELECT * FROM cliente ORDER BY nombre")
    saldos = saldos_de_clientes()
    deudores = [c for c in clientes if saldos.get(c["id_cliente"], 0) > 0]
    return render_template("abonos.html", abonos=lista, deudores=deudores, saldos=saldos)


# ---------------------------------------------------------------------
# Catálogos: productos, categorías, proveedores y clientes
# ---------------------------------------------------------------------

@app.route("/productos", methods=["GET", "POST"])
def productos():
    if request.method == "POST":
        compra, venta = numero(request.form["precio_compra"]), numero(request.form["precio_venta"])
        minima = numero(request.form["existencia_minima"])
        if compra is None or venta is None or minima is None:
            flash("Los precios y la existencia mínima tienen que ser números.")
        elif venta <= compra:
            flash("El precio de venta tiene que ser mayor que el de compra.")
        else:
            bd.ejecutar("""
                INSERT INTO producto (id_categoria, nombre, unidad_medida, precio_compra, precio_venta, existencia_minima)
                VALUES (%(categoria)s, %(nombre)s, %(unidad)s, %(compra)s, %(venta)s, %(minima)s)
            """, {"categoria": int(request.form["categoria"]), "nombre": request.form["nombre"],
                  "unidad": request.form["unidad"], "compra": compra, "venta": venta, "minima": int(minima)})
            flash("Producto guardado. Su existencia sube cuando se registra una compra.")
        return redirect(url_for("productos"))

    lista = bd.consultar("""
        SELECT p.*, c.nombre AS categoria
        FROM producto p
        JOIN categoria c ON c.id_categoria = p.id_categoria
        ORDER BY p.nombre
    """)
    categorias = bd.consultar("SELECT * FROM categoria ORDER BY nombre")
    return render_template("productos.html", productos=lista, categorias=categorias)


@app.route("/categorias", methods=["GET", "POST"])
def categorias():
    if request.method == "POST":
        bd.ejecutar("INSERT INTO categoria (nombre, descripcion) VALUES (%(nombre)s, %(descripcion)s)",
                    {"nombre": request.form["nombre"], "descripcion": request.form["descripcion"] or None})
        flash("Categoría guardada.")
        return redirect(url_for("categorias"))
    return render_template("categorias.html", categorias=bd.consultar("SELECT * FROM categoria ORDER BY nombre"))


@app.route("/proveedores", methods=["GET", "POST"])
def proveedores():
    if request.method == "POST":
        # El proveedor y las categorías que surte (tabla proveedor_categoria).
        with bd.conectar() as con:
            cursor = con.cursor()
            cursor.execute("""
                INSERT INTO proveedor (nombre, telefono, direccion)
                VALUES (%(nombre)s, %(telefono)s, %(direccion)s);
                SELECT SCOPE_IDENTITY() AS id
            """, {"nombre": request.form["nombre"], "telefono": request.form["telefono"] or None,
                  "direccion": request.form["direccion"] or None})
            id_proveedor = int(cursor.fetchone()["id"])
            for categoria in request.form.getlist("categorias"):
                cursor.execute("INSERT INTO proveedor_categoria (id_proveedor, id_categoria) "
                               "VALUES (%(proveedor)s, %(categoria)s)",
                               {"proveedor": id_proveedor, "categoria": int(categoria)})
            con.commit()
        flash("Proveedor guardado.")
        return redirect(url_for("proveedores"))

    lista = bd.consultar("SELECT * FROM proveedor ORDER BY nombre")
    surte = bd.consultar("""
        SELECT pc.id_proveedor, c.nombre
        FROM proveedor_categoria pc
        JOIN categoria c ON c.id_categoria = pc.id_categoria
    """)
    for proveedor in lista:
        proveedor["categorias"] = [s["nombre"] for s in surte if s["id_proveedor"] == proveedor["id_proveedor"]]
    categorias = bd.consultar("SELECT * FROM categoria ORDER BY nombre")
    return render_template("proveedores.html", proveedores=lista, categorias=categorias)


@app.route("/clientes", methods=["GET", "POST"])
def clientes():
    if request.method == "POST":
        limite = numero(request.form["limite_credito"])
        if limite is None or limite < 0:
            flash("El límite de crédito tiene que ser un número (0 o más).")
        else:
            bd.ejecutar("""
                INSERT INTO cliente (nombre, telefono, direccion, limite_credito)
                VALUES (%(nombre)s, %(telefono)s, %(direccion)s, %(limite)s)
            """, {"nombre": request.form["nombre"], "telefono": request.form["telefono"] or None,
                  "direccion": request.form["direccion"] or None, "limite": limite})
            flash("Cliente guardado.")
        return redirect(url_for("clientes"))
    return render_template("clientes.html", clientes=bd.consultar("SELECT * FROM cliente ORDER BY nombre"),
                           saldos=saldos_de_clientes())


# ---------------------------------------------------------------------
# Reportes: las consultas del final del script SQL
# ---------------------------------------------------------------------

REPORTES = [
    ("Productos por reponer", """
        SELECT nombre, existencia, existencia_minima
        FROM producto
        WHERE existencia <= existencia_minima"""),
    ("Productos más vendidos", """
        SELECT p.nombre, SUM(d.cantidad) AS unidades_vendidas
        FROM detalle_venta d
        JOIN producto p ON p.id_producto = d.id_producto
        GROUP BY p.nombre
        ORDER BY unidades_vendidas DESC"""),
    ("Lo fiado a cada cliente", """
        SELECT c.nombre, SUM(d.cantidad * d.precio_unitario) AS total_fiado
        FROM venta v
        JOIN cliente c       ON c.id_cliente = v.id_cliente
        JOIN detalle_venta d ON d.id_venta = v.id_venta
        GROUP BY c.nombre"""),
    ("Lo abonado por cada cliente", """
        SELECT c.nombre, SUM(a.monto) AS total_abonado
        FROM abono a
        JOIN cliente c ON c.id_cliente = a.id_cliente
        GROUP BY c.nombre"""),
    ("Total comprado a cada proveedor", """
        SELECT pr.nombre AS proveedor, SUM(d.cantidad * d.precio_unitario) AS total_comprado
        FROM compra co
        JOIN proveedor pr     ON pr.id_proveedor = co.id_proveedor
        JOIN detalle_compra d ON d.id_compra = co.id_compra
        GROUP BY pr.nombre"""),
    ("Categorías que surte cada proveedor", """
        SELECT pr.nombre AS proveedor, ca.nombre AS categoria
        FROM proveedor_categoria pc
        JOIN proveedor pr ON pr.id_proveedor = pc.id_proveedor
        JOIN categoria ca ON ca.id_categoria = pc.id_categoria"""),
]


@app.route("/reportes")
def reportes():
    resultados = [(titulo, sql, bd.consultar(sql)) for titulo, sql in REPORTES]
    return render_template("reportes.html", reportes=resultados)


# ---------------------------------------------------------------------
# Eliminar
# ON DELETE CASCADE: al borrar una venta o una compra se borra su detalle, y al borrar
#   un proveedor o una categoría se borran sus filas de proveedor_categoria.
# ON DELETE NO ACTION: SQL Server no deja borrar un producto, cliente, proveedor o
#   categoría que ya tiene historial. Esos se pueden marcar como inactivos.
# ---------------------------------------------------------------------

def choca_con_una_regla(error):
    """True si SQL Server rechazó el cambio por una llave foránea o un CHECK (error 547)."""
    texto = str(error)
    return any(clave in texto for clave in ("547", "REFERENCE", "FOREIGN KEY", "CHECK"))


@app.route("/ventas/<int:id_venta>/eliminar", methods=["POST"])
def eliminar_venta(id_venta):
    venta = bd.consultar("SELECT id_cliente FROM venta WHERE id_venta = %(id)s", {"id": id_venta})
    if not venta:
        return redirect(url_for("ventas"))
    detalle = bd.consultar("SELECT id_producto, cantidad, precio_unitario FROM detalle_venta "
                           "WHERE id_venta = %(id)s", {"id": id_venta})
    cliente = venta[0]["id_cliente"]
    total = sum(d["cantidad"] * d["precio_unitario"] for d in detalle)
    if cliente and saldos_de_clientes().get(cliente, 0) < total:
        flash(f"No se puede eliminar la venta #{id_venta}: el cliente ya abonó parte de ese fiado. "
              "Primero elimine sus abonos.")
        return redirect(url_for("ver_venta", id_venta=id_venta))

    # En una transacción: la existencia regresa y se borra la venta (su detalle se borra por CASCADE).
    with bd.conectar() as con:
        cursor = con.cursor()
        for d in detalle:
            cursor.execute("UPDATE producto SET existencia = existencia + %(cantidad)s "
                           "WHERE id_producto = %(producto)s", {"cantidad": d["cantidad"], "producto": d["id_producto"]})
        cursor.execute("DELETE FROM venta WHERE id_venta = %(id)s", {"id": id_venta})
        con.commit()
    flash(f"Venta #{id_venta} eliminada. Su detalle se borró con ella (ON DELETE CASCADE) y la existencia regresó.")
    return redirect(url_for("ventas"))


@app.route("/compras/<int:id_compra>/eliminar", methods=["POST"])
def eliminar_compra(id_compra):
    detalle = bd.consultar("SELECT id_producto, cantidad FROM detalle_compra WHERE id_compra = %(id)s",
                           {"id": id_compra})
    try:
        # En una transacción: la existencia baja y se borra la compra (su detalle se borra por CASCADE).
        # Si ya se vendió esa mercadería, la existencia quedaría negativa: el CHECK lo impide y no se guarda nada.
        with bd.conectar() as con:
            cursor = con.cursor()
            for d in detalle:
                cursor.execute("UPDATE producto SET existencia = existencia - %(cantidad)s "
                               "WHERE id_producto = %(producto)s", {"cantidad": d["cantidad"], "producto": d["id_producto"]})
            cursor.execute("DELETE FROM compra WHERE id_compra = %(id)s", {"id": id_compra})
            con.commit()
    except Exception as error:
        if not choca_con_una_regla(error):
            raise
        flash(f"No se puede eliminar la compra #{id_compra}: ya se vendió parte de esa mercadería y la existencia "
              "quedaría negativa (CHECK). No se borró nada (ROLLBACK).")
        return redirect(url_for("compras"))
    flash(f"Compra #{id_compra} eliminada. Su detalle se borró con ella (ON DELETE CASCADE) y la existencia bajó.")
    return redirect(url_for("compras"))


@app.route("/abonos/<int:id_abono>/eliminar", methods=["POST"])
def eliminar_abono(id_abono):
    bd.ejecutar("DELETE FROM abono WHERE id_abono = %(id)s", {"id": id_abono})
    flash(f"Abono #{id_abono} eliminado. Lo que debe el cliente volvió a subir.")
    return redirect(url_for("abonos"))


def borrar_de_catalogo(tabla, llave, id_fila, que_lo_impide, se_borra_con_el=""):
    """Intenta el DELETE. Si una llave foránea con NO ACTION lo impide, avisa por qué."""
    try:
        bd.ejecutar(f"DELETE FROM {tabla} WHERE {llave} = %(id)s", {"id": id_fila})
    except Exception as error:
        if not choca_con_una_regla(error):
            raise
        flash(f"No se puede eliminar: {que_lo_impide}. La llave foránea (ON DELETE NO ACTION) protege ese historial.")
        return
    flash("Eliminado." + se_borra_con_el)


def cambiar_estado(tabla, llave, id_fila):
    bd.ejecutar(f"UPDATE {tabla} SET estado = CASE WHEN estado = 'Activo' THEN 'Inactivo' ELSE 'Activo' END "
                f"WHERE {llave} = %(id)s", {"id": id_fila})


@app.route("/productos/<int:id_producto>/eliminar", methods=["POST"])
def eliminar_producto(id_producto):
    borrar_de_catalogo("producto", "id_producto", id_producto,
                       "el producto ya tiene ventas o compras. Puede marcarlo como inactivo")
    return redirect(url_for("productos"))


@app.route("/productos/<int:id_producto>/estado", methods=["POST"])
def estado_producto(id_producto):
    cambiar_estado("producto", "id_producto", id_producto)
    flash("Se cambió el estado del producto. Los inactivos no aparecen al vender.")
    return redirect(url_for("productos"))


@app.route("/clientes/<int:id_cliente>/eliminar", methods=["POST"])
def eliminar_cliente(id_cliente):
    borrar_de_catalogo("cliente", "id_cliente", id_cliente,
                       "el cliente ya tiene ventas o abonos. Puede marcarlo como inactivo")
    return redirect(url_for("clientes"))


@app.route("/clientes/<int:id_cliente>/estado", methods=["POST"])
def estado_cliente(id_cliente):
    cambiar_estado("cliente", "id_cliente", id_cliente)
    flash("Se cambió el estado del cliente. Los inactivos no aparecen al vender al crédito.")
    return redirect(url_for("clientes"))


@app.route("/proveedores/<int:id_proveedor>/eliminar", methods=["POST"])
def eliminar_proveedor(id_proveedor):
    borrar_de_catalogo("proveedor", "id_proveedor", id_proveedor,
                       "el proveedor ya tiene compras. Puede marcarlo como inactivo",
                       " Sus categorías en proveedor_categoria se borraron con él (ON DELETE CASCADE).")
    return redirect(url_for("proveedores"))


@app.route("/proveedores/<int:id_proveedor>/estado", methods=["POST"])
def estado_proveedor(id_proveedor):
    cambiar_estado("proveedor", "id_proveedor", id_proveedor)
    flash("Se cambió el estado del proveedor. Los inactivos no aparecen al comprar.")
    return redirect(url_for("proveedores"))


@app.route("/categorias/<int:id_categoria>/eliminar", methods=["POST"])
def eliminar_categoria(id_categoria):
    borrar_de_catalogo("categoria", "id_categoria", id_categoria, "la categoría todavía tiene productos",
                       " También se quitó de los proveedores que la surtían (ON DELETE CASCADE).")
    return redirect(url_for("categorias"))


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 8080)), debug=True)
