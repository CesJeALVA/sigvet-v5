from application.use_cases.registrar_producto import RegistrarProducto
from tests.fakes import RepoProductosEnMemoria


def _caso():
    repo = RepoProductosEnMemoria()
    return RegistrarProducto(repo), repo


def test_registra_accesorio_asigna_id():
    caso, repo = _caso()
    p = caso.ejecutar("accesorio", "Mouse", 50, 10, stock_minimo=2)
    assert p.id == 1 and repo.obtener(1).nombre == "Mouse"


def test_registra_con_caracteristicas_e_imagen():
    caso, repo = _caso()
    p = caso.ejecutar("accesorio", "Mouse", 50, 10, caracteristicas="Inalámbrico, 1600 DPI", imagen="abc123.png")
    guardado = repo.obtener(p.id)
    assert guardado.caracteristicas == "Inalámbrico, 1600 DPI" and guardado.imagen == "abc123.png"


def test_producto_sin_caracteristicas_ni_imagen_queda_vacio():
    caso, repo = _caso()
    p = caso.ejecutar("accesorio", "Teclado", 100, 5)
    guardado = repo.obtener(p.id)
    assert guardado.caracteristicas == "" and guardado.imagen is None


def test_celular_se_registra_como_cualquier_producto_con_su_stock():
    caso, repo = _caso()
    p = caso.ejecutar("celular", "Galaxy", 2500, 6, stock_minimo=2)
    assert repo.obtener(p.id).stock == 6
