"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { ApiError, apiFetch } from "@/lib/api";
import type { Sesion } from "@/types/equipo";

/** - `cargando`: aún no llega la respuesta.
 * - `lista`: se sabe quién es y con qué permiso.
 * - `sinAcceso`: la cuenta inició sesión pero nadie le dio permiso en el negocio (403).
 * - `desconocida`: no se pudo preguntar (servidor caído, sin red). El panel se muestra
 *   igual: cada pantalla avisa de sus propios errores y el servidor sigue cuidando los permisos. */
type Estado = "cargando" | "lista" | "sinAcceso" | "desconocida";

type ValorDelContexto = {
  estado: Estado;
  sesion: Sesion | null;
  /** Vuelve a preguntar (p. ej. después de cambiar el nombre del negocio). */
  recargar: () => void;
};

const SesionContext = createContext<ValorDelContexto>({ estado: "cargando", sesion: null, recargar: () => {} });

/** Pregunta UNA vez al entrar quién es la cuenta, de qué negocio y con qué
 * permiso (dueño, asesor o solo lectura), y lo comparte con todo el panel. Los
 * permisos de verdad los aplica el servidor en cada petición: esto solo sirve
 * para mostrar u ocultar botones y avisos. */
export function SesionProvider({ children }: { children: ReactNode }) {
  const [valor, setValor] = useState<{ estado: Estado; sesion: Sesion | null }>({ estado: "cargando", sesion: null });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let cancelado = false;
    apiFetch<Sesion>("/sesion")
      .then((sesion) => {
        if (!cancelado) setValor({ estado: "lista", sesion });
      })
      .catch((err: unknown) => {
        if (cancelado) return;
        // /sesion es una lectura: el servidor solo la niega (403) a quien no tiene acceso al negocio.
        const sinAcceso = err instanceof ApiError && err.status === 403;
        setValor((v) => ({ estado: sinAcceso ? "sinAcceso" : v.sesion ? "lista" : "desconocida", sesion: sinAcceso ? null : v.sesion }));
      });
    return () => {
      cancelado = true;
    };
  }, [version]);

  const recargar = useCallback(() => setVersion((v) => v + 1), []);

  return <SesionContext.Provider value={{ ...valor, recargar }}>{children}</SesionContext.Provider>;
}

export function useSesion(): ValorDelContexto {
  return useContext(SesionContext);
}

/** ¿Puede cambiar ajustes, productos y el equipo? Mientras no se sabe, se
 * asume que sí para no esconderle nada al dueño mientras carga: si no lo es,
 * el servidor rechaza el cambio con un mensaje claro. */
export function useEsDueno(): boolean {
  const { sesion } = useSesion();
  return !sesion || sesion.rol === "dueno";
}
