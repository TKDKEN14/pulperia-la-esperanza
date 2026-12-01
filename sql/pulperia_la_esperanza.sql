CREATE DATABASE pulperia_la_esperanza;
GO
USE pulperia_la_esperanza;
GO

CREATE TABLE categoria (
    id_categoria  INT IDENTITY(1,1) PRIMARY KEY,
    nombre        VARCHAR(50)  NOT NULL UNIQUE,
    descripcion   VARCHAR(150) NULL
);

CREATE TABLE producto (
    id_producto        INT IDENTITY(1,1) PRIMARY KEY,
    id_categoria       INT           NOT NULL REFERENCES categoria (id_categoria) ON DELETE NO ACTION,
    nombre             VARCHAR(100)  NOT NULL,
    unidad_medida      VARCHAR(20)   NOT NULL CHECK (unidad_medida IN ('Unidad', 'Libra', 'Litro', 'Paquete')),
    precio_compra      DECIMAL(10,2) NOT NULL CHECK (precio_compra > 0),
    precio_venta       DECIMAL(10,2) NOT NULL,
    existencia         INT           NOT NULL DEFAULT 0 CHECK (existencia >= 0),
    existencia_minima  INT           NOT NULL DEFAULT 0 CHECK (existencia_minima >= 0),
    estado             VARCHAR(10)   NOT NULL DEFAULT 'Activo' CHECK (estado IN ('Activo', 'Inactivo')),
    CHECK (precio_venta > precio_compra)
);

CREATE TABLE proveedor (
    id_proveedor  INT IDENTITY(1,1) PRIMARY KEY,
    nombre        VARCHAR(100) NOT NULL,
    telefono      VARCHAR(15)  NULL,
    direccion     VARCHAR(150) NULL,
    estado        VARCHAR(10)  NOT NULL DEFAULT 'Activo' CHECK (estado IN ('Activo', 'Inactivo'))
);

CREATE TABLE proveedor_categoria (
    id_proveedor  INT NOT NULL REFERENCES proveedor (id_proveedor) ON DELETE CASCADE,
    id_categoria  INT NOT NULL REFERENCES categoria (id_categoria) ON DELETE CASCADE,
    PRIMARY KEY (id_proveedor, id_categoria)
);

CREATE TABLE usuario (
    id_usuario       INT IDENTITY(1,1) PRIMARY KEY,
    nombre_completo  VARCHAR(100) NOT NULL,
    rol              VARCHAR(20)  NOT NULL CHECK (rol IN ('Administrador', 'Dependiente')),
    nombre_usuario   VARCHAR(30)  NOT NULL UNIQUE,
    contrasena       VARCHAR(255) NOT NULL,
    estado           VARCHAR(10)  NOT NULL DEFAULT 'Activo' CHECK (estado IN ('Activo', 'Inactivo'))
);

CREATE TABLE cliente (
    id_cliente      INT IDENTITY(1,1) PRIMARY KEY,
    nombre          VARCHAR(100)  NOT NULL,
    telefono        VARCHAR(15)   NULL,
    direccion       VARCHAR(150)  NULL,
    limite_credito  DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (limite_credito >= 0),
    estado          VARCHAR(10)   NOT NULL DEFAULT 'Activo' CHECK (estado IN ('Activo', 'Inactivo'))
);

CREATE TABLE metodo_pago (
    id_metodo_pago  INT IDENTITY(1,1) PRIMARY KEY,
    nombre          VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE compra (
    id_compra     INT IDENTITY(1,1) PRIMARY KEY,
    id_proveedor  INT  NOT NULL REFERENCES proveedor (id_proveedor) ON DELETE NO ACTION,
    id_usuario    INT  NOT NULL REFERENCES usuario (id_usuario) ON DELETE NO ACTION,
    fecha         DATE NOT NULL
);

CREATE TABLE detalle_compra (
    id_detalle_compra  INT IDENTITY(1,1) PRIMARY KEY,
    id_compra          INT           NOT NULL REFERENCES compra (id_compra) ON DELETE CASCADE,
    id_producto        INT           NOT NULL REFERENCES producto (id_producto) ON DELETE NO ACTION,
    cantidad           INT           NOT NULL CHECK (cantidad > 0),
    precio_unitario    DECIMAL(10,2) NOT NULL CHECK (precio_unitario > 0),
    UNIQUE (id_compra, id_producto)
);

CREATE TABLE venta (
    id_venta        INT IDENTITY(1,1) PRIMARY KEY,
    id_cliente      INT      NULL     REFERENCES cliente (id_cliente) ON DELETE NO ACTION,
    id_metodo_pago  INT      NOT NULL REFERENCES metodo_pago (id_metodo_pago) ON DELETE NO ACTION,
    id_usuario      INT      NOT NULL REFERENCES usuario (id_usuario) ON DELETE NO ACTION,
    fecha_hora      DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE detalle_venta (
    id_detalle_venta  INT IDENTITY(1,1) PRIMARY KEY,
    id_venta          INT           NOT NULL REFERENCES venta (id_venta) ON DELETE CASCADE,
    id_producto       INT           NOT NULL REFERENCES producto (id_producto) ON DELETE NO ACTION,
    cantidad          INT           NOT NULL CHECK (cantidad > 0),
    precio_unitario   DECIMAL(10,2) NOT NULL CHECK (precio_unitario > 0),
    UNIQUE (id_venta, id_producto)
);

CREATE TABLE abono (
    id_abono    INT IDENTITY(1,1) PRIMARY KEY,
    id_usuario  INT           NOT NULL REFERENCES usuario (id_usuario) ON DELETE NO ACTION,
    id_cliente  INT           NOT NULL REFERENCES cliente (id_cliente) ON DELETE NO ACTION,
    fecha       DATE          NOT NULL,
    monto       DECIMAL(10,2) NOT NULL CHECK (monto > 0)
);

CREATE INDEX ix_producto_categoria ON producto (id_categoria);
CREATE INDEX ix_venta_cliente ON venta (id_cliente);
CREATE INDEX ix_venta_fecha ON venta (fecha_hora);
CREATE INDEX ix_detalle_venta_producto ON detalle_venta (id_producto);
CREATE INDEX ix_abono_cliente ON abono (id_cliente);

INSERT INTO usuario (nombre_completo, rol, nombre_usuario, contrasena)
VALUES ('Administrador', 'Administrador', 'admin', 'admin123');

INSERT INTO metodo_pago (nombre) VALUES ('Efectivo'), ('Transferencia'), ('Crédito');
GO

INSERT INTO usuario (nombre_completo, rol, nombre_usuario, contrasena)
VALUES ('Carlos Martínez', 'Dependiente', 'cmartinez', 'venta123');

INSERT INTO categoria (nombre, descripcion) VALUES
('Granos básicos', 'Arroz, frijoles y azúcar'),
('Bebidas', 'Gaseosas y agua'),
('Snacks', 'Churros y galletas'),
('Limpieza', 'Detergente y cloro'),
('Higiene personal', 'Jabón y artículos de baño');

INSERT INTO producto (id_categoria, nombre, unidad_medida, precio_compra, precio_venta, existencia_minima) VALUES
(1, 'Arroz', 'Libra', 14.00, 18.00, 10),
(1, 'Frijoles rojos', 'Libra', 16.00, 20.00, 10),
(1, 'Azúcar', 'Libra', 12.00, 15.00, 10),
(2, 'Gaseosa 600 ml', 'Unidad', 15.00, 20.00, 12),
(2, 'Agua purificada 1 L', 'Unidad', 10.00, 14.00, 12),
(3, 'Churros de maíz', 'Paquete', 8.00, 12.00, 15),
(3, 'Galletas de vainilla', 'Paquete', 6.00, 9.00, 15),
(4, 'Detergente en polvo 500 g', 'Unidad', 32.00, 40.00, 5),
(4, 'Cloro', 'Litro', 20.00, 26.00, 5),
(5, 'Jabón de baño', 'Unidad', 14.00, 18.00, 6);

INSERT INTO proveedor (nombre, telefono, direccion) VALUES
('Distribuidora Central', '22345678', 'Comayagüela, Tegucigalpa'),
('Bebidas Nacionales', '22456789', 'Bulevar del Norte, Tegucigalpa'),
('Higiene Total', '22567890', 'Colonia Kennedy, Tegucigalpa');

INSERT INTO proveedor_categoria (id_proveedor, id_categoria) VALUES
(1, 1), (1, 4), (2, 2), (2, 3), (3, 5), (3, 4);

INSERT INTO cliente (nombre, telefono, direccion, limite_credito) VALUES
('José Hernández', '99887766', 'Colonia Kennedy, bloque 5', 500.00),
('María López', '98765432', 'Colonia Kennedy, bloque 8', 300.00),
('Ana Martínez', '97654321', 'Colonia Kennedy, bloque 2', 200.00),
('Luis Ramírez', '96543210', 'Colonia Kennedy, bloque 10', 0.00);

INSERT INTO compra (id_proveedor, id_usuario, fecha) VALUES
(1, 1, '2026-11-23'),
(2, 1, '2026-11-24'),
(3, 1, '2026-11-25');

INSERT INTO detalle_compra (id_compra, id_producto, cantidad, precio_unitario) VALUES
(1, 1, 50, 14.00), (1, 2, 40, 16.00), (1, 3, 30, 12.00), (1, 8, 10, 32.00), (1, 9, 8, 20.00),
(2, 4, 48, 15.00), (2, 5, 24, 10.00), (2, 6, 30, 8.00), (2, 7, 30, 6.00),
(3, 10, 12, 14.00);

INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario, fecha_hora) VALUES
(NULL, 1, 2, '2026-11-26T08:15:00'),
(1, 3, 2, '2026-11-26T10:40:00'),
(NULL, 2, 1, '2026-11-27T17:05:00'),
(2, 3, 2, '2026-11-28T09:30:00'),
(NULL, 1, 2, '2026-11-29T18:20:00'),
(1, 3, 2, '2026-11-30T11:10:00'),
(NULL, 1, 2, '2026-11-30T19:45:00');

INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario) VALUES
(1, 1, 5, 18.00), (1, 4, 2, 20.00),
(2, 2, 4, 20.00), (2, 3, 3, 15.00), (2, 6, 2, 12.00),
(3, 8, 2, 40.00), (3, 9, 3, 26.00),
(4, 1, 10, 18.00), (4, 10, 2, 18.00),
(5, 4, 6, 20.00), (5, 7, 4, 9.00), (5, 6, 5, 12.00),
(6, 1, 3, 18.00), (6, 5, 2, 14.00),
(7, 10, 6, 18.00);

INSERT INTO abono (id_usuario, id_cliente, fecha, monto) VALUES
(2, 1, '2026-11-28', 100.00),
(2, 2, '2026-11-30', 116.00),
(1, 1, '2026-11-30', 50.00);

UPDATE producto
SET existencia =
    (SELECT ISNULL(SUM(dc.cantidad), 0) FROM detalle_compra dc WHERE dc.id_producto = producto.id_producto)
  - (SELECT ISNULL(SUM(dv.cantidad), 0) FROM detalle_venta dv WHERE dv.id_producto = producto.id_producto);
GO

SELECT p.nombre, c.nombre AS categoria, p.existencia, p.existencia_minima
FROM producto p
JOIN categoria c ON c.id_categoria = p.id_categoria
WHERE p.existencia <= p.existencia_minima
ORDER BY p.existencia;

SELECT v.id_venta, v.fecha_hora, m.nombre AS metodo_pago,
       SUM(d.cantidad * d.precio_unitario) AS total
FROM venta v
JOIN metodo_pago m   ON m.id_metodo_pago = v.id_metodo_pago
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY v.id_venta, v.fecha_hora, m.nombre
ORDER BY v.id_venta;

SELECT CAST(v.fecha_hora AS DATE) AS dia, COUNT(DISTINCT v.id_venta) AS ventas,
       SUM(d.cantidad * d.precio_unitario) AS total_del_dia
FROM venta v
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY CAST(v.fecha_hora AS DATE)
ORDER BY dia;

SELECT p.nombre, SUM(d.cantidad) AS unidades_vendidas
FROM detalle_venta d
JOIN producto p ON p.id_producto = d.id_producto
GROUP BY p.nombre
ORDER BY unidades_vendidas DESC;

SELECT m.nombre AS metodo_pago, COUNT(DISTINCT v.id_venta) AS ventas,
       SUM(d.cantidad * d.precio_unitario) AS total
FROM venta v
JOIN metodo_pago m   ON m.id_metodo_pago = v.id_metodo_pago
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY m.nombre;

SELECT c.nombre,
       ISNULL((SELECT SUM(d.cantidad * d.precio_unitario)
               FROM venta v JOIN detalle_venta d ON d.id_venta = v.id_venta
               WHERE v.id_cliente = c.id_cliente), 0)
     - ISNULL((SELECT SUM(a.monto) FROM abono a WHERE a.id_cliente = c.id_cliente), 0) AS saldo
FROM cliente c
ORDER BY saldo DESC;

SELECT c.nombre, SUM(d.cantidad * d.precio_unitario) AS total_fiado
FROM venta v
JOIN cliente c       ON c.id_cliente = v.id_cliente
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY c.nombre
HAVING SUM(d.cantidad * d.precio_unitario) > 200;

SELECT c.nombre, c.limite_credito
FROM cliente c
WHERE NOT EXISTS (SELECT 1 FROM venta v WHERE v.id_cliente = c.id_cliente);

SELECT nombre, precio_venta
FROM producto
WHERE precio_venta > (SELECT AVG(precio_venta) FROM producto)
ORDER BY precio_venta DESC;

SELECT pr.nombre AS proveedor, SUM(d.cantidad * d.precio_unitario) AS total_comprado
FROM compra co
JOIN proveedor pr     ON pr.id_proveedor = co.id_proveedor
JOIN detalle_compra d ON d.id_compra = co.id_compra
GROUP BY pr.nombre
ORDER BY total_comprado DESC;

SELECT pr.nombre AS proveedor, ca.nombre AS categoria
FROM proveedor_categoria pc
JOIN proveedor pr ON pr.id_proveedor = pc.id_proveedor
JOIN categoria ca ON ca.id_categoria = pc.id_categoria
ORDER BY pr.nombre;

SELECT p.nombre, SUM(d.cantidad * (d.precio_unitario - p.precio_compra)) AS ganancia
FROM detalle_venta d
JOIN producto p ON p.id_producto = d.id_producto
GROUP BY p.nombre
ORDER BY ganancia DESC;

SELECT ca.nombre AS categoria, SUM(d.cantidad * d.precio_unitario) AS total_vendido
FROM detalle_venta d
JOIN producto p   ON p.id_producto = d.id_producto
JOIN categoria ca ON ca.id_categoria = p.id_categoria
GROUP BY ca.nombre
HAVING SUM(d.cantidad * d.precio_unitario) >= 100
ORDER BY total_vendido DESC;

SELECT u.nombre_completo, u.rol, COUNT(v.id_venta) AS ventas_registradas
FROM usuario u
LEFT JOIN venta v ON v.id_usuario = u.id_usuario
GROUP BY u.nombre_completo, u.rol;
GO

CREATE VIEW vista_total_venta AS
SELECT v.id_venta, v.fecha_hora, m.nombre AS metodo_pago, c.nombre AS cliente,
       SUM(d.cantidad * d.precio_unitario) AS total
FROM venta v
JOIN metodo_pago m   ON m.id_metodo_pago = v.id_metodo_pago
LEFT JOIN cliente c  ON c.id_cliente = v.id_cliente
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY v.id_venta, v.fecha_hora, m.nombre, c.nombre;
GO

CREATE VIEW vista_saldo_clientes AS
SELECT c.id_cliente, c.nombre, c.limite_credito,
       ISNULL(f.total, 0) AS total_fiado,
       ISNULL(a.total, 0) AS total_abonado,
       ISNULL(f.total, 0) - ISNULL(a.total, 0) AS saldo
FROM cliente c
LEFT JOIN (SELECT v.id_cliente, SUM(d.cantidad * d.precio_unitario) AS total
           FROM venta v JOIN detalle_venta d ON d.id_venta = v.id_venta
           WHERE v.id_cliente IS NOT NULL
           GROUP BY v.id_cliente) f ON f.id_cliente = c.id_cliente
LEFT JOIN (SELECT id_cliente, SUM(monto) AS total
           FROM abono GROUP BY id_cliente) a ON a.id_cliente = c.id_cliente;
GO

CREATE VIEW vista_productos_por_reponer AS
SELECT p.id_producto, p.nombre, c.nombre AS categoria, p.existencia, p.existencia_minima
FROM producto p
JOIN categoria c ON c.id_categoria = p.id_categoria
WHERE p.existencia <= p.existencia_minima;
GO

SELECT * FROM vista_total_venta ORDER BY id_venta;

SELECT * FROM vista_saldo_clientes WHERE saldo > 0 ORDER BY saldo DESC;

SELECT * FROM vista_productos_por_reponer;
GO

BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @id_venta INT;

    INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario, fecha_hora)
    VALUES (NULL, 1, 2, '2026-12-01T10:00:00');
    SET @id_venta = SCOPE_IDENTITY();

    INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario)
    VALUES (@id_venta, 1, 2, 18.00);

    UPDATE producto SET existencia = existencia - 2 WHERE id_producto = 1;

    COMMIT TRANSACTION;
    PRINT 'Venta guardada con COMMIT.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'Venta cancelada con ROLLBACK: ' + ERROR_MESSAGE();
END CATCH;
GO

BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @id_venta INT;

    INSERT INTO venta (id_cliente, id_metodo_pago, id_usuario, fecha_hora)
    VALUES (NULL, 1, 2, '2026-12-01T10:05:00');
    SET @id_venta = SCOPE_IDENTITY();

    INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario)
    VALUES (@id_venta, 10, 100, 18.00);

    UPDATE producto SET existencia = existencia - 100 WHERE id_producto = 10;

    COMMIT TRANSACTION;
    PRINT 'Venta guardada con COMMIT.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'Venta cancelada con ROLLBACK: ' + ERROR_MESSAGE();
END CATCH;
GO

SELECT v.id_venta, v.fecha_hora, SUM(d.cantidad * d.precio_unitario) AS total
FROM venta v
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY v.id_venta, v.fecha_hora
ORDER BY v.id_venta;

SELECT nombre, existencia FROM producto WHERE id_producto IN (1, 10);
GO
