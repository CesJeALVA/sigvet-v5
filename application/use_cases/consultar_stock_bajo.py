from domain.entities.producto import Producto
from domain.ports.repositorios import IRepositorioProductos


class ConsultarStockBajo:
    """RF-08: productos en o bajo su stock mínimo, del más urgente al menos urgente."""

    def __init__(self, repo: IRepositorioProductos):
        self._repo = repo

    def ejecutar(self) -> list[Producto]:
        bajos = [p for p in self._repo.listar() if p.stock_bajo]
        return sorted(bajos, key=lambda p: (p.urgencia, p.nombre))
