"use client";

import { Copy, Loader2, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { InfoButton } from "@/components/app/info-button";
import { SectionCard } from "@/components/app/section-card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useApi } from "@/hooks/use-api";
import { apiFetch, ApiError } from "@/lib/api";
import { formatMoney, normalizarMonto } from "@/lib/format";
import type { ProductoBotDetalle, ProductoBotResumen } from "@/types/producto-bot";

import { EditorEntregas, aOpciones, desdeOpciones } from "../../editor-entregas";
import { Campo, descripcionDe } from "./campo";

/** Resumen de lo guardado, para saber si lo editado cambió algo. */
function firma(d: ProductoBotDetalle): string {
  return JSON.stringify([d.envioIncluido, d.costoFleteEstimado, d.entregas, d.logisticaPorPedido, d.bodega]);
}

/** El envío de este producto (ADR-012): incluido en el precio o con opciones propias (envío, retiro, costo y a
 * quién aplica). Se guarda aparte del resto de la ficha, con su propio botón. */
export function SeccionEnvio({ detalle, sinCambiosPendientes, onCambio }: { detalle: ProductoBotDetalle; sinCambiosPendientes: boolean; onCambio: () => void }) {
  const soloLectura = detalle.estado === "archivado";
  const [incluido, setIncluido] = useState(detalle.envioIncluido);
  const [entregas, setEntregas] = useState(() => desdeOpciones(detalle.entregas));
  const [flete, setFlete] = useState(detalle.costoFleteEstimado ?? "");
  const [logistica, setLogistica] = useState(detalle.logisticaPorPedido ?? "");
  const [bodega, setBodega] = useState(detalle.bodega ?? "");
  const [intento, setIntento] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<{ mensaje: string; motivos: string[] } | null>(null);
  const [origen, setOrigen] = useState<string>("");

  const productos = useApi<ProductoBotResumen[]>("/productos-bot");
  const candidatos = (productos.data ?? []).filter((p) => p.sku !== detalle.sku && !p.envioIncluido);

  const { opciones, errores } = aOpciones(entregas);
  const fleteNormalizado = flete.trim() === "" ? null : normalizarMonto(flete, true);
  const errorFlete = incluido && flete.trim() !== "" && fleteNormalizado === null ? "Escribe un monto válido, por ejemplo 4.50." : undefined;
  const logisticaNormalizada = logistica.trim() === "" ? null : normalizarMonto(logistica, true);
  const errorLogistica =
    logistica.trim() !== "" && (logisticaNormalizada === null || Number(logisticaNormalizada) > 100) ? "Escribe un monto entre 0 y 100, por ejemplo 0.74." : undefined;
  const bodegaNormalizada = bodega.trim() || null;
  const errorBodega = bodega.trim().length > 40 ? "Máximo 40 caracteres." : undefined;
  const hayErrores = (!incluido && errores.some(Boolean)) || Boolean(errorFlete) || Boolean(errorLogistica) || Boolean(errorBodega);

  // ¿Lo editado difiere de lo guardado?
  const guardadoComoOpciones = aOpciones(desdeOpciones(detalle.entregas)).opciones;
  const cambioEntregas = !incluido && JSON.stringify(opciones) !== JSON.stringify(guardadoComoOpciones);
  const cambioIncluido = incluido !== detalle.envioIncluido;
  const cambioFlete = incluido && (fleteNormalizado ?? null) !== (detalle.costoFleteEstimado ?? null);
  const cambioLogistica = (logisticaNormalizada ?? null) !== (detalle.logisticaPorPedido ?? null);
  const cambioBodega = bodegaNormalizada !== (detalle.bodega ?? null);
  const hayCambios = cambioEntregas || cambioIncluido || cambioFlete || cambioLogistica || cambioBodega;

  async function guardar() {
    setIntento(true);
    setError(null);
    if (hayErrores) return;
    setGuardando(true);
    const ruta = `/productos-bot/${encodeURIComponent(detalle.sku)}`;
    try {
      if (!incluido) {
        // Primero las opciones y después marcar «cobrar aparte»: así un producto a la venta nunca queda sin envío definido.
        if (cambioEntregas || cambioIncluido) {
          await apiFetch<ProductoBotDetalle>(`${ruta}/entregas`, { method: "PUT", body: JSON.stringify({ entregas: opciones }) });
        }
        if (cambioIncluido) await apiFetch<ProductoBotDetalle>(ruta, { method: "PATCH", body: JSON.stringify({ envioIncluido: false }) });
      } else if (cambioIncluido || cambioFlete) {
        await apiFetch<ProductoBotDetalle>(ruta, {
          method: "PATCH",
          body: JSON.stringify({ ...(cambioIncluido ? { envioIncluido: true } : {}), ...(cambioFlete ? { costoFleteEstimado: fleteNormalizado } : {}) }),
        });
      }
      if (cambioLogistica || cambioBodega) {
        await apiFetch<ProductoBotDetalle>(ruta, {
          method: "PATCH",
          body: JSON.stringify({ ...(cambioLogistica ? { logisticaPorPedido: logisticaNormalizada } : {}), ...(cambioBodega ? { bodega: bodegaNormalizada } : {}) }),
        });
      }
      toast.success("Envío guardado.");
      onCambio();
    } catch (err) {
      setError(err instanceof ApiError ? { mensaje: err.message, motivos: err.bloqueos } : { mensaje: "No se pudo conectar con el servidor.", motivos: [] });
    } finally {
      setGuardando(false);
    }
  }

  async function copiar() {
    if (!origen) return;
    setGuardando(true);
    setError(null);
    try {
      await apiFetch<ProductoBotDetalle>(`/productos-bot/${encodeURIComponent(detalle.sku)}/entregas/copiar`, { method: "POST", body: JSON.stringify({ desdeSku: origen }) });
      if (detalle.envioIncluido) await apiFetch<ProductoBotDetalle>(`/productos-bot/${encodeURIComponent(detalle.sku)}`, { method: "PATCH", body: JSON.stringify({ envioIncluido: false }) });
      toast.success("Opciones de envío copiadas.");
      onCambio();
    } catch (err) {
      setError(err instanceof ApiError ? { mensaje: err.message, motivos: err.bloqueos } : { mensaje: "No se pudo copiar el envío.", motivos: [] });
    } finally {
      setGuardando(false);
    }
  }

  function descartar() {
    setIncluido(detalle.envioIncluido);
    setEntregas(desdeOpciones(detalle.entregas));
    setFlete(detalle.costoFleteEstimado ?? "");
    setLogistica(detalle.logisticaPorPedido ?? "");
    setBodega(detalle.bodega ?? "");
    setIntento(false);
    setError(null);
  }

  return (
    <SectionCard
      titulo="Envío"
      descripcion="Cómo se entrega y cuánto se cobra."
      info={
        <InfoButton titulo="Envío de este producto">
          <p>Aquí defines cómo se entrega <strong>este</strong> producto y cuánto se le cobra al cliente. Cada producto tiene el suyo.</p>
          <p>El envío se guarda aparte del resto de la ficha, con su propio botón «Guardar envío».</p>
          <p>También puedes copiar las opciones de envío de otro producto para no escribirlas de nuevo.</p>
        </InfoButton>
      }
    >
      <div className="space-y-4 p-4 sm:p-5">
        <EditorEntregas
          envioIncluido={incluido}
          onEnvioIncluido={setIncluido}
          entregas={entregas}
          onEntregas={setEntregas}
          errores={intento ? errores : []}
          costoFlete={flete}
          onCostoFlete={setFlete}
          errorFlete={intento ? errorFlete : undefined}
          deshabilitado={soloLectura || guardando}
        />

        <div className="space-y-4 border-t pt-4">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <div className="flex items-center gap-1">
              <h3 className="text-sm font-medium">Lo que te cuesta despachar un pedido</h3>
              <InfoButton titulo="Costo de despacho de este producto">
                <p>Es lo que Rocketfy te descuenta por cada pedido: el envío de Servientrega, su logística (preparar el pedido y la caja) y el IVA.</p>
                <p>Con este número la app calcula tu precio mínimo y la ganancia de cada venta. Al cliente no se le cobra nada extra por esto.</p>
                <p>Los valores generales se cambian en Catálogo → «Ajustes de precios». Aquí solo corriges este producto si es distinto (por ejemplo, si no lleva caja).</p>
              </InfoButton>
            </div>
            <p className="tabular text-sm font-semibold">{formatMoney(detalle.costoLogistico)}</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Campo
              id="logisticaProducto"
              label="Logística de este producto (USD, sin IVA)"
              error={intento ? errorLogistica : undefined}
              ayuda="Vacío = la general de los Ajustes."
              info={
                <InfoButton titulo="Logística de este producto">
                  <p>Lo que Rocketfy cobra por preparar el pedido: el fulfillment ($0,74) y la caja ($1,00) en los pedidos que vimos.</p>
                  <p>Déjalo vacío para usar el valor general. Escribe otro si este producto no lleva caja (por ejemplo, 0.74) o cuesta distinto prepararlo.</p>
                </InfoButton>
              }
            >
              <Input
                id="logisticaProducto"
                inputMode="decimal"
                autoComplete="off"
                value={logistica}
                onChange={(e) => setLogistica(e.target.value)}
                disabled={soloLectura || guardando}
                aria-invalid={Boolean(intento && errorLogistica)}
                aria-describedby={descripcionDe("logisticaProducto", true, intento ? errorLogistica : undefined)}
                className="tabular max-w-40"
              />
            </Campo>
            <Campo
              id="bodegaProducto"
              label="Bodega de Rocketfy"
              error={intento ? errorBodega : undefined}
              ayuda={detalle.bodegaEfectiva === "rocketfy" ? "Vacío = la bodega general de Rocketfy." : detalle.bodegaEfectiva === "propio" ? "Vacío = producto propio, sin bodega de Rocketfy." : `Vacío = se deduce del código: ${detalle.bodegaEfectiva}.`}
              info={
                <InfoButton titulo="Bodega de Rocketfy">
                  <p>Rocketfy separa en dos pedidos los productos que salen de bodegas distintas, y cada pedido paga su propio envío y su logística.</p>
                  <p>La app deduce la bodega del inicio del código del producto (por ejemplo, «2067-…»). Escríbela aquí solo si la deducción está mal.</p>
                  <p>Si un cliente pide productos de dos bodegas, Victoria no crea el pedido: lo pasa a un asesor para que lo registres tú.</p>
                </InfoButton>
              }
            >
              <Input
                id="bodegaProducto"
                autoComplete="off"
                value={bodega}
                onChange={(e) => setBodega(e.target.value)}
                disabled={soloLectura || guardando}
                aria-invalid={Boolean(intento && errorBodega)}
                aria-describedby={descripcionDe("bodegaProducto", true, intento ? errorBodega : undefined)}
                className="max-w-56"
              />
            </Campo>
          </div>
        </div>

        {!soloLectura && !incluido && candidatos.length > 0 && (
          <div className="flex flex-wrap items-end gap-2 border-t pt-4">
            <div className="grid min-w-0 gap-1.5">
              <Label htmlFor="copiar-envio">Copiar el envío de otro producto</Label>
              <Select value={origen} onValueChange={setOrigen} disabled={guardando || hayCambios}>
                <SelectTrigger id="copiar-envio" className="w-full sm:w-72">
                  <SelectValue placeholder="Elige un producto" />
                </SelectTrigger>
                <SelectContent>
                  {candidatos.map((p) => (
                    <SelectItem key={p.sku} value={p.sku}>
                      {p.nombre}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button type="button" variant="outline" size="sm" disabled={!origen || guardando || hayCambios} onClick={() => void copiar()}>
              <Copy /> Copiar
            </Button>
            {hayCambios && <p className="basis-full text-xs text-muted-foreground">Guarda o descarta tus cambios de envío antes de copiar.</p>}
          </div>
        )}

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
            {!sinCambiosPendientes && hayCambios && <p className="mr-auto text-xs text-muted-foreground">El envío se guarda aparte del resto de la ficha.</p>}
            <Button type="button" variant="outline" disabled={!hayCambios || guardando} onClick={descartar}>
              Descartar
            </Button>
            <Button type="button" disabled={!hayCambios || guardando} onClick={() => void guardar()}>
              {guardando ? (
                <>
                  <Loader2 className="animate-spin" /> Guardando…
                </>
              ) : (
                "Guardar envío"
              )}
            </Button>
          </div>
        )}
      </div>
    </SectionCard>
  );
}

export { firma as firmaDelEnvio };
