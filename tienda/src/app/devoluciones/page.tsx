import type { Metadata } from 'next'

import { BotonWhatsapp } from '@/components/boton-whatsapp'
import { Apartado, Correo, Lista, PaginaLegal } from '@/components/legal'
import { NEGOCIO } from '@/lib/negocio'

export const metadata: Metadata = {
  title: 'Cambios y devoluciones',
  description: 'Tienes 3 días desde que recibes tu pedido para devolverlo. Cómo pedir un cambio o una devolución en AzoShop.',
  alternates: { canonical: '/devoluciones' },
}

export default function Devoluciones() {
  return (
    <PaginaLegal titulo="Cambios y devoluciones" actualizada="10 de diciembre de 2026">
      <p>
        Queremos que estés contento con tu compra. Si no es así, esto es lo que puedes hacer, según la Ley Orgánica de
        Defensa del Consumidor del Ecuador.
      </p>

      <Apartado numero={1} titulo="Tienes 3 días para devolverlo">
        <p>
          Como compraste a distancia (por internet o WhatsApp), puedes devolver el producto dentro de los{' '}
          <strong>3 días siguientes a recibirlo</strong>, sin tener que dar explicaciones, siempre que:
        </p>
        <Lista>
          <li>No esté usado ni dañado.</li>
          <li>Venga en su empaque, con sus accesorios y manuales.</li>
        </Lista>
        <p>Cuando lo recibimos y comprobamos que está en ese estado, te devolvemos el valor que pagaste por el producto.</p>
      </Apartado>

      <Apartado numero={2} titulo="Si llegó con fallas o no es lo que pediste">
        <p>
          Escríbenos dentro de los 3 días de recibirlo, con fotos o un video que muestre el problema. Te lo cambiamos
          por uno igual o, si prefieres, te devolvemos tu dinero.
        </p>
        <p>Si el producto tiene garantía del fabricante, te lo indicamos en su ficha o por WhatsApp.</p>
      </Apartado>

      <Apartado numero={3} titulo="Cómo pedirlo">
        <Lista>
          <li>Escríbenos por WhatsApp o a <Correo correo={NEGOCIO.correo} />.</li>
          <li>Indícanos tu nombre, el producto y la fecha en que lo recibiste.</li>
          <li>Te explicamos cómo enviarlo de vuelta y, si corresponde, cómo te devolvemos el dinero.</li>
        </Lista>
      </Apartado>

      <div className="mt-8">
        <BotonWhatsapp mensaje="Hola, quiero hacer un cambio o una devolución.">Escribir por WhatsApp</BotonWhatsapp>
      </div>
    </PaginaLegal>
  )
}
