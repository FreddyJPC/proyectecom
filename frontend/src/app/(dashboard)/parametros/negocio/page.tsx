"use client";

import { ArrowLeft, Loader2, Lock, TriangleAlert, UserPlus, Users } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";

import { AvatarInitials } from "@/components/app/avatar-initials";
import { EmptyState } from "@/components/app/empty-state";
import { InfoButton } from "@/components/app/info-button";
import { ListSkeleton } from "@/components/app/list-skeleton";
import { PageHeader } from "@/components/app/page-header";
import { SectionCard } from "@/components/app/section-card";
import { useEsDueno, useSesion } from "@/components/sesion-context";
import { StatusBadge } from "@/components/status-badge";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { useApi } from "@/hooks/use-api";
import { apiFetch, ApiError } from "@/lib/api";
import { formatFecha, tiempoRelativo } from "@/lib/format";
import { ROLES, type CuentaSinAcceso, type Empresa, type Equipo, type Miembro, type Rol } from "@/types/equipo";

const MAXIMO_NOMBRE = 60;

/** Mismas reglas que el servidor (RenombrarEmpresaInput): espacios de sobra fuera, de 1 a 60 letras y sin { } < >. */
function revisarNombre(texto: string): { nombre: string; error: string | null } {
  const nombre = texto.replace(/\s+/g, " ").trim();
  if (!nombre) return { nombre, error: "Escribe el nombre del negocio." };
  if (nombre.length > MAXIMO_NOMBRE) return { nombre, error: `Máximo ${MAXIMO_NOMBRE} caracteres.` };
  if (/[{}<>]/.test(nombre)) return { nombre, error: "El nombre no puede llevar { } < >." };
  return { nombre, error: null };
}

export default function NegocioYEquipoPage() {
  const esDueno = useEsDueno();
  const empresa = useApi<Empresa>("/empresa");
  // El equipo solo lo puede ver el dueño: a los demás ni se les pregunta (el servidor diría que no).
  const equipo = useApi<Equipo>(esDueno ? "/equipo" : null);

  return (
    <>
      <Button asChild variant="ghost" size="sm" className="-ml-2 w-fit text-muted-foreground">
        <Link href="/parametros">
          <ArrowLeft /> Parámetros
        </Link>
      </Button>

      <PageHeader
        title="Tu negocio y tu equipo"
        description="El nombre que usa Victoria y quién puede entrar a este panel."
        info={
          <InfoButton titulo="Negocio, equipo y permisos">
            <h3>El nombre del negocio</h3>
            <p>
              Victoria lo usa al presentarse y al hablar del negocio, y la página de seguimiento del pedido lo muestra al agradecer la compra. Si lo cambias, se usa
              desde el siguiente mensaje.
            </p>
            <h3>Los permisos</h3>
            <ul>
              {ROLES.map((r) => (
                <li key={r.valor}>
                  <strong>{r.nombre}:</strong> {r.explicacion.charAt(0).toLowerCase() + r.explicacion.slice(1)}
                </li>
              ))}
            </ul>
            <p>Solo entra al panel quien está en el equipo. Una cuenta sin permiso ve un aviso y no puede mirar nada.</p>
            <h3>Cómo sumar a alguien</h3>
            <p>
              Por ahora la cuenta se crea en Supabase: <strong>Authentication → Users → Add user</strong>, con su correo y una contraseña. En cuanto exista, aparece
              aquí en «Cuentas sin acceso» y le das el permiso que corresponda.
            </p>
          </InfoButton>
        }
      />

      {empresa.error && !empresa.data ? (
        <ErrorAlCargar texto={`No se pudo cargar el nombre del negocio. ${empresa.error}`} onReintentar={empresa.recargar} />
      ) : (
        <SectionCard titulo="Nombre del negocio" descripcion="Así te presenta Victoria a tus clientes.">
          {!empresa.data ? (
            <div className="space-y-2 px-4 py-4 sm:px-5">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="h-9 w-full sm:w-80" />
            </div>
          ) : esDueno ? (
            <FormularioNombre key={`${empresa.data.nombre}#${empresa.data.actualizadaEn}`} empresa={empresa.data} onGuardado={empresa.recargar} />
          ) : (
            <div className="px-4 py-4 sm:px-5">
              <p className="text-base font-semibold">{empresa.data.nombre}</p>
              <p className="text-sm text-muted-foreground">Solo el dueño del negocio puede cambiarlo.</p>
            </div>
          )}
        </SectionCard>
      )}

      {!esDueno ? (
        <SectionCard titulo="Equipo">
          <EmptyState icon={Lock} title="Solo el dueño ve el equipo" description="Si necesitas que alguien más entre al panel, pídeselo al dueño del negocio." />
        </SectionCard>
      ) : equipo.error && !equipo.data ? (
        <ErrorAlCargar texto={`No se pudo cargar el equipo. ${equipo.error}`} onReintentar={equipo.recargar} />
      ) : !equipo.data ? (
        <SectionCard titulo="Equipo" descripcion="Un momento…">
          <ListSkeleton filas={2} />
        </SectionCard>
      ) : (
        <>
          <ListaDelEquipo miembros={equipo.data.miembros} onCambio={equipo.recargar} />
          <CuentasSinAcceso cuentas={equipo.data.sinAcceso} onCambio={equipo.recargar} />
        </>
      )}
    </>
  );
}

function ErrorAlCargar({ texto, onReintentar }: { texto: string; onReintentar: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border border-status-danger/30 bg-status-danger-soft p-4 text-status-danger-ink">
      <TriangleAlert className="size-5 shrink-0" aria-hidden />
      <p className="flex-1 text-sm">{texto}</p>
      <Button variant="outline" size="sm" onClick={onReintentar} className="bg-card text-foreground">
        Reintentar
      </Button>
    </div>
  );
}

function FormularioNombre({ empresa, onGuardado }: { empresa: Empresa; onGuardado: () => void }) {
  const { recargar: recargarSesion } = useSesion();
  const [texto, setTexto] = useState(empresa.nombre);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { nombre } = revisarNombre(texto);
  const sinCambios = nombre === empresa.nombre;

  async function guardar(e: FormEvent) {
    e.preventDefault();
    const revisado = revisarNombre(texto);
    if (revisado.error) {
      setError(revisado.error);
      return;
    }
    setGuardando(true);
    setError(null);
    try {
      await apiFetch<Empresa>("/empresa", { method: "PUT", body: JSON.stringify({ nombre: revisado.nombre }) });
      toast.success("Nombre guardado. Victoria lo usa desde el siguiente mensaje.");
      onGuardado();
      recargarSesion();
    } catch (err) {
      setError(err instanceof ApiError ? [err.message, ...err.bloqueos].join(" ") : "No se pudo guardar el nombre.");
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form onSubmit={(e) => void guardar(e)} className="space-y-3 px-4 py-4 sm:px-5">
      <div className="grid gap-1.5">
        <Label htmlFor="nombre-negocio">Nombre</Label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <Input
            id="nombre-negocio"
            value={texto}
            onChange={(e) => {
              setTexto(e.target.value);
              setError(null);
            }}
            maxLength={MAXIMO_NOMBRE + 10}
            autoComplete="organization"
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? "nombre-negocio-error" : "nombre-negocio-ayuda"}
            className="sm:max-w-80"
          />
          <Button type="submit" disabled={guardando || sinCambios} className="sm:w-auto">
            {guardando && <Loader2 className="animate-spin" />}
            Guardar
          </Button>
        </div>
        {error ? (
          <p id="nombre-negocio-error" role="alert" className="text-sm text-destructive">
            {error}
          </p>
        ) : (
          <p id="nombre-negocio-ayuda" className="text-xs text-muted-foreground">
            {empresa.actualizadoPor ? `Último cambio: ${formatFecha(empresa.actualizadaEn)}, por ${empresa.actualizadoPor}.` : `Hasta ${MAXIMO_NOMBRE} caracteres.`}
          </p>
        )}
      </div>
    </form>
  );
}

function SelectorDeRol({ id, valor, onCambio, disabled, etiqueta }: { id: string; valor: Rol; onCambio: (rol: Rol) => void; disabled?: boolean; etiqueta: string }) {
  return (
    <Select value={valor} onValueChange={(v) => onCambio(v as Rol)} disabled={disabled}>
      <SelectTrigger id={id} aria-label={etiqueta} className="w-full sm:w-40">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {ROLES.map((r) => (
          <SelectItem key={r.valor} value={r.valor}>
            {r.nombre}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function ListaDelEquipo({ miembros, onCambio }: { miembros: Miembro[]; onCambio: () => void }) {
  const [ocupado, setOcupado] = useState<string | null>(null);
  const duenos = miembros.filter((m) => m.rol === "dueno").length;

  async function cambiarRol(m: Miembro, rol: Rol) {
    if (rol === m.rol) return;
    setOcupado(m.usuarioId);
    try {
      await apiFetch<Equipo>(`/equipo/${m.usuarioId}`, { method: "PUT", body: JSON.stringify({ rol }) });
      toast.success(`${m.correo ?? "La cuenta"} ahora es ${ROLES.find((r) => r.valor === rol)?.nombre.toLowerCase()}.`);
      onCambio();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo cambiar el permiso.");
    } finally {
      setOcupado(null);
    }
  }

  async function quitar(m: Miembro) {
    setOcupado(m.usuarioId);
    try {
      await apiFetch<Equipo>(`/equipo/${m.usuarioId}`, { method: "DELETE" });
      toast.success(`${m.correo ?? "La cuenta"} ya no puede entrar al panel.`);
      onCambio();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo quitar el acceso.");
    } finally {
      setOcupado(null);
    }
  }

  return (
    <SectionCard titulo="Equipo" descripcion={miembros.length === 1 ? "1 persona puede entrar al panel." : `${miembros.length} personas pueden entrar al panel.`}>
      <ul className="divide-y">
        {miembros.map((m) => {
          const nombre = m.correo ?? "Cuenta sin correo";
          // Tu propio permiso no se cambia desde aquí: un clic de más te dejaría fuera de esta pantalla.
          // Tampoco se puede dejar al negocio sin dueño (el servidor también lo impide).
          const bloqueado = m.esTuCuenta;
          const ultimoDueno = m.rol === "dueno" && duenos === 1;
          return (
            <li key={m.usuarioId} className="flex flex-wrap items-center gap-3 px-4 py-4 sm:px-5">
              <AvatarInitials nombre={nombre} className="size-9" />
              <div className="min-w-0 flex-1 space-y-0.5">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="truncate text-sm font-semibold">{nombre}</p>
                  {m.esTuCuenta && <StatusBadge label="Tu cuenta" variant="info" />}
                </div>
                <p className="text-sm text-muted-foreground">
                  {m.ultimoIngreso ? `Entró ${tiempoRelativo(m.ultimoIngreso)}` : "Aún no ha entrado"}
                  {m.desde ? ` · en el equipo desde el ${formatFecha(m.desde)}` : ""}
                </p>
              </div>
              {bloqueado ? (
                <p className="w-full text-sm text-muted-foreground sm:w-auto">
                  <span className="font-medium text-foreground">{m.rolNombre}</span> · {ultimoDueno ? "eres el único dueño" : "tu permiso lo cambia otro dueño"}
                </p>
              ) : (
                <div className="flex w-full items-center gap-2 sm:w-auto">
                  <div className="flex-1 sm:flex-none">
                    <SelectorDeRol
                      id={`rol-${m.usuarioId}`}
                      valor={m.rol}
                      etiqueta={`Permiso de ${nombre}`}
                      disabled={ocupado === m.usuarioId}
                      onCambio={(rol) => void cambiarRol(m, rol)}
                    />
                  </div>
                  <AlertDialog>
                    <AlertDialogTrigger asChild>
                      <Button variant="outline" disabled={ocupado === m.usuarioId || ultimoDueno} className="text-destructive hover:text-destructive">
                        {ocupado === m.usuarioId ? <Loader2 className="animate-spin" /> : null}
                        Quitar acceso
                      </Button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>¿Quitarle el acceso a {nombre}?</AlertDialogTitle>
                        <AlertDialogDescription>
                          No podrá volver a entrar al panel. Su cuenta no se borra: aparecerá en «Cuentas sin acceso» por si quieres devolverle el permiso.
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>Cancelar</AlertDialogCancel>
                        <AlertDialogAction onClick={() => void quitar(m)}>Sí, quitar acceso</AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </SectionCard>
  );
}

function CuentasSinAcceso({ cuentas, onCambio }: { cuentas: CuentaSinAcceso[]; onCambio: () => void }) {
  return (
    <SectionCard titulo="Cuentas sin acceso" descripcion="Cuentas creadas que todavía no pueden entrar al panel.">
      {cuentas.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No hay cuentas esperando"
          description={
            <>
              Para sumar a alguien, créale una cuenta en Supabase (<strong>Authentication → Users → Add user</strong>). Aparecerá aquí para que le des permiso.
            </>
          }
        />
      ) : (
        <ul className="divide-y">
          {cuentas.map((c) => (
            <FilaSinAcceso key={c.usuarioId} cuenta={c} onCambio={onCambio} />
          ))}
        </ul>
      )}
    </SectionCard>
  );
}

function FilaSinAcceso({ cuenta, onCambio }: { cuenta: CuentaSinAcceso; onCambio: () => void }) {
  // Asesor por defecto: el permiso más común para alguien que se suma, y no toca ajustes ni precios.
  const [rol, setRol] = useState<Rol>("asesor");
  const [guardando, setGuardando] = useState(false);
  const nombre = cuenta.correo ?? "Cuenta sin correo";

  async function darAcceso() {
    setGuardando(true);
    try {
      await apiFetch<Equipo>(`/equipo/${cuenta.usuarioId}`, { method: "PUT", body: JSON.stringify({ rol }) });
      toast.success(`${nombre} ya puede entrar al panel.`);
      onCambio();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "No se pudo dar el acceso.");
      setGuardando(false);
    }
  }

  return (
    <li className="flex flex-wrap items-center gap-3 px-4 py-4 sm:px-5">
      <AvatarInitials nombre={nombre} className="size-9" />
      <div className="min-w-0 flex-1 space-y-0.5">
        <p className="truncate text-sm font-semibold">{nombre}</p>
        <p className="text-sm text-muted-foreground">{cuenta.desde ? `Cuenta creada el ${formatFecha(cuenta.desde)}` : "Cuenta creada"}</p>
      </div>
      <div className="flex w-full items-center gap-2 sm:w-auto">
        <div className="flex-1 sm:flex-none">
          <SelectorDeRol id={`nuevo-rol-${cuenta.usuarioId}`} valor={rol} etiqueta={`Permiso para ${nombre}`} disabled={guardando} onCambio={setRol} />
        </div>
        <Button onClick={() => void darAcceso()} disabled={guardando}>
          {guardando ? <Loader2 className="animate-spin" /> : <UserPlus />}
          Dar acceso
        </Button>
      </div>
    </li>
  );
}
