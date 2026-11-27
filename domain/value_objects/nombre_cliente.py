import unicodedata


def normalizar_nombre(nombre: str) -> str:
    """Clave para comparar clientes: sin tildes, sin mayúsculas y con espacios simples.

    'José  Pérez', 'jose perez' y ' JOSÉ PÉREZ ' son el mismo cliente.
    """
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", nombre) if unicodedata.category(c) != "Mn")
    return " ".join(sin_tildes.casefold().split())
