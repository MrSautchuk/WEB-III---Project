# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Única porta de saída e entrada de unidades do estoque (RN-05 / ADR-027).
POR QUE FAZ: O estoque real nunca fica negativo e só ele é publicado. A venda que escapa antes de o canal
             processar o zero vai para o estoque virtual, se ligado na loja e no SKU; senão, fica retida até o seller decidir.
MULTI-TENANCY: Quem chama já travou o produto da própria loja, dentro de transaction.atomic().
"""
from typing import NamedTuple

from apps.tenancy.enums import ModuloSistemaEnum


class Baixa(NamedTuple):
    real: int
    virtual: int
    retida: int


def virtual_ligado(produto) -> bool:
    return produto.virtual_ativo and produto.loja.tem_modulo_ativo(ModuloSistemaEnum.ESTOQUE_VIRTUAL)


def retirar(produto, quantidade: int) -> Baixa:
    """Tira primeiro do real. A falta entra inteira no virtual, se estiver ligado, ou fica inteira retida."""
    real = min(produto.estoque, quantidade)
    falta = quantidade - real
    virtual = falta if falta and virtual_ligado(produto) else 0
    produto.estoque -= real
    produto.virtual_devido += virtual
    return Baixa(real, virtual, falta - virtual)


def entrar(produto, quantidade: int) -> int:
    """Entrada de unidades: abate primeiro o virtual e só o resto soma ao real. Devolve quanto foi abatido."""
    abatido = min(produto.virtual_devido, quantidade)
    if abatido:
        _cobrir_pedidos(produto, abatido)
        produto.virtual_devido -= abatido
    produto.estoque += quantidade - abatido
    return abatido


def definir_saldo(produto, novo_saldo: int) -> int:
    """Balanço ou edição do saldo: o que aumentar é entrada; o que diminuir sai do real."""
    if novo_saldo > produto.estoque:
        return entrar(produto, novo_saldo - produto.estoque)
    produto.estoque = novo_saldo
    return 0


def _cobrir_pedidos(produto, abatido: int) -> None:
    """Os pedidos mais antigos são cobertos primeiro."""
    abertas = list(produto.baixas_pedido.select_for_update().filter(quantidade_virtual__gt=0).order_by('pk'))
    sem_pedido = produto.virtual_devido - sum(b.quantidade_virtual for b in abertas)      # negativo anterior ao ADR-027
    resto = abatido - max(0, sem_pedido)
    for baixa in abertas:
        if resto <= 0:
            break
        coberto = min(resto, baixa.quantidade_virtual)
        baixa.quantidade_virtual -= coberto
        baixa.quantidade_real += coberto
        baixa.save(update_fields=['quantidade_virtual', 'quantidade_real'])
        resto -= coberto


def gravar(produto, anterior: int, motivo: str, usuario=None, venda: bool = False) -> None:
    """Salva os dois saldos e o histórico. venda=True envia o novo saldo real aos canais (apps/anuncios/signals.py)."""
    if venda:
        produto._motivo_alteracao = 'VENDA_MARKETPLACE'
    produto._usuario_operacao = usuario
    produto.save(update_fields=['estoque', 'virtual_devido', 'atualizado_em'])
    produto.registrar_historico(estoque_anterior=anterior, novo_estoque=produto.estoque, usuario=usuario, motivo=motivo[:200])
