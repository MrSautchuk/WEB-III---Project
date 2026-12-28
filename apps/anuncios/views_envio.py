# Os códigos foram gerados com auxilio de I.A.
"""Tela Estoque a confirmar: vendas cujo saldo novo o canal ainda não aceitou, em qualquer marketplace (RN-05 / ADR-028)."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView, View

from apps.accounts.rbac import FUNC_MARKETPLACES_SINCRONIZAR, RBACFuncionalidadeRequiredMixin
from apps.core.codigos import so_o_registro
from apps.core.rede import ip_cliente
from apps.marketplaces.enums import CanalMarketplaceEnum, EventoAuditoriaEnum
from apps.marketplaces.models import LogAuditoria
from apps.tenancy.permissions import ModuloRequeridoMixin, usuario_is_dev

from . import envio_estoque
from .models import EnvioEstoque


class EnvioEstoqueMixin(LoginRequiredMixin, ModuloRequeridoMixin, RBACFuncionalidadeRequiredMixin):
    funcionalidade_requerida = FUNC_MARKETPLACES_SINCRONIZAR
    modulo_requerido = 'marketplaces'

    def envios(self):
        todos = EnvioEstoque.objects.select_related('conta__loja', 'produto')
        return todos if usuario_is_dev(self.request.user) else todos.filter(conta__loja=self.request.user.perfil.loja_id)


class EnvioEstoqueListView(EnvioEstoqueMixin, ListView):
    """
    O QUE FAZ: Lista o que o canal ainda não confirmou, com o motivo e o que fazer. Saldo zero vem primeiro.
    PERMISSÕES RBAC: marketplaces.sincronizar_manual.
    MULTI-TENANCY: Só a própria loja; o DEV vê todas.
    """
    template_name = 'anuncios/envio_estoque_list.html'
    context_object_name = 'envios'
    paginate_by = 25

    def get_queryset(self):
        if self.request.GET.get('registro'):                # veio da busca por código: mostra também o já confirmado
            return so_o_registro(self.request, self.envios())
        lista = self.envios().filter(envio_estoque.SEM_CONFIRMACAO)
        canal, termo = self.request.GET.get('canal', ''), self.request.GET.get('q', '').strip()[:100]
        if canal:
            lista = lista.filter(conta__canal=canal)
        if termo:
            lista = lista.filter(Q(produto__sku__icontains=termo) | Q(produto__nome__icontains=termo) | Q(item_id_externo__icontains=termo))
        return lista

    def get_context_data(self, **kwargs):
        sem_pagina = self.request.GET.copy()
        sem_pagina.pop('page', None)
        return super().get_context_data(
            canais=CanalMarketplaceEnum.choices, canal=self.request.GET.get('canal', ''), q=self.request.GET.get('q', ''),
            parametros=sem_pagina.urlencode(), is_dev=usuario_is_dev(self.request.user), **kwargs)


class EnvioEstoqueResolverView(EnvioEstoqueMixin, View):
    """Tenta de novo na hora ou registra que a pessoa já ajustou o saldo direto no canal."""
    http_method_names = ['post']

    def post(self, request, public_id):
        envio = get_object_or_404(self.envios(), public_id=public_id)
        canal = envio.conta.get_canal_display()
        if request.POST.get('acao') == 'ajustei':
            versao = request.POST.get('versao', '')
            if versao.isascii() and versao.isdigit() and len(versao) < 10 and envio_estoque.confirmar_manual(envio.pk, int(versao), request.user):
                LogAuditoria.objects.create(
                    loja=envio.conta.loja, autor=request.user, evento=EventoAuditoriaEnum.SYNC_ESTOQUE, ip_origem=ip_cliente(request),
                    detalhes=f"Informou ter ajustado no canal {canal} o anúncio [{envio.item_id_externo}] para {envio.saldo} un.")
                messages.success(request, f'Anúncio {envio.item_id_externo}: ajuste no {canal} registrado.')
            else:
                messages.error(request, 'O saldo mudou ou já foi confirmado. Confira a lista e tente de novo.')
        elif envio_estoque.tentar_agora(envio.pk, request.user):
            messages.success(request, f'O {canal} confirmou o saldo do anúncio {envio.item_id_externo}.')
        else:
            envio.refresh_from_db()
            messages.error(request, envio.ultimo_erro or 'Este envio já está em andamento ou foi confirmado.')
        return redirect('anuncio_envio_list')
