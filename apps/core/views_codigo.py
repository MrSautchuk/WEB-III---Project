# Os códigos foram gerados com auxilio de I.A.
"""Busca única por código LNLN: descobre a entidade, confere quem pede e leva à página pelo UUID (ADR-026).

O escopo de cada entidade repete a permissão, o módulo e a loja da tela a que ela leva.
"""
from typing import Callable, NamedTuple
from urllib.parse import urlencode

from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.cache import add_never_cache_headers
from django.views.decorators.http import require_POST

from apps.accounts.models import ContaSeguranca, PoliticaAcesso, RegraRBAC
from apps.accounts.rbac import (
    FUNC_ACCOUNTS_MATRIZ, FUNC_ANUNCIOS_VER, FUNC_CATALOGO_CATEGORIA_GERENCIAR, FUNC_CATALOGO_PRODUTO_VER, FUNC_CORE_AUDITORIA_VER,
    FUNC_CORE_LOGS_VER, FUNC_FINANCEIRO_PARAMETROS_CANAIS, FUNC_FINANCEIRO_SIMULADOR, FUNC_FINANCEIRO_TAXAS_EDITAR,
    FUNC_MARKETPLACES_CONECTOR_VER, FUNC_MARKETPLACES_SINCRONIZAR, FUNC_PEDIDOS_VER, FUNC_SITE_TEMA_EDITAR, tem_funcionalidade,
)
from apps.anuncios.models import Anuncio, AnuncioComposicao, EnvioEstoque, HistoricoSincronizacaoAnuncio
from apps.catalogo.models import AnuncioMarketplace, Categoria, HistoricoPreco, Produto
from apps.financeiro.models import ConfiguracaoTaxasLoja, ParametroCanalMarketplace
from apps.marketplaces.models import ContaMarketplace, LogAuditoria, LogSincronizacao, WebhookEventLog
from apps.pedidos.models import BaixaItemPedido, ItemPedidoVenda, PedidoVenda
from apps.site.models import ConfigSite, ConfigTema
from apps.tenancy.models import Loja, ModuloLoja, PerfilUsuario
from apps.tenancy.permissions import (
    pode_configurar_integracao, pode_editar_usuario, pode_visualizar_usuarios, usuario_is_dev,
)

from .busca_codigo import CodigoInvalido, MuitasTentativas, buscar_codigo
from .erros import responder_erro
from .models import EventoCodigo
from .ratelimit import resposta_429


def _tem(*funcionalidades):
    return lambda user: any(tem_funcionalidade(user, f) for f in funcionalidades)


def _pagina(rota, caminho=''):
    """Página de detalhe do próprio objeto ou do pai dele (ex.: item do pedido abre o pedido)."""
    def destino(user, objeto):
        for parte in filter(None, caminho.split('.')):
            objeto = getattr(objeto, parte)
        return reverse(rota, kwargs={'public_id': objeto.public_id})
    return destino


def _lista(rota, **parametros):
    return f'{reverse(rota)}?{urlencode(parametros)}' if parametros else reverse(rota)


def _edicao_ou_lista(pode_editar, rota, lista):
    """Quem só consulta não abre o formulário: vai para a lista."""
    return lambda user, o: _pagina(rota)(user, o) if pode_editar(user, o) else lista(o)


def _no_pai(rota, pai):
    """Histórico: abre a ficha do pai mostrando só aquela linha, que pode ser antiga demais para a lista padrão."""
    return lambda user, o: f'{_pagina(rota, pai)(user, o)}?{urlencode({"registro": o.public_id})}'


def _tema(user, tema):
    """A tela Aparência mostra só o tema de quem a abre; o de outra loja aparece na ficha dela."""
    if tema.loja_id and tema.loja_id != getattr(getattr(user, 'perfil', None), 'loja_id', None):
        return _pagina('loja_detail_uuid', 'loja')(user, tema)
    return _lista('site:aparencia')


def _conta(user, conta):
    if conta.usuario_id == user.pk:
        return _lista('accounts:seguranca')
    perfil = getattr(conta.usuario, 'perfil', None)
    return _pagina('usuario_update')(user, perfil) if perfil else _lista('usuario_list')


class Entrada(NamedTuple):
    modelo: type
    modulo: str                                              # '' = não depende de módulo da loja
    pode: Callable
    loja: str                                                # caminho até a loja; '' = só o DEV; ver também os escopos abaixo
    destino: Callable | None                                 # None = sem tela própria: a busca mostra a ficha
    campos: tuple = ()                                       # o que a ficha mostra; nunca dado pessoal ou segredo


VENDEDOR = '*vendedor'                                       # aviso do canal: vale o vendedor das contas da loja
PROPRIA = '*propria'                                         # só a da própria pessoa
GERAL = '*geral'                                             # vale para o sistema: basta a permissão


ENTRADAS = {
    'loja': Entrada(Loja, '', usuario_is_dev, '', _pagina('loja_detail_uuid')),
    'perfil_usuario': Entrada(PerfilUsuario, '', pode_visualizar_usuarios, 'loja', _edicao_ou_lista(
        lambda u, o: pode_editar_usuario(u, o.usuario), 'usuario_update', lambda o: _lista('usuario_list', q=o.usuario.username))),
    'conta_marketplace': Entrada(ContaMarketplace, 'marketplaces', _tem(FUNC_MARKETPLACES_CONECTOR_VER), 'loja', _edicao_ou_lista(
        lambda u, o: pode_configurar_integracao(u, o.loja), 'conta_marketplace_update', lambda o: _lista('canal_list'))),
    'log_auditoria': Entrada(LogAuditoria, '', _tem(FUNC_CORE_AUDITORIA_VER), 'loja',
                             lambda u, o: _lista('log_auditoria_list', registro=o.public_id)),
    'evento_webhook': Entrada(WebhookEventLog, 'marketplaces', _tem(FUNC_CORE_LOGS_VER), VENDEDOR,
                              lambda u, o: _lista('log_sincronizacao_list', aba='webhooks', registro=o.public_id)),
    'categoria': Entrada(Categoria, 'catalogo', _tem(FUNC_CATALOGO_PRODUTO_VER), 'loja', _edicao_ou_lista(
        lambda u, o: tem_funcionalidade(u, FUNC_CATALOGO_CATEGORIA_GERENCIAR), 'categoria_update',
        lambda o: _lista('categoria_list', q=o.nome))),
    'produto': Entrada(Produto, 'catalogo', _tem(FUNC_CATALOGO_PRODUTO_VER), 'loja', _pagina('produto_detail')),
    'anuncio_marketplace': Entrada(AnuncioMarketplace, 'catalogo', _tem(FUNC_CATALOGO_PRODUTO_VER), 'produto__loja',
                                   _pagina('produto_detail', 'produto')),
    'anuncio': Entrada(Anuncio, 'marketplaces', _tem(FUNC_ANUNCIOS_VER), 'conta__loja', _pagina('anuncio_detail')),
    'anuncio_composicao': Entrada(AnuncioComposicao, 'marketplaces', _tem(FUNC_ANUNCIOS_VER), 'anuncio__conta__loja',
                                  _pagina('anuncio_detail', 'anuncio')),
    'pedido': Entrada(PedidoVenda, 'pedidos', _tem(FUNC_PEDIDOS_VER), 'loja', _pagina('pedido_detail')),
    'item_pedido': Entrada(ItemPedidoVenda, 'pedidos', _tem(FUNC_PEDIDOS_VER), 'pedido__loja', _pagina('pedido_detail', 'pedido')),
    'baixa_item_pedido': Entrada(BaixaItemPedido, 'pedidos', _tem(FUNC_PEDIDOS_VER), 'item__pedido__loja',
                                 _pagina('pedido_detail', 'item.pedido')),
    'envio_estoque': Entrada(EnvioEstoque, 'marketplaces', _tem(FUNC_MARKETPLACES_SINCRONIZAR), 'conta__loja',
                             lambda u, o: _lista('anuncio_envio_list', registro=o.public_id)),
    'configuracao_taxas': Entrada(
        ConfiguracaoTaxasLoja, 'financeiro', _tem(FUNC_FINANCEIRO_TAXAS_EDITAR, FUNC_FINANCEIRO_SIMULADOR), 'loja', _edicao_ou_lista(
            lambda u, o: tem_funcionalidade(u, FUNC_FINANCEIRO_TAXAS_EDITAR), 'taxas_loja_update', lambda o: _lista('taxas_loja_list'))),
    'parametro_canal': Entrada(
        ParametroCanalMarketplace, 'financeiro',
        _tem(FUNC_FINANCEIRO_PARAMETROS_CANAIS, FUNC_FINANCEIRO_TAXAS_EDITAR, FUNC_FINANCEIRO_SIMULADOR), 'loja', _edicao_ou_lista(
            lambda u, o: tem_funcionalidade(u, FUNC_FINANCEIRO_PARAMETROS_CANAIS), 'parametro_canal_update',
            lambda o: _lista('parametro_canal_list', canal=o.marketplace))),
    'log_sincronizacao': Entrada(LogSincronizacao, 'marketplaces', _tem(FUNC_CORE_LOGS_VER), 'loja',
                                 lambda u, o: _lista('log_sincronizacao_list', registro=o.public_id)),
    'historico_preco': Entrada(HistoricoPreco, 'catalogo', _tem(FUNC_CATALOGO_PRODUTO_VER), 'produto__loja',
                               _no_pai('produto_detail', 'produto')),
    'historico_anuncio': Entrada(HistoricoSincronizacaoAnuncio, 'marketplaces', _tem(FUNC_ANUNCIOS_VER), 'anuncio__conta__loja',
                                 _no_pai('anuncio_detail', 'anuncio')),
    'modulo_loja': Entrada(ModuloLoja, '', usuario_is_dev, '', _pagina('loja_detail_uuid', 'loja')),
    'config_tema': Entrada(ConfigTema, '', _tem(FUNC_SITE_TEMA_EDITAR), 'loja', _tema),
    'regra_rbac': Entrada(RegraRBAC, '', _tem(FUNC_ACCOUNTS_MATRIZ), GERAL,
                          lambda u, o: f'{_lista("accounts:matriz")}#switch_{o.funcionalidade}_{o.papel}'),
    'conta_seguranca': Entrada(ContaSeguranca, '', lambda u: True, PROPRIA, _conta),
    'politica_acesso': Entrada(PoliticaAcesso, '', usuario_is_dev, '', lambda u, o: _lista('accounts:politica_acesso')),
    'config_site': Entrada(ConfigSite, '', usuario_is_dev, '', None, ('loja', 'visibilidade_publica', 'atualizado_em')),
    'evento_codigo': Entrada(EventoCodigo, '', usuario_is_dev, '', None, ('hora', 'evento', 'rota', 'total')),
}


def escopo_da_classe(user, classe):
    """Registros da entidade que a pessoa pode ver. Sem permissão, módulo ou loja: nenhum."""
    entrada = ENTRADAS[classe]
    todos, nenhum = entrada.modelo.objects.all(), entrada.modelo.objects.none()
    if usuario_is_dev(user):
        return todos
    if entrada.loja == PROPRIA:
        return todos.filter(usuario=user)
    if entrada.loja == GERAL:
        return todos if entrada.pode(user) else nenhum
    loja = getattr(getattr(user, 'perfil', None), 'loja', None)
    if not loja or not entrada.loja or not entrada.pode(user):
        return nenhum
    if entrada.modulo and not (loja.ativo and loja.tem_modulo_ativo(entrada.modulo)):
        return nenhum
    if entrada.loja == VENDEDOR:
        vendedores = ContaMarketplace.objects.filter(loja=loja).exclude(seller_id_externo=None).exclude(seller_id_externo='')
        return todos.filter(user_id__in=list(vendedores.values_list('seller_id_externo', flat=True)))
    return todos.filter(**{entrada.loja: loja})


@require_POST                                                # o código vai no corpo, nunca na URL
def buscar_por_codigo(request):
    digitado = request.POST.get('codigo', '')[:64]
    try:
        objeto = buscar_codigo(request, lambda classe: escopo_da_classe(request.user, classe), digitado)
    except MuitasTentativas as erro:
        return resposta_429(request, erro.segundos)
    except CodigoInvalido:
        resposta = render(request, 'codigo_invalido.html', {'digitado': digitado}, status=400)
        add_never_cache_headers(resposta)
        return resposta
    if objeto is None:
        return responder_erro(request, 404, template='codigo_nao_encontrado.html')     # inexistente ou sem permissão: a mesma
    entrada = ENTRADAS[objeto.LNLN_CLASSE]
    if entrada.destino:
        return redirect(entrada.destino(request.user, objeto))
    campos = [(objeto._meta.get_field(c).verbose_name, getattr(objeto, c)) for c in entrada.campos]
    resposta = render(request, 'codigo_ficha.html', {'objeto': objeto, 'tipo': objeto._meta.verbose_name, 'campos': campos})
    add_never_cache_headers(resposta)
    return resposta
