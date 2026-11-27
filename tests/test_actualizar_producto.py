"""El administrador puede corregir precio, características, imagen y especificaciones del catálogo."""
import pytest

from application.use_cases.actualizar_producto import ActualizarProducto
from application.use_cases.registrar_producto import RegistrarProducto
from application.use_cases.registrar_venta_contado import RegistrarVentaContado
from domain.exceptions import DatosProductoInvalidos, ProductoNoEncontrado
from tests.fakes import RepoClientesEnMemoria, RepoProductosEnMemoria, RepoVentasEnMemoria
from tests.helpers import fabrica_clientes


@pytest.fixture
def m():
    productos = RepoProductosEnMemoria()
    return dict(
        productos=productos, alta=RegistrarProducto(productos), editar=ActualizarProducto(productos),
        ventas=RepoVentasEnMemoria(), clientes=RepoClientesEnMemoria(),
    )


def test_cambia_precio_caracteristicas_e_imagen(m):
    mouse = m["alta"].ejecutar("accesorio", "Mouse", 50, 10, stock_minimo=2, caracteristicas="Inalámbrico")
    p = m["editar"].ejecutar(mouse.id, "Mouse Logitech", 65.5, 12, 3, {}, "Inalámbrico\n1600 DPI", "nueva.png")
    guardado = m["productos"].obtener(mouse.id)
    assert (guardado.nombre, guardado.precio, guardado.stock, guardado.stock_minimo) == ("Mouse Logitech", 65.5, 12, 3)
    assert guardado.caracteristicas == "Inalámbrico\n1600 DPI" and guardado.imagen == "nueva.png"
    assert p.id == mouse.id and guardado.categoria.value == "accesorio"   # la categoría no cambia


def test_cambia_las_especificaciones_de_un_componente(m):
    cpu = m["alta"].ejecutar("componente", "Ryzen", 1200, 3, atributos={"tipo": "procesador", "socket": "AM4"})
    m["editar"].ejecutar(cpu.id, "Ryzen", 1200, 3, 0, {"tipo": "procesador", "socket": "AM5", "consumo_w": 105}, "", None)
    assert m["productos"].obtener(cpu.id).atributos == {"tipo": "procesador", "socket": "AM5", "consumo_w": 105}


def test_datos_invalidos_no_modifican_el_producto(m):
    mouse = m["alta"].ejecutar("accesorio", "Mouse", 50, 10, caracteristicas="Inalámbrico", imagen="a.png")
    with pytest.raises(DatosProductoInvalidos):
        m["editar"].ejecutar(mouse.id, "Mouse", 0, 10, 0, {}, "otra", None)
    with pytest.raises(DatosProductoInvalidos):
        m["editar"].ejecutar(mouse.id, "   ", 50, 10, 0, {}, "otra", None)
    guardado = m["productos"].obtener(mouse.id)
    assert (guardado.nombre, guardado.precio, guardado.caracteristicas, guardado.imagen) == ("Mouse", 50, "Inalámbrico", "a.png")


def test_un_componente_no_puede_perder_su_tipo(m):
    cpu = m["alta"].ejecutar("componente", "Ryzen", 1200, 3, atributos={"tipo": "procesador"})
    with pytest.raises(DatosProductoInvalidos):
        m["editar"].ejecutar(cpu.id, "Ryzen", 1200, 3, 0, {}, "", None)
    assert m["productos"].obtener(cpu.id).tipo == "procesador"


def test_producto_inexistente(m):
    with pytest.raises(ProductoNoEncontrado):
        m["editar"].ejecutar(99, "X", 10, 1, 0, {}, "", None)


def test_editar_el_catalogo_no_cambia_las_ventas_ya_hechas(m):
    """Cada venta guarda una copia de lo que se vendió: cambiar el precio hoy no altera la factura de ayer."""
    mouse = m["alta"].ejecutar("accesorio", "Mouse", 50, 10, caracteristicas="Inalámbrico")
    contado = RegistrarVentaContado(m["productos"], m["ventas"], m["clientes"])
    venta = contado.ejecutar("ana", fabrica_clientes(m["clientes"])("Juan"), [(mouse.id, 2)])

    m["editar"].ejecutar(mouse.id, "Mouse Gamer", 120, 8, 0, {}, "RGB", None)
    antes = m["ventas"].obtener(venta.id)
    assert antes.total == 100 and antes.items[0].precio_unitario == 50
    assert antes.items[0].nombre == "Mouse" and antes.items[0].caracteristicas == "Inalámbrico"
    nueva = contado.ejecutar("ana", fabrica_clientes(m["clientes"])("Juan"), [(mouse.id, 1)])
    assert nueva.total == 120 and nueva.items[0].nombre == "Mouse Gamer"
