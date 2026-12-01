"""Conexión con SQL Server.

Todo lo que habla con la base de datos pasa por este archivo:
- lee la cadena de conexión (variable CADENA_CONEXION),
- abre una conexión por cada página que se pide,
- si la base está vacía, ejecuta el script sql/pulperia_la_esperanza.sql,
- traduce los errores de SQL Server a mensajes claros.
"""
import os
import re
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pymssql
from flask import g

CARPETA = Path(__file__).resolve().parent
SCRIPT = CARPETA / "sql" / "pulperia_la_esperanza.sql"
NOMBRE_BASE = "pulperia_la_esperanza"

# Honduras usa la hora UTC-6 todo el año.
ZONA_HONDURAS = timezone(timedelta(hours=-6))


def ahora():
    return datetime.now(ZONA_HONDURAS)


def hoy():
    """Fecha de hoy como texto AAAA-MM-DD."""
    return ahora().strftime("%Y-%m-%d")


# ---------------------------------------------------------------------
# Configuración de la conexión
# ---------------------------------------------------------------------

EN_LA_NUBE = bool(os.environ.get("RENDER")) or bool(os.environ.get("CADENA_CONEXION"))


def _partes_cadena(cadena):
    """Separa 'Clave=valor;Clave=valor' en un diccionario.

    Un valor puede ir entre llaves {...} o comillas "..." / '...' (así puede llevar ; adentro).
    Las llaves que Azure pone en {your_password} se quitan si alguien las deja.
    """
    partes, i, n = {}, 0, len(cadena)
    while i < n:
        igual = cadena.find("=", i)
        if igual == -1:
            break
        clave = cadena[i:igual].strip(" ;\t\r\n").lower()
        i = igual + 1
        while i < n and cadena[i] == " ":
            i += 1
        if i < n and cadena[i] in "{\"'":
            cierre = "}" if cadena[i] == "{" else cadena[i]
            i += 1
            letras = []
            while i < n:
                if cadena[i] == cierre:
                    if i + 1 < n and cadena[i + 1] == cierre:  # }} o "" dentro del valor
                        letras.append(cierre)
                        i += 2
                        continue
                    i += 1
                    break
                letras.append(cadena[i])
                i += 1
            valor = "".join(letras)
            fin = cadena.find(";", i)
            i = n if fin == -1 else fin + 1
        else:
            fin = cadena.find(";", i)
            valor = cadena[i:] if fin == -1 else cadena[i:fin]
            i = n if fin == -1 else fin + 1
            valor = valor.strip()
        if clave:
            partes[clave] = valor
    return partes


def leer_configuracion():
    """Devuelve los datos de conexión.

    Acepta la cadena ADO.NET que da Azure, por ejemplo:
    Server=tcp:mi-servidor.database.windows.net,1433;Initial Catalog=pulperia_la_esperanza;
    User ID=kenneth;Password=MiClave;Encrypt=True;...
    Sin cadena, usa SQL Server Express de la computadora con la cuenta de Windows.
    """
    cadena = os.environ.get("CADENA_CONEXION", "").strip()
    if not cadena:
        archivo = CARPETA / "conexion.txt"
        if archivo.exists():
            for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
                linea = linea.strip()
                if linea and not linea.startswith("#"):
                    cadena = linea
                    break
    if not cadena:
        cadena = rf"Server=localhost\SQLEXPRESS;Database={NOMBRE_BASE}"

    partes = _partes_cadena(cadena)
    servidor = (partes.get("server") or partes.get("data source") or partes.get("address") or "localhost").strip()
    if servidor.lower().startswith("tcp:"):
        servidor = servidor[4:]
    puerto = None
    if "," in servidor:
        servidor, puerto = servidor.split(",", 1)
        puerto = puerto.strip()

    return {
        "server": servidor.strip(),
        "port": puerto,
        "database": (partes.get("initial catalog") or partes.get("database") or NOMBRE_BASE).strip(),
        "user": partes.get("user id") or partes.get("uid") or partes.get("user") or None,
        # La contraseña puede ir aparte, en la variable CLAVE_BD (así la cadena no lleva secretos).
        "password": os.environ.get("CLAVE_BD") or partes.get("password") or partes.get("pwd") or None,
    }


def conectar(base=None, autocommit=False):
    """Abre una conexión nueva con SQL Server."""
    datos = leer_configuracion()
    parametros = {
        "server": datos["server"],
        "database": base or datos["database"],
        "user": datos["user"],  # sin usuario, en Windows se usa la cuenta de Windows
        "password": datos["password"],
        "login_timeout": 30,
        "timeout": 60,
        "charset": "UTF-8",
        "tds_version": "7.4",
        "autocommit": autocommit,
        "as_dict": True,
    }
    if datos["port"]:
        parametros["port"] = datos["port"]
    if datos["server"].lower().endswith(".database.windows.net"):
        parametros["encryption"] = "require"  # Azure SQL solo acepta conexiones cifradas
        # Formato usuario@servidor que recomienda Microsoft para pymssql con Azure.
        if parametros["user"] and "@" not in parametros["user"]:
            parametros["user"] = f"{parametros['user']}@{datos['server'].split('.')[0]}"
    return pymssql.connect(**parametros)


# ---------------------------------------------------------------------
# Funciones que usan las páginas
# ---------------------------------------------------------------------

def conexion():
    """La conexión de la página actual (se cierra sola al terminar la página)."""
    if "conexion" not in g:
        g.conexion = conectar()
    return g.conexion


def cerrar_conexion(_error=None):
    con = g.pop("conexion", None)
    if con is not None:
        try:
            con.close()
        except Exception:  # noqa: BLE001
            pass


def _ejecutar(cursor, sql, parametros):
    if parametros is None:
        cursor.execute(sql)
    else:
        cursor.execute(sql, parametros)


def consultar(sql, parametros=None):
    """Ejecuta un SELECT y devuelve una lista de filas (diccionarios)."""
    cursor = conexion().cursor()
    try:
        _ejecutar(cursor, sql, parametros)
        return cursor.fetchall()
    finally:
        cursor.close()


def uno(sql, parametros=None):
    """Ejecuta un SELECT y devuelve la primera fila, o None si no hay."""
    filas = consultar(sql, parametros)
    return filas[0] if filas else None


def ejecutar(sql, parametros=None):
    """Ejecuta un INSERT, UPDATE o DELETE y lo confirma (COMMIT)."""
    con = conexion()
    cursor = con.cursor()
    try:
        _ejecutar(cursor, sql, parametros)
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        cursor.close()


@contextmanager
def transaccion():
    """Varias instrucciones juntas: si una falla, no se guarda ninguna."""
    con = conexion()
    cursor = con.cursor()
    try:
        yield cursor
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        cursor.close()


def en_cursor(cursor, sql, parametros=None):
    """Ejecuta dentro de una transacción y devuelve la primera fila (si hay)."""
    _ejecutar(cursor, sql, parametros)
    if cursor.description:
        return cursor.fetchone()
    return None


# ---------------------------------------------------------------------
# Preparar la base al arrancar
# ---------------------------------------------------------------------

estado = {"lista": False, "mensaje": "Todavía no se ha revisado la base de datos.", "ultimo_intento": 0.0}


def separar_bloques(texto):
    """Divide el script en los bloques que separa la palabra GO."""
    texto = texto.lstrip("﻿")
    return re.split(r"(?im)^\s*GO\s*$", texto)


def _tiene_codigo(bloque):
    return any(l.strip() and not l.strip().startswith("--") for l in bloque.splitlines())


def ejecutar_script(base, completo):
    """Ejecuta el script bloque por bloque.

    completo=True  -> corre todo, incluida la PARTE 1 que crea la base (en la computadora).
    completo=False -> empieza en la PARTE 2 porque la base ya existe (en la nube).
    """
    texto = SCRIPT.read_text(encoding="utf-8-sig")
    con = conectar(base=base, autocommit=True)
    try:
        cursor = con.cursor()
        empezar = completo
        en_transaccion = False
        for numero, bloque in enumerate(separar_bloques(texto), start=1):
            if "CONSULTAS (REPORTES DEL SISTEMA)" in bloque:
                break  # los reportes del final no hacen falta para crear la base
            if not empezar:
                if "CREATE TABLE categoria" not in bloque:
                    continue
                empezar = True
            if not _tiene_codigo(bloque):
                continue
            if "CREATE TABLE categoria" in bloque and not en_transaccion:
                # De las tablas en adelante todo va en una transacción:
                # si algo falla, no queda una base a medias.
                cursor.execute("BEGIN TRANSACTION")
                en_transaccion = True
            try:
                cursor.execute(bloque)
            except pymssql.Error as e:
                if en_transaccion:
                    try:
                        cursor.execute("IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION")
                    except pymssql.Error:
                        pass
                raise RuntimeError(f"Error en el bloque {numero} del script: {mensaje_error(e)}") from e
        if en_transaccion:
            cursor.execute("COMMIT TRANSACTION")
    finally:
        con.close()


def numero_y_texto(error):
    """Saca el número y el mensaje de un error de pymssql."""
    numero, texto = None, str(error)
    argumentos = getattr(error, "args", ())
    if argumentos and isinstance(argumentos[0], int):
        numero = argumentos[0]
        if len(argumentos) > 1:
            texto = argumentos[1]
            if isinstance(texto, bytes):
                texto = texto.decode("utf-8", "replace")
    elif argumentos and isinstance(argumentos[0], tuple) and argumentos[0] and isinstance(argumentos[0][0], int):
        numero = argumentos[0][0]
        texto = argumentos[0][1] if len(argumentos[0]) > 1 else ""
        if isinstance(texto, bytes):
            texto = texto.decode("utf-8", "replace")
    texto = str(texto).split("DB-Lib error message")[0].strip()
    return numero, texto


def preparar_base(forzar=False):
    """Revisa que se pueda entrar a la base y que tenga las tablas. Si está vacía, corre el script."""
    if estado["lista"]:
        return True
    if not forzar and time.time() - estado["ultimo_intento"] < 10:
        return False
    estado["ultimo_intento"] = time.time()
    datos = leer_configuracion()
    try:
        try:
            con = conectar()
        except pymssql.Error as e:
            numero, _ = numero_y_texto(e)
            # Si con la base falla pero con master funciona, la base no existe.
            if numero in (4060, 18456) and _master_funciona():
                if EN_LA_NUBE:
                    raise RuntimeError(
                        f"SQL Server respondió, pero no existe la base \"{datos['database']}\" "
                        "o el usuario no tiene permiso en ella. Revise el nombre de la base en la cadena de conexión.") from e
                ejecutar_script("master", completo=True)
                con = conectar()
            else:
                raise
        try:
            cursor = con.cursor()
            cursor.execute("SELECT DB_NAME() AS base, OBJECT_ID('dbo.categoria', 'U') AS tabla")
            fila = cursor.fetchone()
        finally:
            con.close()
        if fila["base"].lower() == "master":
            raise RuntimeError("La cadena de conexión apunta a la base master. Indique la base de la pulpería.")
        if fila["tabla"] is None:
            ejecutar_script(datos["database"], completo=False)
        estado.update(lista=True, mensaje="Base de datos lista.")
        return True
    except Exception as e:  # noqa: BLE001
        estado.update(lista=False, mensaje=mensaje_error(e) if isinstance(e, pymssql.Error) else str(e))
        return False


def _master_funciona():
    try:
        conectar(base="master").close()
        return True
    except pymssql.Error:
        return False


# ---------------------------------------------------------------------
# Errores de SQL Server traducidos
# ---------------------------------------------------------------------

MENSAJES_RESTRICCIONES = [
    ("chk_producto_unidad", "La unidad de medida tiene que ser Unidad, Libra, Litro o Paquete."),
    ("chk_producto_precio_compra", "El precio de compra tiene que ser mayor que cero."),
    ("chk_producto_precio_venta", "El precio de venta tiene que ser mayor que el precio de compra."),
    ("chk_producto_existencia", "No hay suficiente existencia del producto."),
    ("chk_producto_existencia_minima", "La existencia mínima no puede ser negativa."),
    ("chk_producto_estado", "El estado tiene que ser Activo o Inactivo."),
    ("chk_proveedor_telefono", "El teléfono tiene que tener 8 dígitos, sin guiones ni espacios."),
    ("chk_proveedor_estado", "El estado tiene que ser Activo o Inactivo."),
    ("chk_usuario_rol", "El rol tiene que ser Administrador o Dependiente."),
    ("chk_usuario_nombre_usuario", "El nombre de usuario no puede llevar espacios."),
    ("chk_usuario_estado", "El estado tiene que ser Activo o Inactivo."),
    ("chk_cliente_telefono", "El teléfono tiene que tener 8 dígitos, sin guiones ni espacios."),
    ("chk_cliente_limite", "El límite de crédito no puede ser negativo."),
    ("chk_cliente_estado", "El estado tiene que ser Activo o Inactivo."),
    ("chk_metodo_nombre", "El método de pago tiene que ser Efectivo, Transferencia o Crédito."),
    ("chk_detcompra_cantidad", "La cantidad tiene que ser mayor que cero."),
    ("chk_detcompra_precio", "El precio tiene que ser mayor que cero."),
    ("chk_detventa_cantidad", "La cantidad tiene que ser mayor que cero."),
    ("chk_detventa_precio", "El precio tiene que ser mayor que cero."),
    ("chk_abono_monto", "El monto del abono tiene que ser mayor que cero."),
    ("uq_categoria_nombre", "Ya existe una categoría con ese nombre."),
    ("uq_usuario_nombre_usuario", "Ya existe un usuario con ese nombre de usuario."),
    ("uq_metodo_pago_nombre", "Ese método de pago ya existe."),
    ("uq_detcompra", "Un producto no se puede repetir en la misma compra."),
    ("uq_detventa", "Un producto no se puede repetir en la misma venta."),
    ("fk_producto_categoria", "No se puede eliminar la categoría porque tiene productos."),
    ("fk_provcat_categoria", "No se puede eliminar la categoría porque un proveedor la surte."),
]


def mensaje_error(error):
    """Convierte un error de SQL Server en un mensaje que cualquiera entiende."""
    if not isinstance(error, pymssql.Error):
        return f"Ocurrió un error: {error}"
    numero, texto = numero_y_texto(error)

    # 1. Mensajes de los triggers (THROW 50001, 50002, 50003): ya vienen en español.
    if numero is not None and numero >= 50000:
        return f"SQL Server no lo permitió (trigger): {texto}"
    # 2. Restricciones con nombre (CHECK, UNIQUE, FOREIGN KEY).
    for nombre, mensaje in MENSAJES_RESTRICCIONES:
        if f'"{nombre}"' in texto or f"'{nombre}'" in texto:
            return f"SQL Server no lo permitió ({nombre}): {mensaje}"
    # 3. Errores generales.
    if numero == 547:
        return "SQL Server no lo permitió: está relacionado con otros datos."
    if numero in (2627, 2601):
        return "SQL Server no lo permitió: ese dato ya existe y no se puede repetir."
    if numero in (40613, 40197, 40501, 40540):
        return "La base de datos en la nube se está despertando. Espere un minuto y recargue la página."
    if numero == 18456:
        return "SQL Server rechazó el usuario o la contraseña de la cadena de conexión."
    if numero in (20009, 20002, 20003) or "Unable to connect" in texto or "Adaptive Server is unavailable" in texto:
        return ("No se pudo conectar con SQL Server. En Azure, revise la regla de firewall del servidor; "
                "en la computadora, que SQL Server esté encendido y con TCP/IP activado.")
    return f"Error de SQL Server ({numero}): {texto}" if numero else f"Error de SQL Server: {texto}"
