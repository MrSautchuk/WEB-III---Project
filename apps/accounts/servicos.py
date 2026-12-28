# Os códigos foram gerados com auxilio de I.A.
"""
Regras de conta: senha temporária, troca, revogação da 2FA, auditoria e avisos
(agent_instructions_django.md, Seções 16.3 a 16.9). Senha, código e segredo nunca vão para log ou auditoria.
"""
import logging
from datetime import timedelta
from threading import Thread

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.db.models import F
from django.template.loader import render_to_string
from django.utils import timezone

from apps.core.ratelimit import liberar_conta
from apps.core.rede import ip_cliente

from .mfa import sortear
from .models import ContaSeguranca

logger = logging.getLogger(__name__)


def conta_de(usuario) -> ContaSeguranca:
    try:
        return usuario.conta
    except ContaSeguranca.DoesNotExist:
        conta, _ = ContaSeguranca.objects.get_or_create(usuario=usuario)
        usuario.conta = conta
        return conta


def encerrar_sessoes(usuario) -> int:
    """Encerra todas as sessões da pessoa. Devolve a versão nova."""
    conta = conta_de(usuario)
    ContaSeguranca.objects.filter(pk=conta.pk).update(sessao_versao=F('sessao_versao') + 1)
    conta.refresh_from_db(fields=['sessao_versao'])
    return conta.sessao_versao


def auditar(request, evento, detalhes, afetado=None, autor=None):
    from apps.marketplaces.models import LogAuditoria
    if autor is None and request is not None and request.user.is_authenticated:
        autor = request.user
    loja = getattr(getattr(afetado or autor, 'perfil', None), 'loja', None)
    LogAuditoria.objects.create(loja=loja, autor=autor, usuario_afetado=afetado or autor, evento=evento,
                                detalhes=detalhes, ip_origem=ip_cliente(request) if request is not None else None)


# ---------- E-mail ----------

def recuperacao_por_email_ativa() -> bool:
    """Modo A. Sem provedor real, só funciona no desenvolvimento (o e-mail sai no terminal)."""
    return settings.ACCOUNTS_RECUPERACAO_EMAIL and (settings.EMAIL_PROVEDOR != 'console' or settings.DEBUG
                                                    or settings.IS_TESTING)


def _despachar(mensagem):
    try:
        mensagem.send()
    except Exception as erro:       # sem o conteúdo nem o destinatário no log
        logger.error('Falha ao enviar e-mail de conta: %s', type(erro).__name__)


def enviar_email(destinatario, assunto, modelo, contexto):
    """Envia texto e HTML depois do commit. Falha nunca muda a resposta ao usuário."""
    if not destinatario:
        return
    contexto = {**contexto, 'assunto': assunto}
    mensagem = EmailMultiAlternatives(assunto, render_to_string(f'{modelo}.txt', contexto),
                                      settings.DEFAULT_FROM_EMAIL, [destinatario])
    mensagem.attach_alternative(render_to_string(f'{modelo}.html', contexto), 'text/html')
    if settings.EMAIL_PROVEDOR == 'console' or settings.IS_TESTING:
        transaction.on_commit(lambda: _despachar(mensagem))
    else:                           # em segundo plano: a demora do envio revelaria se a conta existe
        transaction.on_commit(lambda: Thread(target=_despachar, args=(mensagem,), daemon=True).start())


def avisar(usuario, assunto, *linhas):
    enviar_email(usuario.email, assunto, 'emails/aviso', {'usuario': usuario, 'linhas': linhas})


# ---------- Senha ----------

def _sortear_senha(usuario) -> str:
    for _ in range(20):
        senha = sortear(4, 4)
        try:
            validate_password(senha, usuario)
        except ValidationError:
            continue
        return senha
    raise RuntimeError('Não foi possível gerar uma senha aceita pelos validadores.')


def marcar_senha_de_terceiro(usuario):
    """Senha definida por outra pessoa ou por um processo: troca obrigatória no próximo acesso."""
    conta = conta_de(usuario)
    conta.deve_trocar_senha = True
    conta.senha_temporaria_expira_em = timezone.now() + timedelta(hours=settings.SENHA_TEMPORARIA_HORAS)
    conta.save(update_fields=['deve_trocar_senha', 'senha_temporaria_expira_em'])


def definir_senha_temporaria(request, alvo, conta_nova=False) -> str:
    """Gera a senha, encerra as sessões do alvo e o desbloqueia. Devolve a senha para exibição única."""
    from apps.marketplaces.enums import EventoAuditoriaEnum
    with transaction.atomic():
        senha = _sortear_senha(alvo)
        alvo.set_password(senha)
        alvo.save(update_fields=['password'])
        marcar_senha_de_terceiro(alvo)
        encerrar_sessoes(alvo)
        auditar(request, EventoAuditoriaEnum.SENHA_TEMPORARIA,
                f"Senha temporária gerada para '{alvo.username}', válida por {settings.SENHA_TEMPORARIA_HORAS} h.", alvo)
        if not conta_nova:
            avisar(alvo, 'Sua senha foi redefinida',
                   'Um responsável redefiniu a sua senha e vai entregar a você uma senha temporária.',
                   'Ela deve ser trocada no primeiro acesso. Se você não pediu isso, avise o responsável pela sua loja.')
    liberar_conta(alvo.get_username())
    return senha


def concluir_troca(request, usuario, por_email=False) -> int:
    """Efeitos da senha escolhida pelo próprio titular. Devolve a nova versão da sessão."""
    from apps.marketplaces.enums import EventoAuditoriaEnum
    with transaction.atomic():
        conta = conta_de(usuario)
        conta.deve_trocar_senha = False
        conta.senha_temporaria_expira_em = None
        conta.senha_alterada_em = timezone.now()
        conta.save(update_fields=['deve_trocar_senha', 'senha_temporaria_expira_em', 'senha_alterada_em'])
        versao = encerrar_sessoes(usuario)
        origem = 'pelo link do e-mail' if por_email else 'pelo titular'
        auditar(request, EventoAuditoriaEnum.SENHA_ALTERADA, f"Senha alterada {origem}.", usuario, autor=usuario)
        avisar(usuario, 'Sua senha foi alterada', 'A senha da sua conta foi alterada.',
               'Se não foi você, avise o responsável pela sua loja imediatamente.')
    liberar_conta(usuario.get_username())
    return versao


def revogar_2fa(request, alvo):
    """Perda do dispositivo: apaga segredo e códigos. O próximo login exige novo cadastro."""
    from apps.marketplaces.enums import EventoAuditoriaEnum
    with transaction.atomic():
        conta = conta_de(alvo)
        conta.mfa_ativa = False
        conta.mfa_segredo_cifrado = ''
        conta.mfa_codigos = []
        conta.save(update_fields=['mfa_ativa', 'mfa_segredo_cifrado', 'mfa_codigos'])
        encerrar_sessoes(alvo)
        auditar(request, EventoAuditoriaEnum.MFA_REVOGADA, f"2FA de '{alvo.username}' revogada.", alvo)
        avisar(alvo, 'Sua verificação em duas etapas foi revogada',
               'Um responsável removeu o dispositivo da sua verificação em duas etapas.',
               'No próximo acesso você cadastra outro. Se você não pediu isso, avise o responsável pela sua loja.')
