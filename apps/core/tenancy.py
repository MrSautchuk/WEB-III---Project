# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Resolve a loja (tenant) da requisição, conforme o Doc ① §10.6 e o ADR-003.
POR QUE FAZ: Um ponto só decide de qual loja são os dados. Quem não tem loja recebe None, nunca a loja de outra pessoa.
MULTI-TENANCY: Modo 'row': um banco só, com cada registro ligado à sua loja.
"""

from django.conf import settings
from django.core.checks import Error, Tags, register


def get_tenant_mode() -> str:
    """Modo de tenancy declarado no settings.py."""
    return settings.TENANCY_MODE


def get_tenant(request=None, explicit_tenant=None):
    """
    Loja do perfil da pessoa, ou None quando ela não tem uma (ex.: DEV, visitante).
    Tarefas, comandos e testes informam a loja em `explicit_tenant`. Quem chama deve tratar o None.
    """
    if explicit_tenant is not None:
        return explicit_tenant
    perfil = getattr(getattr(request, 'user', None), 'perfil', None)
    return getattr(perfil, 'loja', None)


@register(Tags.security)
def checar_modo_de_tenancy(app_configs, **kwargs):
    """Recusa iniciar em um modo que o código não atende, ou sem o ADR da decisão."""
    erros = []
    if settings.TENANCY_MODE != 'row':
        erros.append(Error(f"TENANCY_MODE='{settings.TENANCY_MODE}' não é atendido: este sistema tem várias lojas no mesmo banco.",
                           hint="Retire TENANCY_MODE do .env ou use 'row' (ADR-003).", id='core.E010'))
    if not getattr(settings, 'TENANCY_ADR', ''):
        erros.append(Error('TENANCY_ADR vazio: o modo multi-loja exige o ADR da decisão (Doc ① §10.6).', id='core.E011'))
    return erros
