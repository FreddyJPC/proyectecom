/** Negocio, equipo y permisos (F4, migración 045). Espejo de
 * `backend/src/routes/equipo/schemas.py`. */

/** dueno: todo · asesor: atiende chats, pedidos y visitas · lectura: solo mira. */
export type Rol = "dueno" | "asesor" | "lectura";

export const ROLES: { valor: Rol; nombre: string; explicacion: string }[] = [
  { valor: "dueno", nombre: "Dueño", explicacion: "Puede ver y cambiar todo, incluido el equipo." },
  { valor: "asesor", nombre: "Asesor", explicacion: "Atiende conversaciones, leads, pedidos y visitas. No cambia ajustes, productos ni precios." },
  { valor: "lectura", nombre: "Solo lectura", explicacion: "Puede mirar todo el panel, pero no cambia nada." },
];

/** Quién entró al panel, de qué negocio y con qué permiso (GET /sesion). */
export type Sesion = {
  usuarioId: string;
  correo: string | null;
  empresaId: number;
  empresaNombre: string;
  rol: Rol;
  rolNombre: string;
};

export type Empresa = {
  id: number;
  nombre: string;
  actualizadaEn: string | null;
  actualizadoPor: string | null;
};

export type Miembro = {
  usuarioId: string;
  correo: string | null;
  rol: Rol;
  rolNombre: string;
  desde: string | null;
  ultimoIngreso: string | null;
  esTuCuenta: boolean;
};

/** Una cuenta creada en Supabase que aún no tiene permiso en ningún negocio. */
export type CuentaSinAcceso = {
  usuarioId: string;
  correo: string | null;
  desde: string | null;
  ultimoIngreso: string | null;
};

export type Equipo = {
  miembros: Miembro[];
  sinAcceso: CuentaSinAcceso[];
};
