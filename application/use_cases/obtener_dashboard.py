from collections import Counter, defaultdict
from dataclasses import dataclass, field

from domain.entities.venta import EstadoVenta, TipoVenta
from domain.ports.repositorios import IRepositorioProductos, IRepositorioVentas


@dataclass
class Dashboard:
    cantidad_ventas: int = 0
    monto_total: float = 0.0
    monto_contado: float = 0.0
    monto_credito: float = 0.0
    creditos_pendientes: int = 0
    saldo_por_cobrar: float = 0.0
    creditos_en_mora: int = 0
    monto_en_mora: float = 0.0
    productos_stock_bajo: int = 0
    top_productos: list[tuple[str, int]] = field(default_factory=list)
    ventas_por_vendedor: list[tuple[str, float]] = field(default_factory=list)


class ObtenerDashboard:
    """RF-09: métricas clave para el administrador."""

    def __init__(self, repo_productos: IRepositorioProductos, repo_ventas: IRepositorioVentas):
        self._productos = repo_productos
        self._ventas = repo_ventas

    def ejecutar(self, top: int = 5) -> Dashboard:
        ventas = self._ventas.listar()
        productos = {p.id: p for p in self._productos.listar()}

        unidades: Counter = Counter()
        por_vendedor: dict[str, float] = defaultdict(float)
        d = Dashboard(cantidad_ventas=len(ventas))

        for v in ventas:
            d.monto_total += v.total_a_pagar
            por_vendedor[v.vendedor] += v.total_a_pagar
            if v.tipo is TipoVenta.CONTADO:
                d.monto_contado += v.total_a_pagar
            else:
                d.monto_credito += v.total_a_pagar
                if v.estado is not EstadoVenta.PAGADA:
                    d.creditos_pendientes += 1
                    d.saldo_por_cobrar += v.saldo_pendiente
                if v.tiene_mora:
                    d.creditos_en_mora += 1
                    d.monto_en_mora += sum(c.monto for c in v.cuotas if c.en_mora())
            for item in v.items:
                nombre = productos[item.producto_id].nombre if item.producto_id in productos else f"#{item.producto_id}"
                unidades[nombre] += item.cantidad

        d.monto_total = round(d.monto_total, 2)
        d.monto_contado = round(d.monto_contado, 2)
        d.monto_credito = round(d.monto_credito, 2)
        d.saldo_por_cobrar = round(d.saldo_por_cobrar, 2)
        d.top_productos = unidades.most_common(top)
        d.ventas_por_vendedor = sorted(((k, round(m, 2)) for k, m in por_vendedor.items()), key=lambda x: -x[1])
        d.monto_en_mora = round(d.monto_en_mora, 2)
        d.productos_stock_bajo = sum(1 for p in productos.values() if p.stock_bajo)
        return d
