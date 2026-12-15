from marshmallow import EXCLUDE, Schema, ValidationError, fields, validate, validates

from src.config.acceso import ROLES

LARGO_MAXIMO_NOMBRE = 60


class RenombrarEmpresaInput(Schema):
    class Meta:
        unknown = EXCLUDE

    nombre = fields.Str(required=True)

    @validates("nombre")
    def _nombre(self, valor: str, **_kwargs) -> None:
        limpio = " ".join(valor.split())
        if not limpio:
            raise ValidationError("Escribe el nombre del negocio.")
        if len(limpio) > LARGO_MAXIMO_NOMBRE:
            raise ValidationError(f"Máximo {LARGO_MAXIMO_NOMBRE} caracteres.")
        if any(c in limpio for c in "{}<>"):
            raise ValidationError("No uses llaves { } ni los signos < >.")


class FijarRolInput(Schema):
    class Meta:
        unknown = EXCLUDE

    rol = fields.Str(required=True, validate=validate.OneOf(ROLES, error="El permiso no existe."))


class EmpresaSchema(Schema):
    id = fields.Int()
    nombre = fields.Str()
    actualizada_en = fields.DateTime(data_key="actualizadaEn", allow_none=True)
    actualizado_por = fields.Str(data_key="actualizadoPor", allow_none=True)


class MiembroSchema(Schema):
    usuario_id = fields.Str(data_key="usuarioId")
    correo = fields.Str(allow_none=True)
    rol = fields.Str()
    rol_nombre = fields.Str(data_key="rolNombre")
    desde = fields.DateTime(allow_none=True)
    ultimo_ingreso = fields.DateTime(data_key="ultimoIngreso", allow_none=True)
    es_tu_cuenta = fields.Bool(data_key="esTuCuenta")


class CuentaSinAccesoSchema(Schema):
    usuario_id = fields.Str(data_key="usuarioId")
    correo = fields.Str(allow_none=True)
    desde = fields.DateTime(allow_none=True)
    ultimo_ingreso = fields.DateTime(data_key="ultimoIngreso", allow_none=True)


class EquipoSchema(Schema):
    miembros = fields.List(fields.Nested(MiembroSchema))
    sin_acceso = fields.List(fields.Nested(CuentaSinAccesoSchema), data_key="sinAcceso")


class SesionSchema(Schema):
    usuario_id = fields.Str(data_key="usuarioId")
    correo = fields.Str(allow_none=True)
    empresa_id = fields.Int(data_key="empresaId")
    empresa_nombre = fields.Str(data_key="empresaNombre")
    rol = fields.Str()
    rol_nombre = fields.Str(data_key="rolNombre")


def limpiar_nombre(valor: str) -> str:
    return " ".join(valor.split())
