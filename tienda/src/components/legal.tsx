import { Migas } from './migas'

/** Molde común de las páginas legales: título, fecha de actualización y texto legible. */
export function PaginaLegal({
  titulo,
  actualizada,
  children,
}: {
  titulo: string
  actualizada: string
  children: React.ReactNode
}) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-6 md:px-6 md:py-10">
      <Migas migas={[{ nombre: 'Inicio', href: '/' }, { nombre: titulo }]} />
      <h1 className="mt-3 text-3xl font-bold tracking-tight md:text-4xl">{titulo}</h1>
      <p className="mt-2 text-sm text-suave">Última actualización: {actualizada}</p>
      <div className="mt-6 leading-relaxed text-neutral-700">{children}</div>
    </div>
  )
}

export function Apartado({ numero, titulo, children }: { numero: number; titulo: string; children: React.ReactNode }) {
  return (
    <section className="mt-8" aria-labelledby={`apartado-${numero}`}>
      <h2 id={`apartado-${numero}`} className="text-xl font-bold text-tinta">
        {numero}. {titulo}
      </h2>
      <div className="mt-3 space-y-3">{children}</div>
    </section>
  )
}

export function Lista({ children }: { children: React.ReactNode }) {
  return <ul className="list-disc space-y-1.5 pl-6">{children}</ul>
}

export function Correo({ correo }: { correo: string }) {
  return (
    <a href={`mailto:${correo}`} className="font-medium text-tinta underline underline-offset-2">
      {correo}
    </a>
  )
}
