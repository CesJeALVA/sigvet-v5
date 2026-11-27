from abc import ABC, abstractmethod


class IHasheadorContrasenas(ABC):
    @abstractmethod
    def hashear(self, contrasena: str) -> str: ...

    @abstractmethod
    def verificar(self, contrasena: str, hash_guardado: str) -> bool: ...
