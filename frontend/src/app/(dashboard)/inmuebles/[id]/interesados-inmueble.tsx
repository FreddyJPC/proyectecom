"use client";

import { MessageSquare, RotateCw, Users } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { EmptyState } from "@/components/app/empty-state";
import { FilterChips, type Chip } from "@/components/app/filter-chips";
import { InfoButton } from "@/components/app/info-button";
import { ListSkeleton } from "@/components/app/list-skeleton";
import { SectionCard } from "@/components/app/section-card";
import { Button } from "@/components/ui/button";
import { useApi } from "@/hooks/use-api";
import { formatFecha, formatPhone } from "@/lib/format";
import { NOMBRE_TIPO_INTERES, type Interesado } from "@/types/inmueble";

const FILTROS: Chip[] = [
  { value: "todos", label: "Todos" },
  { value: "financiamiento", label: "Con financiamiento" },
  { value: "oferta", label: "Precio" },
  { value: "corredor", label: "Corredores" },
  { value: "llamada", label: "Pidieron llamar" },
];

/** Quién mostró un interés que conviene recordar (migración 049). Sirve, sobre todo, para avisarles a los «con financiamiento»
 * si algún día se acepta BIESS o crédito. */
export function InteresadosInmueble({ inmuebleId }: { inmuebleId: number }) {
  const [filtro, setFiltro] = useState("todos");
  const ruta = `/inmuebles/${inmuebleId}/interesados${filtro === "todos" ? "" : `?tipo=${filtro}`}`;
  const lista = useApi<Interesado[]>(ruta);

  return (
    <SectionCard
      titulo="Interesados"
      descripcion="Quién pidió precio, financiamiento o llamar."
      info={
        <InfoButton titulo="Interesados">
          <p>
            El asistente anota aquí a quien pidió el contacto para hablar de precio, a quien preguntó por financiamiento (BIESS o
            crédito), a los corredores e inmobiliarias y a quien pidió llamar.
          </p>
          <p>Si algún día se acepta financiamiento, filtra «Con financiamiento» y escríbeles desde su conversación.</p>
        </InfoButton>
      }
    >
      <div className="flex flex-col gap-3 p-4 sm:p-5">
        <FilterChips chips={FILTROS} value={filtro} onChange={setFiltro} label="Qué interesados ver" />
        {lista.cargando ? (
          <ListSkeleton filas={3} />
        ) : lista.error ? (
          <EmptyState
            icon={Users}
            tone="danger"
            title="No se pudo cargar la lista"
            description={lista.error}
            action={
              <Button variant="outline" onClick={lista.recargar}>
                <RotateCw /> Reintentar
              </Button>
            }
          />
        ) : !lista.data?.length ? (
          <EmptyState icon={Users} title="Todavía no hay interesados anotados" />
        ) : (
          <ul className="flex flex-col divide-y rounded-lg ring-1 ring-border">
            {lista.data.map((i) => (
              <li key={i.id} className="flex flex-wrap items-center justify-between gap-2 p-3">
                <div className="min-w-0">
                  <p className="font-medium">{i.nombreCliente ?? "Sin nombre"}</p>
                  <p className="text-xs text-muted-foreground">
                    {NOMBRE_TIPO_INTERES[i.tipo]} · {formatFecha(i.creadoEn)}
                    {i.telefono ? ` · ${formatPhone(i.telefono)}` : ""}
                  </p>
                  {i.detalle && <p className="text-sm">«{i.detalle}»</p>}
                </div>
                {i.conversacionId && (
                  <Button asChild variant="outline" size="sm" className="min-h-10">
                    <Link href={`/conversaciones/${i.conversacionId}`}>
                      <MessageSquare /> Ver conversación
                    </Link>
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </SectionCard>
  );
}
