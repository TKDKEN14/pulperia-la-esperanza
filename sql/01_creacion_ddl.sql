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
