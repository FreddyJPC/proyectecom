import type { Metadata } from 'next'

import { Apartado, Correo, Lista, PaginaLegal } from '@/components/legal'
import { NEGOCIO } from '@/lib/negocio'

// Esta dirección (azoshopec.com/privacidad) está registrada en Meta como la
// política de privacidad de WhatsApp: no cambiarla de lugar.
export const metadata: Metadata = {
  title: 'Política de privacidad',
  description:
    'Qué datos personales recoge AzoShop, para qué los usa, con quién los comparte, cuánto tiempo los conserva y cómo ejercer tus derechos.',
  alternates: { canonical: '/privacidad' },
}

export default function Privacidad() {
  const { marca, responsable, ruc, ciudad, correo } = NEGOCIO
  return (
    <PaginaLegal titulo="Política de privacidad" actualizada="10 de diciembre de 2026">
      <p>
        En {marca} cuidamos tus datos personales. Esta página explica, en lenguaje claro, qué datos recogemos cuando
        visitas nuestra tienda o nos escribes por WhatsApp, para qué los usamos, con quién los compartimos, cuánto
        tiempo los conservamos y cómo puedes ejercer tus derechos, conforme a la Ley Orgánica de Protección de Datos
        Personales del Ecuador.
      </p>

      <Apartado numero={1} titulo="Quién es el responsable de tus datos">
        <p>
          El responsable del tratamiento de tus datos personales es <strong>{responsable}</strong>, que opera la tienda
          bajo la marca <strong>{marca}</strong>, con RUC <strong>{ruc}</strong>, con domicilio en{' '}
          <strong>{ciudad}</strong>.
        </p>
        <p>
          Para cualquier consulta sobre tus datos puedes escribirnos a <Correo correo={correo} />.
        </p>
      </Apartado>

      <Apartado numero={2} titulo="Qué datos recogemos">
        <p>
          Para mirar la tienda no necesitas crear una cuenta ni darnos ningún dato. Recogemos datos solo cuando nos
          escribes o haces un pedido:
        </p>
        <Lista>
          <li>
            <strong>Si nos escribes por WhatsApp:</strong> tu número de teléfono, el nombre de tu perfil de WhatsApp y el
            contenido de los mensajes. Si llegas desde un anuncio nuestro en Meta (Facebook o Instagram) o desde un
            producto de esta tienda, también sabemos de qué anuncio o producto vienes.
          </li>
          <li>
            <strong>Si haces un pedido:</strong> nombre, dirección de entrega (calle, ciudad y referencia), provincia y
            cantón, productos elegidos, forma de pago y los datos necesarios para emitir la factura (nombre, correo,
            teléfono y dirección).
          </li>
        </Lista>
        <p>No recogemos datos sensibles ni te pedimos información que no necesitemos para atenderte.</p>
      </Apartado>

      <Apartado numero={3} titulo="Para qué usamos tus datos">
        <Lista>
          <li>Atender tus consultas y registrar tu pedido.</li>
          <li>Confirmar la venta, coordinar el envío y la entrega, y cobrar al recibir cuando aplique.</li>
          <li>
            Mostrarte en qué va tu pedido en un enlace privado de seguimiento (ver apartado 8).
          </li>
          <li>Emitir facturas y cumplir obligaciones tributarias y contables.</li>
          <li>Darte soporte antes y después de la compra (cambios, reclamos, novedades de tu envío).</li>
          <li>Proteger la tienda frente a fraudes y abusos.</li>
        </Lista>
        <p>
          Los usamos porque son necesarios para atender tu solicitud o ejecutar tu compra, para cumplir obligaciones
          legales y, en lo demás, con tu consentimiento. No vendemos tus datos ni los usamos para publicidad de terceros.
        </p>
      </Apartado>

      <Apartado numero={4} titulo="Asistente virtual con inteligencia artificial">
        <p>
          Parte de la atención por WhatsApp la realiza un asistente virtual llamado <strong>Victoria</strong>, que
          funciona con inteligencia artificial. Para responderte, el contenido de tus mensajes se envía a un proveedor de
          inteligencia artificial (ver apartado 5).
        </p>
        <p>
          Si la conversación lo requiere, o si tú lo pides, una persona del equipo toma el control del chat. Puedes
          pedir en cualquier momento hablar con una persona y solicitar que una persona revise cualquier decisión tomada
          en la atención automatizada.
        </p>
      </Apartado>

      <Apartado numero={5} titulo="Con quién compartimos tus datos">
        <p>
          Solo compartimos los datos que cada proveedor necesita para prestar su servicio, y únicamente para los fines de
          esta política:
        </p>
        <Lista>
          <li>
            <strong>Rocketfy</strong> (logística y entregas): nombre, teléfono, dirección, ciudad, productos y monto a
            cobrar, para gestionar y entregar tu pedido.
          </li>
          <li>
            <strong>Meta Platforms (WhatsApp)</strong>: los mensajes que intercambias con nosotros pasan por WhatsApp,
            que los trata según su propia política de privacidad.
          </li>
          <li>
            <strong>Anthropic</strong> (inteligencia artificial): procesa el texto de los mensajes para que el asistente
            pueda responderte.
          </li>
          <li>
            <strong>Supabase, Railway y Vercel</strong>: servicios en la nube donde se alojan la tienda, el panel de
            gestión y las bases de datos.
          </li>
          <li>
            <strong>Telegram</strong>: avisos internos al equipo (por ejemplo, el teléfono y el motivo cuando una
            conversación necesita atención de una persona).
          </li>
          <li>
            <strong>Autoridades</strong>, cuando una ley o una orden válida nos lo exija.
          </li>
        </Lista>
      </Apartado>

      <Apartado numero={6} titulo="Transferencias fuera del Ecuador">
        <p>
          Varios de estos proveedores almacenan o procesan datos en servidores ubicados principalmente en Estados Unidos.
          Al usar {marca} entiendes que tus datos pueden tratarse fuera del Ecuador. Solo trabajamos con proveedores
          reconocidos que aplican medidas de seguridad adecuadas.
        </p>
      </Apartado>

      <Apartado numero={7} titulo="Cuánto tiempo conservamos tus datos">
        <Lista>
          <li>
            <strong>Mensajes y chats de WhatsApp:</strong> hasta 12 meses desde tu última interacción.
          </li>
          <li>
            <strong>Datos de pedidos y envíos:</strong> hasta 24 meses desde la entrega o el cierre del pedido, para
            atender garantías y reclamos.
          </li>
          <li>
            <strong>Facturas y documentos tributarios:</strong> el tiempo que exija la normativa tributaria y contable
            ecuatoriana.
          </li>
        </Lista>
        <p>
          Al terminar estos plazos eliminamos o anonimizamos los datos. Las copias de seguridad de nuestros proveedores se
          borran en sus ciclos normales.
        </p>
      </Apartado>

      <Apartado numero={8} titulo="Cómo protegemos tus datos">
        <p>
          Usamos conexiones cifradas (HTTPS), acceso restringido al panel de gestión con inicio de sesión y verificación
          de la autenticidad de los mensajes que recibimos de WhatsApp. Ningún sistema es infalible, pero trabajamos para
          reducir los riesgos y te avisaremos si ocurre una brecha que te afecte, según la ley.
        </p>
        <p>
          <strong>Enlace de seguimiento:</strong> cada pedido tiene su propio enlace con un código al azar que no se puede
          adivinar. Solo muestra el estado del envío, la transportadora y el número de guía, los productos, el total, tu
          cantón y tu primer nombre; nunca tu dirección, tu teléfono ni tu cédula. Los buscadores no lo indexan y deja de
          funcionar un tiempo después de la entrega. No lo compartas en redes.
        </p>
      </Apartado>

      <Apartado numero={9} titulo="Tus derechos y cómo ejercerlos">
        <p>Tienes derecho a:</p>
        <Lista>
          <li>Saber qué datos tuyos tratamos y para qué (información y acceso).</li>
          <li>Corregir o actualizar tus datos.</li>
          <li>
            <strong>Pedir que eliminemos tus datos.</strong>
          </li>
          <li>Oponerte al tratamiento o pedir que lo suspendamos.</li>
          <li>Recibir tus datos en un formato que puedas reutilizar (portabilidad).</li>
          <li>No ser objeto de decisiones basadas únicamente en tratamientos automatizados.</li>
          <li>Retirar tu consentimiento cuando el tratamiento se base en él.</li>
        </Lista>
        <p>
          Para ejercerlos escríbenos a <Correo correo={correo} /> indicando tu nombre y el teléfono o correo con el que
          nos contactaste, para poder identificarte. Responderemos lo antes posible y dentro de los plazos que fija la
          ley. Si pides la eliminación, borraremos tus datos, salvo los que debamos conservar por obligación legal (por
          ejemplo, las facturas).
        </p>
        <p>
          Si crees que tus derechos no fueron atendidos, puedes presentar un reclamo ante la{' '}
          <strong>Superintendencia de Protección de Datos Personales</strong> del Ecuador.
        </p>
      </Apartado>

      <Apartado numero={10} titulo="Cookies y almacenamiento en tu navegador">
        <p>
          La tienda no usa cookies de sesión, de publicidad ni herramientas de analítica o seguimiento de terceros. Tu
          navegador puede guardar una copia de las páginas y fotos para que carguen más rápido la próxima vez.
        </p>
      </Apartado>

      <Apartado numero={11} titulo="Menores de edad">
        <p>
          {marca} no está dirigida a menores de 18 años. Si crees que un menor nos entregó sus datos sin la autorización de
          su representante, escríbenos y los eliminaremos.
        </p>
      </Apartado>

      <Apartado numero={12} titulo="Cambios en esta política">
        <p>
          Podemos actualizar esta política para reflejar cambios en la tienda o en la ley. Publicaremos la versión vigente
          en esta misma página, con su fecha de actualización.
        </p>
      </Apartado>

      <Apartado numero={13} titulo="Contacto">
        <p>
          {responsable} ({marca}) · RUC {ruc} · {ciudad}
          <br />
          Correo: <Correo correo={correo} />
        </p>
      </Apartado>
    </PaginaLegal>
  )
}
