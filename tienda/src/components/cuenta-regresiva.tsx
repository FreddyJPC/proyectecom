'use client'

import { useEffect, useState } from 'react'

/**
 * «Termina en 2 d 5 h». Primero se muestra la fecha fija que llega del servidor
 * («Hasta el 15 de diciembre») y, ya en el navegador, se cambia por la cuenta
 * regresiva, que se actualiza cada minuto. Si la oferta ya terminó, lo dice.
 */
export function CuentaRegresiva({ hasta, textoInicial }: { hasta: string; textoInicial: string }) {
  const [texto, setTexto] = useState(textoInicial)

  useEffect(() => {
    const fin = new Date(hasta).getTime()
    if (Number.isNaN(fin)) return
    const actualizar = () => setTexto(restante(fin - Date.now()))
    actualizar()
    const reloj = window.setInterval(actualizar, 60_000)
    return () => window.clearInterval(reloj)
  }, [hasta])

  return <span>{texto}</span>
}

function restante(ms: number): string {
  if (ms <= 0) return 'Esta oferta ya terminó'
  const minutos = Math.floor(ms / 60_000)
  const dias = Math.floor(minutos / 1440)
  const horas = Math.floor((minutos % 1440) / 60)
  const resto = minutos % 60
  if (dias > 0) return `Termina en ${dias} d ${horas} h`
  if (horas > 0) return `Termina en ${horas} h ${resto} min`
  return `Termina en ${Math.max(resto, 1)} min`
}
