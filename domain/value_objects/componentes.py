"""Tipos de componente de una PC y las especificaciones técnicas de cada uno.

Es el único lugar que sabe qué datos tiene cada pieza: el formulario de alta/edición se dibuja a partir de
`ESPECIFICACIONES` y el verificador de armado (`domain/services/compatibilidad.py`) lee las mismas claves.
Agregar una especificación nueva = agregar un `Campo` aquí.
"""
from dataclasses import dataclass
from typing import Optional

# Tipos de campo del formulario.
TEXTO, NUMERO, SI_NO, OPCIONES, MULTIOPCIONES, LISTA = "texto", "numero", "si_no", "opciones", "multiopciones", "lista"

FACTORES_PLACA = ["ATX", "Micro-ATX", "Mini-ITX", "E-ATX"]
INTERFACES_ALMACENAMIENTO = ["NVMe (M.2)", "SATA"]


@dataclass(frozen=True)
class Campo:
    clave: str
    etiqueta: str
    tipo: str = TEXTO
    opciones: tuple[str, ...] = ()
    ayuda: str = ""


@dataclass(frozen=True)
class TipoComponente:
    clave: str
    etiqueta: str            # "Procesador"
    requerido: bool          # una PC funcional necesita esta pieza
    multiple: bool           # puede haber más de una (varios módulos de RAM, varios discos)
    campos: tuple[Campo, ...] = ()


TIPOS_COMPONENTE: dict[str, TipoComponente] = {t.clave: t for t in (
    TipoComponente("procesador", "Procesador", True, False, (
        Campo("socket", "Socket", ayuda="Ej. AM4, AM5, LGA1700"),
        Campo("consumo_w", "Consumo (TDP) en W", NUMERO),
        Campo("graficos_integrados", "Tiene gráficos integrados", SI_NO),
        Campo("incluye_cooler", "Incluye disipador", SI_NO),
    )),
    TipoComponente("placa_madre", "Placa madre", True, False, (
        Campo("socket", "Socket", ayuda="Ej. AM4, AM5, LGA1700"),
        Campo("tipo_memoria", "Tipo de memoria", ayuda="Ej. DDR4, DDR5"),
        Campo("factor", "Formato", OPCIONES, tuple(FACTORES_PLACA)),
        Campo("ranuras_ram", "Ranuras de RAM", NUMERO),
        Campo("ranuras_m2", "Ranuras M.2", NUMERO),
    )),
    TipoComponente("ram", "Memoria RAM", True, True, (
        Campo("tipo_memoria", "Tipo de memoria", ayuda="Ej. DDR4, DDR5"),
        Campo("modulos", "Módulos del kit", NUMERO, ayuda="Un kit 2x8 GB son 2 módulos"),
    )),
    TipoComponente("almacenamiento", "Almacenamiento", True, True, (
        Campo("interfaz", "Interfaz", OPCIONES, tuple(INTERFACES_ALMACENAMIENTO)),
    )),
    TipoComponente("tarjeta_video", "Tarjeta de video", False, False, (
        Campo("consumo_w", "Consumo en W", NUMERO),
        Campo("longitud_mm", "Longitud en mm", NUMERO),
    )),
    TipoComponente("fuente_poder", "Fuente de poder", True, False, (
        Campo("potencia_w", "Potencia en W", NUMERO),
    )),
    TipoComponente("gabinete", "Gabinete", True, False, (
        Campo("factores", "Formatos de placa que admite", MULTIOPCIONES, tuple(FACTORES_PLACA)),
        Campo("longitud_gpu_max_mm", "Largo máximo de tarjeta de video (mm)", NUMERO),
        Campo("altura_cooler_max_mm", "Altura máxima del enfriador (mm)", NUMERO),
    )),
    TipoComponente("enfriador", "Enfriador de CPU", False, False, (
        Campo("sockets", "Sockets compatibles", LISTA, ayuda="Separados por coma: AM4, AM5, LGA1700"),
        Campo("altura_mm", "Altura en mm", NUMERO),
    )),
)}


def etiqueta_tipo(clave: Optional[str]) -> str:
    tipo = TIPOS_COMPONENTE.get(clave or "")
    return tipo.etiqueta if tipo else (clave or "?")
