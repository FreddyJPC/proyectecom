# Análisis completo de la campaña del Set 3 en 1 (Black Friday, 21 al 30 de noviembre de 2026)

**Hecho el:** 2026-12-01, con datos reales de Meta (conector Meta Ads, solo lectura) y de Supabase (conversaciones, mensajes,
ventas). Complementa el análisis de los primeros días: `docs/ANALISIS_PRUEBA_SET3EN1_2026-11-21.md`.

## Hacemos esto para…

Decidir con números si seguimos con el Set 3 en 1 (ahora a $29,99) y qué hay que cambiar antes de volver a gastar en anuncios.

---

## 1. Resumen

| | Tramo 1 (21–25 nov) | Tramo 2: «último día» (30 nov, 15:00–23:59) | **Total** |
|---|---|---|---|
| Gasto en anuncios | $39,97 | $10,03 | **$50,00** |
| Personas alcanzadas | 12 240 | ≈ 4 870 | ≈ 17 000 (con repeticiones entre tramos) |
| CTR (clics ÷ vistas) | 1,56 % | 2,10 % | |
| Conversaciones (Meta) | 33 | 4 | **37** |
| **Costo por conversación** | **$1,21** | **$2,51** | **$1,35** |
| Ventas | 2 (Rómulo, Ivan) | 0 (1 cliente interesado sin cerrar) | **2** |
| Ventas ÷ conversaciones | 6 % | 0 % | **5,4 %** |
| Costo en anuncios por venta | $20 | — | **$25** |

**Resultado de dinero (las dos ventas ya entregadas):**

| | Rómulo (Naranjito) | Ivan (Quito) | Total |
|---|---|---|---|
| Cobrado | $24,99 | $62,49 | $87,48 |
| Productos | −$5,85 | −$25,65 (set + 3 tablas; las tablas son estimadas) | −$31,50 |
| Logística real de Rocketfy | −$9,25 | −$10,69 − $9,64 (dos pedidos) | −$29,58 |
| **Ganancia antes de anuncios** | **$9,89** | **$16,51** | **$26,40** |
| Anuncios | | | −$50,00 |
| **Resultado de la campaña** | | | **≈ −$23,60** |

No incluye una posible comisión de Rocketfy por cobrar contra entrega (no la conocemos; pendiente preguntar).

---

## 2. El último día (30 de noviembre)

### 2.1 Qué pasó con la entrega

- Los anuncios estuvieron **5 días detenidos** (26 al 29 nov) porque la cuenta llegó a su **límite de gasto de $40** el 25 nov.
  Nadie se enteró: el sistema no avisa cuando Meta deja de gastar.
- Freddy reseteó el límite a las 12:01. Los grupos A y B, aprobados a las 12:05, se quedaron más de 2 h en «preparando» sin
  mostrarse y sin errores. Los grupos nuevos **A2 y B2** (mismo público, presupuesto total de $5 cada uno) arrancaron a las 15:00.
- Se gastaron $10,03 en 9 horas.

### 2.2 Números del día

| Grupo | Gasto | Vistas | Alcance | CTR | Conversaciones | Costo por conversación |
|---|---|---|---|---|---|---|
| A2 · Cocina y hogar | $5,00 | 2 849 | 2 547 | 2,04 % | 2 | $2,50 |
| B2 · Abierto | $4,98 | 2 456 | 2 276 | 2,16 % | 2 | $2,49 |

**Dónde se vio:**

| Ubicación | Gasto | Clics | Conversaciones | Costo por conversación |
|---|---|---|---|---|
| **Reels de Facebook** | $3,52 | 30 | **4** | **$0,88** |
| Feed de Facebook | $4,96 | 75 | 0 | — |
| Instagram (feed, reels, historias) | $1,31 | 6 | 0 | — |
| Marketplace e historias de Facebook | $0,24 | 3 | 0 | — |

**Por hora:** las 4 conversaciones llegaron entre las 17:00 y las 21:00.

**Edades:** una conversación de cada grupo: hombre 25–34, hombre 35–44, mujer 45–54 y **hombre de 65 o más** (fuera del rango
anterior: lo trajo «Advantage+ Audience»).

### 2.3 Por qué el último día costó el doble ($2,51 contra $1,21)

1. **Grupos nuevos:** empezaron la fase de aprendizaje desde cero.
2. **Ritmo apurado:** $10 en 9 horas en lugar de 24.
3. **El Feed se llevó la mitad del dinero y no trajo ninguna conversación.** Los clics fueron muchos (114 en total, CTR 2,1 %,
   mejor que el primer tramo), pero solo 4 de 114 terminaron escribiendo (3,5 %). El texto de «último día» generó curiosidad,
   no mensajes.

---

## 3. Cómo atendió Victoria el último día (4 conversaciones)

| # | Llegó | Grupo | Qué pasó | Cómo lo hizo Victoria | Resultado |
|---|---|---|---|---|---|
| 50 | 17:17 | A2 | «¿De cuántos litros?» → 1,5 L y precio → «Muy pequeña, gracias» | Bien: dato correcto y un intento corto de rescatar (medidas en cm, ofrecer fotos), sin insistir | **Perdido por el tamaño** (objeción real del producto) |
| 51 | 18:12 | B2 | Pidió fotos → Victoria mandó 2 fotos y el video al instante | Bien. **El seguimiento automático salió al día siguiente 09:12** (el fallo F1 del primer tramo ya está corregido) | Sin respuesta todavía |
| **52** | 20:07 | B2 | «Deseo comprar, dónde» → Victoria mandó el mensaje fijo de datos al instante. El cliente: «no conozco ninguna agencia», «envíenme a mi casa» (3 veces) | Explicó la agencia **3 veces** antes de pasar al asesor. La regla dice pasar cuando insiste: con la segunda insistencia bastaba | Freddy contestó en **14 min** y pidió la dirección de la casa; el cliente no respondió. Freddy volvió a escribir a las 08:43. **Abierto** |
| 53 | 20:42 | A2 | «Quiero más información» → precio y detalles | Bien. Seguimiento al día siguiente 09:12 | Sin respuesta todavía |

**Lo bueno:**
- Respuestas en 10–15 segundos, sin errores de datos, fotos y video enviados al momento.
- El seguimiento automático funciona (a 51 y 53). A 50 no le escribió, y está bien: dijo que no.
- El mensaje fijo de datos salió apenas el cliente dijo «quiero comprar».
- Freddy contestó en 14 minutos (en el primer tramo se perdieron clientes por esperas de más de una hora).

**Lo que hay que mejorar:**
1. **«Solo agencia» frenó al único comprador decidido del día.** El cliente quería que se lo llevaran a su casa. En el primer
   tramo Rómulo sí aceptó agencia, pero aquí fue la traba. Desde la API de Rocketfy el pedido a domicilio es justamente lo que
   se crea solo (el retiro en agencia hoy se hace a mano). **Hay que decidir el modo de entrega** (§5).
2. Pasar al asesor **a la segunda** insistencia, no a la tercera.
3. El primer mensaje sigue siendo «precio + descripción + ¿tiene dudas o quiere fotos?». En el primer tramo el 69 % no contestó
   ese mensaje; el último día, 1 de 4 no contestó. La muestra es chica, pero sigue siendo el punto más débil.
4. **La objeción del tamaño (1,5 L) apareció otra vez** (ya había pasado en el primer tramo). El anuncio no muestra el tamaño:
   el video con una mano en la toma lo resolvería.

---

## 4. Las dos campañas juntas: lo que aprendimos

1. **El anuncio consigue conversaciones baratas** ($1,35 en promedio), sobre todo en **Reels de Facebook**: 61 % de las
   conversaciones del primer tramo y **todas** las del último día, con una imagen fija pensada para el feed. El Feed gasta mucho y
   trae poco.
2. **La conversión es el problema:** 2 ventas de 37 conversaciones (5,4 %). Para no perder plata hace falta al menos 1 de cada
   10 (10 %) al precio de $29,99, o 1 de cada 6 al de $24,99.
3. **La cuenta por venta, con los costos reales ($10,63 de logística por pedido):**

   | Precio | Ganancia por venta | Conversaciones que se pueden pagar a $1,35 | Conversión mínima para no perder |
   |---|---|---|---|
   | $24,99 (Black Friday) | $8,51 | 6,3 | **16 %** |
   | $20 por transferencia | $3,52 | 2,6 | 38 % |
   | **$29,99 (normal)** | **$13,51** | 10 | **10 %** |
   | $25 por transferencia (normal) | $8,52 | 6,3 | 16 % |
   | **2 por $55 (un pedido)** | **$32,67** | 24 | **4 %** |

   **El precio normal y el combo de 2 cambian la historia.** Con 2 por $55 la conversión que ya tenemos (5,4 %) alcanzaría.
4. **Lo que hizo perder ventas** (en las dos campañas): esperas largas del asesor (corregido), preguntas de confianza sin buena
   respuesta, el tamaño, la agencia obligatoria y no ofrecer otros productos.
5. **Operación:** un límite de gasto detuvo la campaña 5 días sin aviso, y los grupos detenidos no volvieron a arrancar. Hacen
   falta una alerta («la campaña dejó de gastar») y un límite pensado para toda la duración de la campaña.
6. **Ivan compró 4 productos:** ofrecer otros productos funciona. También dejó ver el costo de los pedidos partidos por bodega
   (dos logísticas); el sistema ya lo cuenta desde la entrada 0.0.183.

---

## 5. Conclusión y recomendación

**El Set 3 en 1 no está descartado, pero tal como está pierde plata.** Atrae barato, la competencia lo sigue anunciando y los
dos compradores recibieron su pedido. El problema no es el interés: es que convertimos 5 de cada 100 conversaciones y
necesitamos 10 (a $29,99) o vender de a 2.

**No volvería a encender anuncios hasta tener tres cosas** (por orden de impacto):

1. **Un video vertical** de 15–25 s en uso, con una mano para que se vea el tamaño. Reels es donde funciona y el video responde
   las dos objeciones que más se repiten («¿es pequeño?», «¿cómo es?»).
2. **Decidir el modo de entrega:** mi recomendación es **permitir domicilio** (el cliente elige: casa o agencia). El pedido a
   domicilio sale solo por la API, sin trabajo manual, y fue la traba del único comprador decidido del último día. Antes,
   confirmar con Rocketfy si el domicilio cuesta más y cuántas devoluciones hay a domicilio.
3. **Ofrecer el combo «2 por $55» en el primer mensaje** (uno para usted y otro para regalar: diciembre), además de $29,99.

**Después, una segunda prueba de 7 días:** un solo grupo (para que Meta aprenda más rápido), $10 por día, solo Reels y
Stories (el Feed gastó sin traer conversaciones), edad 25–65 y el video. **Regla para decidir al llegar a 50 conversaciones:** 5 o
más ventas (10 %) → seguir y subir de a poco; 3 o 4 → cambiar el ángulo o el precio; 2 o menos → pasar a otro producto del
análisis del catálogo.

**Lo que hago yo (código, cuando Freddy lo apruebe):** alerta cuando una campaña activa deja de gastar; que Victoria pase al
asesor a la segunda insistencia por el domicilio; el combo en el primer mensaje; y el modo de entrega que se decida.

---

## 6. Lo que no se pudo verificar

- **La comisión de Rocketfy por cobrar contra entrega** y el costo real de las 3 tablas de Ivan (supuse $6,60 cada una).
- **Las ventas del último día pueden cambiar:** el cliente 52 sigue abierto y 51 y 53 recibieron el seguimiento.
- **Meta cuenta «conversaciones» con 1 día después de ver y 7 después del clic:** las cifras del 30 de noviembre todavía pueden
  subir un poco.
- **Cuántas personas distintas vieron las dos campañas:** Meta no suma el alcance entre fechas separadas.
