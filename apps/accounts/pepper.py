# Os códigos foram gerados com auxilio de I.A.
"""
Quem calcula o HMAC do pepper das senhas (agent_instructions_django.md, Seção 16.1).

O pepper é um segredo do sistema que fica fora do banco. O lugar recomendado é um KMS, que faz a conta
sem entregar a chave. Enquanto o projeto não tem KMS, ele fica no .env (PASSWORD_PEPPERS).
"""
import hashlib
import hmac

from django.conf import settings
from django.core.checks import Tags, Warning, register
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string

LOCAL = 'apps.accounts.pepper.local'


class PepperIndisponivel(Exception):
    """O serviço não respondeu. O login responde 503 neutro e não conta como senha errada."""


def local(versao: str, dados: bytes) -> bytes:
    """A chave vem do .env."""
    try:
        chave = settings.PASSWORD_PEPPERS[versao].encode()
    except KeyError as erro:
        raise PepperIndisponivel(f'versão {versao} sem chave') from erro
    return hmac.digest(chave, dados, hashlib.sha256)


def calcular(versao: str, dados: bytes) -> bytes:
    return import_string(settings.PEPPER_PROVEDOR)(versao, dados)


def validar_configuracao():
    """Chamada no ready() do AppConfig: sem pepper, o sistema não inicia."""
    if settings.PEPPER_PROVEDOR == LOCAL and len(settings.PASSWORD_PEPPERS.get(settings.PEPPER_VERSAO, '')) < 32:
        raise ImproperlyConfigured(
            'PASSWORD_PEPPERS sem chave de 32 ou mais caracteres para a versão atual. '
            'Gere uma e ponha no .env: PASSWORD_PEPPERS=v1=<chave> (passo a passo no README.md).')


@register(Tags.security)
def checar_pepper(app_configs, **kwargs):
    if settings.DEBUG or settings.PEPPER_PROVEDOR != LOCAL:
        return []
    return [Warning('O pepper das senhas está no .env. Quem invadir o servidor lê o .env e o banco juntos.',
                    hint='Sempre que possível, use um KMS e indique a função dele em PEPPER_PROVEDOR.',
                    id='accounts.W003')]
