USE pulperia_la_esperanza;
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
