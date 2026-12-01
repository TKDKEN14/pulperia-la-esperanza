USE pulperia_la_esperanza;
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
