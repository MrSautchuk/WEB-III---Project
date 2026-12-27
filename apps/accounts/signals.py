# Os códigos foram gerados com auxilio de I.A.
"""Marca a sessão no login e encerra as sessões quando o acesso da pessoa muda (Seção 16.8)."""
import logging
import time

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .servicos import auditar, conta_de, encerrar_sessoes

logger = logging.getLogger(__name__)


@receiver(user_logged_in, dispatch_uid='accounts_marcar_sessao')
def marcar_sessao(sender, request, user, **kwargs):
    from apps.marketplaces.enums import EventoAuditoriaEnum
    agora = int(time.time())
    request.session.update({'login_em': agora, 'ultima_atividade': agora,
                            'sessao_versao': conta_de(user).sessao_versao, 'mfa_ok': False})
    if getattr(request, 'META', None):          # os testes entram sem uma requisição real
        auditar(request, EventoAuditoriaEnum.LOGIN, 'Senha aceita.', user, autor=user)


@receiver(user_login_failed, dispatch_uid='accounts_login_falhou')
def login_falhou(sender, credentials, request=None, **kwargs):
    """Não grava o texto digitado: a pessoa pode ter posto a senha no campo de usuário."""
    from apps.marketplaces.enums import EventoAuditoriaEnum
    if request is None or getattr(request, 'login_bloqueado_por', 0):     # barrado: já houve alerta; não encher o banco
        return
    Usuario = get_user_model()
    alvo = Usuario.objects.filter(username=credentials.get('username') or '').first()
    if alvo:
        auditar(request, EventoAuditoriaEnum.LOGIN_FALHOU, 'Senha recusada.', alvo)


def _mudou(sender, instance, campos) -> bool:
    if not instance.pk:
        return False
    antes = sender.objects.filter(pk=instance.pk).values(*campos).first()
    return bool(antes) and any(antes[c] != getattr(instance, c) for c in campos)


@receiver(pre_save, sender=get_user_model(), dispatch_uid='accounts_usuario_mudou')
def usuario_mudou(sender, instance, update_fields=None, **kwargs):
    campos = ('is_active', 'is_staff', 'is_superuser')
    if update_fields is not None and not set(campos) & set(update_fields):
        return
    if _mudou(sender, instance, campos):
        encerrar_sessoes(instance)


@receiver(pre_save, sender='tenancy.PerfilUsuario', dispatch_uid='accounts_perfil_mudou')
def perfil_mudou(sender, instance, **kwargs):
    if _mudou(sender, instance, ('papel', 'loja_id')):
        encerrar_sessoes(instance.usuario)
