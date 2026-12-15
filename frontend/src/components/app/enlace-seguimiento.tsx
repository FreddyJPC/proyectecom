"use client";

import { Check, Copy, ExternalLink } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";

/**
 * El enlace «Seguir mi pedido» de una venta (fase F3 de la tienda web) para mandárselo al cliente por WhatsApp: con él ve en
 * azoshopec.com en qué va su pedido sin tener que preguntar. El servidor solo lo manda cuando la tienda nueva ya tiene su
 * dirección; mientras tanto este bloque no aparece.
 */
export function EnlaceSeguimiento({ enlace, className }: { enlace: string; className?: string }) {
  const [copiado, setCopiado] = useState(false);

  async function copiar() {
    try {
      await navigator.clipboard.writeText(enlace);
      setCopiado(true);
      toast.success("Enlace copiado. Pégalo en el chat del cliente.");
      window.setTimeout(() => setCopiado(false), 2000);
    } catch {
      toast.error("No se pudo copiar. Mantén presionado el enlace para copiarlo a mano.");
    }
  }

  return (
    <div className={className}>
      <p className="text-xs text-muted-foreground">Enlace para que el cliente siga su pedido</p>
      <p className="mt-1 rounded-md bg-muted/60 px-3 py-2 font-mono text-xs break-all select-all">{enlace}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button type="button" variant="outline" size="sm" className="min-h-10" onClick={copiar}>
          {copiado ? <Check /> : <Copy />} {copiado ? "Copiado" : "Copiar enlace"}
        </Button>
        <Button variant="ghost" size="sm" className="min-h-10" asChild>
          <a href={enlace} target="_blank" rel="noopener noreferrer">
            <ExternalLink /> Ver como el cliente
          </a>
        </Button>
      </div>
    </div>
  );
}
