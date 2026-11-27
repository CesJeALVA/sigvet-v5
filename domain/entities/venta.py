from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Optional

from domain.exceptions import CuotaInvalida, VentaInvalida

MIN_CUOTAS, MAX_CUOTAS = 2, 24
TASA_INTERES_MENSUAL = 0.02  # 2% mensual, interés simple (Art. 409 Código Civil: tope legal 3% mensual)


class TipoVenta(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"


class EstadoCuota(str, Enum):
    PENDIENTE = "pendiente"
    PAGADA = "pagada"


class EstadoVenta(str, Enum):
    PENDIENTE = "PENDIENTE"
    EN_PAGO = "EN_PAGO"
    PAGADA = "PAGADA"


@dataclass
class ItemVenta:
    """Una línea de la venta. Guarda una copia de los datos del producto al momento de vender: si después el
    administrador cambia el nombre, el precio o las características, la factura sigue diciendo lo que se vendió."""

    producto_id: int
    cantidad: int
    precio_unitario: float
    nombre: str = ""
    categoria: str = ""
    caracteristicas: str = ""

    @property
    def subtotal(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)


@dataclass(frozen=True)
class CotizacionCredito:
    """Objeto de valor: resultado de SIMULAR un plazo, sin persistir nada."""

    n_cuotas: int
    monto_cuota: float
    total_a_pagar: float
    interes_total: float


@dataclass
class Cuota:
    numero: int
    monto: float
    vencimiento: date
    estado: EstadoCuota = EstadoCuota.PENDIENTE
    fecha_pago: Optional[datetime] = None

    def en_mora(self, hoy: Optional[date] = None) -> bool:
        """Se deriva de la fecha: nadie marca una cuota en mora a mano."""
        return self.estado is EstadoCuota.PENDIENTE and self.vencimiento < (hoy or date.today())

    def dias_mora(self, hoy: Optional[date] = None) -> int:
        if not self.en_mora(hoy):
            return 0
        return ((hoy or date.today()) - self.vencimiento).days


@dataclass
class Venta:
    vendedor: str
    tipo: TipoVenta
    items: list[ItemVenta] = field(default_factory=list)
    fecha: datetime = field(default_factory=datetime.now)
    id: Optional[int] = None
    cliente: str = ""
    cuotas: list[Cuota] = field(default_factory=list)
    cliente_id: Optional[int] = None  # None en ventas antiguas, que solo guardaban el nombre
    # Copia de los datos del cliente al momento de la venta (la factura no cambia si luego se edita al cliente).
    cliente_documento: str = ""
    cliente_telefono: str = ""
    garante_nombre: str = ""
    garante_telefono: str = ""

    def asignar_cliente(self, cliente) -> None:
        """Copia en la venta los datos del cliente (y de su garante, si lo tiene)."""
        self.cliente, self.cliente_id = cliente.nombre, cliente.id
        self.cliente_documento, self.cliente_telefono = cliente.documento, cliente.telefono
        self.garante_nombre, self.garante_telefono = cliente.garante_nombre, cliente.garante_telefono

    @property
    def numero_factura(self) -> str:
        return f"F-{self.id:06d}" if self.id is not None else "F-------"

    @property
    def total(self) -> float:
        return round(sum(i.subtotal for i in self.items), 2)

    @property
    def estado(self) -> EstadoVenta:
        """Contado: siempre PAGADA. Crédito: se deriva de sus cuotas."""
        if self.tipo is TipoVenta.CONTADO:
            return EstadoVenta.PAGADA
        pagadas = sum(1 for c in self.cuotas if c.estado is EstadoCuota.PAGADA)
        if pagadas == 0:
            return EstadoVenta.PENDIENTE
        return EstadoVenta.PAGADA if pagadas == len(self.cuotas) else EstadoVenta.EN_PAGO

    @property
    def saldo_pendiente(self) -> float:
        return round(sum(c.monto for c in self.cuotas if c.estado is EstadoCuota.PENDIENTE), 2)

    @property
    def tiene_mora(self) -> bool:
        return any(c.en_mora() for c in self.cuotas)

    @property
    def dias_mora_maxima(self) -> int:
        return max((c.dias_mora() for c in self.cuotas), default=0)

    @property
    def monto_financiado(self) -> float:
        """Total + interés simple sobre el precio original (no sobre saldo, no compuesto)."""
        return round(self.total * (1 + TASA_INTERES_MENSUAL * len(self.cuotas)), 2) if self.cuotas else self.total

    @property
    def total_a_pagar(self) -> float:
        """Lo que el cliente paga en total: el precio en contado, el financiado en crédito."""
        return self.monto_financiado if self.tipo is TipoVenta.CREDITO else self.total

    def cotizar_plazos(self, plazos: list[int]) -> list["CotizacionCredito"]:
        """RF-06: simula el costo en distintos plazos SIN modificar la venta ni tocar la base de datos."""
        cotizaciones = []
        for n in plazos:
            interes = round(self.total * TASA_INTERES_MENSUAL * n, 2)
            total_con_interes = round(self.total + interes, 2)
            cotizaciones.append(CotizacionCredito(
                n_cuotas=n, monto_cuota=round(total_con_interes / n, 2),
                total_a_pagar=total_con_interes, interes_total=interes,
            ))
        return cotizaciones

    def generar_plan(self, n_cuotas: int) -> None:
        """Reparte el total MÁS el interés simple (2% mensual) en cuotas mensuales;
        la última cuota absorbe el redondeo."""
        if not (MIN_CUOTAS <= n_cuotas <= MAX_CUOTAS):
            raise VentaInvalida(f"El número de cuotas debe estar entre {MIN_CUOTAS} y {MAX_CUOTAS}.")
        total_con_interes = round(self.total * (1 + TASA_INTERES_MENSUAL * n_cuotas), 2)
        base = round(total_con_interes / n_cuotas, 2)
        self.cuotas = []
        for i in range(1, n_cuotas + 1):
            monto = base if i < n_cuotas else round(total_con_interes - base * (n_cuotas - 1), 2)
            self.cuotas.append(Cuota(i, monto, self.fecha.date() + timedelta(days=30 * i)))

    def pagar_cuota(self, numero: int, cuando: Optional[datetime] = None) -> Cuota:
        """Regla de negocio: las cuotas se pagan en orden."""
        pendientes = [c for c in self.cuotas if c.estado is EstadoCuota.PENDIENTE]
        cuota = next((c for c in self.cuotas if c.numero == numero), None)
        if cuota is None:
            raise CuotaInvalida(f"La venta no tiene la cuota {numero}.")
        if cuota.estado is EstadoCuota.PAGADA:
            raise CuotaInvalida(f"La cuota {numero} ya fue pagada.")
        if cuota is not pendientes[0]:
            raise CuotaInvalida(f"Debe pagarse primero la cuota {pendientes[0].numero}.")
        cuota.estado = EstadoCuota.PAGADA
        cuota.fecha_pago = cuando or datetime.now()
        return cuota

    def validar(self) -> None:
        if not self.items:
            raise VentaInvalida("La venta debe tener al menos un producto.")
        if any(i.cantidad <= 0 for i in self.items):
            raise VentaInvalida("Las cantidades deben ser mayores a 0.")
        if not self.cliente.strip():
            raise VentaInvalida("La venta requiere los datos del cliente.")
        if self.tipo is TipoVenta.CREDITO and not self.cuotas:
            raise VentaInvalida("La venta a crédito requiere un plan de cuotas.")
