"""Pulpería La Esperanza - Sistema de Control de Inventario y Ventas.

Aplicación web en Python (Flask) con JavaScript, conectada a SQL Server.

Cómo funciona, en pocas palabras:
1. basedatos.py se conecta a SQL Server y, si la base está vacía, ejecuta el script SQL.
2. Cada archivo de la carpeta rutas/ atiende una parte del sistema (ventas, compras, ...):
   recibe lo que se hace en el navegador, ejecuta la consulta en SQL Server y devuelve la página.
3. Las páginas están en templates/ y el diseño y el JavaScript en static/.

Para correrla en la computadora:  python app.py
En Render se corre con:            gunicorn app:app
"""
import os
import secrets
import webbrowser
from threading import Timer

from flask import Flask, render_template, request

import basedatos as bd
import formato
import sesion
from rutas import abonos, categorias, clientes, compras, inicio, productos, proveedores, reportes, tablas, usuarios, ventas


def crear_app():
    app = Flask(__name__)
    # Clave para firmar la sesión: la variable SECRET_KEY o, si no hay, una al azar en cada arranque.
    app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    formato.registrar(app)
    app.teardown_appcontext(bd.cerrar_conexion)

    for parte in (sesion, inicio, ventas, compras, abonos, productos, categorias,
                  proveedores, clientes, usuarios, reportes, tablas):
        app.register_blueprint(parte.bp)

    @app.context_processor
    def datos_comunes():
        return {"usuario": sesion.usuario_actual(), "es_admin": sesion.es_admin()}

    @app.before_request
    def revisar_base():
        """Antes de cada página: si la base no está lista, se muestra qué falta."""
        if request.endpoint in ("static", "estado") or bd.estado["lista"]:
            return None
        if bd.preparar_base(forzar=request.args.get("reintentar") == "1"):
            return None
        return render_template("configurar.html", mensaje=bd.estado["mensaje"],
                               en_la_nube=bd.EN_LA_NUBE), 503

    @app.get("/estado")
    def estado():
        """Para revisar rápido si la app y la base están bien (Render la usa)."""
        return {"app": "ok", "base_lista": bd.estado["lista"]}

    @app.errorhandler(404)
    def no_encontrada(_e):
        return render_template("error.html", titulo="No encontrada",
                               mensaje="Esa página no existe."), 404

    return app


app = crear_app()
# Al arrancar se prepara la base (en Render: una sola vez, gracias a --preload).
bd.preparar_base(forzar=True)


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", "8080"))
    print("==============================================")
    print("  Pulpería La Esperanza - Aplicación web")
    print("==============================================")
    print(f"Base de datos: {bd.estado['mensaje']}")
    print(f"Abra http://localhost:{puerto} en el navegador. Para apagarla: Ctrl + C")
    Timer(1.5, lambda: webbrowser.open(f"http://localhost:{puerto}")).start()
    app.run(host="127.0.0.1", port=puerto, debug=False)
