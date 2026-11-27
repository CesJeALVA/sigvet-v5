from typing import Optional

from domain.entities.cliente import Cliente, normalizar_documento
from domain.exceptions import ClienteDuplicado
from domain.ports.repositorios import IRepositorioClientes


class RegistrarCliente:
    """Alta de un cliente. El documento de identidad es único. El garante es opcional:
    solo hace falta para vender a crédito."""

    def __init__(self, repo_clientes: IRepositorioClientes):
        self._clientes = repo_clientes

    def ejecutar(
        self, nombre: str, documento: str, telefono: str, garante_nombre: str = "", garante_telefono: str = ""
    ) -> Cliente:
        cliente = Cliente(
            nombre=nombre.strip(), documento=normalizar_documento(documento), telefono=telefono.strip(),
            garante_nombre=garante_nombre.strip(), garante_telefono=garante_telefono.strip(),
        )
        cliente.validar()
        if self._clientes.obtener_por_documento(cliente.documento):
            raise ClienteDuplicado(f"Ya existe un cliente con el documento {cliente.documento}.")
        return self._clientes.guardar(cliente)


class ListarClientes:
    def __init__(self, repo_clientes: IRepositorioClientes):
        self._clientes = repo_clientes

    def ejecutar(self, texto: Optional[str] = None) -> list[Cliente]:
        return self._clientes.listar(texto=(texto or "").strip())
