"use client";

import { Loader2, Pin, PinOff } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { useEsDueno } from "@/components/sesion-context";
import { Button } from "@/components/ui/button";
import { apiFetch, ApiError } from "@/lib/api";

import { avisarCambioEnLaLista } from "../inbox-list";

/** Botón para fijar el chat arriba en la lista de Conversaciones, o soltarlo (entrada 0.0.216, migración 051). Solo lo ve el
 * dueño: el servidor no deja fijar al asesor. */
export function FijarConversacion({ conversacionId, fijada, onCambio }: { conversacionId: string; fijada: boolean; onCambio: () => void }) {
  const esDueno = useEsDueno();
  const [guardando, setGuardando] = useState(false);
  if (!esDueno) return null;

  async function cambiar() {
    setGuardando(true);
    try {
      await apiFetch(`/conversaciones/${conversacionId}/fijada`, { method: "PATCH", body: JSON.stringify({ fijada: !fijada }) });
      toast.success(fijada ? "Se quitó de arriba." : "Fijada arriba en la lista.");
      onCambio();
      avisarCambioEnLaLista();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo cambiar. Intenta de nuevo.");
    } finally {
      setGuardando(false);
    }
  }

  const etiqueta = fijada ? "Quitar de arriba" : "Fijar arriba";
  return (
    <Button
      variant="outline"
      size="icon"
      className="size-10 shrink-0"
      onClick={cambiar}
      disabled={guardando}
      aria-pressed={fijada}
      aria-label={etiqueta}
      title={etiqueta}
    >
      {guardando ? <Loader2 className="animate-spin" /> : fijada ? <PinOff /> : <Pin />}
    </Button>
  );
}
