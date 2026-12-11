-- Fase F2 (migración 046): extrae la copia del catálogo de la tienda vieja para cargarla en `tienda_vieja_productos`.
-- Se corre UNA vez, de solo lectura, en la base VIEJA (Supabase «AzoShop's Project», ddkovbxdhtsqtxtpncuh). Devuelve una fila
-- por producto, solo con datos públicos del catálogo (nada de clientes ni pedidos). El resultado se inserta en la base del
-- panel con `insert ... on conflict (id_viejo) do nothing`, así repetirla no duplica nada.
-- El stock viejo no se copia: eran números de relleno (400 de cada uno).
select p.id as id_viejo,
       btrim(p.name) as nombre,
       p.description as descripcion,
       coalesce((select array_agg(distinct c.name order by c.name)
                   from product_categories pc join categories c on c.id = pc.category_id
                  where pc.product_id = p.id), '{}') as categorias,
       coalesce((select jsonb_agg(jsonb_build_object('nombre', v.name, 'precio', v.price, 'descuento', coalesce(v.discount_percentage, 0))
                                  order by v.created_at, v.id)
                   from product_variants v where v.product_id = p.id), '[]'::jsonb) as variantes,
       coalesce((select array_agg(i.image_url order by i.sort_order, i.id) from product_images i where i.product_id = p.id), '{}') as fotos
  from products p
 order by p.name;
