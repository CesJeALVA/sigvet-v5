from domain.entities.usuario import Rol, Usuario
from domain.exceptions import CredencialesInvalidas, DatosUsuarioInvalidos, UsuarioDuplicado
from domain.ports.repositorios import IRepositorioUsuarios
from domain.ports.seguridad import IHasheadorContrasenas

MIN_LARGO_CONTRASENA = 6


class Autenticar:
    """RF-10: login. Mismo mensaje de error para usuario inexistente o contraseña errada."""

    def __init__(self, repo: IRepositorioUsuarios, hasheador: IHasheadorContrasenas):
        self._repo = repo
        self._hasheador = hasheador

    def ejecutar(self, username: str, contrasena: str) -> Usuario:
        usuario = self._repo.obtener_por_username(username.strip().lower())
        if (
            usuario is None
            or not usuario.activo
            or not self._hasheador.verificar(contrasena, usuario.password_hash)
        ):
            raise CredencialesInvalidas("Usuario o contraseña incorrectos.")
        return usuario


class RegistrarUsuario:
    def __init__(self, repo: IRepositorioUsuarios, hasheador: IHasheadorContrasenas):
        self._repo = repo
        self._hasheador = hasheador

    def ejecutar(self, username: str, contrasena: str, rol: str, nombre: str = "") -> Usuario:
        username = username.strip().lower()
        if not username:
            raise DatosUsuarioInvalidos("El usuario es obligatorio.")
        if len(contrasena) < MIN_LARGO_CONTRASENA:
            raise DatosUsuarioInvalidos(f"La contraseña debe tener al menos {MIN_LARGO_CONTRASENA} caracteres.")
        try:
            rol_enum = Rol(rol)
        except ValueError:
            raise DatosUsuarioInvalidos(f"Rol desconocido: {rol}")
        if self._repo.obtener_por_username(username):
            raise UsuarioDuplicado(f"El usuario '{username}' ya existe.")
        return self._repo.guardar(
            Usuario(username=username, rol=rol_enum, nombre=nombre.strip(),
                    password_hash=self._hasheador.hashear(contrasena))
        )


class ListarUsuarios:
    def __init__(self, repo: IRepositorioUsuarios):
        self._repo = repo

    def ejecutar(self) -> list[Usuario]:
        return self._repo.listar()
