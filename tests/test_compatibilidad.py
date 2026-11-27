"""Armado de una PC completa: compatibilidad entre todas las piezas."""
import pytest

from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.verificar_compatibilidad import VerificarCompatibilidad
from domain.exceptions import DatosProductoInvalidos, ProductoNoEncontrado
from tests.fakes import RepoProductosEnMemoria


class Banco:
    """Registra piezas y las identifica por una clave corta para armar combinaciones en cada prueba."""

    def __init__(self):
        self.repo = RepoProductosEnMemoria()
        self.alta = RegistrarProducto(self.repo)
        self.caso = VerificarCompatibilidad(self.repo)
        self.p = {}

    def add(self, clave, nombre, tipo, precio=100, stock=5, **atributos):
        self.p[clave] = self.alta.ejecutar("componente", nombre, precio, stock, atributos={"tipo": tipo, **atributos})
        return self

    def ids(self, *claves):
        return [self.p[c].id for c in claves]

    def verificar(self, *claves):
        return self.caso.ejecutar(self.ids(*claves))


@pytest.fixture
def b():
    banco = Banco()
    banco.add("cpu", "Ryzen 5 5600G", "procesador", 1200, socket="AM4", consumo_w=65, graficos_integrados=True, incluye_cooler=True)
    banco.add("cpu_sin_video", "Ryzen 5 5600", "procesador", 1100, socket="AM4", consumo_w=65, graficos_integrados=False, incluye_cooler=True)
    banco.add("cpu_igpu", "Core i5", "procesador", 1400, socket="LGA1700", consumo_w=65, graficos_integrados=True, incluye_cooler=True)
    banco.add("cpu_sin_cooler", "Ryzen 7", "procesador", 2300, socket="AM5", consumo_w=105, graficos_integrados=True, incluye_cooler=False)
    banco.add("placa", "B450", "placa_madre", 800, socket="AM4", tipo_memoria="DDR4", factor="Micro-ATX", ranuras_ram=4, ranuras_m2=1)
    banco.add("placa_mal", "Z790", "placa_madre", 1500, socket="LGA1700", tipo_memoria="DDR5", factor="ATX", ranuras_ram=2, ranuras_m2=2)
    banco.add("ram", "Kingston 16GB", "ram", 400, tipo_memoria="DDR4", modulos=2)
    banco.add("ram_ddr5", "Corsair DDR5", "ram", 700, tipo_memoria="DDR5", modulos=2)
    banco.add("nvme", "NVMe 500", "almacenamiento", 290, interfaz="NVMe (M.2)")
    banco.add("nvme2", "NVMe 1TB", "almacenamiento", 450, interfaz="NVMe (M.2)")
    banco.add("sata", "SATA 480", "almacenamiento", 230, interfaz="SATA")
    banco.add("gpu", "RTX 3060", "tarjeta_video", 2900, consumo_w=170, longitud_mm=242)
    banco.add("gpu_larga", "RTX 4070 Ti", "tarjeta_video", 6100, consumo_w=285, longitud_mm=336)
    banco.add("fuente500", "Fuente 500", "fuente_poder", 320, potencia_w=500)
    banco.add("fuente150", "Fuente 150", "fuente_poder", 100, potencia_w=150)
    banco.add("fuente300", "Fuente 300", "fuente_poder", 150, potencia_w=300)
    banco.add("caja_micro", "Gabinete Micro", "gabinete", 280, factores=["Micro-ATX", "Mini-ITX"], longitud_gpu_max_mm=280, altura_cooler_max_mm=150)
    banco.add("caja_atx", "Gabinete ATX", "gabinete", 520, factores=["ATX", "Micro-ATX"], longitud_gpu_max_mm=410, altura_cooler_max_mm=166)
    banco.add("cooler", "Hyper 212", "enfriador", 210, sockets=["AM4", "AM5", "LGA1700"], altura_mm=159)
    banco.add("cooler_intel", "Cooler Intel", "enfriador", 120, sockets=["LGA1700"], altura_mm=140)
    banco.p["mouse"] = banco.alta.ejecutar("accesorio", "Mouse", 50, 10)
    return banco


BASE = ["cpu", "placa", "ram", "nvme", "fuente500", "caja_micro"]


def test_un_armado_completo_y_compatible(b):
    r = b.verificar(*BASE, "gpu")
    assert r.compatible and r.completa and r.lista_para_armar
    assert r.problemas == [] and r.faltantes == []
    assert r.precio_total == 1200 + 800 + 400 + 290 + 320 + 280 + 2900
    assert r.consumo_estimado_w == 65 + 170 + 100 and r.potencia_fuente_w == 500


def test_compatibles_aunque_falten_piezas(b):
    r = b.verificar("cpu", "placa", "ram")
    assert r.compatible and r.problemas == []
    assert not r.completa and set(r.faltantes) == {"Almacenamiento", "Fuente de poder", "Gabinete"}


def test_incompatibles_reporta_problemas(b):
    r = b.verificar("cpu", "placa_mal", "ram")
    assert not r.compatible and len(r.problemas) == 2  # socket y tipo de memoria


def test_socket_y_memoria_ignoran_mayusculas_y_espacios(b):
    b.add("cpu_x", "CPU x", "procesador", socket=" am4 ")
    b.add("ram_x", "RAM x", "ram", tipo_memoria="ddr4")
    assert b.verificar("cpu_x", "placa", "ram_x").compatible


def test_dato_faltante_en_la_ficha_es_advertencia_no_incompatibilidad(b):
    b.add("cpu_sin_dato", "CPU sin socket", "procesador")
    r = b.verificar("cpu_sin_dato", "placa")
    assert r.compatible and any("socket" in a for a in r.advertencias)


def test_ranuras_de_ram(b):
    b.add("ram8", "Kit 4 módulos", "ram", tipo_memoria="DDR4", modulos=4)
    r = b.verificar("placa_mal", "ram_ddr5", "ram_ddr5")    # 4 módulos DDR5 en una placa de 2 ranuras
    assert not r.compatible and any("ranura" in p for p in r.problemas)
    assert b.verificar("placa", "ram8").compatible          # 4 módulos en 4 ranuras


def test_discos_nvme_contra_ranuras_m2(b):
    r = b.verificar("placa", "nvme", "nvme2")               # placa con 1 ranura M.2
    assert not r.compatible and any("M.2" in p for p in r.problemas)
    assert b.verificar("placa", "nvme", "sata").compatible  # un NVMe y uno SATA sí


def test_placa_contra_gabinete(b):
    r = b.verificar("placa_mal", "caja_micro")              # placa ATX en gabinete Micro-ATX
    assert not r.compatible and any("ATX" in p for p in r.problemas)
    assert b.verificar("placa_mal", "caja_atx").compatible


def test_tarjeta_de_video_contra_gabinete(b):
    r = b.verificar("gpu_larga", "caja_micro")
    assert not r.compatible and any("336" in p and "280" in p for p in r.problemas)
    assert b.verificar("gpu_larga", "caja_atx").compatible


def test_enfriador_contra_procesador_y_gabinete(b):
    r = b.verificar("cpu", "cooler_intel")                  # socket AM4 vs enfriador solo LGA1700
    assert not r.compatible and any("socket" in p for p in r.problemas)
    r = b.verificar("cooler", "caja_micro")                 # 159 mm en un gabinete de 150 mm
    assert not r.compatible and any("159" in p for p in r.problemas)
    assert b.verificar("cpu", "cooler", "caja_atx").compatible


def test_procesador_sin_cooler_y_sin_enfriador_avisa(b):
    assert any("disipador" in a for a in b.verificar("cpu_sin_cooler", "placa").advertencias)
    assert not any("disipador" in a for a in b.verificar("cpu_sin_cooler", "cooler").advertencias)


def test_sin_graficos_integrados_hace_falta_tarjeta_de_video(b):
    r = b.verificar("cpu_sin_video", "placa", "ram")        # Ryzen 5 5600 sin gráficos y sin tarjeta
    assert not r.compatible and any("salida de imagen" in p for p in r.problemas)
    assert b.verificar("cpu_sin_video", "placa", "gpu").compatible
    assert b.verificar("cpu", "placa", "ram").compatible    # con gráficos integrados no hace falta


def test_fuente_que_no_alcanza_o_con_poco_margen(b):
    # consumo estimado = CPU 65 + base 100 = 165 W
    r = b.verificar("cpu_igpu", "fuente150")
    assert not r.compatible and any("no alcanza" in p for p in r.problemas)
    r = b.verificar("cpu_igpu", "fuente300")                # alcanza, pero 300 > 165 * 1.25 → ok sin aviso
    assert r.compatible and not any("margen" in a for a in r.advertencias)
    r = b.verificar("cpu", "gpu", "fuente300")              # 65+170+100 = 335 > 300 → no alcanza
    assert not r.compatible
    r = b.verificar("cpu", "gpu", "fuente500")              # 335 W con una fuente de 500: alcanza
    assert r.compatible
    b.add("fuente380", "Fuente 380", "fuente_poder", potencia_w=380)
    r = b.verificar("cpu", "gpu", "fuente380")              # 335 * 1.25 = 418 > 380 → alcanza con poco margen
    assert r.compatible and any("poco margen" in a for a in r.advertencias)


def test_no_se_puede_repetir_una_pieza_unica(b):
    r = b.verificar("cpu", "cpu_igpu", "placa")
    assert not r.compatible and any("2 piezas" in p for p in r.problemas)
    assert b.verificar("placa", "ram", "ram_ddr5").compatible is False   # (la 2.ª RAM es DDR5) pero varias RAM se permiten


def test_avisa_si_una_pieza_esta_agotada(b):
    b.add("agotada", "Fuente agotada", "fuente_poder", stock=0, potencia_w=600)
    assert any("agotado" in a for a in b.verificar("cpu_igpu", "agotada").advertencias)


def test_requiere_dos_o_mas(b):
    with pytest.raises(DatosProductoInvalidos):
        b.caso.ejecutar(b.ids("cpu"))


def test_rechaza_no_componentes_y_ids_inexistentes(b):
    with pytest.raises(DatosProductoInvalidos):
        b.caso.ejecutar(b.ids("cpu", "mouse"))
    with pytest.raises(ProductoNoEncontrado):
        b.caso.ejecutar([b.p["cpu"].id, 999])
