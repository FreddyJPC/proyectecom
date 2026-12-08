# Segundo producto: 3 candidatos del catálogo de Rocketfy (2026-12-08)

Pedido de Freddy: buscar 3 candidatos con el filtro de su clase de selección de producto («Triángulo de las Bermudas», las 8 preguntas,
«Qué evitar»). **Solo lectura**: se bajó el catálogo completo por la API (`POST /products/list`, 196 páginas, **3 918 productos**) y se
buscaron precios de la competencia en internet. Nada se publicó ni se cambió.

## Filtro automático
- Stock ≥ 200, peso ≤ 2 kg, precio sugerido ≤ $70.
- **Ganancia ≥ $13 por venta** = precio sugerido − costo − **$10,63 de logística real** (entrada 0.0.183). Antes se usaba $5 y por eso
  la lista de noviembre era más larga.
- Fuera por palabras: salud/suplementos, mascotas, marcas (Makita, Rolex, Stitch…), cosmética, frágil (vidrio, cerámica), tallas (ropa,
  calzado), temporada (Navidad), electrónica digital y cámaras (restricciones de Meta, #80), juguetes.
- Resultado: **30 productos**, revisados uno por uno a mano.

## Comparación de los que quedaron
| Producto (SKU) | Costo → sugerido | Ganancia | Stock | Peso | 8 preguntas | Competencia (internet) | Veredicto |
|---|---|---|---|---|---|---|---|
| Tendedero de pared inoxidable (`TEND-PARE-INOX`) | $3,85 → $29,99 | $15,51 | 397 | 0,95 kg | 7/8 | Colombia ≈ $20–27; Ecuador sin datos | **Candidato 1 (volumen)** |
| Limpiador de vapor portátil (`LIMPIADORVAPORPORTATIL`) | $20,16 → $59,99 | $29,20 | 558 | 1,5 kg | 7/8 | Mercado Libre Ecuador $40–70 | **Candidato 2 (rentabilidad)** |
| Sellador al vacío (`SELLADORALVACIO`) | $6,83 → $29,99 | $12,53 | 303 | 0,5 kg | 7/8 | Ecuador sin datos | **Candidato 3 (volumen, con pack)** |
| Mega linterna LED recargable | $19,50 → $59,99 | $29,86 | 967 | 0,5 kg | 5/8 | Ecuador desde $6 hasta $28 | Descartado: se consigue barato |
| Dispensador de arroz | $13,00 → $49,99 | $26,36 | 1 894 | 1,3 kg | 5/8 | Mercado Libre Ecuador ≈ $22–24 | Descartado: el doble que la competencia |
| Aspiradora multifuncional (soplar y aspirar) | $15,40 → $49,99 | $23,96 | 306 | 2,0 kg | 6/8 | Ecuador $18–56 | Reserva |
| Grifo de agua caliente eléctrico | $17,03 → $49,99 | $22,33 | 300 | 1,0 kg | 5/8 | — | Descartado: instalación eléctrica |
| Calentador/enfriador de aire portátil | $5,25 → $29,99 | $14,11 | 1 467 | 0,3 kg | — | — | Descartado: promete más de lo que hace (reclamos) |
| Luz LED solar ×2 | $6,65 → $29,99 | $12,71 | 4 999 | 0,35 kg | 6/8 | — | Reserva (ya viene en pack) |
| Set 3 en 1 (el actual) | $5,85 → $30,00 | $13,52 | 2 057 | 0,15 kg | 5–6/8 | — | En prueba |

## Corrección (2026-12-08, pregunta de Freddy)
El filtro sacó **toda** la electrónica y **todas** las cámaras, y fue demasiado amplio. Lo que dicen las reglas que se anotaron en el
pendiente #80 es más estrecho:
- **WhatsApp** prohíbe vender **dispositivos digitales** (celulares, consolas, TV), aparatos de streaming y sus accesorios, y aparatos para
  interferir o espiar.
- **Los anuncios de Meta** prohíben los **equipos de vigilancia ocultos**: cámaras espía y rastreadores.

Una cámara deportiva, una cámara para el auto, una bocina o unos audífonos **no** aparecen en esas listas. La parte de «aparatos con
garantía y devoluciones» fue un criterio propio, no una regla de Meta. Los productos que quedaron fuera por error son la mini cámara
deportiva, la cámara frontal y trasera para auto, la cámara robótica IP66, la bocina y los audífonos; están pendientes de revisión.

## Lo que no se pudo verificar
- Precios del tendedero y del sellador en Ecuador (solo hubo resultados de otros países).
- Demanda, tasa de entrega y calidad: la API no los da; se sabe vendiendo o pidiendo una muestra.
- Que el «tendedero» sea el modelo retráctil de cuerda (la descripción lo indica) y la potencia del limpiador de vapor (no hay ficha técnica).
