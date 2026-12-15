"""
Reglas del negocio y su equipo. El SQL vive en repository.py; quién puede llamar a cada cosa lo decide el login (acceso.py).
"""
from typing import Any, Dict, Optional

from src.config.acceso import NOMBRES_DE_ROL, Membresia, accesos, es_uuid
from src.config.negocio import negocio

from .repository import CuentaNoExisteError, EquipoRepository, UltimoDuenoError


class EquipoError(Exception):
    """Un cambio del equipo que no se puede hacer. `mensaje` es para la persona; `estado`, el código HTTP."""

    def __init__(self, mensaje: str, estado: int = 422):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado


MENSAJE_ULTIMO_DUENO = "El negocio no puede quedarse sin dueño: primero haz dueño a otra persona."


class EquipoServicio:
    def __init__(self, repo: Optional[EquipoRepository] = None):
        self._repo = repo or EquipoRepository()

    def sesion(self, membresia: Membresia, correo: Optional[str]) -> Dict[str, Any]:
        return {
            "usuario_id": membresia.usuario_id,
            "correo": correo,
            "empresa_id": membresia.empresa_id,
            "empresa_nombre": membresia.empresa_nombre,
            "rol": membresia.rol,
            "rol_nombre": NOMBRES_DE_ROL.get(membresia.rol, membresia.rol),
        }

    def empresa(self, empresa_id: int) -> Dict[str, Any]:
        empresa = self._repo.empresa(empresa_id)
        if empresa is None:
            raise EquipoError("No se encontró el negocio.", 404)
        return empresa

    def renombrar(self, empresa_id: int, nombre: str, usuario: Optional[str]) -> Dict[str, Any]:
        empresa = self._repo.renombrar_empresa(empresa_id, nombre, usuario)
        if empresa is None:
            raise EquipoError("No se encontró el negocio.", 404)
        # Victoria y la página de seguimiento lo usan desde el siguiente mensaje; el acceso de cada cuenta lleva el nombre.
        negocio.invalidar()
        accesos.olvidar()
        return empresa

    def equipo(self, empresa_id: int, mi_usuario_id: str) -> Dict[str, Any]:
        miembros = [
            {**m, "rol_nombre": NOMBRES_DE_ROL.get(m["rol"], m["rol"]), "es_tu_cuenta": m["usuario_id"] == mi_usuario_id}
            for m in self._repo.miembros(empresa_id)
        ]
        return {"miembros": miembros, "sin_acceso": self._repo.cuentas_sin_acceso()}

    def fijar_rol(
        self, empresa_id: int, usuario_id: str, rol: str, usuario: Optional[str], mi_usuario_id: str
    ) -> Dict[str, Any]:
        """Da acceso o cambia el rol y devuelve el equipo como queda."""
        if not es_uuid(usuario_id):
            raise EquipoError("No se encontró esa cuenta.", 404)
        try:
            self._repo.fijar_rol(empresa_id, usuario_id, rol, usuario)
        except UltimoDuenoError:
            raise EquipoError(MENSAJE_ULTIMO_DUENO) from None
        except CuentaNoExisteError:
            raise EquipoError("No se encontró esa cuenta.", 404) from None
        accesos.olvidar()
        return self.equipo(empresa_id, mi_usuario_id)

    def quitar(self, empresa_id: int, usuario_id: str, mi_usuario_id: str) -> Dict[str, Any]:
        """Quita el acceso y devuelve el equipo como queda."""
        if not es_uuid(usuario_id):
            raise EquipoError("No se encontró esa cuenta.", 404)
        try:
            quitado = self._repo.quitar(empresa_id, usuario_id)
        except UltimoDuenoError:
            raise EquipoError(MENSAJE_ULTIMO_DUENO) from None
        accesos.olvidar()
        if not quitado:
            raise EquipoError("Esa cuenta no tenía acceso.", 404)
        return self.equipo(empresa_id, mi_usuario_id)
