USE pulperia_la_esperanza;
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
