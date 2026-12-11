"use client";

import { ArrowLeft, Ban, Check, Loader2, PackageSearch, Search, TriangleAlert, Undo2 } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/app/empty-state";
import { FilterChips } from "@/components/app/filter-chips";
import { InfoButton } from "@/components/app/info-button";
import { ListSkeleton } from "@/components/app/list-skeleton";
import { PageHeader } from "@/components/app/page-header";
import { useEsDueno } from "@/components/sesion-context";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { useApi } from "@/hooks/use-api";
import { apiFetch, ApiError } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { formatMoney } from "@/lib/format";
import type { ProductoBotDetalle } from "@/types/producto-bot";
import type { ProductoTiendaVieja, ResultadoImportar } from "@/types/tienda-vieja";

import { BUCKET, prepararFoto } from "../producto/[sku]/galeria-fotos";

/** Igual que en la galería de la ficha: máximo de fotos por producto. */
const MAXIMO_FOTOS = 12;

type Filtro = "pendiente" | "importado" | "descartado" | "marca";

function sinTildes(texto: string) {
  return texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

/** Copia las fotos de la tienda vieja al bucket del panel, como si el dueño las subiera desde la ficha: se bajan, se
 * reducen a JPEG y se anotan en la galería. Devuelve cuántas se copiaron; las que fallan se pueden subir a mano. */
async function copiarFotos(sku: string, fotos: string[], avance: (texto: string) => void): Promise<number> {
  if (fotos.length === 0) return 0;
  const ruta = `/productos-bot/${encodeURIComponent(sku)}`;
  const detalle = await apiFetch<ProductoBotDetalle>(ruta);
  const supabase = createClient();
  let copiadas = 0;
  for (const [i, url] of fotos.slice(0, MAXIMO_FOTOS).entries()) {
    avance(`Copiando foto ${i + 1} de ${Math.min(fotos.length, MAXIMO_FOTOS)}…`);
    let rutaStorage: string | null = null;
    try {
      const respuesta = await fetch(url);
      if (!respuesta.ok) throw new Error("La tienda vieja no entregó la foto.");
      const original = await respuesta.blob();
      const foto = await prepararFoto(new File([original], "foto", { type: original.type || "image/jpeg" }));
      rutaStorage = `${detalle.carpetaFotos}/${crypto.randomUUID()}.jpg`;
      const { error } = await supabase.storage.from(BUCKET).upload(rutaStorage, foto, { contentType: "image/jpeg", upsert: false });
      if (error) throw new Error(error.message);
      await apiFetch<ProductoBotDetalle>(`${ruta}/imagenes`, { method: "POST", body: JSON.stringify({ storagePath: rutaStorage }) });
      copiadas += 1;
    } catch {
      if (rutaStorage) void supabase.storage.from(BUCKET).remove([rutaStorage]);
    }
  }
  return copiadas;
}

function Tarjeta({ producto, onCambio }: { producto: ProductoTiendaVieja; onCambio: () => void }) {
  const esDueno = useEsDueno();
  const [trabajando, setTrabajando] = useState<string | null>(null);
  const [confirmo, setConfirmo] = useState(false);
  const [resultado, setResultado] = useState<{ sku: string; copiadas: number; total: number } | null>(null);
  const bloqueado = producto.marca === "bloqueado";
  const revisar = producto.marca === "revisar";
  const idConfirmar = `confirmo-${producto.id}`;

  async function traer() {
    setTrabajando("Creando el producto…");
    try {
      const r = await apiFetch<ResultadoImportar>(`/tienda-vieja/${producto.id}/importar`, {
        method: "POST",
        body: JSON.stringify({ confirmoOriginal: confirmo }),
      });
      const copiadas = await copiarFotos(r.sku, r.fotos, setTrabajando);
      setResultado({ sku: r.sku, copiadas, total: Math.min(r.fotos.length, MAXIMO_FOTOS) });
      toast.success(`«${producto.nombre}» ya está en tu panel como borrador.`);
    } catch (err) {
      toast.error(err instanceof ApiError || err instanceof Error ? err.message : "No se pudo traer el producto.");
      onCambio();
    } finally {
      setTrabajando(null);
    }
  }

  async function cambiar(accion: "descartar" | "recuperar") {
    setTrabajando(accion === "descartar" ? "Descartando…" : "Recuperando…");
    try {
      await apiFetch(`/tienda-vieja/${producto.id}/${accion}`, { method: "POST" });
      onCambio();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo guardar el cambio.");
    } finally {
      setTrabajando(null);
    }
  }

  const fichaHref = (sku: string) => `/catalogo/producto/${encodeURIComponent(sku)}`;
  const traido = resultado?.sku ?? (producto.estado === "importado" ? producto.productoSku : null);

  return (
    <li className="flex gap-3 rounded-xl border bg-card p-3">
      <div className="size-20 shrink-0 overflow-hidden rounded-lg border bg-muted sm:size-24">
        {producto.fotos[0] ? (
          // eslint-disable-next-line @next/next/no-img-element -- la foto viene de la tienda vieja (Supabase público)
          <img src={producto.fotos[0]} alt={`Foto de ${producto.nombre}`} loading="lazy" className="size-full object-cover" />
        ) : (
          <p className="flex size-full items-center justify-center p-1 text-center text-xs text-muted-foreground">Sin foto</p>
        )}
      </div>
      <div className="min-w-0 flex-1 space-y-2">
        <div>
          <p className="font-medium leading-snug">{producto.nombre}</p>
          <p className="text-sm text-muted-foreground">
            {producto.precio ? formatMoney(producto.precio) : "Sin precio"}
            {producto.variantes ? ` · ${producto.variantes}` : ""}
            {producto.categorias.length > 0 ? ` · ${producto.categorias.join(", ")}` : ""}
            {` · ${producto.fotos.length} ${producto.fotos.length === 1 ? "foto" : "fotos"}`}
          </p>
        </div>

        {producto.motivo && producto.estado === "pendiente" && (
          <p className={`flex items-start gap-1.5 rounded-md px-2 py-1.5 text-sm ${bloqueado ? "bg-status-danger-soft text-status-danger-ink" : "bg-status-warning-soft text-status-warning-ink"}`}>
            {bloqueado ? <Ban className="mt-0.5 size-4 shrink-0" aria-hidden /> : <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />}
            <span>{producto.motivo}</span>
          </p>
        )}

        {traido ? (
          <div className="space-y-1 text-sm">
            <p className="flex items-center gap-1.5 text-status-success-ink">
              <Check className="size-4" aria-hidden /> En tu panel como borrador
              {resultado && resultado.total > 0 && ` (${resultado.copiadas} de ${resultado.total} fotos copiadas)`}
            </p>
            {resultado && resultado.copiadas < resultado.total && (
              <p className="text-muted-foreground">Las fotos que no se copiaron, súbelas a mano en la ficha.</p>
            )}
            <Button asChild variant="outline" size="sm">
              <Link href={fichaHref(traido)}>Abrir la ficha: pon costo, stock y entregas</Link>
            </Button>
          </div>
        ) : producto.estado === "importado" ? (
          <p className="text-sm text-muted-foreground">Se trajo al panel y después se borró de allí.</p>
        ) : producto.estado === "descartado" ? (
          <Button variant="outline" size="sm" disabled={!esDueno || !!trabajando} onClick={() => cambiar("recuperar")}>
            {trabajando ? <Loader2 className="animate-spin" /> : <Undo2 />} Recuperar
          </Button>
        ) : (
          <div className="space-y-2">
            {revisar && (
              <label htmlFor={idConfirmar} className="flex min-h-11 cursor-pointer items-start gap-2 rounded-lg border bg-card p-2.5 text-sm">
                <Checkbox id={idConfirmar} checked={confirmo} onCheckedChange={(v) => setConfirmo(v === true)} className="mt-0.5" />
                <span>Es original y las fotos son mías o del proveedor.</span>
              </label>
            )}
            <div className="flex flex-wrap gap-2">
              <Button size="sm" disabled={!esDueno || bloqueado || !producto.precio || (revisar && !confirmo) || !!trabajando} onClick={traer}>
                {trabajando ? <Loader2 className="animate-spin" /> : <PackageSearch />} {trabajando ?? "Traer al panel"}
              </Button>
              <Button variant="ghost" size="sm" disabled={!esDueno || !!trabajando} onClick={() => cambiar("descartar")}>
                Descartar
              </Button>
            </div>
          </div>
        )}
      </div>
    </li>
  );
}

export default function TiendaViejaPage() {
  const { data, error, cargando, recargar } = useApi<ProductoTiendaVieja[]>("/tienda-vieja");
  const [filtro, setFiltro] = useState<Filtro>("pendiente");
  const [busqueda, setBusqueda] = useState("");

  const conteos = useMemo(() => {
    const lista = data ?? [];
    return {
      pendiente: lista.filter((p) => p.estado === "pendiente" && p.marca !== "bloqueado").length,
      marca: lista.filter((p) => p.estado === "pendiente" && p.marca === "bloqueado").length,
      importado: lista.filter((p) => p.estado === "importado").length,
      descartado: lista.filter((p) => p.estado === "descartado").length,
    };
  }, [data]);

  const visibles = useMemo(() => {
    const q = sinTildes(busqueda.trim());
    return (data ?? []).filter((p) => {
      const enFiltro =
        filtro === "marca"
          ? p.estado === "pendiente" && p.marca === "bloqueado"
          : filtro === "pendiente"
            ? p.estado === "pendiente" && p.marca !== "bloqueado"
            : p.estado === filtro;
      return enFiltro && (!q || sinTildes(p.nombre).includes(q));
    });
  }, [data, filtro, busqueda]);

  return (
    <div className="space-y-4">
      <Button asChild variant="ghost" size="sm" className="-ml-2">
        <Link href="/catalogo?tab=mis-productos">
          <ArrowLeft /> Mis productos
        </Link>
      </Button>
      <PageHeader
        title="Traer de la tienda vieja"
        description="Elige qué productos de la tienda anterior pasan a tu panel. Entran como borrador: nadie los ve hasta que los publiques."
        info={
          <InfoButton titulo="¿Cómo funciona?">
            <p>
              Al traer un producto se crea como <strong>producto propio en borrador</strong>, con su nombre, descripción, precio,
              tallas o variantes y sus fotos. Después, en su ficha, pon cuánto te cuesta, cuántas unidades tienes y cómo lo
              entregas, y publícalo. Para que salga en azoshopec.com, enciende «Mostrar en la tienda web».
            </p>
            <p>
              El stock de la tienda vieja no era real, por eso entra en 0. Los productos con nombre de una marca de terceros o
              que se anuncian como réplica no se pueden traer. La tienda vieja se apaga más adelante: lo que no traigas se pierde
              entonces.
            </p>
          </InfoButton>
        }
      />

      <div className="relative max-w-md">
        <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
        <Input
          type="search"
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          placeholder="Buscar por nombre"
          aria-label="Buscar en la tienda vieja"
          className="pl-9"
        />
      </div>

      <FilterChips
        label="Qué productos ver"
        value={filtro}
        onChange={(v) => setFiltro(v as Filtro)}
        chips={[
          { value: "pendiente", label: "Por revisar", count: conteos.pendiente },
          { value: "importado", label: "Ya traídos", count: conteos.importado },
          { value: "descartado", label: "Descartados", count: conteos.descartado },
          { value: "marca", label: "De marca (no pasan)", count: conteos.marca, tone: "danger" },
        ]}
      />

      {cargando && !data ? (
        <ListSkeleton />
      ) : error ? (
        <EmptyState
          icon={TriangleAlert}
          tone="danger"
          title="No se pudo cargar la tienda vieja"
          description={error}
          action={<Button variant="outline" onClick={recargar}>Reintentar</Button>}
        />
      ) : (data ?? []).length === 0 ? (
        <EmptyState icon={PackageSearch} title="Todavía no hay productos copiados" description="La copia del catálogo de la tienda vieja aún no se cargó." />
      ) : visibles.length === 0 ? (
        <EmptyState icon={PackageSearch} title="Nada por aquí" description={busqueda ? "Ningún producto coincide con la búsqueda." : "No hay productos en este grupo."} />
      ) : (
        <ul className="grid gap-3 lg:grid-cols-2">
          {visibles.map((p) => (
            <Tarjeta key={p.id} producto={p} onCambio={recargar} />
          ))}
        </ul>
      )}
    </div>
  );
}
