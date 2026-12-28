# Os códigos foram gerados com auxilio de I.A.
"""2FA para todos os usuários (agent_instructions_django.md, Seção 16.5)."""
import hashlib
import hmac
import secrets

from django.conf import settings
from django.core.checks import Error, Tags, Warning, register
from django.db import transaction

from apps.core.security import get_fernet_instance

from . import totp

ALFABETO = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'      # sem 0/O, 1/I/L
TOTAL_CODIGOS = 10


def mfa_exigida() -> bool:
    """Só o desenvolvimento local (DEBUG=True) pode desligar a 2FA; na dúvida, exige."""
    return settings.MFA_OBRIGATORIA or not settings.DEBUG


@register(Tags.security)
def checar_2fa(app_configs, **kwargs):
    if settings.MFA_OBRIGATORIA:
        return []
    if settings.DEBUG:
        return [Warning('2FA desligada (MFA_OBRIGATORIA=False): vale só neste ambiente de desenvolvimento local.',
                        hint='Religue antes de testar o fluxo de login.', id='accounts.W001')]
    return [Error('MFA_OBRIGATORIA=False só vale com DEBUG=True; aqui ela é ignorada e a 2FA continua exigida.',
                  hint='Remova MFA_OBRIGATORIA do .env deste ambiente.', id='accounts.E001')]


def cifrar(texto: str) -> str:
    return get_fernet_instance().encrypt(texto.encode()).decode()


def decifrar(token: str) -> str:
    return get_fernet_instance().decrypt(token.encode()).decode()


def _hash_codigo(codigo: str) -> str:
    limpo = ''.join(c for c in codigo.upper() if c.isalnum())
    return hmac.new(settings.HMAC_KEY.encode(), f'mfa:{limpo}'.encode(), hashlib.sha256).hexdigest()


def sortear(grupos: int, tamanho: int) -> str:
    return '-'.join(''.join(secrets.choice(ALFABETO) for _ in range(tamanho)) for _ in range(grupos))


def gerar_codigos(conta) -> list[str]:
    """Novos códigos de recuperação; os anteriores deixam de valer. Só o hash fica no banco."""
    codigos = [sortear(2, 6) for _ in range(TOTAL_CODIGOS)]
    conta.mfa_codigos = [_hash_codigo(c) for c in codigos]
    conta.save(update_fields=['mfa_codigos'])
    return codigos


def conferir(conta, codigo: str) -> str:
    """'totp', 'recuperacao' ou '' (recusado). Cada código vale uma única vez."""
    from .models import ContaSeguranca
    codigo = (codigo or '').strip()
    if not conta.mfa_ativa or not codigo or len(codigo) > 20:
        return ''
    passo = totp.verificar(decifrar(conta.mfa_segredo_cifrado), codigo)
    if passo is not None:
        # A gravação condicional impede o reuso mesmo com dois envios ao mesmo tempo
        usado = ContaSeguranca.objects.filter(pk=conta.pk, mfa_ultimo_passo__lt=passo).update(mfa_ultimo_passo=passo)
        return 'totp' if usado else ''
    alvo = _hash_codigo(codigo)
    with transaction.atomic():
        atual = ContaSeguranca.objects.select_for_update().get(pk=conta.pk)
        restantes = [h for h in atual.mfa_codigos if not hmac.compare_digest(h, alvo)]
        if len(restantes) == len(atual.mfa_codigos):
            return ''
        atual.mfa_codigos = restantes
        atual.save(update_fields=['mfa_codigos'])
    return 'recuperacao'
