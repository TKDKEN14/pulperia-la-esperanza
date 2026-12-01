# Pulpería La Esperanza

Sistema de Control de Inventario y Ventas para la Pulpería La Esperanza.
Aplicación web en **Python (Flask) + JavaScript**, con la base de datos en **SQL Server**.

Proyecto final de **Fundamentos de Base de Datos**, UNAH, sección 1801.
Catedrático: José Ávila. Grupo G06:

- Kenneth Rene Madrid Ochoa
- Christian Eduardo Vijil Hernandez
- Edwin Osmani Castro Galvez

**Publicada en:** https://pulperia-esperanza.onrender.com (si tarda, Render la está despertando: esperar un minuto).

![Inicio](docs/inicio.png)

## Qué hace

| Parte del sistema | Qué demuestra de la base de datos |
|---|---|
| **Nueva venta** (la caja) | `venta` y `detalle_venta` en una transacción. Los triggers `trg_venta_resta_existencia` (no deja vender más de lo que hay) y `trg_venta_credito_con_cliente` (una venta al crédito necesita cliente). |
| **Compras** | `compra` y `detalle_compra`. El trigger `trg_compra_suma_existencia` sube la existencia y `trg_compra_solo_admin` solo deja registrar al Administrador. Solo aparecen los productos de las categorías que surte el proveedor (`proveedor_categoria`). |
| **Cuaderno de fiados** | Abonos de los clientes. Lo que debe cada uno lo calcula la vista `vista_saldo_clientes`. |
| **Productos, clientes, proveedores, categorías y usuarios** | Restricciones `CHECK`, `UNIQUE` y `FOREIGN KEY` con nombre: cuando SQL Server rechaza algo, la app muestra el nombre de la restricción. |
| **Reportes** | Las 8 consultas del final del script SQL, ejecutadas en vivo, con gráficos. |
| **Base de datos** | Las 12 tablas, las 4 vistas y los 4 triggers, con su estructura y sus registros. |

Las contraseñas se guardan cifradas con `HASHBYTES('SHA2_256', ...)`. Los totales, subtotales y saldos no se guardan: se calculan con las vistas (3FN).

![La caja](docs/caja.png)

## Usuarios de prueba

| Usuario | Contraseña | Rol |
|---|---|---|
| `mlopez` | `admin123` | Administrador (ve todo) |
| `cmartinez` | `venta123` | Dependiente (vende, registra abonos y clientes) |

## Publicarla en internet

Así está publicada ahora: la página en **Render** (plan gratis, región Frankfurt) y la base en **SQL Server 2025 gratis de [MonsterASP.NET](https://www.monsterasp.net)** (Europa, sin tarjeta). Render no tiene SQL Server, por eso la base va aparte.

### 1. La base de datos en MonsterASP.NET

1. Crear la cuenta gratis (solo pide el correo y un código que llega ahí).
2. **New database** → **Free** → **SQL Server 2025**, intercalación `Modern_Spanish_CI_AS` → datacenter **EU** → **Create Database**.
3. En la base, pestaña **Remote access** → **Enabled**. Anotar el servidor (`dbXXXXX.public.databaseasp.net`), el usuario y la contraseña.

No hace falta correr el script: la app crea las 12 tablas, los triggers, los datos y las vistas la primera vez que se conecta.

### 2. El servicio en Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/TKDKEN14/pulperia-la-esperanza)

El botón crea el servicio con `render.yaml` (región Frankfurt, cerca de la base) y pide dos variables:

| Variable | Valor |
|---|---|
| `CADENA_CONEXION` | `Server=dbXXXXX.public.databaseasp.net,1433;Initial Catalog=dbXXXXX;User ID=dbXXXXX;` |
| `CLAVE_BD` | la contraseña de la base (no va en la cadena ni en GitHub) |

El plan gratis de Render se duerme después de 15 minutos sin visitas y tarda cerca de un minuto en despertar. Antes de presentar, abrir la página unos minutos antes.

### Otra opción: Azure SQL Database

Azure también tiene SQL Server gratis ([aka.ms/azuresqlhub](https://aka.ms/azuresqlhub) → **Start free**, autenticación SQL, regla de firewall `0.0.0.0` a `255.255.255.255`). En `CADENA_CONEXION` va la cadena ADO.NET de Azure; la contraseña puede ir en la cadena o en `CLAVE_BD`.

## Correrla en la computadora (SQL Server Express)

Necesita Python 3.12 o más nuevo y SQL Server Express con la instancia `SQLEXPRESS`.

```
pip install -r requirements.txt
python app.py
```

Se abre el navegador en `http://localhost:8080`. Sin configuración usa `localhost\SQLEXPRESS` con la cuenta de Windows y, si la base no existe, corre el script completo `sql/pulperia_la_esperanza.sql`. Para otro servidor, crear un archivo `conexion.txt` (no se sube a GitHub) con una línea como:

```
Server=localhost\SQLEXPRESS;Database=pulperia_la_esperanza;User ID=sa;Password=MiClave
```

Con la cadena de MonsterASP (y `Password=` al final) la app de la computadora usa la misma base que la de internet.

## Cómo está hecha

```
app.py              arranca la app y une todas las partes
basedatos.py        conexión con SQL Server (pymssql), crea la base y traduce los errores
sesion.py           inicio de sesión y permisos por rol
rutas/              una parte por archivo: ventas, compras, abonos, productos, reportes...
templates/          las páginas (HTML con Jinja)
static/js/          JavaScript: la caja, la compra, los gráficos
static/css/         el diseño
sql/                el script de la base de datos (el mismo del avance)
render.yaml         la configuración para Render
```

Cada página ejecuta su consulta en SQL Server en el momento: nada se guarda en Python. Las reglas importantes las hace cumplir la base de datos (triggers y restricciones), no la página.

![Cuaderno de fiados](docs/cuaderno.png)
