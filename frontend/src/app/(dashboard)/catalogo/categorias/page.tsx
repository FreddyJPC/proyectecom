"use client";

import { ArrowLeft, FolderOpen, Loader2, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/app/empty-state";
import { InfoButton } from "@/components/app/info-button";
import { ListSkeleton } from "@/components/app/list-skeleton";
import { PageHeader } from "@/components/app/page-header";
import { useEsDueno } from "@/components/sesion-context";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { useApi } from "@/hooks/use-api";
import { apiFetch, ApiError } from "@/lib/api";
import type { Categoria } from "@/types/producto-bot";

/** Mismas reglas que el backend (`routes/publico/slug.py`). */
const PATRON_DIRECCION = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const LARGO_DIRECCION = 80;
const LARGO_NOMBRE = 60;

function errorDeDireccion(valor: string): string | undefined {
  if (valor === "") return "Escribe una dirección (por ejemplo: cocina).";
  if (valor.length > LARGO_DIRECCION) return `Máximo ${LARGO_DIRECCION} caracteres.`;
  return PATRON_DIRECCION.test(valor) ? undefined : "Solo letras minúsculas sin tildes, números y guiones entre palabras (por ejemplo: cocina).";
}

function errorDeOrden(valor: string): string | undefined {
  return valor === "" || /^\d{1,4}$/.test(valor) ? undefined : "Escribe un número entero de 0 a 9999, o déjalo vacío.";
}

/** Si la categoría se ve hoy en la tienda, según lo GUARDADO. */
function estadoEnLaWeb(c: Categoria) {
  if (!c.activo) return { label: "Desactivada", variant: "neutral" as const };
  if (!c.webVisible) return { label: "Oculta en la web", variant: "neutral" as const };
  if (!c.slug) return { label: "Sin dirección", variant: "warning" as const };
  return { label: "Visible en la web", variant: "success" as const };
}

function FilaCategoria({ categoria, puedeEditar, onCambio }: { categoria: Categoria; puedeEditar: boolean; onCambio: () => void }) {
  const [nombre, setNombre] = useState(categoria.nombre);
  const [direccion, setDireccion] = useState(categoria.slug ?? "");
  const [visible, setVisible] = useState(categoria.webVisible ?? true);
  const [activa, setActiva] = useState(categoria.activo);
  const [orden, setOrden] = useState(categoria.orden == null ? "" : String(categoria.orden));
  const [intento, setIntento] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const id = `categoria-${categoria.id}`;
  const nombreLimpio = nombre.trim();
  const direccionLimpia = direccion.trim();
  const ordenLimpio = orden.trim();
  const errores = {
    nombre: nombreLimpio === "" ? "Escribe un nombre." : undefined,
    direccion: errorDeDireccion(direccionLimpia),
    orden: errorDeOrden(ordenLimpio),
  };
  const hayErrores = Boolean(errores.nombre || errores.direccion || errores.orden);
  const ordenGuardado = categoria.orden == null ? "" : String(categoria.orden);
  const hayCambios =
    nombreLimpio !== categoria.nombre ||
    direccionLimpia !== (categoria.slug ?? "") ||
    visible !== (categoria.webVisible ?? true) ||
    activa !== categoria.activo ||
    ordenLimpio !== ordenGuardado;
  const deshabilitado = !puedeEditar || guardando;
  const estado = estadoEnLaWeb(categoria);

  async function guardar() {
    setIntento(true);
    setError(null);
    if (hayErrores) return;
    setGuardando(true);
    // Solo lo que cambió: así un cambio de nombre no toca la dirección (los enlaces que circulan siguen sirviendo).
    const cuerpo: Record<string, unknown> = {};
    if (nombreLimpio !== categoria.nombre) cuerpo.nombre = nombreLimpio;
    if (direccionLimpia !== (categoria.slug ?? "")) cuerpo.slug = direccionLimpia;
    if (visible !== (categoria.webVisible ?? true)) cuerpo.webVisible = visible;
    if (activa !== categoria.activo) cuerpo.activo = activa;
    if (ordenLimpio !== ordenGuardado) cuerpo.orden = ordenLimpio === "" ? null : Number(ordenLimpio);
    try {
      await apiFetch<Categoria>(`/categorias-producto/${categoria.id}`, { method: "PATCH", body: JSON.stringify(cuerpo) });
      toast.success(`«${nombreLimpio}» guardada.`);
      setIntento(false);
      onCambio();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo conectar con el servidor.");
    } finally {
      setGuardando(false);
    }
  }

  function descartar() {
    setNombre(categoria.nombre);
    setDireccion(categoria.slug ?? "");
    setVisible(categoria.webVisible ?? true);
    setActiva(categoria.activo);
    setOrden(ordenGuardado);
    setIntento(false);
    setError(null);
  }

  const mostrar = (campo: keyof typeof errores) => (intento ? errores[campo] : undefined);

  return (
    <li className="space-y-3 rounded-xl border bg-card p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold">{categoria.nombre}</h2>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground tabular">
            {categoria.productos === 1 ? "1 producto" : `${categoria.productos} productos`}
          </span>
          <StatusBadge label={estado.label} variant={estado.variant} />
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor={`${id}-nombre`}>Nombre</Label>
          <Input
            id={`${id}-nombre`}
            value={nombre}
            maxLength={LARGO_NOMBRE}
            onChange={(e) => setNombre(e.target.value)}
            disabled={deshabilitado}
            aria-invalid={Boolean(mostrar("nombre"))}
            aria-describedby={mostrar("nombre") ? `${id}-nombre-error` : undefined}
          />
          {mostrar("nombre") && (
            <p id={`${id}-nombre-error`} className="text-xs font-medium text-status-danger-ink">
              {mostrar("nombre")}
            </p>
          )}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor={`${id}-direccion`}>Dirección en la web</Label>
          <Input
            id={`${id}-direccion`}
            value={direccion}
            autoComplete="off"
            autoCapitalize="none"
            spellCheck={false}
            maxLength={LARGO_DIRECCION + 10}
            onChange={(e) => setDireccion(e.target.value.toLowerCase())}
            disabled={deshabilitado}
            aria-invalid={Boolean(mostrar("direccion"))}
            aria-describedby={`${id}-direccion-ayuda${mostrar("direccion") ? ` ${id}-direccion-error` : ""}`}
          />
          <p id={`${id}-direccion-ayuda`} className="break-all text-xs text-muted-foreground">
            azoshopec.com/tienda?categoria=<strong className="font-medium text-foreground">{direccionLimpia || "…"}</strong>
          </p>
          {mostrar("direccion") && (
            <p id={`${id}-direccion-error`} className="text-xs font-medium text-status-danger-ink">
              {mostrar("direccion")}
            </p>
          )}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor={`${id}-orden`}>Orden en la web (opcional)</Label>
          <Input
            id={`${id}-orden`}
            inputMode="numeric"
            autoComplete="off"
            value={orden}
            onChange={(e) => setOrden(e.target.value)}
            disabled={deshabilitado}
            className="tabular max-w-28"
            aria-invalid={Boolean(mostrar("orden"))}
            aria-describedby={`${id}-orden-ayuda${mostrar("orden") ? ` ${id}-orden-error` : ""}`}
          />
          <p id={`${id}-orden-ayuda`} className="text-xs text-muted-foreground">
            El número menor va primero. Sin número, van al final por nombre.
          </p>
          {mostrar("orden") && (
            <p id={`${id}-orden-error`} className="text-xs font-medium text-status-danger-ink">
              {mostrar("orden")}
            </p>
          )}
        </div>
        <div className="space-y-3 sm:pt-6">
          <div className="flex min-h-11 items-center gap-3">
            <Switch id={`${id}-visible`} checked={visible} onCheckedChange={setVisible} disabled={deshabilitado} />
            <Label htmlFor={`${id}-visible`}>Visible en la tienda web</Label>
          </div>
          <div className="flex min-h-11 items-center gap-3">
            <Switch id={`${id}-activa`} checked={activa} onCheckedChange={setActiva} disabled={deshabilitado} />
            <Label htmlFor={`${id}-activa`}>Activa (se puede elegir en los productos)</Label>
          </div>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2.5 rounded-lg bg-status-danger-soft p-3 text-sm text-status-danger-ink">
          <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
          <p className="font-medium">{error}</p>
        </div>
      )}

      {puedeEditar && hayCambios && (
        <div className="flex flex-wrap justify-end gap-2 border-t pt-3">
          <Button type="button" variant="outline" disabled={guardando} onClick={descartar}>
            Descartar
          </Button>
          <Button type="button" disabled={guardando} onClick={() => void guardar()}>
            {guardando ? (
              <>
                <Loader2 className="animate-spin" /> Guardando…
              </>
            ) : (
              "Guardar"
            )}
          </Button>
        </div>
      )}
    </li>
  );
}

/** Categorías de productos y cómo se ven en la tienda web (pendiente #106 a): nombre, dirección, si se ven y su orden. */
export default function CategoriasPage() {
  const esDueno = useEsDueno();
  const { data, error, cargando, recargar } = useApi<Categoria[]>("/categorias-producto?incluirInactivas=true");
  const categorias = [...(data ?? [])].sort(
    (a, b) => Number(b.activo) - Number(a.activo) || (a.orden ?? 10000) - (b.orden ?? 10000) || a.nombre.localeCompare(b.nombre, "es"),
  );

  return (
    <div className="space-y-4">
      <Button asChild variant="ghost" size="sm" className="-ml-2">
        <Link href="/catalogo?tab=mis-productos">
          <ArrowLeft /> Mis productos
        </Link>
      </Button>
      <PageHeader
        title="Categorías"
        description="Cómo se agrupan tus productos y cómo se ven en azoshopec.com."
        info={
          <InfoButton titulo="¿Para qué sirve?">
            <p>
              En la tienda web, cada categoría con productos publicados sale en la portada y en el catálogo. Aquí decides su{" "}
              <strong>dirección</strong> (el final del enlace), si se <strong>ve</strong> en la web y en qué <strong>orden</strong>.
            </p>
            <p>
              Cambiar el nombre no cambia la dirección, para que los enlaces que ya compartiste sigan sirviendo. Si cambias la
              dirección, los enlaces viejos a esa categoría llevan al catálogo completo.
            </p>
            <p>
              Una categoría <strong>desactivada</strong> ya no aparece al elegir la categoría de un producto ni en la web; los
              productos que la tenían no cambian.
            </p>
          </InfoButton>
        }
      />

      {!esDueno && (
        <p className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">Solo el dueño puede cambiar las categorías.</p>
      )}

      {cargando && !data ? (
        <ListSkeleton />
      ) : error ? (
        <EmptyState
          icon={TriangleAlert}
          tone="danger"
          title="No se pudieron cargar las categorías"
          description={error}
          action={
            <Button variant="outline" onClick={() => recargar()}>
              Reintentar
            </Button>
          }
        />
      ) : categorias.length === 0 ? (
        <EmptyState
          icon={FolderOpen}
          title="Aún no tienes categorías"
          description="Se crean desde la ficha de un producto, en «Categoría»."
        />
      ) : (
        <ul className="space-y-3">
          {categorias.map((c) => (
            <FilaCategoria
              key={`${c.id}-${c.nombre}-${c.slug}-${c.webVisible}-${c.activo}-${c.orden}`}
              categoria={c}
              puedeEditar={esDueno}
              onCambio={() => recargar()}
            />
          ))}
        </ul>
      )}
    </div>
  );
}
