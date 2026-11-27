"""Errores de dominio de SIGVET."""


class ErrorDominio(Exception):
    """Base de todos los errores de negocio."""


class CategoriaDesconocida(ErrorDominio):
    pass


class DatosProductoInvalidos(ErrorDominio):
    pass


class ProductoNoEncontrado(ErrorDominio):
    pass


class StockInsuficiente(ErrorDominio):
    pass


class VentaInvalida(ErrorDominio):
    pass


class CuotaInvalida(ErrorDominio):
    pass


class CredencialesInvalidas(ErrorDominio):
    pass


class UsuarioDuplicado(ErrorDominio):
    pass


class DatosUsuarioInvalidos(ErrorDominio):
    pass


class AccesoDenegado(ErrorDominio):
    pass


class ClienteEnMora(ErrorDominio):
    pass


class ClienteInvalido(ErrorDominio):
    """Faltan datos del cliente o de su garante; `campos` dice cuáles, para resaltarlos en la pantalla."""

    def __init__(self, mensaje: str, campos: tuple[str, ...] = ()):
        super().__init__(mensaje)
        self.campos = campos


class ClienteDuplicado(ErrorDominio):
    pass


class ClienteNoEncontrado(ErrorDominio):
    pass
