from dataclasses import dataclass
from typing import Optional

from domain.exceptions import ClienteInvalido

# campo -> etiqueta que ve el usuario.
# Todo cliente necesita sus datos propios: las facturas salen a su nombre.
CAMPOS_CLIENTE = {
    "nombre": "Nombre del cliente",
    "documento": "Documento de identidad (CI)",
    "telefono": "Teléfono del cliente",
}
# El garante solo se exige para vender a crédito.
CAMPOS_GARANTE = {
    "garante_nombre": "Nombre del garante",
    "garante_telefono": "Teléfono del garante",
}
CAMPOS_OBLIGATORIOS = {**CAMPOS_CLIENTE, **CAMPOS_GARANTE}


def normalizar_documento(documento: str) -> str:
    """'1234567 cb' y '1234567CB' son el mismo documento."""
    return "".join(documento.split()).upper()


@dataclass
class Cliente:
    nombre: str
    documento: str
    telefono: str
    garante_nombre: str = ""
    garante_telefono: str = ""
    id: Optional[int] = None

    def _validar(self, campos: dict[str, str]) -> None:
        faltan = tuple(c for c in campos if not getattr(self, c).strip())
        if faltan:
            detalle = ", ".join(campos[c] for c in faltan)
            raise ClienteInvalido(f"Datos incompletos del cliente o garante: {detalle}.", faltan)

    def validar(self) -> None:
        """Datos mínimos para registrar al cliente y venderle (al contado o a crédito).
        El garante es opcional, pero si se empieza a escribir debe quedar completo."""
        self._validar(CAMPOS_CLIENTE)
        if self.garante_nombre.strip() or self.garante_telefono.strip():
            self._validar(CAMPOS_GARANTE)

    def validar_para_credito(self) -> None:
        """Un crédito exige además los datos del garante."""
        self._validar(CAMPOS_OBLIGATORIOS)

    @property
    def tiene_garante(self) -> bool:
        return bool(self.garante_nombre.strip() and self.garante_telefono.strip())
