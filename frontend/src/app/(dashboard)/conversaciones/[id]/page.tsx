"use client";

import { Banknote, Bot, CircleSlash, Clock, Info, Loader2, MapPin, NotebookPen, Package, PackageCheck, PencilLine, Play, SendHorizontal, TriangleAlert, UserRound } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { toast } from "sonner";

import { AvatarInitials } from "@/components/app/avatar-initials";
import { EmptyState } from "@/components/app/empty-state";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { useApi } from "@/hooks/use-api";
import { apiFetch, ApiError } from "@/lib/api";
import { estadoConversacionInfo } from "@/lib/estados";
import { lineaDeCanal, nombreCanal, nombreDeCliente } from "@/lib/canales";
import { etiquetaDia, formatFechaHora, formatHora, formatMoney, formatPhone, tiempoRestante } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { ConversacionDetalleCompleto, LeadConversacion, MensajeConversacion } from "@/types/conversacion";

import { ArchivoDelMensaje } from "./archivo-del-mensaje";
import { AsistenteConversacion } from "./asistente-conversacion";
import { ContinuarVentaDialog } from "./continuar-venta-dialog";
import { DatosEnvioDialog } from "./datos-envio-dialog";
import { PedidoRocketfyDialog } from "./pedido-rocketfy-dialog";
import { EnviarArchivoDialog } from "./enviar-archivo-dialog";
import { EnviarMaterialDialog } from "./enviar-material-dialog";
import { FijarConversacion } from "./fijar-conversacion";
import { OrigenCliente } from "./origen-cliente";

const REFRESCO_MS = 15_000;

function Dato({ label, children }: { label: string; children?: ReactNode }) {
  const vacio = children === undefined || children === null || children === "";
  return (
    <div className="space-y-0.5">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className={cn("text-sm", vacio && "text-muted-foreground italic")}>{vacio ? "Sin definir aún" : children}</dd>
    </div>
  );
}

/** Lo que el dueño le dejó dicho a Victoria desde el panel (el cliente nunca lo ve): se muestra como una nota corta, no como el texto interno. */
function NotaDelSistema({ m }: { m: MensajeConversacion }) {
  const confirmoElPago = m.contenido.includes("CONFIRMÓ");
  const indicacion = /\[Indicación del dueño para ti: ([\s\S]*?)\]\s*$/.exec(m.contenido)?.[1]?.trim();
  return (
    <div className="flex flex-col items-center gap-0.5 py-1 text-center">
      <span className="flex items-center gap-1.5 rounded-full bg-muted px-3 py-1 text-xs text-muted-foreground">
        <Bot className="size-3" aria-hidden />
        {confirmoElPago ? "Confirmaste el pago y Victoria continúa con el pedido" : "Le devolviste la conversación a Victoria para que continúe"}
        <span className="tabular shrink-0 whitespace-nowrap opacity-80">· {formatHora(m.creadoEn)}</span>
      </span>
      {indicacion && <span className="max-w-xs text-xs text-muted-foreground">Tu indicación: «{indicacion}»</span>}
    </div>
  );
}

// Un enlace dentro del texto (p. ej. «[Ubicación compartida — https://maps.google.com/?q=…]»). Se corta antes de un «]» o de
// la puntuación final, para que no se lleve el cierre del corchete ni el punto de la frase.
const ENLACE = /(https?:\/\/[^\s\]]+[^\s\].,;:!?)])/g;

const esMapa = (url: string) => url.includes("maps.google.");

/** El texto del mensaje con sus enlaces tocables (se abren en otra pestaña; una ubicación abre Google Maps). */
function TextoConEnlaces({ texto }: { texto: string }) {
  const partes = texto.split(ENLACE);
  return (
    <>
      {partes.map((parte, i) =>
        i % 2 === 1 ? (
          <a key={i} href={parte} target="_blank" rel="noopener noreferrer" className={cn("underline underline-offset-2", !esMapa(parte) && "break-all")}>
            {esMapa(parte) ? "Abrir en Google Maps" : parte}
          </a>
        ) : (
          parte
        ),
      )}
    </>
  );
}

/** La foto o el video del catálogo que se le ENVIÓ al cliente (enlace público del bucket): se ve directo en la burbuja.
 * Tocarlo abre el archivo completo en otra pestaña. */
function MaterialEnviado({ url, tipo }: { url: string; tipo: string }) {
  const [falla, setFalla] = useState(false);
  if (falla) return <span className="mt-1 block text-xs not-italic opacity-80">No se pudo mostrar el archivo.</span>;
  if (tipo === "video") {
    return (
      <video
        src={url}
        controls
        playsInline
        preload="metadata"
        aria-label="Video enviado al cliente"
        onError={() => setFalla(true)}
        className="mt-2 max-h-72 w-full rounded-lg bg-black object-contain not-italic"
      />
    );
  }
  return (
    <a href={url} target="_blank" rel="noopener noreferrer" className="mt-2 block rounded-lg outline-none focus-visible:ring-3 focus-visible:ring-ring/50">
      {/* eslint-disable-next-line @next/next/no-img-element -- la foto viene del bucket público de Supabase */}
      <img src={url} alt="Foto enviada al cliente" loading="lazy" onError={() => setFalla(true)} className="max-h-72 w-full rounded-lg bg-card object-contain" />
    </a>
  );
}

function Burbuja({ m, mostrarAutor, conversacionId, nombreBot = "Victoria" }: { m: MensajeConversacion; mostrarAutor: boolean; conversacionId: string; nombreBot?: string }) {
  if (m.rol === "sistema") return <NotaDelSistema m={m} />;
  const esCliente = m.rol === "cliente";
  const esBot = m.rol === "bot";
  const esMedia = m.tipo !== "texto" || /^\[.*\]$/.test(m.contenido);

  return (
    <div className={cn("flex flex-col gap-1", esCliente ? "items-start" : "items-end")}>
      {mostrarAutor && (
        <span className="flex items-center gap-1 px-1 text-xs text-muted-foreground">
          {esBot && <Bot className="size-3" aria-hidden />}
          {esCliente ? "Cliente" : esBot ? nombreBot : "Tú"}
        </span>
      )}
      <div
        className={cn(
          "max-w-[86%] rounded-2xl px-3.5 py-2 text-[0.9375rem] leading-relaxed whitespace-pre-wrap shadow-card sm:max-w-md lg:max-w-lg",
          esCliente && "rounded-tl-md border bg-card",
          esBot && "rounded-tr-md bg-accent text-accent-foreground",
          !esCliente && !esBot && "rounded-tr-md bg-primary text-primary-foreground",
          esMedia && "italic opacity-90",
        )}
      >
        <TextoConEnlaces texto={m.contenido} />
        {m.mediaUrl && <MaterialEnviado url={m.mediaUrl} tipo={m.tipo} />}
        {m.tieneArchivo && <ArchivoDelMensaje conversacionId={conversacionId} mensajeId={m.id} tipo={m.tipo} deCliente={esCliente} nombreArchivo={m.nombreArchivo} />}
        {m.analisis && (
          <span className="mt-1.5 block text-xs not-italic leading-snug text-muted-foreground">
            {m.tipo === "audio" ? "Lo que dice: " : "Lo que se entendió: "}
            {m.analisis}
          </span>
        )}
        <span
          className={cn(
            "tabular mt-0.5 block text-right text-[0.65rem] leading-none",
            esCliente ? "text-muted-foreground" : esBot ? "text-accent-foreground/80" : "text-primary-foreground/85",
          )}
        >
          {formatHora(m.creadoEn)}
        </span>
      </div>
    </div>
  );
}

function PanelDatos({
  lead,
  conversacion,
  nota,
  onNota,
  onGuardarNota,
  guardandoNota,
  notaCambiada,
  telefono,
  onDatosGuardados,
}: {
  onDatosGuardados: () => void;
  lead: LeadConversacion | null;
  conversacion: ConversacionDetalleCompleto["conversacion"];
  nota: string;
  onNota: (v: string) => void;
  onGuardarNota: () => void;
  guardandoNota: boolean;
  notaCambiada: boolean;
  telefono: string | null;
}) {
  const puedeCrearPedido = Boolean(lead?.nombreCliente && lead?.direccion && lead?.productoNombre) && lead?.estado !== "despachado" && lead?.estado !== "cancelado";

  const paramsPedido = new URLSearchParams();
  if (lead?.nombreCliente) paramsPedido.set("nombreCliente", lead.nombreCliente);
  if (telefono) paramsPedido.set("telefono", telefono);
  if (lead?.direccion) paramsPedido.set("direccion", lead.direccion);
  if (lead?.canton) paramsPedido.set("canton", lead.canton);
  if (lead?.provincia) paramsPedido.set("provincia", lead.provincia);
  if (lead?.productoSku) paramsPedido.set("productoSku", lead.productoSku);
  if (lead?.productoNombre) paramsPedido.set("productoNombre", lead.productoNombre);
  if (lead?.total) paramsPedido.set("total", lead.total);
  if (lead?.referencia) paramsPedido.set("direccion2", lead.referencia);
  if (lead?.indicacionesEntrega) paramsPedido.set("observaciones", lead.indicacionesEntrega);
  // El pedido manual queda unido a esta venta: Victoria ya no podrá crear otro (evita duplicados).
  paramsPedido.set("conversacionId", String(conversacion.id));
  const puedeEditarEnvio = Boolean(lead) && !["despachado", "por_gestionar", "cancelado"].includes(lead?.estado ?? "");
  const agenciaPendiente = lead?.tipoEntrega === "agencia" && !lead?.agenciaDefinidaEn;

  // Módulo «Inmuebles»: una conversación de propiedades no tiene envío ni compra (no es una venta de la tienda).
  const esInmuebles = conversacion.asistente === "inmuebles";

  return (
    // Orden por uso (entrada 0.0.182): lo que se mira y se toca casi siempre (la compra y el envío) arriba; lo que se consulta de
    // vez en cuando (origen, quién atiende) al final. El primer bloque no lleva la línea divisoria de arriba.
    <div className="flex flex-col gap-6 p-4 [&>*:first-child]:border-t-0 [&>*:first-child]:pt-0">
      {!esInmuebles && (
      <section aria-labelledby="t-pedido" className="space-y-3 border-t pt-5">
        <h2 id="t-pedido" className="flex items-center gap-2 text-sm font-semibold">
          <Package className="size-4 text-muted-foreground" aria-hidden /> Compra
        </h2>
        {/* Entrada 0.0.183: productos de bodegas distintas = varios pedidos en Rocketfy. Victoria no crea ninguno: lo hace el dueño. */}
        {(lead?.pedidosRocketfy ?? 1) > 1 && lead?.idPedidoRocketfy == null && (
          <div role="status" className="space-y-1 rounded-lg bg-status-warning-soft p-3 text-sm text-status-warning-ink">
            <p className="flex items-start gap-2 font-medium">
              <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden /> Salen de {lead?.pedidosRocketfy} bodegas distintas
            </p>
            <p>Rocketfy los separa en {lead?.pedidosRocketfy} pedidos. Créalos en Rocketfy, une el primero con «Ya hice el pedido en Rocketfy» y los demás con «Unir otro pedido de esta venta».</p>
          </div>
        )}
        <dl className="space-y-3">
          <Dato label="Producto">{lead?.productoNombre}</Dato>
          {lead?.productoVariante && <Dato label="Variante">{lead.productoVariante}</Dato>}
          <Dato label="Total">{lead?.total ? <span className="tabular font-semibold">{formatMoney(lead.total)}</span> : undefined}</Dato>
          <Dato label="Método de pago">{lead?.metodoPago}</Dato>
          <Dato label="Estado del lead">{lead?.estado?.replace(/_/g, " ")}</Dato>
        </dl>

        {lead?.idPedidoRocketfy && lead?.idPedidoLocal && (
          <Button variant="outline" asChild className="w-full">
            <Link href={`/pedidos/${lead.idPedidoLocal}`}>Ver pedido #{lead.idPedidoLocal}</Link>
          </Button>
        )}
        {puedeCrearPedido && (
          <Button asChild className="w-full">
            <Link href={`/pedidos/nuevo?${paramsPedido.toString()}`}>Crear pedido con estos datos</Link>
          </Button>
        )}
        {/* El dueño creó el pedido a mano en el panel de Rocketfy: se une a esta venta para que no se cree otro (pendiente #89). */}
        {puedeEditarEnvio && (
          <PedidoRocketfyDialog
            conversacionId={String(conversacion.id)}
            onListo={onDatosGuardados}
            trigger={
              <Button variant="outline" className="w-full">
                <PackageCheck /> Ya hice el pedido en Rocketfy
              </Button>
            }
          />
        )}
      </section>
      )}
      {!esInmuebles && (
      <section aria-labelledby="t-envio" className="space-y-3 border-t pt-5">
        <h2 id="t-envio" className="flex items-center gap-2 text-sm font-semibold">
          <MapPin className="size-4 text-muted-foreground" aria-hidden /> Envío
        </h2>
        {agenciaPendiente && (
          <div role="status" className="space-y-1 rounded-lg bg-status-warning-soft p-3 text-sm text-status-warning-ink">
            <p className="flex items-start gap-2 font-medium">
              <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden /> Falta definir la agencia
            </p>
            <p>El cliente dijo: «{lead?.agenciaIndicada || "no dijo cuál"}». Acuerda la agencia con él, escríbela en «Datos de envío» y pulsa «Que Victoria continúe».</p>
          </div>
        )}
        <dl className="space-y-3">
          <Dato label="Entrega">{lead?.tipoEntrega === "agencia" ? "Retiro en agencia de Servientrega" : lead?.tipoEntrega === "domicilio" ? "A domicilio" : undefined}</Dato>
          <Dato label={lead?.tipoEntrega === "agencia" ? "Agencia" : "Dirección"}>{agenciaPendiente ? undefined : lead?.direccion}</Dato>
          {lead?.referencia && <Dato label="Referencia">{lead.referencia}</Dato>}
          {lead?.indicacionesEntrega && <Dato label="Indicaciones al repartidor">{lead.indicacionesEntrega}</Dato>}
          {lead?.ubicacionCompartida && (
            <Dato label="Ubicación que compartió">
              <a href={lead.ubicacionCompartida} target="_blank" rel="noreferrer" className="text-primary underline-offset-2 hover:underline">
                Ver en el mapa
              </a>
            </Dato>
          )}
        </dl>
        {puedeEditarEnvio && lead && (
          <DatosEnvioDialog
            conversacionId={String(conversacion.id)}
            lead={lead}
            onGuardado={onDatosGuardados}
            trigger={
              <Button type="button" variant={agenciaPendiente ? "default" : "outline"} className="w-full">
                <PencilLine /> {agenciaPendiente ? "Definir la agencia" : "Editar datos de envío"}
              </Button>
            }
          />
        )}
        {/* Rocketfy separó la venta en varios pedidos (productos de proveedores distintos): se unen a la MISMA venta. */}
        {lead?.estado === "despachado" && lead?.idPedidoRocketfy && (
          <PedidoRocketfyDialog
            adicional
            conversacionId={String(conversacion.id)}
            onListo={onDatosGuardados}
            trigger={
              <Button variant="outline" className="w-full">
                <PackageCheck /> Unir otro pedido de esta venta
              </Button>
            }
          />
        )}
      </section>
      )}
      <section aria-labelledby="t-cliente" className="space-y-3 border-t pt-5">
        <h2 id="t-cliente" className="flex items-center gap-2 text-sm font-semibold">
          <UserRound className="size-4 text-muted-foreground" aria-hidden /> Cliente
        </h2>
        <dl className="space-y-3">
          <Dato label="Nombre">{lead?.nombreCliente ?? (esInmuebles ? conversacion.nombre : undefined)}</Dato>
          <Dato label="Canal">{nombreCanal(conversacion.canal)}</Dato>
          <Dato label="Teléfono">
            {telefono ? (
              <a href={`tel:+${telefono}`} className="tabular text-primary underline-offset-2 hover:underline">
                {formatPhone(telefono)}
              </a>
            ) : null}
          </Dato>
          <Dato label="Ciudad y provincia">{[lead?.canton, lead?.provincia].filter(Boolean).join(", ")}</Dato>
          {!esInmuebles && (
            <>
              <Dato label="Cédula">{lead?.cedula ? <span className="tabular">{lead.cedula}</span> : undefined}</Dato>
              <Dato label="Celular de contacto">
                {lead?.telefonoContacto ? (
                  <a href={`tel:${lead.telefonoContacto}`} className="tabular text-primary underline-offset-2 hover:underline">
                    {lead.telefonoContacto}
                  </a>
                ) : undefined}
              </Dato>
              {lead?.correo && <Dato label="Correo">{lead.correo}</Dato>}
            </>
          )}
        </dl>
      </section>
      <section aria-labelledby="t-notas" className="space-y-3 border-t pt-5">
        <h2 id="t-notas" className="flex items-center gap-2 text-sm font-semibold">
          <NotebookPen className="size-4 text-muted-foreground" aria-hidden /> Notas internas
        </h2>
        <p className="text-xs text-muted-foreground">Privadas: nunca se le muestran al cliente ni a Victoria.</p>
        <Textarea value={nota} onChange={(e) => onNota(e.target.value)} rows={4} aria-label="Notas internas" placeholder="Escribe aquí lo que debas recordar de este cliente…" />
        <Button size="sm" variant={notaCambiada ? "default" : "outline"} onClick={onGuardarNota} disabled={guardandoNota || !notaCambiada}>
          {guardandoNota ? (
            <>
              <Loader2 className="animate-spin" /> Guardando…
            </>
          ) : notaCambiada ? (
            "Guardar nota"
          ) : (
            "Guardada"
          )}
        </Button>
      </section>
      <OrigenCliente conversacion={conversacion} />
      <div className="border-t pt-5">
        <AsistenteConversacion conversacion={conversacion} onCambio={onDatosGuardados} />
      </div>
    </div>
  );
}

export default function ConversacionDetallePage() {
  const { id } = useParams<{ id: string }>();
  const { data, error, cargando, recargar } = useApi<ConversacionDetalleCompleto>(`/conversaciones/${id}`, {
    intervalo: REFRESCO_MS,
  });

  const [mensaje, setMensaje] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [pendientes, setPendientes] = useState<MensajeConversacion[]>([]);
  const [notaLocal, setNotaLocal] = useState<string | null>(null);
  const [guardandoNota, setGuardandoNota] = useState(false);
  const [reactivando, setReactivando] = useState(false);
  const [tomando, setTomando] = useState(false);
  const [panelAbierto, setPanelAbierto] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  const mensajes = data ? [...data.mensajes, ...pendientes] : [];

  // Al llegar mensajes nuevos (o al abrir otro chat) bajar al último.
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [mensajes.length, id]);

  async function handleEnviar(e?: FormEvent) {
    e?.preventDefault();
    const texto = mensaje.trim();
    if (!texto || !data || enviando) return;

    setEnviando(true);
    const optimista: MensajeConversacion = {
      id: -Date.now(),
      rol: "humano",
      contenido: texto,
      tipo: "texto",
      creadoEn: new Date().toISOString(),
    };
    // Actualización optimista: el mensaje aparece al instante. Si falla (p. ej.
    // 409 porque la ventana se cerró justo ahora) se quita y se devuelve el texto.
    setPendientes((p) => [...p, optimista]);
    setMensaje("");

    try {
      await apiFetch(`/conversaciones/${id}/mensajes`, { method: "POST", body: JSON.stringify({ contenido: texto }) });
      recargar();
      setPendientes((p) => p.filter((x) => x.id !== optimista.id));
    } catch (err) {
      setPendientes((p) => p.filter((x) => x.id !== optimista.id));
      setMensaje(texto);
      toast.error(err instanceof ApiError ? err.message : "No se pudo enviar el mensaje.");
      recargar();
    } finally {
      setEnviando(false);
    }
  }

  function alTeclear(e: KeyboardEvent<HTMLTextAreaElement>) {
    // En escritorio Enter envía y Shift+Enter hace salto de línea; en pantallas
    // táctiles Enter es salto de línea (para eso está el botón de enviar).
    const esTactil = window.matchMedia("(pointer: coarse)").matches;
    if (e.key === "Enter" && !e.shiftKey && !esTactil) {
      e.preventDefault();
      void handleEnviar();
    }
  }

  async function handleGuardarNota() {
    if (notaLocal === null) return;
    setGuardandoNota(true);
    try {
      await apiFetch(`/conversaciones/${id}/notas`, { method: "PATCH", body: JSON.stringify({ notasInternas: notaLocal }) });
      toast.success("Nota guardada.");
      recargar();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo guardar la nota.");
    } finally {
      setGuardandoNota(false);
    }
  }

  async function handleTomar() {
    setTomando(true);
    try {
      await apiFetch(`/conversaciones/${id}/tomar`, { method: "POST" });
      toast.success(`${data?.conversacion.asistente === "inmuebles" ? "El asistente" : "Victoria"} ya no responde en este chat: lo atiendes tú.`);
      recargar();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo tomar la conversación.");
    } finally {
      setTomando(false);
    }
  }

  async function handleReactivar() {
    setReactivando(true);
    try {
      await apiFetch(`/conversaciones/${id}/reactivar`, { method: "POST" });
      toast.success(`Se devolvió el control ${data?.conversacion.asistente === "inmuebles" ? "al asistente" : "a Victoria"}.`);
      recargar();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo reactivar la conversación.");
    } finally {
      setReactivando(false);
    }
  }

  if (cargando) {
    return (
      <div className="flex flex-1 flex-col" aria-busy="true">
        <div className="flex items-center gap-3 border-b bg-card p-4">
          <Skeleton className="size-11 rounded-full" />
          <div className="space-y-2">
            <Skeleton className="h-4 w-40" />
            <Skeleton className="h-3 w-28" />
          </div>
        </div>
        <div className="flex-1 space-y-4 p-4">
          <Skeleton className="h-12 w-3/5 rounded-2xl" />
          <Skeleton className="ml-auto h-16 w-2/3 rounded-2xl" />
          <Skeleton className="h-10 w-1/2 rounded-2xl" />
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <EmptyState
          icon={CircleSlash}
          tone="danger"
          title="No se pudo abrir la conversación"
          description={error ?? `No se encontró la conversación ${id}.`}
          action={
            <Button variant="outline" onClick={recargar}>
              Reintentar
            </Button>
          }
        />
      </div>
    );
  }

  const { conversacion, lead } = data;
  // Módulo «Inmuebles»: en una conversación de propiedades no atiende Victoria sino el asistente de inmuebles.
  const esInmuebles = conversacion.asistente === "inmuebles";
  const ElBot = esInmuebles ? "El asistente" : "Victoria";
  const elBot = esInmuebles ? "el asistente" : "Victoria";
  const aBot = esInmuebles ? "al asistente" : "a Victoria";
  const info = estadoConversacionInfo(conversacion.estado);
  const nombre = nombreDeCliente({ nombreCliente: lead?.nombreCliente, nombre: conversacion.nombre, telefono: conversacion.telefono, idExterno: conversacion.idExterno });
  const nota = notaLocal ?? conversacion.notasInternas ?? "";
  const notaCambiada = notaLocal !== null && notaLocal !== (conversacion.notasInternas ?? "");

  // Algo en el detalle espera al dueño: la agencia por definir.
  const faltaAgencia = lead?.tipoEntrega === "agencia" && !lead?.agenciaDefinidaEn;
  const variasBodegas = (lead?.pedidosRocketfy ?? 1) > 1 && lead?.idPedidoRocketfy == null;
  const hayAlgoPorHacer = (faltaAgencia || variasBodegas) && !esInmuebles;

  const panel = (
    <PanelDatos
      lead={lead}
      conversacion={conversacion}
      telefono={conversacion.telefono}
      nota={nota}
      onNota={setNotaLocal}
      onGuardarNota={handleGuardarNota}
      guardandoNota={guardandoNota}
      notaCambiada={notaCambiada}
      onDatosGuardados={recargar}
    />
  );

  return (
    <div className="flex min-h-0 flex-1">
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {/* Cabecera del chat */}
        <div className="flex items-center gap-3 border-b bg-card px-4 py-3">
          <AvatarInitials nombre={lead?.nombreCliente ?? conversacion.nombre ?? conversacion.telefono} semilla={conversacion.idExterno} className="size-11" />
          <div className="min-w-0 flex-1">
            <h1 className="sr-only lg:hidden">Conversación con {nombre}</h1>
            <h2 className="sr-only hidden lg:block">Conversación con {nombre}</h2>
            <p className="truncate font-semibold">{nombre}</p>
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <StatusBadge label={info.label} variant={info.variant} className="h-5 px-2 text-[0.7rem]" />
              <span className="tabular truncate text-xs text-muted-foreground">{lineaDeCanal(conversacion)}</span>
            </div>
          </div>
          <FijarConversacion conversacionId={id} fijada={conversacion.fijada} onCambio={recargar} />
          {/* Entrada 0.0.182: el detalle (compra, envío, cliente, notas, origen) ya no es una tercera columna fija que apretaba el
              chat: se abre en un panel lateral, en cualquier tamaño de pantalla. El punto avisa que hay algo por hacer ahí. */}
          <Sheet open={panelAbierto} onOpenChange={setPanelAbierto}>
            <SheetTrigger asChild>
              <Button variant="outline" className="relative h-10 shrink-0 max-sm:w-10 max-sm:px-0">
                <Info />
                <span className="max-sm:sr-only">Ver detalle</span>
                {hayAlgoPorHacer && (
                  <>
                    <span className="absolute -top-1 -right-1 size-3 rounded-full bg-status-danger ring-2 ring-card" aria-hidden />
                    <span className="sr-only">{faltaAgencia ? "(falta definir la agencia)" : "(venta con varios pedidos por crear)"}</span>
                  </>
                )}
              </Button>
            </SheetTrigger>
            <SheetContent className="w-full overflow-y-auto sm:max-w-md">
              <SheetHeader className="border-b">
                <SheetTitle>Detalle del cliente</SheetTitle>
                <SheetDescription>{nombre}</SheetDescription>
              </SheetHeader>
              {panel}
            </SheetContent>
          </Sheet>
        </div>

        {/* Pago por transferencia que espera la confirmación del dueño: al confirmar, Victoria sigue y cierra el pedido. */}
        {lead?.metodoPago === "transferencia" && lead.estadoPago !== "confirmado" && lead.idPedidoRocketfy == null && (
          <div className="flex items-center justify-between gap-3 border-b bg-status-warning-soft px-4 py-2.5 text-status-warning-ink">
            <p className="text-sm">
              <strong className="font-semibold">Pago por transferencia pendiente</strong>
              {lead.total && <span className="tabular"> · {formatMoney(lead.total)}</span>}
              <span className="hidden opacity-85 md:inline"> Cuando veas el pago en tu banco, confírmalo.</span>
            </p>
            <ContinuarVentaDialog
              conversacionId={id}
              pagoConfirmado
              total={lead.total ? formatMoney(lead.total) : null}
              trigger={
                <Button size="sm" className="shrink-0">
                  <Banknote />
                  Confirmar pago
                </Button>
              }
              onListo={recargar}
            />
          </div>
        )}

        {/* Aviso de escalada: la acción principal es responder; devolverle el
            control a Victoria es la salida cuando ya no hace falta una persona. */}
        {conversacion.estado === "escalada" && (
          <div className="flex items-center justify-between gap-3 border-b bg-status-danger-soft px-4 py-2.5 text-status-danger-ink">
            <p className="text-sm">
              <strong className="font-semibold">{ElBot} pasó este chat a una persona.</strong>
              <span className="hidden opacity-85 md:inline"> Respóndele al cliente o devuélvele el control.</span>
            </p>
            <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
              <ContinuarVentaDialog
                conversacionId={id}
                pagoConfirmado={false}
                trigger={
                  <Button variant="outline" size="sm" className="bg-card text-foreground">
                    <Play />
                    <span className="hidden sm:inline">Que {elBot} continúe</span>
                    <span className="sm:hidden">Continuar</span>
                  </Button>
                }
                onListo={recargar}
              />
              <Button variant="outline" size="sm" onClick={handleReactivar} disabled={reactivando} className="bg-card text-foreground">
                {reactivando ? <Loader2 className="animate-spin" /> : <Bot />}
                {reactivando ? "Devolviendo…" : (
                  <>
                    <span className="hidden sm:inline">Devolver {aBot}</span>
                    <span className="sm:hidden">Devolver</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        )}

        {/* El dueño tomó la conversación a mano: Victoria no responde hasta que se la devuelva. */}
        {conversacion.estado === "manual" && (
          <div className="flex items-center justify-between gap-3 border-b bg-status-info-soft px-4 py-2.5 text-status-info-ink">
            <p className="text-sm">
              <strong className="font-semibold">Atiendes tú este chat.</strong>
              <span className="hidden opacity-85 md:inline"> {ElBot} no responde mientras tanto. Devuélvele el control cuando quieras.</span>
            </p>
            <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
              <ContinuarVentaDialog
                conversacionId={id}
                pagoConfirmado={false}
                trigger={
                  <Button variant="outline" size="sm" className="bg-card text-foreground">
                    <Play />
                    <span className="hidden sm:inline">Que {elBot} continúe</span>
                    <span className="sm:hidden">Continuar</span>
                  </Button>
                }
                onListo={recargar}
              />
              <Button variant="outline" size="sm" onClick={handleReactivar} disabled={reactivando} className="bg-card text-foreground">
                {reactivando ? <Loader2 className="animate-spin" /> : <Bot />}
                {reactivando ? "Devolviendo…" : (
                  <>
                    <span className="hidden sm:inline">Devolver {aBot}</span>
                    <span className="sm:hidden">Devolver</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        )}

        {/* Victoria atiende este chat: el dueño puede sacarla y responder él (si no, al escribir desde aquí también la saca). */}
        {(conversacion.estado === "activa" || conversacion.estado === "esperando_pago") && (
          <div className="flex items-center justify-between gap-3 border-b bg-muted/40 px-4 py-2 text-foreground">
            <p className="text-sm">
              <strong className="font-semibold">{ElBot} atiende este chat.</strong>
              <span className="hidden text-muted-foreground md:inline"> Si le escribes al cliente desde aquí, deja de responder.</span>
            </p>
            <Button variant="outline" size="sm" onClick={handleTomar} disabled={tomando} className="shrink-0 bg-card">
              {tomando ? <Loader2 className="animate-spin" /> : <UserRound />}
              {tomando ? "Tomando…" : (
                <>
                  <span className="hidden sm:inline">Tomar la conversación</span>
                  <span className="sm:hidden">Tomar</span>
                </>
              )}
            </Button>
          </div>
        )}

        {/* ADR-012: un producto propio no crea el pedido solo; el dueño atiende la conversación. */}
        {conversacion.estado === "en_gestion" && (
          <div className="flex items-center justify-between gap-3 border-b bg-status-info-soft px-4 py-2.5 text-status-info-ink">
            <p className="text-sm">
              <strong className="font-semibold">Este chat está en gestión: lo atiendes tú.</strong>
              <span className="hidden opacity-85 md:inline"> {ElBot} ya no responde. Mira «Por gestionar» para ver qué pidió el cliente.</span>
            </p>
            <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
              <ContinuarVentaDialog
                conversacionId={id}
                pagoConfirmado={false}
                trigger={
                  <Button variant="outline" size="sm" className="bg-card text-foreground">
                    <Play />
                    <span className="hidden sm:inline">Que {elBot} continúe</span>
                    <span className="sm:hidden">Continuar</span>
                  </Button>
                }
                onListo={recargar}
              />
              <Button variant="outline" size="sm" onClick={handleReactivar} disabled={reactivando} className="bg-card text-foreground">
                {reactivando ? <Loader2 className="animate-spin" /> : <Bot />}
                {reactivando ? "Devolviendo…" : (
                  <>
                    <span className="hidden sm:inline">Devolver {aBot}</span>
                    <span className="sm:hidden">Devolver</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        )}

        {/* Mensajes */}
        <div
          ref={scrollRef}
          role="log"
          tabIndex={0}
          aria-label="Mensajes de la conversación"
          aria-live="polite"
          className="relative min-h-0 flex-1 space-y-1.5 overflow-y-auto bg-muted/40 px-4 py-4 outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset"
        >
          {mensajes.length === 0 && <p className="py-10 text-center text-sm text-muted-foreground">Sin mensajes todavía.</p>}
          {mensajes.map((m, i) => {
            const anterior = mensajes[i - 1];
            const nuevoDia = !anterior || etiquetaDia(anterior.creadoEn ?? "") !== etiquetaDia(m.creadoEn ?? "");
            const mostrarAutor = nuevoDia || anterior.rol !== m.rol;
            return (
              <div key={m.id} className={cn(mostrarAutor && !nuevoDia && "pt-2")}>
                {nuevoDia && m.creadoEn && (
                  <div className="my-3 flex justify-center">
                    <span className="rounded-full bg-card px-3 py-1 text-xs font-medium text-muted-foreground shadow-card ring-1 ring-border">
                      {etiquetaDia(m.creadoEn)}
                    </span>
                  </div>
                )}
                <Burbuja m={m} mostrarAutor={mostrarAutor} conversacionId={id} nombreBot={esInmuebles ? "Asistente" : "Victoria"} />
              </div>
            );
          })}
        </div>

        {/* Estado de la ventana de 24 h de WhatsApp: una línea pegada al campo de respuesta, que es donde importa (entrada
            0.0.182; antes era otra franja arriba del chat que se sumaba a la del estado). */}
        <p
          className={cn(
            "flex items-center gap-1.5 border-t px-4 py-1.5 text-xs",
            conversacion.ventanaAbierta ? "bg-card text-muted-foreground" : "bg-status-warning-soft text-status-warning-ink",
          )}
        >
          <Clock className="size-3.5 shrink-0" aria-hidden />
          {conversacion.ventanaAbierta ? (
            <span>
              Puedes responder libremente
              {conversacion.ventanaExpiraEn && (
                <>
                  {" "}· se cierra en <strong className="font-semibold">{tiempoRestante(conversacion.ventanaExpiraEn)}</strong>
                  <span className="hidden sm:inline"> ({formatFechaHora(conversacion.ventanaExpiraEn)})</span>
                </>
              )}
            </span>
          ) : (
            <span>Ventana de WhatsApp cerrada: podrás escribir cuando el cliente vuelva a hablar.</span>
          )}
        </p>

        {/* Campo de respuesta, siempre visible abajo */}
        <form onSubmit={handleEnviar} className="flex items-end gap-2 bg-card p-3 pt-2">
          <EnviarArchivoDialog conversacionId={id} deshabilitado={!conversacion.ventanaAbierta} onEnviado={recargar} />
          {conversacion.asistente !== "inmuebles" && (
            <EnviarMaterialDialog
              conversacionId={id}
              skuInicial={lead?.productoSku ?? conversacion.anuncio?.producto?.sku ?? null}
              deshabilitado={!conversacion.ventanaAbierta}
              onEnviado={recargar}
            />
          )}
          <Textarea
            value={mensaje}
            rows={1}
            disabled={!conversacion.ventanaAbierta}
            onChange={(e) => setMensaje(e.target.value)}
            onKeyDown={alTeclear}
            aria-label="Escribe una respuesta"
            placeholder={conversacion.ventanaAbierta ? "Escribe una respuesta…" : "Ventana cerrada"}
            className="max-h-36 min-h-10 resize-none py-2.5"
          />
          <Button
            type="submit"
            size="icon-lg"
            disabled={!conversacion.ventanaAbierta || enviando || !mensaje.trim()}
            aria-label="Enviar mensaje"
            className="shrink-0 rounded-full"
          >
            {enviando ? <Loader2 className="animate-spin" /> : <SendHorizontal />}
          </Button>
        </form>
      </div>

    </div>
  );
}
