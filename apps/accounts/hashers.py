# Os códigos foram gerados com auxilio de I.A.
# apps/accounts/hashers.py — Argon2id com salt e, sobre o resultado, HMAC-SHA256 com o pepper (Seção 16.1)
import base64

from django.conf import settings
from django.contrib.auth.hashers import Argon2PasswordHasher, must_update_salt
from django.utils.crypto import constant_time_compare

from .pepper import calcular


class Argon2PepperPasswordHasher(Argon2PasswordHasher):
    """Guarda: argon2_pepper$<versão>$argon2id$v=19$m=…,t=…,p=…$<salt>$<HMAC>. O hash do Argon2id nunca é guardado."""

    algorithm = 'argon2_pepper'

    def _aplicar(self, argon, versao):
        """argon = 'argon2id$v=19$m=…$<salt>$<hash>'; o último campo dá lugar ao HMAC."""
        mac = base64.b64encode(calcular(versao, argon.encode())).decode().rstrip('=')
        return f"{self.algorithm}${versao}${argon.rsplit('$', 1)[0]}${mac}"

    def _separar(self, encoded):
        _, versao, argon = encoded.split('$', 2)
        return versao, argon

    def encode(self, password, salt):
        argon = super().encode(password, salt).removeprefix(f'{self.algorithm}$')
        return self._aplicar(argon, settings.PEPPER_VERSAO)

    def decode(self, encoded):
        versao, argon = self._separar(encoded)
        return {**super().decode(f'{self.algorithm}${argon}'), 'pepper': versao}

    def verify(self, password, encoded):
        versao, _ = self._separar(encoded)
        dados = self.decode(encoded)
        p = dados['params']
        argon = self._load_library().low_level.hash_secret(
            password.encode(), dados['salt'].encode('latin1'), time_cost=p.time_cost, memory_cost=p.memory_cost,
            parallelism=p.parallelism, hash_len=p.hash_len, type=p.type, version=p.version,
        ).decode('ascii').removeprefix('$')
        return constant_time_compare(self._aplicar(argon, versao), encoded)

    def must_update(self, encoded):
        dados = self.decode(encoded)
        atual, novo = dados['params'], self.params()
        novo.salt_len = atual.salt_len
        return (dados['pepper'] != settings.PEPPER_VERSAO or atual != novo
                or must_update_salt(dados['salt'], self.salt_entropy))

    def envolver(self, encoded):
        """Protege um hash do Argon2 do Django já gravado, sem conhecer a senha."""
        return self._aplicar(encoded.removeprefix('argon2$'), settings.PEPPER_VERSAO)
