# Pulpería La Esperanza

Sistema de Control de Inventario y Ventas. Proyecto de **Fundamentos de Base de Datos**, UNAH, sección 1801 (catedrático José Ávila).
Grupo G06: Kenneth Rene Madrid Ochoa, Christian Eduardo Vijil Hernandez y Edwin Osmani Castro Galvez.

Página publicada: https://pulperia-esperanza.onrender.com (usuario `admin`, contraseña `admin123`).

## Qué hay

| Archivo | Qué es |
|---|---|
| `sql/01_creacion_ddl.sql` | DDL: la base, las 12 tablas con sus restricciones, los índices, el usuario administrador y las formas de pago. |
| `sql/02_datos_dml.sql` | DML: datos de prueba. |
| `sql/03_consultas.sql` | 14 consultas de los reportes. |
| `sql/04_vistas.sql` | 3 vistas. |
| `sql/05_transacciones.sql` | Una venta como transacción con COMMIT y ROLLBACK. |
| `app.py` | La página web en Python (Flask). Cada función es una página: ventas, compras, abonos, productos, categorías, proveedores, clientes y reportes. |
| `bd.py` | La conexión con SQL Server. |
| `templates/` | El HTML de cada página. |
| `static/estilos.css` | Los colores y el diseño. |
| `requirements.txt`, `render.yaml` | Lo que necesita Render para publicarla. |

Las 12 tablas se usan así: **usuario** para entrar; **categoria**, **producto**, **proveedor**, **proveedor_categoria** y **cliente** desde sus páginas; **compra** y **detalle_compra** al registrar una compra (sube la existencia); **venta**, **detalle_venta** y **metodo_pago** al registrar una venta (baja la existencia); **abono** cuando un cliente paga lo que debe.

## Dónde está publicada

- La página: Render (plan gratis). Variables en *Environment*: `BD_SERVIDOR`, `BD_NOMBRE`, `BD_USUARIO` y `CLAVE_BD`.
- La base: SQL Server 2025 gratis en [MonsterASP.NET](https://www.monsterasp.net). Si la base está vacía, la app crea las tablas sola con el script.
- Para publicar un cambio subido a GitHub: en Render, **Manual Deploy** > **Deploy latest commit**.

## Correrla en la computadora

1. Ejecutar en SQL Server Management Studio, en orden, los scripts de la carpeta `sql` (01 a 05).
2. Instalar Python 3.12 y, en esta carpeta: `pip install -r requirements.txt`
3. `python app.py` y abrir http://localhost:8080

Sin variables se conecta a `localhost\SQLEXPRESS` con la cuenta de Windows (en SQL Server Configuration Manager tiene que estar activado TCP/IP y encendido SQL Server Browser).
