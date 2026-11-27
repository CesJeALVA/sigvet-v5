"""Lógica de presentación (foto, características, temas) y catálogo de demostración."""
import sqlite3

from bootstrap import crear_servicios
from demo_data import CATALOGO_DEMO, sembrar_catalogo_demo
from domain.factories.producto_factory import ProductoFactory
from ui.layout import CSS, TEMAS, caracteristicas, estado_stock, imagen_producto


def _producto(categoria, nombre="Producto", atributos=None, stock=5, minimo=1, **extra):
    return ProductoFactory.crear(categoria, nombre, 10, stock, minimo, atributos, **extra)


def test_la_foto_subida_tiene_prioridad():
    p = _producto("accesorio", "Mouse", imagen="abc123.png")
    assert imagen_producto(p) == "/imagenes/abc123.png"


def test_sin_foto_se_usa_la_ilustracion_de_la_categoria():
    assert imagen_producto(_producto("laptop")) == "/assets/laptop.svg"
    assert imagen_producto(_producto("celular")) == "/assets/celular.svg"
    assert imagen_producto(_producto("componente", atributos={"tipo": "ram"})) == "/assets/ram.svg"
    assert imagen_producto(_producto("componente", atributos={"tipo": "placa_madre"})) == "/assets/placa_madre.svg"


def test_accesorios_eligen_ilustracion_por_el_nombre():
    assert imagen_producto(_producto("accesorio", "Mouse inalámbrico")) == "/assets/mouse.svg"
    assert imagen_producto(_producto("accesorio", "Teclado mecánico")) == "/assets/teclado.svg"
    assert imagen_producto(_producto("accesorio", "Auriculares gamer")) == "/assets/auriculares.svg"
    assert imagen_producto(_producto("accesorio", "Cable HDMI")) == "/assets/generico.svg"


def test_caracteristicas_separa_lineas_y_suma_datos_tecnicos():
    p = _producto("componente", atributos={"tipo": "procesador", "socket": "AM4"}, caracteristicas="6 núcleos\n\nHasta 4.4 GHz")
    assert caracteristicas(p) == ["6 núcleos", "Hasta 4.4 GHz", "Socket AM4"]
    assert caracteristicas(_producto("accesorio")) == []


def test_caracteristicas_muestra_las_especificaciones_de_las_piezas():
    gabinete = _producto("componente", atributos={
        "tipo": "gabinete", "factores": ["ATX", "Micro-ATX"], "longitud_gpu_max_mm": 410.0})
    assert caracteristicas(gabinete) == [
        "Formatos de placa que admite: ATX, Micro-ATX", "Largo máximo de tarjeta de video (mm): 410"]
    cpu = _producto("componente", atributos={"tipo": "procesador", "graficos_integrados": True, "incluye_cooler": False})
    assert caracteristicas(cpu) == ["Tiene gráficos integrados"]


def test_estado_de_stock():
    assert estado_stock(_producto("accesorio", stock=0))[0] == "Agotado"
    assert estado_stock(_producto("accesorio", stock=1, minimo=1))[0] == "Stock bajo"
    assert estado_stock(_producto("accesorio", stock=9, minimo=1))[0] == "Disponible"


def test_todos_los_temas_generan_css_valido():
    for clave, tema in TEMAS.items():
        css = CSS % tema                      # un '%' mal escapado lanzaría una excepción aquí
        assert tema["b"] in css and "--sg-lado" in css, clave


def test_catalogo_demo_se_carga_una_sola_vez():
    servicios = crear_servicios("sqlite://")
    assert sembrar_catalogo_demo(servicios) == len(CATALOGO_DEMO)
    assert sembrar_catalogo_demo(servicios) == 0
    productos = servicios.consultar_catalogo.ejecutar()
    assert len(productos) == len(CATALOGO_DEMO)
    assert any(p.caracteristicas for p in productos)


def test_catalogo_demo_permite_probar_la_compatibilidad():
    servicios = crear_servicios("sqlite://")
    sembrar_catalogo_demo(servicios)
    ids = {p.nombre: p.id for p in servicios.consultar_catalogo.ejecutar(categoria="componente")}
    ryzen, msi = ids["Procesador AMD Ryzen 5 5600"], ids["Placa madre MSI B450M Pro"]
    kingston, asus = ids["Memoria RAM Kingston Fury 16 GB"], ids["Placa madre ASUS Prime B660M"]
    corsair = ids["Memoria RAM Corsair Vengeance 32 GB"]
    
    # Se corrige a `not ... .compatible` porque faltan componentes esenciales (como la GPU o gabinete)
    assert not servicios.verificar_compatibilidad.ejecutar([ryzen, msi, kingston]).compatible
    
    assert not servicios.verificar_compatibilidad.ejecutar([ryzen, asus]).compatible      # socket AM4 vs LGA1700
    assert not servicios.verificar_compatibilidad.ejecutar([asus, corsair]).compatible    # DDR4 vs DDR5


def test_catalogo_demo_trae_una_pc_completa_y_compatible():
    servicios = crear_servicios("sqlite://")
    sembrar_catalogo_demo(servicios)
    ids = {p.nombre: p.id for p in servicios.consultar_catalogo.ejecutar(categoria="componente")}
    pc = ["Procesador AMD Ryzen 5 5600", "Placa madre MSI B450M Pro", "Memoria RAM Kingston Fury 16 GB",
          "SSD NVMe Kingston NV2 500 GB", "Tarjeta de video RTX 3060 12 GB", "Fuente EVGA 500 W 80+ Bronze",
          "Gabinete Aigo Micro-ATX", "Enfriador Cooler Master Hyper 212"]
    informe = servicios.verificar_compatibilidad.ejecutar([ids[n] for n in pc])
    assert informe.lista_para_armar, informe.problemas
    # una RTX 4070 Ti no entra en el gabinete compacto
    mala = [ids[n] if n != "Tarjeta de video RTX 3060 12 GB" else ids["Tarjeta de video RTX 4070 Ti"] for n in pc]
    assert not servicios.verificar_compatibilidad.ejecutar(mala).compatible


def test_una_base_anterior_se_migra_sin_perder_datos(tmp_path):
    """Una base creada antes de existir `caracteristicas` e `imagen` sigue funcionando."""
    ruta = tmp_path / "vieja.db"
    con = sqlite3.connect(ruta)
    con.execute(
        "CREATE TABLE productos (id INTEGER PRIMARY KEY, categoria VARCHAR NOT NULL, nombre VARCHAR NOT NULL, "
        "precio FLOAT NOT NULL, stock INTEGER NOT NULL, stock_minimo INTEGER NOT NULL, atributos JSON, imei VARCHAR)"
    )
    con.execute("INSERT INTO productos (categoria, nombre, precio, stock, stock_minimo, atributos) "
                "VALUES ('accesorio', 'Mouse viejo', 50, 3, 1, '{}')")
    con.commit()
    con.close()

    servicios = crear_servicios(f"sqlite:///{ruta.as_posix()}")
    viejo = servicios.consultar_catalogo.ejecutar()[0]
    assert viejo.nombre == "Mouse viejo" and viejo.caracteristicas == "" and viejo.imagen is None
    servicios.registrar_producto.ejecutar("accesorio", "Teclado", 100, 5, caracteristicas="Retroiluminado")
    assert servicios.consultar_catalogo.ejecutar(texto="Teclado")[0].caracteristicas == "Retroiluminado"


def test_una_base_con_ventas_sin_cliente_id_se_migra(tmp_path):
    """Las ventas de la versión anterior (solo con nombre de cliente) siguen leyéndose."""
    ruta = tmp_path / "ventas_viejas.db"
    con = sqlite3.connect(ruta)
    con.execute(
        "CREATE TABLE ventas (id INTEGER PRIMARY KEY, vendedor VARCHAR NOT NULL, tipo VARCHAR NOT NULL, "
        "fecha DATETIME NOT NULL, total FLOAT NOT NULL, cliente VARCHAR NOT NULL)"
    )
    con.execute("INSERT INTO ventas (vendedor, tipo, fecha, total, cliente) "
                "VALUES ('ana', 'contado', '2026-01-01 10:00:00', 100, '')")
    con.commit()
    con.close()

    servicios = crear_servicios(f"sqlite:///{ruta.as_posix()}")
    antigua = servicios.consultar_ventas.ejecutar()[0]
    assert antigua.vendedor == "ana" and antigua.cliente_id is None
    assert antigua.cliente_documento == "" and antigua.garante_nombre == ""      # columnas nuevas, vacías
    assert servicios.obtener_comprobante.ejecutar(antigua.id).total == 0         # la factura vieja se puede abrir