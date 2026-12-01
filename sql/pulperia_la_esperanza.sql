-- =====================================================================
-- Pulpería La Esperanza
-- Sistema de Control de Inventario y Ventas
-- Fundamentos de Base de Datos, UNAH, sección 1801. Grupo G06
-- =====================================================================

-- 1. CREAR LA BASE DE DATOS
CREATE DATABASE pulperia_la_esperanza;
GO
USE pulperia_la_esperanza;
GO

-- 2. CREAR LAS 12 TABLAS
-- IDENTITY(1,1): el id se llena solo (1, 2, 3...).
-- REFERENCES: llave foránea hacia la tabla indicada.

CREATE TABLE categoria (
    id_categoria  INT IDENTITY(1,1) PRIMARY KEY,
    nombre        VARCHAR(50)  NOT NULL,
    descripcion   VARCHAR(150) NULL
);

CREATE TABLE producto (
    id_producto        INT IDENTITY(1,1) PRIMARY KEY,
    id_categoria       INT           NOT NULL REFERENCES categoria (id_categoria),
    nombre             VARCHAR(100)  NOT NULL,
    unidad_medida      VARCHAR(20)   NOT NULL,
    precio_compra      DECIMAL(10,2) NOT NULL,
    precio_venta       DECIMAL(10,2) NOT NULL,
    existencia         INT           NOT NULL DEFAULT 0,
    existencia_minima  INT           NOT NULL DEFAULT 0,
    estado             VARCHAR(10)   NOT NULL DEFAULT 'Activo'
);

CREATE TABLE proveedor (
    id_proveedor  INT IDENTITY(1,1) PRIMARY KEY,
    nombre        VARCHAR(100) NOT NULL,
    telefono      VARCHAR(15)  NULL,
    direccion     VARCHAR(150) NULL,
    estado        VARCHAR(10)  NOT NULL DEFAULT 'Activo'
);

-- Qué categorías surte cada proveedor. La llave primaria es la pareja.
CREATE TABLE proveedor_categoria (
    id_proveedor  INT NOT NULL REFERENCES proveedor (id_proveedor),
    id_categoria  INT NOT NULL REFERENCES categoria (id_categoria),
    PRIMARY KEY (id_proveedor, id_categoria)
);

CREATE TABLE usuario (
    id_usuario       INT IDENTITY(1,1) PRIMARY KEY,
    nombre_completo  VARCHAR(100) NOT NULL,
    rol              VARCHAR(20)  NOT NULL,
    nombre_usuario   VARCHAR(30)  NOT NULL,
    contrasena       VARCHAR(255) NOT NULL,
    estado           VARCHAR(10)  NOT NULL DEFAULT 'Activo'
);

CREATE TABLE cliente (
    id_cliente      INT IDENTITY(1,1) PRIMARY KEY,
    nombre          VARCHAR(100)  NOT NULL,
    telefono        VARCHAR(15)   NULL,
    direccion       VARCHAR(150)  NULL,
    limite_credito  DECIMAL(10,2) NOT NULL DEFAULT 0,
    estado          VARCHAR(10)   NOT NULL DEFAULT 'Activo'
);

CREATE TABLE metodo_pago (
    id_metodo_pago  INT IDENTITY(1,1) PRIMARY KEY,
    nombre          VARCHAR(30) NOT NULL
);

CREATE TABLE compra (
    id_compra     INT IDENTITY(1,1) PRIMARY KEY,
    id_proveedor  INT  NOT NULL REFERENCES proveedor (id_proveedor),
    id_usuario    INT  NOT NULL REFERENCES usuario (id_usuario),
    fecha         DATE NOT NULL
);

CREATE TABLE detalle_compra (
    id_detalle_compra  INT IDENTITY(1,1) PRIMARY KEY,
    id_compra          INT           NOT NULL REFERENCES compra (id_compra),
    id_producto        INT           NOT NULL REFERENCES producto (id_producto),
    cantidad           INT           NOT NULL,
    precio_unitario    DECIMAL(10,2) NOT NULL
);

-- id_cliente solo se llena cuando la venta es al crédito.
CREATE TABLE venta (
    id_venta        INT IDENTITY(1,1) PRIMARY KEY,
    id_cliente      INT      NULL     REFERENCES cliente (id_cliente),
    id_metodo_pago  INT      NOT NULL REFERENCES metodo_pago (id_metodo_pago),
    id_usuario      INT      NOT NULL REFERENCES usuario (id_usuario),
    fecha_hora      DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE detalle_venta (
    id_detalle_venta  INT IDENTITY(1,1) PRIMARY KEY,
    id_venta          INT           NOT NULL REFERENCES venta (id_venta),
    id_producto       INT           NOT NULL REFERENCES producto (id_producto),
    cantidad          INT           NOT NULL,
    precio_unitario   DECIMAL(10,2) NOT NULL
);

CREATE TABLE abono (
    id_abono    INT IDENTITY(1,1) PRIMARY KEY,
    id_usuario  INT           NOT NULL REFERENCES usuario (id_usuario),
    id_cliente  INT           NOT NULL REFERENCES cliente (id_cliente),
    fecha       DATE          NOT NULL,
    monto       DECIMAL(10,2) NOT NULL
);

-- 3. DATOS INICIALES
-- Un usuario para entrar al sistema y las 3 formas de pago.
-- Lo demás (categorías, productos, clientes...) se agrega desde la página.

INSERT INTO usuario (nombre_completo, rol, nombre_usuario, contrasena)
VALUES ('Administrador', 'Administrador', 'admin', 'admin123');

INSERT INTO metodo_pago (nombre) VALUES ('Efectivo'), ('Transferencia'), ('Crédito');
GO

-- 4. CONSULTAS (REPORTES)
-- Las mismas que muestra la página en "Reportes".

-- Productos que hay que volver a comprar.
SELECT nombre, existencia, existencia_minima
FROM producto
WHERE existencia <= existencia_minima;

-- Total de cada venta (el total no se guarda: se calcula).
SELECT v.id_venta, v.fecha_hora, m.nombre AS metodo_pago,
       SUM(d.cantidad * d.precio_unitario) AS total
FROM venta v
JOIN metodo_pago m   ON m.id_metodo_pago = v.id_metodo_pago
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY v.id_venta, v.fecha_hora, m.nombre;

-- Productos más vendidos.
SELECT p.nombre, SUM(d.cantidad) AS unidades_vendidas
FROM detalle_venta d
JOIN producto p ON p.id_producto = d.id_producto
GROUP BY p.nombre
ORDER BY unidades_vendidas DESC;

-- Lo que se le ha fiado a cada cliente (ventas al crédito).
SELECT c.nombre, SUM(d.cantidad * d.precio_unitario) AS total_fiado
FROM venta v
JOIN cliente c       ON c.id_cliente = v.id_cliente
JOIN detalle_venta d ON d.id_venta = v.id_venta
GROUP BY c.nombre;

-- Lo que ha abonado cada cliente.
SELECT c.nombre, SUM(a.monto) AS total_abonado
FROM abono a
JOIN cliente c ON c.id_cliente = a.id_cliente
GROUP BY c.nombre;

-- Total comprado a cada proveedor.
SELECT pr.nombre AS proveedor, SUM(d.cantidad * d.precio_unitario) AS total_comprado
FROM compra co
JOIN proveedor pr     ON pr.id_proveedor = co.id_proveedor
JOIN detalle_compra d ON d.id_compra = co.id_compra
GROUP BY pr.nombre;

-- Categorías que surte cada proveedor.
SELECT pr.nombre AS proveedor, ca.nombre AS categoria
FROM proveedor_categoria pc
JOIN proveedor pr ON pr.id_proveedor = pc.id_proveedor
JOIN categoria ca ON ca.id_categoria = pc.id_categoria;
