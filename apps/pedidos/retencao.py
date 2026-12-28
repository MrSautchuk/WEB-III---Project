# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Decisões do seller sobre a venda sem saldo: aceitar no virtual, atender com o real ou cancelar (RN-05 / ADR-027).
POR QUE FAZ: Nenhuma venda é cancelada nem aceita com o estoque virtual desligado sem alguém decidir. Nada aqui avisa o marketplace.
MULTI-TENANCY: A view já restringiu o pedido à loja de quem decide; os produtos vêm das baixas do próprio pedido.
"""
from collections import defaultdict

from django.db import transaction

from apps.catalogo import estoque
from apps.catalogo.models import Produto
from apps.marketplaces.enums import EventoAuditoriaEnum
from apps.marketplaces.models import LogAuditoria

from .enums import StatusPedidoEnum
from .models import BaixaItemPedido, PedidoVenda

ACEITAR, ATENDER, CANCELAR = 'aceitar', 'atender', 'cancelar'
ACOES = {ACEITAR: 'aceito no estoque virtual', ATENDER: 'atendido com o estoque real', CANCELAR: 'cancelado no Hub'}


class DecisaoRecusada(Exception):
    """A decisão não cabe na situação atual do pedido. O texto pode ir para a tela."""


def situacao(pedido) -> dict:
    """O que a tela oferece. Serve só para mostrar: decidir() confere tudo de novo com os produtos travados."""
    baixas = BaixaItemPedido.objects.filter(item__pedido=pedido).select_related('produto__loja')
    faltas = defaultdict(int)
    for baixa in baixas:
        faltas[baixa.produto] += baixa.quantidade_retida
    faltas = {p: q for p, q in faltas.items() if q}
    retido = pedido.status == StatusPedidoEnum.RETIDO
    no_virtual = any(b.quantidade_virtual for b in baixas)
    return {
        'faltas': [{'produto': p, 'falta': q} for p, q in faltas.items()],
        'pode_aceitar': retido and all(p and estoque.virtual_ligado(p) for p in faltas),
        'pode_atender': retido and all(p and p.estoque >= q for p, q in faltas.items()),
        'pode_cancelar': retido or (pedido.status == StatusPedidoEnum.PAGO and no_virtual),
        'no_virtual': no_virtual,
    }


def decidir(pedido_pk: int, acao: str, usuario, ip=None) -> PedidoVenda:
    with transaction.atomic():
        pedido = PedidoVenda.objects.select_for_update().get(pk=pedido_pk)
        ids = BaixaItemPedido.objects.filter(item__pedido=pedido).values_list('produto_id', flat=True)
        produtos = {p.pk: p for p in Produto.objects.select_for_update().select_related('loja').filter(pk__in=ids).order_by('pk')}
        anteriores = {pk: p.estoque for pk, p in produtos.items()}
        baixas = list(BaixaItemPedido.objects.select_for_update().filter(item__pedido=pedido).order_by('produto_id', 'pk'))

        if acao == CANCELAR:
            _devolver(pedido, produtos, baixas)
        elif acao in (ACEITAR, ATENDER):
            _liberar(pedido, produtos, baixas, acao)
        else:
            raise DecisaoRecusada('Escolha uma decisão válida.')

        motivo = f'Pedido #{pedido.pedido_id_externo} {ACOES[acao]}'
        for pk, produto in produtos.items():
            # Só a saída vai sozinha ao canal. A devolução fica pendente, como toda entrada de estoque
            estoque.gravar(produto, anteriores[pk], motivo, usuario=usuario, venda=produto.estoque < anteriores[pk])
        pedido.save(update_fields=['status', 'atualizado_em'])
        LogAuditoria.objects.create(loja=pedido.loja, autor=usuario, evento=EventoAuditoriaEnum.PEDIDO_DECIDIDO, ip_origem=ip,
                                    detalhes=f'{motivo}.')
        return pedido


def _liberar(pedido, produtos, baixas, acao):
    if pedido.status != StatusPedidoEnum.RETIDO:
        raise DecisaoRecusada('Este pedido não está mais aguardando decisão.')
    for baixa in baixas:
        if not baixa.quantidade_retida:
            continue
        produto = produtos.get(baixa.produto_id)
        if produto is None:
            raise DecisaoRecusada('Um produto deste pedido foi excluído do catálogo. Só é possível cancelar.')
        if acao == ACEITAR and not estoque.virtual_ligado(produto):
            raise DecisaoRecusada(f"O estoque virtual do SKU '{produto.sku}' está desligado.")
        saida = estoque.retirar(produto, baixa.quantidade_retida)
        if acao == ATENDER and saida.real < baixa.quantidade_retida:
            raise DecisaoRecusada(f"O estoque real do SKU '{produto.sku}' ainda não cobre este pedido.")
        baixa.quantidade_real += saida.real
        baixa.quantidade_virtual += saida.virtual
        baixa.quantidade_retida = 0
        baixa.save(update_fields=['quantidade_real', 'quantidade_virtual', 'quantidade_retida'])
    pedido.itens.filter(produto__isnull=False).update(estoque_baixado=True)
    pedido.status = StatusPedidoEnum.PAGO


def _devolver(pedido, produtos, baixas):
    no_virtual = any(b.quantidade_virtual for b in baixas)
    if not (pedido.status == StatusPedidoEnum.RETIDO or (pedido.status == StatusPedidoEnum.PAGO and no_virtual)):
        raise DecisaoRecusada('Este pedido não pode ser cancelado por aqui.')
    devolver = []
    for baixa in baixas:                                     # primeiro o negativo do próprio pedido deixa de existir
        produto = produtos.get(baixa.produto_id)
        if produto:
            produto.virtual_devido -= baixa.quantidade_virtual
            devolver.append((produto, baixa.quantidade_real))
        baixa.quantidade_real = baixa.quantidade_virtual = baixa.quantidade_retida = 0
        baixa.save(update_fields=['quantidade_real', 'quantidade_virtual', 'quantidade_retida'])
    for produto, quantidade in devolver:                     # depois as unidades reais voltam, cobrindo outros pedidos antes
        estoque.entrar(produto, quantidade)
    pedido.itens.update(estoque_baixado=False)
    pedido.status = StatusPedidoEnum.CANCELADO
