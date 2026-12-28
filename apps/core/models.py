# Os códigos foram gerados com auxilio de I.A.
"""Registro das buscas por código que falharam (Doc ① §21.1)."""
import logging
from datetime import timedelta

from django.conf import settings
from django.db import models, transaction
from django.db.models import F
from django.utils import timezone

from .codigos import LNLNModel, restricao_lnln

logger = logging.getLogger(__name__)


class EventoCodigo(LNLNModel):
    """Uma linha por evento, usuário, rede, rota e hora. Nunca guarda o código digitado."""

    # Tipo do código LNLN desta entidade no tipos.json
    LNLN_CLASSE = 'evento_codigo'

    hora = models.DateTimeField(db_index=True)
    evento = models.CharField(max_length=20)                # INVALIDO, INEXISTENTE ou SEM_PERMISSAO
    usuario = models.CharField(max_length=36)
    rede = models.CharField(max_length=43)
    rota = models.CharField(max_length=100)
    total = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Busca por código que falhou'
        verbose_name_plural = 'Buscas por código que falharam'
        constraints = [restricao_lnln('evento_codigo'), models.UniqueConstraint(fields=['hora', 'evento', 'usuario', 'rede', 'rota'], name='evento_codigo_unico')]


def somar_evento(evento: str, usuario: str, rede: str, rota: str) -> None:
    """Soma na hora atual e apaga o que passou do prazo: usuário e rede são dados pessoais (LGPD)."""
    agora = timezone.now()
    try:
        with transaction.atomic():
            linha, nova = EventoCodigo.objects.get_or_create(
                hora=agora.replace(minute=0, second=0, microsecond=0), evento=evento, usuario=usuario, rede=rede, rota=rota[:100])
            EventoCodigo.objects.filter(pk=linha.pk).update(total=F('total') + 1)
            if nova:
                EventoCodigo.objects.filter(hora__lt=agora - timedelta(days=settings.LNLN_EVENTOS_DIAS)).delete()
    except Exception:                                       # falha ao registrar não derruba a página
        logger.exception('Não foi possível registrar o evento de busca por código')
