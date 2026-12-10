"use client";

import { Globe, Loader2, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { InfoAviso, InfoButton } from "@/components/app/info-button";
import { SectionCard } from "@/components/app/section-card";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { apiFetch, ApiError } from "@/lib/api";
import { estadoProductoBotInfo, type EstadoInfo } from "@/lib/estados";
import type { GuardarWebInput, ProductoBotDetalle } from "@/types/producto-bot";

import { Campo, descripcionDe } from "./campo";

/** Mismas reglas que el backend (`routes/publico/slug.py`): minúsculas sin tildes, números y guiones sueltos. */
const PATRON_DIRECCION = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const LARGO_DIRECCION = 80;
const DOMINIO = "azoshopec.com/p/";

/** Si el producto se ve hoy en la web, según lo GUARDADO (no lo que se está editando). */
function visibilidad(d: ProductoBotDetalle): EstadoInfo & { detalle?: string } {
  if (!d.webPublicado) return { label: "No está en la web", variant: "neutral" };
  if (d.estado === "activo") return { label: "En la tienda web", variant: "success" };
  if (d.estado === "agotado") return { label: "En la web como agotado", variant: "warning", detalle: "Se ve con el aviso «Agotado» y sin botón para pedir." };
  return {
    label: "Marcado, pero no se ve",
    variant: "warning",
    detalle: `Mientras esté «${estadoProductoBotInfo(d.estado).label}» no aparece en la web. Se verá cuando esté activo.`,
  };
}

/** «Tienda web» (fase F1 del plan de la tienda nacional): si el producto se muestra en azoshopec.com, con qué dirección y
 * en qué lugar. Se guarda aparte del resto de la ficha, con su propio botón, como el envío. */
export function SeccionWeb({ detalle, sinCambiosPendientes, onCambio }: { detalle: ProductoBotDetalle; sinCambiosPendientes: boolean; onCambio: () => void }) {
  const soloLectura = detalle.estado === "archivado";
  const [publicado, setPublicado] = useState(detalle.webPublicado);
  const [direccion, setDireccion] = useState(detalle.webSlug ?? "");
  const [destacado, setDestacado] = useState(detalle.webDestacado);
  const [orden, setOrden] = useState(detalle.webOrden == null ? "" : String(detalle.webOrden));
  const [intento, setIntento] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<{ mensaje: string; motivos: string[] } | null>(null);

  const direccionLimpia = direccion.trim();
  const errorDireccion =
    direccionLimpia === ""
      ? undefined
      : direccionLimpia.length > LARGO_DIRECCION
        ? `Máximo ${LARGO_DIRECCION} caracteres.`
        : PATRON_DIRECCION.test(direccionLimpia)
          ? undefined
          : "Solo letras minúsculas sin tildes, números y guiones entre palabras (por ejemplo: set-3-en-1).";
  const ordenLimpio = orden.trim();
  const ordenNumero = ordenLimpio === "" ? null : /^\d{1,4}$/.test(ordenLimpio) ? Number(ordenLimpio) : NaN;
  const errorOrden = Number.isNaN(ordenNumero) ? "Escribe un número entero de 0 a 9999, o déjalo vacío." : undefined;
  const tieneFoto = detalle.imagenes.some((i) => i.tipo !== "video");
  const errorFoto = publicado && !tieneFoto ? "Sube al menos una foto en «Fotos», aquí arriba, antes de mostrarlo en la web." : undefined;
  const hayErrores = Boolean(errorDireccion || errorOrden || errorFoto);

  const hayCambios =
    publicado !== detalle.webPublicado ||
    direccionLimpia !== (detalle.webSlug ?? "") ||
    destacado !== detalle.webDestacado ||
    (Number.isNaN(ordenNumero) ? true : ordenNumero !== detalle.webOrden);

  const estadoWeb = visibilidad(detalle);

  async function guardar() {
    setIntento(true);
    setError(null);
    if (hayErrores) return;
    setGuardando(true);
    const cuerpo: GuardarWebInput = { publicado, slug: direccionLimpia || null, destacado, orden: Number.isNaN(ordenNumero) ? null : ordenNumero };
    try {
      await apiFetch<ProductoBotDetalle>(`/productos-bot/${encodeURIComponent(detalle.sku)}/web`, { method: "PUT", body: JSON.stringify(cuerpo) });
      toast.success(publicado && !detalle.webPublicado ? "Marcado para la tienda web." : "Tienda web guardada.");
      onCambio();
    } catch (err) {
      setError(err instanceof ApiError ? { mensaje: err.message, motivos: err.bloqueos } : { mensaje: "No se pudo conectar con el servidor.", motivos: [] });
    } finally {
      setGuardando(false);
    }
  }

  function descartar() {
    setPublicado(detalle.webPublicado);
    setDireccion(detalle.webSlug ?? "");
    setDestacado(detalle.webDestacado);
    setOrden(detalle.webOrden == null ? "" : String(detalle.webOrden));
    setIntento(false);
    setError(null);
  }

  return (
    <SectionCard
      titulo="Tienda web"
      descripcion="Si este producto se muestra en azoshopec.com."
      info={
        <InfoButton titulo="Tienda web">
          <p>
            Con <strong>«Mostrar en la tienda web»</strong> encendido, el producto aparece en azoshopec.com con lo que tiene esta ficha: nombre, precio, descripción,
            variantes, preguntas frecuentes, opciones de envío y fotos. <strong>Nunca</strong> se muestran tu costo, el proveedor ni tus notas internas.
          </p>
          <ul>
            <li>
              <strong>Solo se ve mientras esté «Activo».</strong> Si está agotado se ve con el aviso «Agotado»; si lo pausas, sale de la web.
            </li>
            <li>
              <strong>Dirección:</strong> es el final del enlace del producto. Si la dejas vacía, se arma sola con el nombre. No cambia aunque cambies el nombre, para que
              los enlaces que ya compartiste sigan funcionando.
            </li>
            <li>
              <strong>Pedir por WhatsApp:</strong> el mensaje del cliente lleva la dirección, así Victoria sabe qué producto estaba viendo.
            </li>
            <li>
              <strong>Destacado y orden:</strong> los destacados salen primero en la portada; el orden decide quién va antes (el número menor primero).
            </li>
          </ul>
          <InfoAviso>
            <p>
              Por ahora azoshopec.com sigue mostrando su catálogo antiguo: empieza a leer estos datos cuando se conecte la tienda nueva (fase F2). Puedes ir marcando
              los productos desde ya.
            </p>
          </InfoAviso>
        </InfoButton>
      }
    >
      <div className="space-y-4 p-4 sm:p-5">
        <div className="space-y-1.5">
          <p className="flex flex-wrap items-center gap-2 text-sm">
            <Globe className="size-4 text-muted-foreground" aria-hidden />
            <StatusBadge label={estadoWeb.label} variant={estadoWeb.variant} />
          </p>
          {estadoWeb.detalle && <p className="text-xs text-muted-foreground">{estadoWeb.detalle}</p>}
        </div>

        <div className="flex items-center gap-3">
          <Switch id="web-publicado" checked={publicado} onCheckedChange={setPublicado} disabled={soloLectura || guardando} aria-describedby={errorFoto ? "web-publicado-error" : undefined} />
          <Label htmlFor="web-publicado" className="text-sm font-medium">
            Mostrar en la tienda web
          </Label>
        </div>
        {errorFoto && (
          <p id="web-publicado-error" role="alert" className="-mt-2 text-xs font-medium text-status-danger-ink">
            {errorFoto}
          </p>
        )}

        <Campo
          id="web-direccion"
          label="Dirección en la web"
          opcional
          error={intento ? errorDireccion : undefined}
          ayuda={
            <span className="break-all">
              {DOMINIO}
              <strong className="font-medium text-foreground">{direccionLimpia || "se-arma-sola-con-el-nombre"}</strong>
            </span>
          }
        >
          <Input
            id="web-direccion"
            autoComplete="off"
            autoCapitalize="none"
            spellCheck={false}
            value={direccion}
            onChange={(e) => setDireccion(e.target.value.toLowerCase())}
            disabled={soloLectura || guardando}
            maxLength={LARGO_DIRECCION + 10}
            aria-invalid={Boolean(intento && errorDireccion)}
            aria-describedby={descripcionDe("web-direccion", true, intento ? errorDireccion : undefined)}
            className="max-w-md"
          />
        </Campo>

        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <Switch id="web-destacado" checked={destacado} onCheckedChange={setDestacado} disabled={soloLectura || guardando} />
            <Label htmlFor="web-destacado" className="text-sm font-medium">
              Destacado en la portada
            </Label>
          </div>
          <Campo id="web-orden" label="Orden" opcional error={intento ? errorOrden : undefined} ayuda="El número menor va primero.">
            <Input
              id="web-orden"
              inputMode="numeric"
              autoComplete="off"
              value={orden}
              onChange={(e) => setOrden(e.target.value)}
              disabled={soloLectura || guardando}
              aria-invalid={Boolean(intento && errorOrden)}
              aria-describedby={descripcionDe("web-orden", true, intento ? errorOrden : undefined)}
              className="tabular max-w-28"
            />
          </Campo>
        </div>

        {error && (
          <div role="alert" className="flex items-start gap-2.5 rounded-lg bg-status-danger-soft p-3 text-sm text-status-danger-ink">
            <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
            <div className="min-w-0 space-y-1">
              <p className="font-medium">{error.mensaje}</p>
              {error.motivos.length > 0 && (
                <ul className="list-disc space-y-1 pl-4">
                  {error.motivos.map((m) => (
                    <li key={m}>{m}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {!soloLectura && (
          <div className="flex flex-wrap items-center justify-end gap-2 border-t pt-4">
            {!sinCambiosPendientes && hayCambios && <p className="mr-auto text-xs text-muted-foreground">La tienda web se guarda aparte del resto de la ficha.</p>}
            <Button type="button" variant="outline" disabled={!hayCambios || guardando} onClick={descartar}>
              Descartar
            </Button>
            <Button type="button" disabled={!hayCambios || guardando || Boolean(errorFoto)} onClick={() => void guardar()}>
              {guardando ? (
                <>
                  <Loader2 className="animate-spin" /> Guardando…
                </>
              ) : (
                "Guardar tienda web"
              )}
            </Button>
          </div>
        )}
      </div>
    </SectionCard>
  );
}
