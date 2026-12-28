# Os códigos foram gerados com auxilio de I.A.
"""TOTP (RFC 6238) só com a biblioteca padrão: HMAC-SHA1, 6 dígitos, passo de 30 s, tolerância de um passo."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote, urlencode

PASSO = 30
TOLERANCIA = 1


def novo_segredo() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def codigo(segredo: str, passo: int, digitos: int = 6) -> str:
    resumo = hmac.new(base64.b32decode(segredo), struct.pack('>Q', passo), hashlib.sha1).digest()
    inicio = resumo[-1] & 0x0F
    numero = struct.unpack('>I', resumo[inicio:inicio + 4])[0] & 0x7FFFFFFF
    return str(numero % 10 ** digitos).zfill(digitos)


def verificar(segredo: str, digitado: str, agora: float | None = None) -> int | None:
    """Devolve o passo aceito, para impedir o reuso, ou None."""
    digitado = digitado.replace(' ', '')
    if len(digitado) != 6 or not (digitado.isascii() and digitado.isdigit()):
        return None
    atual = int(time.time() if agora is None else agora) // PASSO
    aceito = None
    for passo in range(atual - TOLERANCIA, atual + TOLERANCIA + 1):
        if hmac.compare_digest(codigo(segredo, passo), digitado):
            aceito = passo
    return aceito


def uri(segredo: str, conta: str, emissor: str) -> str:
    parametros = urlencode({'secret': segredo, 'issuer': emissor}, quote_via=quote)
    return f'otpauth://totp/{quote(emissor)}:{quote(conta)}?{parametros}'
