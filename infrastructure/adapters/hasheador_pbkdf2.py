import hashlib
import hmac
import secrets

from domain.ports.seguridad import IHasheadorContrasenas

ITERACIONES = 120_000


class HasheadorPBKDF2(IHasheadorContrasenas):
    """Adaptador de seguridad con la librería estándar (sin dependencias extra).
    Formato guardado: pbkdf2_sha256$iteraciones$salt_hex$hash_hex"""

    def hashear(self, contrasena: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", contrasena.encode(), salt, ITERACIONES)
        return f"pbkdf2_sha256${ITERACIONES}${salt.hex()}${digest.hex()}"

    def verificar(self, contrasena: str, hash_guardado: str) -> bool:
        try:
            _, iteraciones, salt_hex, digest_hex = hash_guardado.split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", contrasena.encode(), bytes.fromhex(salt_hex), int(iteraciones)
            )
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(digest.hex(), digest_hex)
