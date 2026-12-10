"use client";

import { Eye, LogOut, ShieldOff } from "lucide-react";
import { useRouter } from "next/navigation";
import { useMemo, useState, type ReactNode } from "react";

import { BrandMark } from "@/components/brand-mark";
import { useSesion } from "@/components/sesion-context";
import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";

/** Decide si se muestra el panel. Una cuenta que inició sesión pero no tiene
 * permiso en el negocio (nadie la agregó al equipo) ve una pantalla que lo
 * explica, en vez de un panel lleno de errores. Mientras se pregunta, se
 * muestra el panel normal para no hacer esperar a quien sí tiene acceso. */
export function PuertaDeAcceso({ children }: { children: ReactNode }) {
  const { estado } = useSesion();
  if (estado === "sinAcceso") return <SinAcceso />;
  return <>{children}</>;
}

function SinAcceso() {
  const router = useRouter();
  const supabase = useMemo(() => createClient(), []);
  const [saliendo, setSaliendo] = useState(false);

  async function salir() {
    setSaliendo(true);
    await supabase.auth.signOut();
    router.push("/login");
    router.refresh();
  }

  return (
    <main id="contenido" className="flex min-h-dvh items-center justify-center bg-muted/40 p-4">
      <div className="w-full max-w-md space-y-6 rounded-2xl border bg-card p-6 text-center shadow-card sm:p-8">
        <div className="flex justify-center">
          <BrandMark className="size-12" />
        </div>
        <div className="space-y-2">
          <span className="mx-auto flex size-10 items-center justify-center rounded-full bg-status-warning-soft text-status-warning-ink">
            <ShieldOff className="size-5" aria-hidden />
          </span>
          <h1 className="text-xl font-semibold tracking-tight text-balance">Tu cuenta aún no tiene acceso</h1>
          <p className="text-sm text-muted-foreground text-pretty">
            Entraste bien, pero el dueño del negocio todavía no te dio permiso en este panel. Pídele que te agregue en <strong>Parámetros → Tu negocio y tu equipo</strong>
            , y vuelve a entrar.
          </p>
        </div>
        <Button onClick={() => void salir()} disabled={saliendo} className="w-full" size="lg">
          <LogOut /> Cerrar sesión
        </Button>
      </div>
    </main>
  );
}

/** Franja fija arriba del contenido para quien tiene permiso de solo lectura:
 * que sepa desde el principio que puede mirar pero no cambiar nada, en vez de
 * enterarse al primer botón que falle. */
export function AvisoSoloLectura() {
  const { sesion } = useSesion();
  if (sesion?.rol !== "lectura") return null;
  return (
    <div role="status" className="flex items-start gap-3 rounded-xl border border-status-info/30 bg-status-info-soft p-3 text-sm text-status-info-ink sm:items-center sm:p-4">
      <Eye className="mt-0.5 size-4 shrink-0 sm:mt-0" aria-hidden />
      <p className="text-pretty">
        <strong>Modo solo lectura.</strong> Puedes mirar todo el panel, pero no cambiar nada. Si necesitas hacer un cambio, pídeselo al dueño del negocio.
      </p>
    </div>
  );
}
