import pytest

from application.use_cases.clientes import ListarClientes, RegistrarCliente
from domain.entities.cliente import normalizar_documento
from domain.exceptions import ClienteDuplicado, ClienteInvalido
from tests.fakes import RepoClientesEnMemoria


@pytest.fixture
def casos():
    repo = RepoClientesEnMemoria()
    return RegistrarCliente(repo), ListarClientes(repo)


def alta(registrar, **cambios):
    datos = dict(nombre="Ana Mamani", documento="1234567", telefono="70000000",
                 garante_nombre="Pedro Mamani", garante_telefono="71111111")
    datos.update(cambios)
    return registrar.ejecutar(**datos)


def test_registra_cliente_con_garante(casos):
    registrar, listar = casos
    ana = alta(registrar, nombre="  Ana Mamani ")
    assert ana.id is not None and ana.nombre == "Ana Mamani" and ana.garante_nombre == "Pedro Mamani"
    assert [c.nombre for c in listar.ejecutar()] == ["Ana Mamani"]


def test_el_documento_se_normaliza_y_es_unico(casos):
    registrar, _ = casos
    assert alta(registrar, documento="1234567 cb").documento == "1234567CB"
    with pytest.raises(ClienteDuplicado):
        alta(registrar, nombre="Otra", documento=" 1234567CB ")


@pytest.mark.parametrize("campo", ["nombre", "documento", "telefono"])
def test_los_datos_del_cliente_son_obligatorios(casos, campo):
    registrar, listar = casos
    with pytest.raises(ClienteInvalido) as error:
        alta(registrar, **{campo: "   "})
    assert error.value.campos == (campo,) and listar.ejecutar() == []


def test_el_garante_es_opcional_pero_si_se_empieza_debe_quedar_completo(casos):
    registrar, listar = casos
    sin_garante = alta(registrar, garante_nombre="", garante_telefono="")
    assert sin_garante.id is not None and not sin_garante.tiene_garante
    with pytest.raises(ClienteInvalido) as error:
        alta(registrar, nombre="Otro", documento="999", garante_nombre="Pedro", garante_telefono="")
    assert error.value.campos == ("garante_telefono",)
    assert len(listar.ejecutar()) == 1


def test_informa_todos_los_campos_vacios_a_la_vez(casos):
    registrar, _ = casos
    with pytest.raises(ClienteInvalido) as error:
        alta(registrar, nombre="", documento="", telefono="")
    assert set(error.value.campos) == {"nombre", "documento", "telefono"}


def test_listar_filtra_por_nombre_o_documento(casos):
    registrar, listar = casos
    alta(registrar)
    alta(registrar, nombre="Luis Rojas", documento="7654321")
    assert [c.nombre for c in listar.ejecutar("rojas")] == ["Luis Rojas"]
    assert [c.nombre for c in listar.ejecutar("12345")] == ["Ana Mamani"]


def test_normalizar_documento():
    assert normalizar_documento(" 12 34 cb ") == "1234CB"
