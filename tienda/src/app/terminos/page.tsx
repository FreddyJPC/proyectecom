import type { Metadata } from 'next'
import Link from 'next/link'

import { Apartado, Correo, Lista, PaginaLegal } from '@/components/legal'
import { NEGOCIO } from '@/lib/negocio'

export const metadata: Metadata = {
  title: 'Términos y condiciones',
  description: 'Cómo se compra en AzoShop: precios, formas de pago, envíos, ofertas y reclamos.',
  alternates: { canonical: '/terminos' },
}

export default function Terminos() {
  const { marca, responsable, ruc, ciudad, correo } = NEGOCIO
  return (
    <PaginaLegal titulo="Términos y condiciones" actualizada="10 de diciembre de 2026">
      <p>
        Estos términos explican cómo funciona una compra en {marca}. Al pedirnos un producto aceptas estas condiciones,
        que se rigen por la Ley Orgánica de Defensa del Consumidor del Ecuador.
      </p>

      <Apartado numero={1} titulo="Quién vende">
        <p>
          Vende <strong>{responsable}</strong>, bajo la marca <strong>{marca}</strong>, RUC <strong>{ruc}</strong>, con
          domicilio en {ciudad}. Contacto: WhatsApp (botón en cada página) y <Correo correo={correo} />.
        </p>
      </Apartado>

      <Apartado numero={2} titulo="Cómo se hace un pedido">
        <Lista>
          <li>En la tienda eliges el producto y tocas «Pedir por WhatsApp». No necesitas crear una cuenta.</li>
          <li>
            Por WhatsApp te confirmamos el precio final, el costo del envío a tu ciudad (si no está incluido) y el
            tiempo estimado de entrega.
          </li>
          <li>El pedido queda hecho cuando aceptas esas condiciones y nos das los datos de entrega.</li>
        </Lista>
        <p>
          Parte de la atención la hace Victoria, nuestro asistente virtual. Siempre puedes pedir hablar con una persona.
        </p>
      </Apartado>

      <Apartado numero={3} titulo="Precios">
        <p>
          Los precios están en dólares de los Estados Unidos y son el valor que pagas por el producto. El costo del envío
          se indica en la ficha de cada producto o te lo confirmamos antes de enviar; si dice «Envío incluido», no pagas
          nada más por él.
        </p>
        <p>
          Algunos productos tienen un precio más bajo si pagas por transferencia o si llevas varias unidades. Lo verás en
          su ficha. Si por un error evidente un precio se publica mal, te avisaremos antes de enviar y podrás cancelar el
          pedido sin costo.
        </p>
      </Apartado>

      <Apartado numero={4} titulo="Formas de pago">
        <Lista>
          <li>
            <strong>Efectivo al recibir:</strong> pagas al repartidor cuando el pedido está en tus manos.
          </li>
          <li>
            <strong>Transferencia bancaria:</strong> te enviamos los datos por WhatsApp.
          </li>
        </Lista>
        <p>No cobramos con tarjeta de crédito ni de débito.</p>
      </Apartado>

      <Apartado numero={5} titulo="Envíos">
        <p>
          Enviamos a todo el Ecuador, a tu domicilio o a la agencia más cercana, con empresas de mensajería. Los tiempos
          de entrega son estimados y pueden variar por causas de la mensajería, el clima o feriados; si hay un retraso,
          te avisamos por WhatsApp.
        </p>
      </Apartado>

      <Apartado numero={6} titulo="Disponibilidad">
        <p>
          Mostramos solo productos que tenemos a la venta. Si después de tu pedido un producto se agota, te avisamos y
          puedes esperar a que vuelva, cambiarlo por otro o cancelar. Si ya pagaste por transferencia, te devolvemos el
          valor completo.
        </p>
      </Apartado>

      <Apartado numero={7} titulo="Ofertas">
        <p>
          Cada oferta indica qué incluye y hasta cuándo dura o si tiene un cupo limitado. Respetamos el precio de la
          oferta a quien la pida mientras esté vigente.
        </p>
      </Apartado>

      <Apartado numero={8} titulo="Cambios, devoluciones y garantía">
        <p>
          Tienes 3 días desde que recibes el producto para devolverlo, como establece la ley para compras a distancia.
          Lee el detalle en{' '}
          <Link href="/devoluciones" className="font-medium text-tinta underline underline-offset-2">
            Cambios y devoluciones
          </Link>
          .
        </p>
      </Apartado>

      <Apartado numero={9} titulo="Reclamos">
        <p>
          Si algo no salió bien, escríbenos por WhatsApp o a <Correo correo={correo} /> y lo resolvemos. Si no quedas
          conforme, puedes acudir a la Defensoría del Pueblo del Ecuador, que atiende los reclamos de consumidores.
        </p>
      </Apartado>

      <Apartado numero={10} titulo="Tus datos">
        <p>
          Cómo usamos tus datos personales está explicado en la{' '}
          <Link href="/privacidad" className="font-medium text-tinta underline underline-offset-2">
            Política de privacidad
          </Link>
          .
        </p>
      </Apartado>
    </PaginaLegal>
  )
}
