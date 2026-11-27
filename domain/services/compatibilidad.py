"""Verificación del armado de una PC: ¿las piezas elegidas funcionan juntas y está completa?

Es lógica pura de negocio (sin base de datos ni interfaz). Distingue tres cosas:
  · problemas     → incompatibilidades reales: con esas piezas la PC no funciona o no se puede armar.
  · advertencias  → cosas a revisar (poco margen de fuente, datos que faltan en la ficha de una pieza...).
  · faltantes     → piezas imprescindibles que todavía no se eligieron.
"""
import re
from dataclasses import dataclass, field
from typing import Optional

from domain.entities.producto import Componente
from domain.value_objects.componentes import TIPOS_COMPONENTE, etiqueta_tipo

CONSUMO_BASE_W = 100        # placa, RAM, discos y ventiladores: estimación fija
MARGEN_RECOMENDADO = 1.25   # la fuente debería superar el consumo estimado en un 25 %


@dataclass
class InformeArmado:
    problemas: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    faltantes: list[str] = field(default_factory=list)
    consumo_estimado_w: Optional[int] = None
    potencia_fuente_w: Optional[int] = None
    precio_total: float = 0.0

    @property
    def compatible(self) -> bool:
        """Sin incompatibilidades (aunque falten piezas por elegir)."""
        return not self.problemas

    @property
    def completa(self) -> bool:
        return not self.faltantes

    @property
    def lista_para_armar(self) -> bool:
        return self.compatible and self.completa


# ------------------------------------------------------------------ utilidades de lectura de atributos
def _norm(valor) -> str:
    """'Micro-ATX', 'micro atx' y 'MICROATX' son lo mismo; 'am4' y 'AM4' también."""
    return re.sub(r"[\s\-_]", "", str(valor)).casefold()


def _lista(valor) -> list[str]:
    if valor is None or valor == "":
        return []
    if isinstance(valor, (list, tuple, set)):
        return [str(v) for v in valor if str(v).strip()]
    return [x.strip() for x in str(valor).split(",") if x.strip()]


def _num(c: Componente, clave: str) -> Optional[float]:
    valor = c.atributos.get(clave)
    if valor in (None, ""):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _texto(c: Componente, clave: str) -> Optional[str]:
    valor = c.atributos.get(clave)
    return str(valor).strip() if valor not in (None, "") else None


def _por_tipo(componentes: list[Componente], tipo: str) -> list[Componente]:
    return [c for c in componentes if c.tipo == tipo]


def _es_nvme(c: Componente) -> bool:
    return "nvme" in _norm(c.atributos.get("interfaz", "")) or "m2" in _norm(c.atributos.get("interfaz", ""))


# ------------------------------------------------------------------ el verificador
def evaluar_armado(componentes: list[Componente]) -> InformeArmado:
    inf = InformeArmado(precio_total=round(sum(c.precio for c in componentes), 2))

    # 1) Cantidades: piezas que faltan y piezas que no pueden repetirse.
    for clave, tipo in TIPOS_COMPONENTE.items():
        elegidas = _por_tipo(componentes, clave)
        if not elegidas and tipo.requerido:
            inf.faltantes.append(tipo.etiqueta)
        if len(elegidas) > 1 and not tipo.multiple:
            inf.problemas.append(
                f"Eligió {len(elegidas)} piezas de tipo «{tipo.etiqueta}» ({', '.join(c.nombre for c in elegidas)}); "
                "una PC lleva solo una."
            )

    cpu = next(iter(_por_tipo(componentes, "procesador")), None)
    placa = next(iter(_por_tipo(componentes, "placa_madre")), None)
    gpu = next(iter(_por_tipo(componentes, "tarjeta_video")), None)
    fuente = next(iter(_por_tipo(componentes, "fuente_poder")), None)
    caja = next(iter(_por_tipo(componentes, "gabinete")), None)
    cooler = next(iter(_por_tipo(componentes, "enfriador")), None)
    rams = _por_tipo(componentes, "ram")
    discos = _por_tipo(componentes, "almacenamiento")

    def comparar(a: Componente, b: Componente, clave: str, nombre_dato: str) -> None:
        va, vb = _texto(a, clave), _texto(b, clave)
        if va is None or vb is None:
            falta = a if va is None else b
            inf.advertencias.append(
                f"No se pudo comprobar el {nombre_dato} entre {a.nombre} y {b.nombre}: "
                f"a «{falta.nombre}» le falta ese dato en su ficha."
            )
        elif _norm(va) != _norm(vb):
            inf.problemas.append(
                f"{a.nombre} ({nombre_dato}: {va}) no es compatible con {b.nombre} ({nombre_dato}: {vb})."
            )

    # 2) Procesador ↔ placa madre.
    if cpu and placa:
        comparar(cpu, placa, "socket", "socket")

    # 3) Memoria RAM ↔ placa madre (tipo y cantidad de ranuras).
    if placa:
        for ram in rams:
            comparar(ram, placa, "tipo_memoria", "tipo de memoria")
        modulos = sum(int(_num(r, "modulos") or 1) for r in rams)
        ranuras = _num(placa, "ranuras_ram")
        if rams and ranuras is not None and modulos > ranuras:
            inf.problemas.append(
                f"Los módulos de RAM elegidos ({modulos}) no caben en la placa {placa.nombre}, "
                f"que tiene {int(ranuras)} ranura(s)."
            )

    # 4) Discos NVMe ↔ ranuras M.2 de la placa.
    if placa:
        nvme = [d for d in discos if _es_nvme(d)]
        m2 = _num(placa, "ranuras_m2")
        if nvme and m2 is None:
            inf.advertencias.append(f"No se pudo comprobar las ranuras M.2: a «{placa.nombre}» le falta ese dato en su ficha.")
        elif nvme and len(nvme) > m2:
            inf.problemas.append(
                f"Eligió {len(nvme)} disco(s) NVMe pero la placa {placa.nombre} tiene {int(m2)} ranura(s) M.2."
            )

    # 5) Placa madre ↔ gabinete.
    if placa and caja:
        factor, admitidos = _texto(placa, "factor"), _lista(caja.atributos.get("factores"))
        if factor is None or not admitidos:
            falta = placa if factor is None else caja
            inf.advertencias.append(
                f"No se pudo comprobar que la placa entre en el gabinete: a «{falta.nombre}» le falta el dato del formato."
            )
        elif _norm(factor) not in {_norm(f) for f in admitidos}:
            inf.problemas.append(
                f"La placa {placa.nombre} es {factor} y el gabinete {caja.nombre} solo admite {', '.join(admitidos)}."
            )

    # 6) Tarjeta de video ↔ gabinete (largo).
    if gpu and caja:
        largo, maximo = _num(gpu, "longitud_mm"), _num(caja, "longitud_gpu_max_mm")
        if largo is not None and maximo is not None and largo > maximo:
            inf.problemas.append(
                f"La tarjeta de video {gpu.nombre} mide {int(largo)} mm y el gabinete {caja.nombre} "
                f"admite hasta {int(maximo)} mm."
            )

    # 7) Enfriador ↔ procesador (socket) y ↔ gabinete (altura).
    if cooler:
        if cpu:
            socket_cpu, sockets = _texto(cpu, "socket"), _lista(cooler.atributos.get("sockets"))
            if socket_cpu is None or not sockets:
                falta = cpu if socket_cpu is None else cooler
                inf.advertencias.append(
                    f"No se pudo comprobar el enfriador con el procesador: a «{falta.nombre}» le falta el dato del socket."
                )
            elif _norm(socket_cpu) not in {_norm(x) for x in sockets}:
                inf.problemas.append(
                    f"El enfriador {cooler.nombre} no admite el socket {socket_cpu} del procesador {cpu.nombre}."
                )
        if caja:
            altura, maximo = _num(cooler, "altura_mm"), _num(caja, "altura_cooler_max_mm")
            if altura is not None and maximo is not None and altura > maximo:
                inf.problemas.append(
                    f"El enfriador {cooler.nombre} mide {int(altura)} mm y el gabinete {caja.nombre} "
                    f"admite hasta {int(maximo)} mm."
                )
    elif cpu and cpu.atributos.get("incluye_cooler") is False:
        inf.advertencias.append(f"El procesador {cpu.nombre} no incluye disipador y no eligió un enfriador.")

    # 8) Salida de video: sin gráficos integrados y sin tarjeta de video la PC no muestra imagen.
    if cpu and gpu is None and cpu.atributos.get("graficos_integrados") is False:
        inf.problemas.append(
            f"El procesador {cpu.nombre} no tiene gráficos integrados y no eligió una tarjeta de video: "
            "la PC no tendría salida de imagen."
        )

    # 9) Consumo estimado ↔ potencia de la fuente.
    consumo_cpu = _num(cpu, "consumo_w") if cpu else None
    if consumo_cpu is not None:
        consumo_gpu = (_num(gpu, "consumo_w") or 0) if gpu else 0
        if gpu and _num(gpu, "consumo_w") is None:
            inf.advertencias.append(f"No se pudo incluir a {gpu.nombre} en el consumo: le falta el dato de consumo.")
        inf.consumo_estimado_w = int(round(consumo_cpu + consumo_gpu + CONSUMO_BASE_W))
    if fuente:
        potencia = _num(fuente, "potencia_w")
        inf.potencia_fuente_w = int(potencia) if potencia is not None else None
        if potencia is None:
            inf.advertencias.append(f"No se pudo comprobar la fuente: a «{fuente.nombre}» le falta la potencia en su ficha.")
        elif inf.consumo_estimado_w is not None:
            if potencia < inf.consumo_estimado_w:
                inf.problemas.append(
                    f"La fuente {fuente.nombre} ({int(potencia)} W) no alcanza: el consumo estimado es "
                    f"{inf.consumo_estimado_w} W."
                )
            elif potencia < inf.consumo_estimado_w * MARGEN_RECOMENDADO:
                inf.advertencias.append(
                    f"La fuente {fuente.nombre} ({int(potencia)} W) alcanza, pero con poco margen para un consumo "
                    f"estimado de {inf.consumo_estimado_w} W."
                )

    # 10) Disponibilidad.
    for c in componentes:
        if c.stock <= 0:
            inf.advertencias.append(f"«{c.nombre}» está agotado en el inventario.")

    return inf
