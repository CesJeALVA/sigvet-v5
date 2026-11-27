from domain.entities.cliente import Cliente


def fabrica_clientes(repo):
    """Devuelve `cli(nombre) -> id`: crea el cliente (con garante completo) la primera vez y reutiliza el mismo después."""

    def cli(nombre: str) -> int:
        existente = next((c for c in repo.listar() if c.nombre == nombre), None)
        if existente:
            return existente.id
        n = len(repo.listar()) + 1
        return repo.guardar(Cliente(nombre, f"{1000000 + n}", "70000000", f"Garante de {nombre}", "71111111")).id

    return cli
