from domain.entities.producto import Componente
from domain.exceptions import DatosProductoInvalidos, ProductoNoEncontrado
from domain.ports.repositorios import IRepositorioProductos
from domain.services.compatibilidad import InformeArmado, evaluar_armado

ResultadoCompatibilidad = InformeArmado   # nombre anterior, por si algo lo importaba


class VerificarCompatibilidad:
    """RF-03: valida que las piezas elegidas para armar una PC funcionen juntas y que el armado esté completo."""

    def __init__(self, repo: IRepositorioProductos):
        self._repo = repo

    def ejecutar(self, producto_ids: list[int]) -> InformeArmado:
        if len(producto_ids) < 2:
            raise DatosProductoInvalidos("Seleccione al menos dos componentes.")

        componentes: list[Componente] = []
        for pid in producto_ids:
            prod = self._repo.obtener(pid)
            if prod is None:
                raise ProductoNoEncontrado(f"No existe el producto {pid}.")
            if not isinstance(prod, Componente):
                raise DatosProductoInvalidos(f"'{prod.nombre}' no es un componente.")
            componentes.append(prod)
        return evaluar_armado(componentes)
