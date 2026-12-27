# Os códigos foram gerados com auxilio de I.A.
"""Busca por LNLN: limite, registro e resposta que não revela se o código existe (Doc ① §19.4)."""
import logging

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .codigos import registro
from .models import somar_evento
from .ratelimit import bloqueio_restante, registrar_falha
from .rede import rede_cliente

logger = logging.getLogger(__name__)

LIMITES_CODIGO = (     # nome, eventos que contam, parte da chave, máximo, janela em segundos, bloqueia?
    ('codigo_invalido', ('INVALIDO',), 'usuario', 20, 60, True),
    ('codigo_nao_encontrado', ('INEXISTENTE', 'SEM_PERMISSAO'), 'usuario', 5, 60, True),   # juntos, de propósito
    ('codigo_rede', ('INVALIDO', 'INEXISTENTE', 'SEM_PERMISSAO'), 'rede', 100, 15 * 60, True),
    ('codigo_sem_permissao', ('SEM_PERMISSAO',), 'usuario', 3, 10 * 60, False),            # só alerta
    ('codigo_total', ('INEXISTENTE', 'SEM_PERMISSAO'), 'sistema', settings.LNLN_ALERTA_TOTAL, 60, False),
)


class CodigoInvalido(Exception):
    """Erro de digitação: a view responde 400 com "Confira o código digitado.". Não diz nada sobre o banco."""


class MuitasTentativas(Exception):
    """A view responde com resposta_429(request, erro.segundos)."""

    def __init__(self, segundos: int):
        self.segundos = segundos
        super().__init__(segundos)


def buscar_codigo(request, escopo_da_classe, digitado: str):
    """
    Objeto do código digitado ou None. `escopo_da_classe(classe)` devolve o queryset JÁ filtrado por quem pede.
    Inexistente e sem permissão devolvem o mesmo None; só o registro interno os distingue.
    Código com erro de digitação levanta CodigoInvalido, sem consultar tabela de registros.
    """
    rota = request.resolver_match.view_name
    if rota not in settings.LNLN_ENTRADAS:
        raise ImproperlyConfigured(f'{rota} recebe LNLN e não está em LNLN_ENTRADAS.')
    chaves = {'usuario': str(request.user.pk), 'rede': rede_cliente(request), 'sistema': 'todos'}
    if settings.LNLN_BUSCA_MODO != 'observar':
        espera = max(bloqueio_restante(request, nome, chaves[parte], maximo, janela)
                     for nome, _, parte, maximo, janela, bloqueia in LIMITES_CODIGO if bloqueia)
        if espera:
            raise MuitasTentativas(espera)

    r = registro().validar(digitado[:64])
    evento = 'INVALIDO'
    if r:
        evento = 'INEXISTENTE'
        for classe in registro().classes(r.canonico):
            escopo = escopo_da_classe(classe)
            objeto = escopo.filter(codigo=r.canonico).first()
            if objeto:
                return objeto
            # Segunda consulta, sem escopo: só para o registro interno. O resultado NÃO sai desta função.
            if escopo.model._base_manager.filter(codigo=r.canonico).exists():
                evento = 'SEM_PERMISSAO'

    somar_evento(evento, chaves['usuario'], chaves['rede'], rota)
    for nome, eventos, parte, maximo, janela, _ in LIMITES_CODIGO:
        if evento in eventos and registrar_falha(request, nome, chaves[parte], maximo, janela):
            logger.warning('Alerta de busca por código: limite %s atingido (%s %s)', nome, parte, chaves[parte])
    if evento == 'INVALIDO':
        raise CodigoInvalido
    return None
