# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Leva aos canais o saldo real depois de uma venda e insiste até haver confirmação (RN-05 / ADR-028).
POR QUE FAZ: O canal só para de vender quando aceita o saldo novo. Falha nunca pode parecer sucesso.
COMO: solicitar() grava o pedido de envio junto com a venda; o envio sai depois do commit. O que falhar volta por
      `manage.py reenviar_estoque`. Vale para todos os canais: o que não tem integração vira tarefa manual com aviso.
MULTI-TENANCY: As linhas nascem do produto da loja; as telas filtram por conta__loja.
"""
import logging
from datetime import timedelta
from functools import partial

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.marketplaces.connectors.factory import get_connector_for_conta

from .models import Anuncio, EnvioEstoque, HistoricoSincronizacaoAnuncio

logger = logging.getLogger(__name__)

ESPERAS = (1, 2, 5, 15, 30, 60)                             # minutos; a última se repete até o canal aceitar
RESERVA = timedelta(minutes=3)                              # maior que o pior caso de um envio (tempos limite e repetições)
SEM_CONFIRMACAO = Q(situacao=EnvioEstoque.MANUAL) | Q(situacao=EnvioEstoque.PENDENTE, tentativas__gt=0)


def solicitar(produto, anuncio=None) -> None:
    """Chame com o produto já salvo, na mesma transação da venda. `anuncio`: o vendido, quando não tem composição."""
    alvos = {(v.conta_marketplace_id, v.item_id_externo): produto.estoque for v in produto.anuncios.all()}
    if anuncio and not anuncio.itens_composicao.exists():
        alvos[anuncio.conta_id, anuncio.item_id_externo] = produto.estoque
    for composto in Anuncio.objects.filter(composicoes__produto=produto).distinct():
        alvos[composto.conta_id, composto.item_id_externo] = composto.calcular_cota_disponivel()
    agora = timezone.now()
    for (conta_id, item), saldo in alvos.items():
        saldo = max(0, saldo)
        envio, novo = EnvioEstoque.objects.get_or_create(
            conta_id=conta_id, item_id_externo=item, defaults={'produto': produto, 'saldo': saldo})
        if not novo:
            reaberto = {'pendente_desde': agora, 'tentativas': 0, 'ultimo_erro': ''} if envio.situacao == EnvioEstoque.CONFIRMADO else {}
            EnvioEstoque.objects.filter(pk=envio.pk).update(
                produto=produto, saldo=saldo, situacao=EnvioEstoque.PENDENTE, versao=F('versao') + 1, proxima_tentativa=agora, **reaberto)
        Anuncio.objects.filter(conta_id=conta_id, item_id_externo=item).exclude(status_sincronizacao='CANCELADO').update(
            status_sincronizacao='PENDENTE')
        versao = EnvioEstoque.objects.values_list('versao', flat=True).get(pk=envio.pk)
        transaction.on_commit(partial(_enviar_solicitado, envio.pk, versao), robust=True)


def _enviar_solicitado(envio_pk, versao) -> None:
    """A mesma venda pode pedir mais de uma vez; só o último pedido envia."""
    if EnvioEstoque.objects.filter(pk=envio_pk, versao=versao).exists():
        enviar(envio_pk)


def enviar(envio_pk: int, usuario=None) -> bool:
    """Envia e só encerra com o aceite do canal. Uma venda durante o envio faz enviar de novo, com o saldo mais novo."""
    for _ in range(5):
        agora = timezone.now()
        livre = EnvioEstoque.objects.filter(pk=envio_pk, situacao=EnvioEstoque.PENDENTE).filter(
            Q(enviando_ate=None) | Q(enviando_ate__lt=agora))
        if not livre.update(enviando_ate=agora + RESERVA):
            return False                                    # já confirmado, ou outro processo está enviando
        envio = EnvioEstoque.objects.select_related('conta__loja', 'produto').get(pk=envio_pk)
        atual = _saldo_atual(envio)
        if atual < envio.saldo:                             # balanço ou avaria depois da venda: nunca publicar mais do que há
            envio.saldo = atual
            EnvioEstoque.objects.filter(pk=envio_pk, versao=envio.versao).update(saldo=atual)
        integrado, aceito, mensagem = _chamar_canal(envio, usuario)
        if _registrar(envio, integrado, aceito, mensagem, usuario):
            return aceito
    return False


def _chamar_canal(envio, usuario):
    try:
        conector = get_connector_for_conta(envio.conta)
        if not conector.envia_estoque:
            return False, False, f'O Hub ainda não envia estoque para {envio.conta.get_canal_display()}. Ajuste direto no canal.'
        aceito, mensagem, _ = conector.atualizar_estoque(envio.item_id_externo, envio.saldo, usuario=usuario)
        return True, bool(aceito), str(mensagem)
    except Exception:
        logger.warning('Falha ao enviar o estoque do anúncio %s', envio.item_id_externo, exc_info=True)
        return True, False, 'Erro inesperado ao falar com o canal.'


@transaction.atomic
def _registrar(envio, integrado, aceito, mensagem, usuario) -> bool:
    """Devolve False se o saldo mudou durante o envio: a resposta valia para o saldo antigo."""
    linha = EnvioEstoque.objects.select_for_update().get(pk=envio.pk)
    linha.enviando_ate = None
    if linha.versao != envio.versao or linha.situacao != EnvioEstoque.PENDENTE:
        linha.save(update_fields=['enviando_ate', 'atualizado_em'])
        return linha.situacao != EnvioEstoque.PENDENTE
    if aceito:
        _encerrar(linha, usuario, 'Saldo confirmado pelo canal após a venda')
        return True
    primeira = linha.tentativas == 0
    linha.tentativas += 1
    linha.ultimo_erro = mensagem[:255]
    linha.situacao = EnvioEstoque.PENDENTE if integrado else EnvioEstoque.MANUAL
    linha.proxima_tentativa = timezone.now() + timedelta(minutes=ESPERAS[min(linha.tentativas, len(ESPERAS)) - 1])
    linha.save()
    if primeira:
        _historico(linha, 'PENDENTE', usuario, f'O canal não confirmou o saldo após a venda: {mensagem}')
    return True


def _encerrar(linha, usuario, motivo) -> None:
    linha.situacao, linha.tentativas, linha.ultimo_erro, linha.enviando_ate = EnvioEstoque.CONFIRMADO, 0, '', None
    linha.save()
    _historico(linha, 'ENVIADO', usuario, motivo)
    anuncios = Anuncio.objects.filter(conta_id=linha.conta_id, item_id_externo=linha.item_id_externo)
    anuncios.update(estoque_publicado=linha.saldo, atualizado_em=timezone.now())
    em_dia = _saldo_atual(linha) == linha.saldo             # entrada de estoque feita depois segue pendente de aprovação
    anuncios.exclude(status_sincronizacao='CANCELADO').update(status_sincronizacao='ENVIADO' if em_dia else 'PENDENTE')


def _saldo_atual(linha) -> int:
    composto = next((a for a in _anuncios(linha) if a.itens_composicao.exists()), None)
    return max(0, composto.calcular_cota_disponivel() if composto else linha.produto.estoque)


def _anuncios(linha):
    return Anuncio.objects.filter(conta_id=linha.conta_id, item_id_externo=linha.item_id_externo)


def _historico(linha, status, usuario, motivo) -> None:
    for anuncio in _anuncios(linha):
        HistoricoSincronizacaoAnuncio.objects.create(
            anuncio=anuncio, status_resultante=status, preco_anterior=anuncio.preco_venda, preco_proposto=anuncio.preco_venda,
            estoque_anterior=anuncio.estoque_publicado, estoque_proposto=linha.saldo, usuario=usuario, motivo=motivo[:255],
            data_pendencia=linha.pendente_desde)


def tentar_agora(envio_pk: int, usuario) -> bool:
    """Pedido da pessoa: não espera o intervalo. Também serve ao canal que ganhou integração depois."""
    EnvioEstoque.objects.filter(pk=envio_pk, situacao=EnvioEstoque.MANUAL).update(situacao=EnvioEstoque.PENDENTE)
    return enviar(envio_pk, usuario)


@transaction.atomic
def confirmar_manual(envio_pk: int, versao: int, usuario) -> bool:
    """A pessoa ajustou direto no canal. Recusa se outra venda mudou o saldo depois que a tela foi aberta."""
    linha = EnvioEstoque.objects.select_for_update().get(pk=envio_pk)
    if linha.situacao == EnvioEstoque.CONFIRMADO or linha.versao != versao:
        return False
    _encerrar(linha, usuario, 'Saldo ajustado direto no canal, informado pela pessoa')
    return True


def pendencia(conta_id, item_id_externo):
    """Antes de um envio manual: a pendência que ele pode quitar."""
    return EnvioEstoque.objects.filter(conta_id=conta_id, item_id_externo=item_id_externo).exclude(situacao=EnvioEstoque.CONFIRMADO).first()


def quitar(antes, saldo) -> None:
    """O canal aceitou um envio manual: sem isto, a nova tentativa mandaria o saldo antigo por cima. Venda no meio mantém a pendência."""
    if antes:
        EnvioEstoque.objects.filter(pk=antes.pk, versao=antes.versao).update(
            situacao=EnvioEstoque.CONFIRMADO, saldo=saldo, tentativas=0, ultimo_erro='', atualizado_em=timezone.now())


def reenviar_vencidos() -> tuple[int, int]:
    """Uma passada do agendamento. Devolve (tentados, confirmados)."""
    vencidos = list(EnvioEstoque.objects.filter(situacao=EnvioEstoque.PENDENTE, proxima_tentativa__lte=timezone.now())
                    .order_by('saldo', 'proxima_tentativa').values_list('pk', flat=True))
    return len(vencidos), sum(enviar(pk) for pk in vencidos)
