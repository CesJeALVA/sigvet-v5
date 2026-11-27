import pytest

from domain.entities.producto import Accesorio, Celular, Componente, Laptop
from domain.exceptions import CategoriaDesconocida, DatosProductoInvalidos
from domain.factories.producto_factory import ProductoFactory


def test_crea_cada_categoria():
    assert isinstance(ProductoFactory.crear("laptop", "HP", 5000, 2), Laptop)
    assert isinstance(ProductoFactory.crear("accesorio", "Mouse", 50, 10), Accesorio)
    assert isinstance(
        ProductoFactory.crear("componente", "Ryzen 5", 1200, 3, atributos={"tipo": "procesador"}), Componente
    )
    assert isinstance(ProductoFactory.crear("celular", "Galaxy", 2500, 4, 1), Celular)


def test_categoria_desconocida():
    with pytest.raises(CategoriaDesconocida):
        ProductoFactory.crear("televisor", "TV", 100, 1)


def test_componente_requiere_un_tipo_conocido():
    with pytest.raises(DatosProductoInvalidos):
        ProductoFactory.crear("componente", "Algo", 100, 1)
    with pytest.raises(DatosProductoInvalidos):
        ProductoFactory.crear("componente", "Algo", 100, 1, atributos={"tipo": "teletransportador"})
    for tipo in ("procesador", "placa_madre", "ram", "almacenamiento", "tarjeta_video", "fuente_poder", "gabinete", "enfriador"):
        assert ProductoFactory.crear("componente", tipo, 100, 1, atributos={"tipo": tipo}).tipo == tipo


def test_el_celular_ya_no_es_unidad_unica_ni_pide_imei():
    celular = ProductoFactory.crear("celular", "Galaxy", 2500, 7, stock_minimo=2)
    assert celular.stock == 7 and not hasattr(celular, "imei")
    assert celular.stock_bajo is False
    celular.stock = 2
    assert celular.stock_bajo is True      # como cualquier otro producto, genera alerta de reposición


def test_precio_invalido():
    with pytest.raises(DatosProductoInvalidos):
        ProductoFactory.crear("accesorio", "Mouse", 0, 1)
