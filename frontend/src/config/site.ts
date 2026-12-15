import type { LucideIcon } from "lucide-react";
import { AlertTriangle, BarChart3, Boxes, Building2, CalendarDays, ClipboardList, GraduationCap, LayoutDashboard, Megaphone, MessageCircle, Package, PlusCircle, SlidersHorizontal, Tag, Target } from "lucide-react";

/** Metadata y navegación del sitio. Única fuente de verdad: cualquier
 * texto/ruta que aparezca en más de un lugar (layout, sidebar, header,
 * barra inferior, migas de pan) se define acá, no se repite. */
export const SITE = {
  name: "AzoShop App",
  /** Nombre corto para espacios chicos (logo, barra móvil). */
  short: "A",
  title: "AzoShop App · Panel",
  description: "Panel operativo del negocio: pedidos, incidencias, stock y métricas.",
} as const;

export type NavItem = {
  title: string;
  /** Etiqueta corta para la barra inferior del móvil (cabe bajo un ícono). */
  short: string;
  url: string;
  icon: LucideIcon;
};

export const NAV_GRUPOS: { label: string; items: NavItem[] }[] = [
  {
    label: "Operación",
    items: [
      { title: "Resumen", short: "Resumen", url: "/", icon: LayoutDashboard },
      { title: "Conversaciones", short: "Chats", url: "/conversaciones", icon: MessageCircle },
      { title: "Leads", short: "Leads", url: "/leads", icon: Target },
      { title: "Pedidos", short: "Pedidos", url: "/pedidos", icon: Package },
      { title: "Por gestionar", short: "Gestión", url: "/gestion", icon: ClipboardList },
    ],
  },
  {
    // Módulo «Inmuebles»: propiedades que atiende un asistente aparte de Victoria, y la agenda de visitas.
    label: "Inmuebles",
    items: [
      { title: "Propiedades", short: "Propiedades", url: "/inmuebles", icon: Building2 },
      { title: "Agenda de visitas", short: "Agenda", url: "/agenda", icon: CalendarDays },
    ],
  },
  {
    label: "Control",
    items: [
      { title: "Incidencias y alertas", short: "Alertas", url: "/incidencias", icon: AlertTriangle },
      { title: "Catálogo y stock", short: "Catálogo", url: "/catalogo", icon: Boxes },
      { title: "Anuncios", short: "Anuncios", url: "/anuncios", icon: Megaphone },
      { title: "Ofertas y combos", short: "Ofertas", url: "/ofertas", icon: Tag },
      { title: "Métricas", short: "Métricas", url: "/metricas", icon: BarChart3 },
      { title: "Aprendizaje de Victoria", short: "Aprendizaje", url: "/aprendizaje", icon: GraduationCap },
      { title: "Parámetros", short: "Ajustes", url: "/parametros", icon: SlidersHorizontal },
    ],
  },
];

export const NAV_PRINCIPAL: NavItem[] = NAV_GRUPOS.flatMap((g) => g.items);

export const NAV_NUEVO_PEDIDO: NavItem = {
  title: "Nuevo pedido",
  short: "Nuevo",
  url: "/pedidos/nuevo",
  icon: PlusCircle,
};

/** ¿Esta ruta del menú es la activa? "/" solo coincide exacto; el resto
 * también cuando se está en una subpágina (p. ej. /pedidos/1040 -> Pedidos). */
export function esRutaActiva(pathname: string, url: string): boolean {
  if (url === "/") return pathname === "/";
  if (url === "/pedidos") return pathname === "/pedidos" || (pathname.startsWith("/pedidos/") && pathname !== "/pedidos/nuevo");
  return pathname === url || pathname.startsWith(url + "/");
}

export type Miga = { label: string; href?: string };

/** Migas de pan para la cabecera, derivadas de la ruta. */
export function migasDe(pathname: string): Miga[] {
  if (pathname === "/") return [{ label: "Resumen" }];

  const seccion = NAV_PRINCIPAL.find((i) => i.url !== "/" && (pathname === i.url || pathname.startsWith(i.url + "/")));
  if (!seccion) return [{ label: SITE.name }];

  const resto = pathname.slice(seccion.url.length).replace(/^\//, "");
  if (!resto) return [{ label: seccion.title }];

  if (pathname === NAV_NUEVO_PEDIDO.url) {
    return [{ label: seccion.title, href: seccion.url }, { label: "Nuevo pedido" }];
  }
  if (seccion.url === "/pedidos") return [{ label: seccion.title, href: seccion.url }, { label: `Pedido #${resto}` }];
  if (seccion.url === "/conversaciones") return [{ label: seccion.title, href: seccion.url }, { label: "Conversación" }];
  if (seccion.url === "/inmuebles") {
    return [{ label: seccion.title, href: seccion.url }, { label: resto === "nueva" ? "Nueva propiedad" : "Propiedad" }];
  }
  if (seccion.url === "/catalogo" && resto === "propio/nuevo") {
    return [{ label: seccion.title, href: `${seccion.url}?tab=mis-productos` }, { label: "Publicar producto propio" }];
  }
  if (seccion.url === "/parametros" && resto === "negocio") {
    return [{ label: seccion.title, href: seccion.url }, { label: "Tu negocio y tu equipo" }];
  }
  if (seccion.url === "/parametros" && resto === "instrucciones") {
    return [{ label: seccion.title, href: seccion.url }, { label: "Instrucciones de Victoria" }];
  }
  if (seccion.url === "/parametros" && resto === "cuentas") {
    return [{ label: seccion.title, href: seccion.url }, { label: "Cuentas para transferir" }];
  }
  if (seccion.url === "/parametros" && resto === "meta") {
    return [{ label: seccion.title, href: seccion.url }, { label: "Conexión con Meta" }];
  }
  if (seccion.url === "/ofertas") {
    return [{ label: seccion.title, href: seccion.url }, { label: resto === "nueva" ? "Nueva oferta" : "Editar oferta" }];
  }
  if (seccion.url === "/catalogo" && resto.startsWith("producto/")) {
    return [{ label: seccion.title, href: `${seccion.url}?tab=mis-productos` }, { label: "Ficha del producto" }];
  }
  return [{ label: seccion.title, href: seccion.url }, { label: resto }];
}
