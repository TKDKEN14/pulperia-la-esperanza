USE pulperia_la_esperanza;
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
