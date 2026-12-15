-- Quita la copia del catálogo de la tienda vieja (tabla de la migración 046).
--
-- Decisión de Freddy (2026-12-11, PROGRESS.md entrada 0.0.200): la tienda vieja nunca tuvo clientes ni ventas, y sus
-- productos no interesan. La herramienta «Traer de la tienda vieja» se quitó del panel y del backend en el mismo cambio
-- (nada lee ni escribe esta tabla), así que la tabla sobra.
--
-- Solo BORRA esa tabla: los productos que alguna vez se hubieran traído al panel viven en `productos_bot` y no se tocan
-- (la referencia `producto_sku` era de esta tabla hacia `productos_bot`, no al revés). La copia se puede volver a armar
-- desde la base vieja mientras exista (fase F5).
--
-- Orden de despliegue: primero el código sin la herramienta y DESPUÉS esta migración (un backend viejo que aún tuviera
-- las rutas fallaría con la tabla ya borrada).

drop table if exists tienda_vieja_productos;
