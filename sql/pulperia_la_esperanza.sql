-- =====================================================================
-- PROYECTO FINAL: Sistema de Control de Inventario y Ventas
-- Pulpería La Esperanza
-- Fundamentos de Base de Datos, Sección 1801
-- Base de datos en SQL Server. Modelo normalizado en 3FN con 12 tablas.
--
-- El script tiene 5 partes:
--   1. Crear la base de datos
--   2. Crear las 12 tablas
--   3. Reglas automáticas (triggers)
--   4. Datos de prueba
--   5. Vistas y consultas (reportes)
--
-- Cómo ejecutarlo: abrirlo en SQL Server Management Studio (SSMS)
-- y presionar Execute (F5). La palabra GO separa el script en bloques;
-- SQL Server ejecuta un bloque a la vez.
--
-- Usuarios para entrar a la aplicación web:
--   mlopez    / admin123  (Administrador)
--   cmartinez / venta123  (Dependiente)
-- =====================================================================


-- =====================================================================
-- PARTE 1. CREAR LA BASE DE DATOS
-- Si ya existe, se borra y se crea de nuevo para empezar limpio.
-- SINGLE_USER cierra las conexiones abiertas (por ejemplo, la app web)
-- para que se pueda borrar.
-- =====================================================================
USE master;
GO

IF DB_ID('pulperia_la_esperanza') IS NOT NULL
BEGIN
    ALTER DATABASE pulperia_la_esperanza SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE pulperia_la_esperanza;
END
GO

CREATE DATABASE pulperia_la_esperanza COLLATE Modern_Spanish_CI_AS;
GO

USE pulperia_la_esperanza;
GO


-- =====================================================================
-- PARTE 2. CREAR LAS 12 TABLAS
-- Primero van las tablas que no dependen de otras (catálogos)
-- y después las que tienen llaves foráneas.
-- IDENTITY(1,1) hace que el id sea autoincremental: empieza en 1 y sube de 1 en 1.
-- =====================================================================

-- Tipos de producto: granos, bebidas, limpieza, etc.
CREATE TABLE categoria (
    id_categoria  INT IDENTITY(1,1) PRIMARY KEY,
    nombre        VARCHAR(50)  NOT NULL,
    descripcion   VARCHAR(150) NULL,
    CONSTRAINT uq_categoria_nombre UNIQUE (nombre)
);

-- Productos que vende la pulpería y cuántos hay en inventario.
CREATE TABLE producto (
    id_producto        INT IDENTITY(1,1) PRIMARY KEY,
    id_categoria       INT           NOT NULL,
    nombre             VARCHAR(100)  NOT NULL,
    unidad_medida      VARCHAR(20)   NOT NULL,
    precio_compra      DECIMAL(10,2) NOT NULL,
    precio_venta       DECIMAL(10,2) NOT NULL,
    existencia         INT           NOT NULL DEFAULT 0,
    existencia_minima  INT           NOT NULL DEFAULT 0,
    estado             VARCHAR(10)   NOT NULL DEFAULT 'Activo',
    CONSTRAINT fk_producto_categoria FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria),
    CONSTRAINT chk_producto_unidad CHECK (unidad_medida IN ('Unidad', 'Libra', 'Litro', 'Paquete')),
    CONSTRAINT chk_producto_precio_compra CHECK (precio_compra > 0),
    CONSTRAINT chk_producto_precio_venta CHECK (precio_venta > precio_compra),
    CONSTRAINT chk_producto_existencia CHECK (existencia >= 0),
    CONSTRAINT chk_producto_existencia_minima CHECK (existencia_minima >= 0),
    CONSTRAINT chk_producto_estado CHECK (estado IN ('Activo', 'Inactivo'))
);

-- Empresas o personas que le venden mercadería a la pulpería.
-- El teléfono, si se escribe, tiene que ser de 8 dígitos.
CREATE TABLE proveedor (
    id_proveedor  INT IDENTITY(1,1) PRIMARY KEY,
    nombre        VARCHAR(100) NOT NULL,
    telefono      VARCHAR(15)  NULL,
    direccion     VARCHAR(150) NULL,
    estado        VARCHAR(10)  NOT NULL DEFAULT 'Activo',
    CONSTRAINT chk_proveedor_telefono CHECK (telefono LIKE '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'),
    CONSTRAINT chk_proveedor_estado CHECK (estado IN ('Activo', 'Inactivo'))
);

-- Qué categorías surte cada proveedor (reemplaza al campo tipo_productos).
-- La llave primaria es la pareja de los dos campos.
CREATE TABLE proveedor_categoria (
    id_proveedor  INT NOT NULL,
    id_categoria  INT NOT NULL,
    PRIMARY KEY (id_proveedor, id_categoria),
    CONSTRAINT fk_provcat_proveedor FOREIGN KEY (id_proveedor) REFERENCES proveedor (id_proveedor),
    CONSTRAINT fk_provcat_categoria FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria)
);

-- Personas que usan el sistema. La columna rol dice si es Administrador o Dependiente.
CREATE TABLE usuario (
    id_usuario       INT IDENTITY(1,1) PRIMARY KEY,
    nombre_completo  VARCHAR(100) NOT NULL,
    rol              VARCHAR(20)  NOT NULL,
    nombre_usuario   VARCHAR(30)  NOT NULL,
    contrasena       VARCHAR(255) NOT NULL,
    estado           VARCHAR(10)  NOT NULL DEFAULT 'Activo',
    CONSTRAINT uq_usuario_nombre_usuario UNIQUE (nombre_usuario),
    CONSTRAINT chk_usuario_rol CHECK (rol IN ('Administrador', 'Dependiente')),
    CONSTRAINT chk_usuario_nombre_usuario CHECK (nombre_usuario NOT LIKE '% %'),
    CONSTRAINT chk_usuario_estado CHECK (estado IN ('Activo', 'Inactivo'))
);

-- Clientes a los que se les fía.
CREATE TABLE cliente (
    id_cliente      INT IDENTITY(1,1) PRIMARY KEY,
    nombre          VARCHAR(100)  NOT NULL,
    telefono        VARCHAR(15)   NULL,
    direccion       VARCHAR(150)  NULL,
    limite_credito  DECIMAL(10,2) NOT NULL DEFAULT 0,
    estado          VARCHAR(10)   NOT NULL DEFAULT 'Activo',
    CONSTRAINT chk_cliente_telefono CHECK (telefono LIKE '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'),
    CONSTRAINT chk_cliente_limite CHECK (limite_credito >= 0),
    CONSTRAINT chk_cliente_estado CHECK (estado IN ('Activo', 'Inactivo'))
);

-- Formas de pago: Efectivo, Transferencia y Crédito.
CREATE TABLE metodo_pago (
    id_metodo_pago  INT IDENTITY(1,1) PRIMARY KEY,
    nombre          VARCHAR(30) NOT NULL,
    CONSTRAINT uq_metodo_pago_nombre UNIQUE (nombre),
    CONSTRAINT chk_metodo_nombre CHECK (nombre IN ('Efectivo', 'Transferencia', 'Crédito'))
);

-- Encabezado de cada compra a un proveedor (el total NO se guarda, se calcula).
CREATE TABLE compra (
    id_compra     INT IDENTITY(1,1) PRIMARY KEY,
    id_proveedor  INT  NOT NULL,
    id_usuario    INT  NOT NULL,
    fecha         DATE NOT NULL,
    CONSTRAINT fk_compra_proveedor FOREIGN KEY (id_proveedor) REFERENCES proveedor (id_proveedor),
    CONSTRAINT fk_compra_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
);

-- Productos que entraron en cada compra (el subtotal NO se guarda, se calcula).
CREATE TABLE detalle_compra (
    id_detalle_compra  INT IDENTITY(1,1) PRIMARY KEY,
    id_compra          INT           NOT NULL,
    id_producto        INT           NOT NULL,
    cantidad           INT           NOT NULL,
    precio_unitario    DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_detcompra_compra FOREIGN KEY (id_compra) REFERENCES compra (id_compra),
    CONSTRAINT fk_detcompra_producto FOREIGN KEY (id_producto) REFERENCES producto (id_producto),
    CONSTRAINT uq_detcompra UNIQUE (id_compra, id_producto),
    CONSTRAINT chk_detcompra_cantidad CHECK (cantidad > 0),
    CONSTRAINT chk_detcompra_precio CHECK (precio_unitario > 0)
);

-- Encabezado de cada venta. id_cliente solo se llena cuando la venta es al crédito.
CREATE TABLE venta (
    id_venta        INT IDENTITY(1,1) PRIMARY KEY,
    id_cliente      INT      NULL,
    id_metodo_pago  INT      NOT NULL,
    id_usuario      INT      NOT NULL,
    fecha_hora      DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT fk_venta_cliente FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente),
    CONSTRAINT fk_venta_metodo FOREIGN KEY (id_metodo_pago) REFERENCES metodo_pago (id_metodo_pago),
    CONSTRAINT fk_venta_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
);

-- Productos vendidos en cada venta. Se guarda el precio de ese momento.
CREATE TABLE detalle_venta (
    id_detalle_venta  INT IDENTITY(1,1) PRIMARY KEY,
    id_venta          INT           NOT NULL,
    id_producto       INT           NOT NULL,
    cantidad          INT           NOT NULL,
    precio_unitario   DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_detventa_venta FOREIGN KEY (id_venta) REFERENCES venta (id_venta),
    CONSTRAINT fk_detventa_producto FOREIGN KEY (id_producto) REFERENCES producto (id_producto),
    CONSTRAINT uq_detventa UNIQUE (id_venta, id_producto),
    CONSTRAINT chk_detventa_cantidad CHECK (cantidad > 0),
    CONSTRAINT chk_detventa_precio CHECK (precio_unitario > 0)
);

-- Pagos que hacen los clientes para bajar lo que deben.
CREATE TABLE abono (
    id_abono    INT IDENTITY(1,1) PRIMARY KEY,
    id_usuario  INT           NOT NULL,
    id_cliente  INT           NOT NULL,
    fecha       DATE          NOT NULL,
    monto       DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_abono_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario),
    CONSTRAINT fk_abono_cliente FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente),
    CONSTRAINT chk_abono_monto CHECK (monto > 0)
);
GO


-- =====================================================================
-- PARTE 3. REGLAS AUTOMÁTICAS (TRIGGERS)
-- Un trigger es una acción que la base de datos hace sola
-- cada vez que se inserta un registro.
-- "inserted" es una tabla temporal con las filas que se acaban de insertar.
-- THROW muestra un error y deshace el INSERT.
-- SET NOCOUNT ON evita mensajes extra de "filas afectadas".
-- =====================================================================

-- Regla 1: solo el administrador puede registrar compras.
CREATE TRIGGER trg_compra_solo_admin
ON compra
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1
               FROM inserted i
               JOIN usuario u ON u.id_usuario = i.id_usuario
               WHERE u.rol <> 'Administrador')
    BEGIN
        THROW 50001, 'Solo el administrador puede registrar compras.', 1;
    END
END;
GO

-- Regla 2: una venta al crédito tiene que tener cliente.
CREATE TRIGGER trg_venta_credito_con_cliente
ON venta
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1
               FROM inserted i
               JOIN metodo_pago mp ON mp.id_metodo_pago = i.id_metodo_pago
               WHERE mp.nombre = 'Crédito'
                 AND i.id_cliente IS NULL)
    BEGIN
        THROW 50002, 'Una venta al crédito necesita un cliente.', 1;
    END
END;
GO

-- Regla 3: al registrar una compra, la existencia del producto sube.
-- Se suma por producto, por si en un mismo INSERT viene el mismo producto en varias compras.
CREATE TRIGGER trg_compra_suma_existencia
ON detalle_compra
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE p
    SET p.existencia = p.existencia + t.cantidad
    FROM producto p
    JOIN (SELECT id_producto, SUM(cantidad) AS cantidad
          FROM inserted
          GROUP BY id_producto) AS t ON t.id_producto = p.id_producto;
END;
GO

-- Regla 4: al registrar una venta, la existencia del producto baja.
-- Antes se revisa que alcance; si no hay suficiente, no deja vender.
CREATE TRIGGER trg_venta_resta_existencia
ON detalle_venta
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1
               FROM producto p
               JOIN (SELECT id_producto, SUM(cantidad) AS cantidad
                     FROM inserted
                     GROUP BY id_producto) AS t ON t.id_producto = p.id_producto
               WHERE p.existencia < t.cantidad)
    BEGIN
        THROW 50003, 'No hay suficiente existencia del producto para hacer la venta.', 1;
    END

    UPDATE p
    SET p.existencia = p.existencia - t.cantidad
    FROM producto p
    JOIN (SELECT id_producto, SUM(cantidad) AS cantidad
          FROM inserted
          GROUP BY id_producto) AS t ON t.id_producto = p.id_producto;
END;
GO


-- =====================================================================
-- PARTE 4. DATOS DE PRUEBA
-- =====================================================================

INSERT INTO categoria (nombre, descripcion) VALUES
('Granos',   'Arroz, frijoles, azúcar y otros granos básicos'),
('Bebidas',  'Gaseosas, agua y leche'),
('Snacks',   'Churros, galletas y boquitas'),
('Limpieza', 'Productos para limpiar la casa'),
('Higiene',  'Productos de aseo personal');

-- Inventario inicial de cada producto.
INSERT INTO producto (id_categoria, nombre, unidad_medida, precio_compra, precio_venta, existencia, existencia_minima) VALUES
(1, 'Arroz',               'Libra',   14.00, 18.00, 50, 10),
(1, 'Frijoles rojos',      'Libra',   16.00, 20.00, 40, 10),
(1, 'Azúcar',              'Libra',   12.00, 15.00, 30, 10),
(2, 'Gaseosa 600 ml',      'Unidad',  15.00, 20.00, 48, 12),
(2, 'Agua purificada 1 L', 'Unidad',  10.00, 15.00, 24,  6),
(2, 'Leche',               'Litro',   28.00, 34.00, 12,  8),
(3, 'Churros',             'Paquete',  6.00, 10.00, 30, 10),
(3, 'Galletas',            'Paquete',  8.00, 12.00, 25,  8),
(4, 'Detergente en polvo', 'Paquete', 25.00, 32.00,  8,  5),
(5, 'Jabón de baño',       'Unidad',  15.00, 20.00,  4,  5);

INSERT INTO proveedor (nombre, telefono, direccion) VALUES
('Distribuidora Granos del Valle', '22345678', 'Colonia Kennedy, Tegucigalpa'),
('Bebidas Nacionales',             '22456789', 'Bulevar del Norte, Tegucigalpa'),
('Snacks Honduras',                '22567890', 'Colonia Las Torres, Comayagüela'),
('Distribuidora La Limpieza',      '22678901', 'Barrio El Centro, Tegucigalpa');

INSERT INTO proveedor_categoria (id_proveedor, id_categoria) VALUES
(1, 1), (2, 2), (3, 3), (4, 4), (4, 5);

-- Las contraseñas se guardan cifradas con SHA2_256 (no se guarda el texto original).
INSERT INTO usuario (nombre_completo, rol, nombre_usuario, contrasena) VALUES
('María López',     'Administrador', 'mlopez',    CONVERT(VARCHAR(64), HASHBYTES('SHA2_256', 'admin123'), 2)),
('Carlos Martínez', 'Dependiente',   'cmartinez', CONVERT(VARCHAR(64), HASHBYTES('SHA2_256', 'venta123'), 2));

INSERT INTO cliente (nombre, telefono, direccion, limite_credito) VALUES
('José Hernández', '98765432', 'Colonia Kennedy, bloque 3', 1000.00),
('Ana Rodríguez',  '97654321', 'Colonia Kennedy, bloque 7',  500.00),
('Luis Mejía',     '96543210', 'Colonia Kennedy, bloque 1',  800.00),
('Rosa Flores',    NULL,       'Colonia Kennedy, bloque 5',  300.00);

INSERT INTO metodo_pago (nombre) VALUES ('Efectivo'), ('Transferencia'), ('Crédito');

-- Compras (las registra la administradora). El trigger suma la existencia.
INSERT INTO compra (id_proveedor, id_usuario, fecha) VALUES
(1, 1, '2026-11-20'),
(2, 1, '2026-11-21'),
(4, 1, '2026-11-22');

INSERT INTO detalle_compra (id_compra, id_producto, cantidad, precio_unitario) VALUES
(1, 1, 20, 14.00),
(1, 2, 20, 16.00),
(2, 4, 24, 15.00),
(2, 5, 12, 10.00),
(3, 9,  6, 25.00);

-- Ventas. Las de crédito (método 3) llevan cliente; las demás no.
-- La fecha va con una T entre el día y la hora (formato ISO) para que
-- funcione igual en un SQL Server en español o en inglés.
INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario, fecha_hora) VALUES
(NULL, 1, 2, '2026-11-23T08:15:00'),
(1,    3, 2, '2026-11-23T10:40:00'),
(NULL, 2, 1, '2026-11-24T09:05:00'),
(2,    3, 2, '2026-11-25T17:30:00'),
(NULL, 1, 2, '2026-11-26T12:10:00'),
(3,    3, 1, '2026-11-27T18:45:00');

-- Detalle de cada venta con el precio de ese momento. El trigger resta la existencia.
INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario) VALUES
(1, 1, 2, 18.00), (1, 4, 3, 20.00),
(2, 2, 3, 20.00), (2, 6, 2, 34.00), (2, 3, 2, 15.00),
(3, 9, 1, 32.00), (3, 10, 2, 20.00),
(4, 1, 5, 18.00), (4, 8, 4, 12.00),
(5, 7, 6, 10.00), (5, 5, 4, 15.00), (5, 4, 2, 20.00),
(6, 6, 3, 34.00), (6, 1, 3, 18.00);

INSERT INTO abono (id_usuario, id_cliente, fecha, monto) VALUES
(2, 1, '2026-11-25', 100.00),
(1, 2, '2026-11-27',  50.00);
GO


-- =====================================================================
-- PARTE 5. VISTAS Y CONSULTAS
-- Una vista es una consulta guardada con nombre.
-- Aquí se calculan los valores que NO se guardan en las tablas
-- (subtotal, total y saldo pendiente), como pide la 3FN.
-- =====================================================================

-- Cada venta con su total (suma de cantidad x precio de su detalle).
CREATE VIEW vista_ventas AS
SELECT v.id_venta,
       v.fecha_hora,
       v.id_cliente,
       mp.nombre                              AS metodo_pago,
       ISNULL(c.nombre, 'Sin cliente')        AS cliente,
       u.nombre_completo                      AS registrada_por,
       SUM(dv.cantidad * dv.precio_unitario)  AS total
FROM venta v
JOIN metodo_pago mp   ON mp.id_metodo_pago = v.id_metodo_pago
JOIN usuario u        ON u.id_usuario = v.id_usuario
LEFT JOIN cliente c   ON c.id_cliente = v.id_cliente
JOIN detalle_venta dv ON dv.id_venta = v.id_venta
GROUP BY v.id_venta, v.fecha_hora, v.id_cliente, mp.nombre, c.nombre, u.nombre_completo;
GO

-- Cada compra con su total.
CREATE VIEW vista_compras AS
SELECT co.id_compra,
       co.fecha,
       pr.nombre                              AS proveedor,
       u.nombre_completo                      AS registrada_por,
       SUM(dc.cantidad * dc.precio_unitario)  AS total
FROM compra co
JOIN proveedor pr      ON pr.id_proveedor = co.id_proveedor
JOIN usuario u         ON u.id_usuario = co.id_usuario
JOIN detalle_compra dc ON dc.id_compra = co.id_compra
GROUP BY co.id_compra, co.fecha, pr.nombre, u.nombre_completo;
GO

-- Saldo pendiente de cada cliente = lo que se le fió - lo que ha abonado.
CREATE VIEW vista_saldo_clientes AS
SELECT t.id_cliente,
       t.nombre,
       t.limite_credito,
       t.total_fiado,
       t.total_abonado,
       t.total_fiado - t.total_abonado AS saldo_pendiente
FROM (
    SELECT c.id_cliente,
           c.nombre,
           c.limite_credito,
           ISNULL((SELECT SUM(vv.total) FROM vista_ventas vv
                   WHERE vv.id_cliente = c.id_cliente
                     AND vv.metodo_pago = 'Crédito'), 0)     AS total_fiado,
           ISNULL((SELECT SUM(a.monto) FROM abono a
                   WHERE a.id_cliente = c.id_cliente), 0)    AS total_abonado
    FROM cliente c
) AS t;
GO

-- Productos que ya llegaron a su existencia mínima.
CREATE VIEW vista_productos_por_reponer AS
SELECT id_producto, nombre, existencia, existencia_minima
FROM producto
WHERE existencia <= existencia_minima
  AND estado = 'Activo';
GO


-- ---------------------------------------------------------------------
-- CONSULTAS (REPORTES DEL SISTEMA)
-- Son las mismas que muestra la página Reportes de la aplicación web.
-- ---------------------------------------------------------------------

-- Reporte 1: productos por reponer.
SELECT * FROM vista_productos_por_reponer;

-- Reporte 2: ventas por día.
SELECT CAST(fecha_hora AS DATE) AS dia,
       COUNT(*)                 AS cantidad_ventas,
       SUM(total)               AS total_vendido
FROM vista_ventas
GROUP BY CAST(fecha_hora AS DATE)
ORDER BY dia;

-- Reporte 3: ventas por mes.
SELECT YEAR(fecha_hora)  AS anio,
       MONTH(fecha_hora) AS mes,
       COUNT(*)          AS cantidad_ventas,
       SUM(total)        AS total_vendido
FROM vista_ventas
GROUP BY YEAR(fecha_hora), MONTH(fecha_hora)
ORDER BY anio, mes;

-- Reporte 4: los 5 productos más vendidos.
SELECT TOP 5
       p.nombre,
       SUM(dv.cantidad)                      AS unidades_vendidas,
       SUM(dv.cantidad * dv.precio_unitario) AS total_vendido
FROM detalle_venta dv
JOIN producto p ON p.id_producto = dv.id_producto
GROUP BY p.id_producto, p.nombre
ORDER BY unidades_vendidas DESC;

-- Reporte 5: clientes que deben (saldo pendiente).
SELECT nombre, limite_credito, total_fiado, total_abonado, saldo_pendiente
FROM vista_saldo_clientes
WHERE saldo_pendiente > 0
ORDER BY saldo_pendiente DESC;

-- Reporte 6: compras por proveedor.
SELECT proveedor,
       COUNT(*)   AS cantidad_compras,
       SUM(total) AS total_comprado
FROM vista_compras
GROUP BY proveedor
ORDER BY total_comprado DESC;

-- Reporte 7: detalle de una venta, como una factura (venta número 2).
SELECT p.nombre                         AS producto,
       dv.cantidad,
       dv.precio_unitario,
       dv.cantidad * dv.precio_unitario AS subtotal
FROM detalle_venta dv
JOIN producto p ON p.id_producto = dv.id_producto
WHERE dv.id_venta = 2;

-- Reporte 8: qué categorías surte cada proveedor (usa la tabla proveedor_categoria).
SELECT pr.nombre AS proveedor,
       c.nombre  AS categoria
FROM proveedor_categoria pc
JOIN proveedor pr ON pr.id_proveedor = pc.id_proveedor
JOIN categoria c  ON c.id_categoria = pc.id_categoria
ORDER BY pr.nombre, c.nombre;
GO


-- ---------------------------------------------------------------------
-- PRUEBAS DE LAS REGLAS (opcional, para la exposición)
-- Están comentadas para que el script corra completo sin errores.
-- Para probarlas, quitar los dos guiones (--), seleccionar la línea y presionar F5.
-- Cada una debe mostrar un error, porque la base de datos no deja hacerlo.
-- ---------------------------------------------------------------------

-- Un dependiente intenta registrar una compra (error de la Regla 1):
-- INSERT INTO compra (id_proveedor, id_usuario, fecha) VALUES (1, 2, '2026-11-28');

-- Venta al crédito sin cliente (error de la Regla 2):
-- INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario) VALUES (NULL, 3, 2);

-- Vender más jabones de los que hay (quedan 2, error de la Regla 4):
-- INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario) VALUES (1, 10, 5, 20.00);

-- Precio de venta menor que el de compra (error de la regla precio_venta > precio_compra):
-- INSERT INTO producto (id_categoria, nombre, unidad_medida, precio_compra, precio_venta) VALUES (1, 'Maíz', 'Libra', 10.00, 8.00);
