# Os códigos foram gerados com auxilio de I.A.
"""
Limite de tentativas (agent_instructions_django.md, Seções 19.2 a 19.4).

O login é limitado por um backend de autenticação e pelos sinais do Django. Assim a regra vale para
todas as entradas: a página inicial, /auth/login/ e o Django Admin.
"""
import hashlib
import logging
import uuid

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.dispatch import receiver
from django.shortcuts import render
from django_ratelimit.core import get_usage

from .rede import rede_cliente

logger = logging.getLogger(__name__)
ESPERA_SEM_CACHE = 60       # cache fora do ar: conta e senha recusam (falha fechada)

CAMADAS_LOGIN = (           # nome, partes da chave, máximo, janela em segundos, bloqueia?
    ('conta_rede_5min', ('conta', 'rede'), 5, 5 * 60, True),
    ('conta_rede_15min', ('conta', 'rede'), 10, 15 * 60, True),
    ('conta_1h', ('conta',), 20, 60 * 60, False),        # só alerta: bloquear deixaria um estranho trancar o dono
    ('rede_15min', ('rede',), 100, 15 * 60, True),
)


def _hash(texto):
    return hashlib.sha256(texto.encode()).hexdigest()


def _uso(request, escopo, identificador, maximo, janela, contar):
    chave = _hash(identificador)
    geracao = cache.get(f'rl_geracao:{escopo}:{chave}', '')     # muda no acerto e zera a contagem
    return get_usage(request, group=f'hub.{escopo}', key=lambda g, r: f'{chave}{geracao}',
                     rate=f'{maximo}/{janela}s', increment=contar)


def bloqueio_restante(request, escopo, identificador, maximo, janela) -> int:
    """Segundos de bloqueio que faltam (0 = liberado). Não conta tentativa."""
    try:
        uso = _uso(request, escopo, identificador, maximo, janela, contar=False)
    except Exception:
        logger.exception('Rate limit sem cache no escopo %s', escopo)
        return ESPERA_SEM_CACHE
    if not uso:
        return 0
    if uso['count'] < maximo:
        # should_limit com contagem baixa: o cache não respondeu (falha fechada)
        return ESPERA_SEM_CACHE if uso['should_limit'] else 0
    return max(1, uso['time_left'])


def registrar_falha(request, escopo, identificador, maximo, janela) -> bool:
    """Conta uma falha. True quando a conta acaba de atingir o limite."""
    try:
        uso = _uso(request, escopo, identificador, maximo, janela, contar=True)
    except Exception:
        logger.exception('Rate limit sem cache no escopo %s', escopo)
        return False
    return bool(uso) and uso['count'] == maximo


def limpar_falhas(escopo, identificador, janela):
    try:
        cache.set(f'rl_geracao:{escopo}:{_hash(identificador)}', uuid.uuid4().hex, janela)
    except Exception:
        logger.exception('Rate limit sem cache no escopo %s', escopo)


def resposta_429(request, segundos):
    resposta = render(request, '429.html', {'minutos': max(1, -(-segundos // 60))}, status=429)
    resposta['Retry-After'] = str(segundos)
    return resposta


def _conta_normalizada(conta) -> str:
    return (conta or '').strip().lower()


def liberar_conta(conta):
    """Zera as falhas de login da conta em todas as redes (senha redefinida ou alterada)."""
    try:
        cache.set(f'rl_conta:{_hash(_conta_normalizada(conta))}', uuid.uuid4().hex, 60 * 60)
    except Exception:
        logger.exception('Rate limit sem cache ao liberar uma conta')


def _geracao_conta(conta) -> str:
    try:
        return cache.get(f'rl_conta:{_hash(conta)}', '')
    except Exception:       # quem decide a falha fechada é bloqueio_restante()
        return ''


def _chave(request, conta, partes):
    conta = _conta_normalizada(conta)
    valores = {'conta': conta + _geracao_conta(conta) if 'conta' in partes else '', 'rede': rede_cliente(request)}
    return '|'.join(valores[p] for p in partes)


def login_bloqueado(request, conta) -> int:
    return max(bloqueio_restante(request, f'login_{nome}', _chave(request, conta, partes), maximo, janela)
               for nome, partes, maximo, janela, bloqueia in CAMADAS_LOGIN if bloqueia)


class LimiteLoginBackend:
    """Primeiro backend da lista: não autentica ninguém, só interrompe quando há bloqueio."""

    def authenticate(self, request, username=None, **credenciais):
        if request is None or not username:
            return None
        segundos = login_bloqueado(request, username)
        if segundos:
            request.login_bloqueado_por = segundos
            raise PermissionDenied('Muitas tentativas de login.')
        return None


class LimiteLoginMiddleware:
    """Troca a tela de login pela página 429 quando a tentativa foi barrada."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resposta = self.get_response(request)
        segundos = getattr(request, 'login_bloqueado_por', 0)
        return resposta_429(request, segundos) if segundos else resposta


@receiver(user_login_failed, dispatch_uid='core_login_falhou')
def login_falhou(sender, credentials, request=None, **kwargs):
    conta = credentials.get('username')
    if request is None or not conta or getattr(request, 'login_bloqueado_por', 0):
        return
    for nome, partes, maximo, janela, bloqueia in CAMADAS_LOGIN:
        if registrar_falha(request, f'login_{nome}', _chave(request, conta, partes), maximo, janela):
            logger.warning('Limite de login atingido na camada %s (rede %s, bloqueia=%s)',
                           nome, rede_cliente(request), bloqueia)


@receiver(user_logged_in, dispatch_uid='core_login_acertou')
def login_acertou(sender, request, user, **kwargs):
    if request is None:
        return
    for nome, partes, _maximo, janela, _bloqueia in CAMADAS_LOGIN:
        if partes == ('conta', 'rede'):
            limpar_falhas(f'login_{nome}', _chave(request, user.get_username(), partes), janela)
