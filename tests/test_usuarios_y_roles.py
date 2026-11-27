import pytest

from application.use_cases.usuarios import Autenticar, ListarUsuarios, RegistrarUsuario
from domain.entities.usuario import Rol, Usuario
from domain.exceptions import (
    AccesoDenegado, CredencialesInvalidas, DatosUsuarioInvalidos, UsuarioDuplicado,
)
from domain.permisos import Permiso, exigir_permiso, tiene_permiso
from domain.ports.repositorios import IRepositorioUsuarios
from infrastructure.adapters.hasheador_pbkdf2 import HasheadorPBKDF2


class RepoUsuariosEnMemoria(IRepositorioUsuarios):
    def __init__(self):
        self.datos: dict[str, Usuario] = {}

    def guardar(self, usuario):
        usuario.id = usuario.id or len(self.datos) + 1
        self.datos[usuario.username] = usuario
        return usuario

    def obtener_por_username(self, username):
        return self.datos.get(username)

    def listar(self):
        return list(self.datos.values())


@pytest.fixture
def casos():
    repo, h = RepoUsuariosEnMemoria(), HasheadorPBKDF2()
    return RegistrarUsuario(repo, h), Autenticar(repo, h), ListarUsuarios(repo), repo


def test_hasheador_no_guarda_texto_plano_y_verifica():
    h = HasheadorPBKDF2()
    hash1, hash2 = h.hashear("secreto123"), h.hashear("secreto123")
    assert "secreto123" not in hash1 and hash1 != hash2   # salt aleatorio
    assert h.verificar("secreto123", hash1)
    assert not h.verificar("otra", hash1)
    assert not h.verificar("x", "formato-roto")


def test_registro_y_login(casos):
    registrar, autenticar, listar, _ = casos
    u = registrar.ejecutar("  Ana ", "clave123", "vendedor", "Ana López")
    assert u.username == "ana" and u.rol is Rol.VENDEDOR and u.password_hash != "clave123"
    assert autenticar.ejecutar("ANA", "clave123").rol is Rol.VENDEDOR   # el usuario no distingue mayúsculas
    assert [x.username for x in listar.ejecutar()] == ["ana"]


def test_login_falla_con_el_mismo_mensaje(casos):
    registrar, autenticar, _, repo = casos
    registrar.ejecutar("ana", "clave123", "vendedor")
    with pytest.raises(CredencialesInvalidas) as e1:
        autenticar.ejecutar("ana", "mala")
    with pytest.raises(CredencialesInvalidas) as e2:
        autenticar.ejecutar("noexiste", "clave123")
    assert str(e1.value) == str(e2.value)
    repo.datos["ana"].activo = False
    with pytest.raises(CredencialesInvalidas):
        autenticar.ejecutar("ana", "clave123")


def test_validaciones_de_registro(casos):
    registrar, *_ = casos
    registrar.ejecutar("ana", "clave123", "vendedor")
    with pytest.raises(UsuarioDuplicado):
        registrar.ejecutar("ANA", "clave123", "admin" if False else "vendedor")
    with pytest.raises(DatosUsuarioInvalidos):
        registrar.ejecutar("", "clave123", "vendedor")
    with pytest.raises(DatosUsuarioInvalidos):
        registrar.ejecutar("beto", "123", "vendedor")
    with pytest.raises(DatosUsuarioInvalidos):
        registrar.ejecutar("beto", "clave123", "superusuario")


def test_matriz_de_permisos_rbac():
    assert tiene_permiso(Rol.VENDEDOR, Permiso.REGISTRAR_VENTA)
    assert not tiene_permiso(Rol.VENDEDOR, Permiso.REGISTRAR_PRODUCTO)
    assert not tiene_permiso(Rol.VENDEDOR, Permiso.VER_DASHBOARD)
    assert tiene_permiso(Rol.ENCARGADO, Permiso.REGISTRAR_PRODUCTO)
    assert not tiene_permiso(Rol.ENCARGADO, Permiso.REGISTRAR_VENTA)
    assert tiene_permiso(Rol.ADMIN, Permiso.GESTIONAR_USUARIOS)
    assert not tiene_permiso(Rol.ADMIN, Permiso.REGISTRAR_VENTA)  # el admin supervisa, no vende
    for rol in Rol:
        assert tiene_permiso(rol, Permiso.CONSULTAR_CATALOGO)
    with pytest.raises(AccesoDenegado):
        exigir_permiso(Rol.VENDEDOR, Permiso.GESTIONAR_USUARIOS)
