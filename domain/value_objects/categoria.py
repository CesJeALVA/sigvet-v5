from enum import Enum


class Categoria(str, Enum):
    COMPONENTE = "componente"
    LAPTOP = "laptop"
    ACCESORIO = "accesorio"
    CELULAR = "celular"
