# Os códigos foram gerados com auxilio de I.A.
"""Tela Estoque Virtual: localizar um SKU e definir se ele aceita a venda que escapou antes de o canal encerrar (RN-05 / ADR-027)."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import ListView, View

from apps.accounts.rbac import FUNC_CATALOGO_ESTOQUE_VIRTUAL, RBACFuncionalidadeRequiredMixin
from apps.core.escolhas import filtrar_por_uuid
from apps.core.rede import ip_cliente
from apps.marketplaces.enums import EventoAuditoriaEnum
from apps.marketplaces.models import LogAuditoria
from apps.tenancy.enums import ModuloSistemaEnum
from apps.tenancy.models import Loja
from apps.tenancy.permissions import ModuloRequeridoMixin, usuario_is_dev

from .models import Categoria, Produto

SITUACOES = {
    'ativados': ('Ativados', Q(virtual_ativo=True) | Q(virtual_devido__gt=0)),
    'desativados': ('Desativados', Q(virtual_ativo=False)),
    'todos': ('Todos os SKUs', Q()),
}
SALDOS = {
    'negativo': ('Com negativo', Q(virtual_devido__gt=0)),
    'sem_negativo': ('Sem negativo', Q(virtual_devido=0)),
}
class EstoqueVirtualMixin(LoginRequiredMixin, ModuloRequeridoMixin, RBACFuncionalidadeRequiredMixin):
    funcionalidade_requerida = FUNC_CATALOGO_ESTOQUE_VIRTUAL
    modulo_requerido = ModuloSistemaEnum.ESTOQUE_VIRTUAL

    def produtos(self):
        todos = Produto.objects.all()
        return todos if usuario_is_dev(self.request.user) else todos.filter(loja=self.request.user.perfil.loja_id)


class EstoqueVirtualListView(EstoqueVirtualMixin, ListView):
    """
    O QUE FAZ: Lista os SKUs com estoque virtual, com negativo e pedidos envolvidos; filtra e altera na própria linha.
    PERMISSÕES RBAC: catalogo.estoque_virtual, com o recurso ligado na loja.
    MULTI-TENANCY: Só a própria loja; o DEV vê todas e pode filtrar por loja.
    """
    template_name = 'catalogo/estoque_virtual.html'
    context_object_name = 'produtos'
    paginate_by = 25

    def filtro(self, nome):
        return self.request.GET.get(nome, '').strip()

    def get_queryset(self):
        situacao = SITUACOES.get(self.filtro('situacao'), SITUACOES['ativados'])[1]
        lista = self.produtos().filter(situacao).select_related('categoria', 'loja')
        if self.filtro('saldo') in SALDOS:
            lista = lista.filter(SALDOS[self.filtro('saldo')][1])
        if self.filtro('categoria'):
            lista = filtrar_por_uuid(lista, self.filtro('categoria'), 'categoria')
        if self.filtro('loja') and usuario_is_dev(self.request.user):
            lista = filtrar_por_uuid(lista, self.filtro('loja'), 'loja')
        if self.filtro('q'):
            lista = lista.filter(Q(sku__icontains=self.filtro('q')) | Q(nome__icontains=self.filtro('q')))
        def pedidos(campo):
            return Count('baixas_pedido__item__pedido', distinct=True, filter=Q(**{f'baixas_pedido__{campo}__gt': 0}))
        return lista.annotate(pedidos_no_virtual=pedidos('quantidade_virtual'), pedidos_retidos=pedidos('quantidade_retida')) \
            .order_by('-virtual_devido', 'nome', 'pk')

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        is_dev = usuario_is_dev(self.request.user)
        sem_pagina = self.request.GET.copy()
        sem_pagina.pop('page', None)
        categorias = Categoria.objects.select_related('loja').order_by('nome')
        contexto.update({
            'is_dev': is_dev, 'filtros': {n: self.filtro(n) for n in ('q', 'situacao', 'saldo', 'categoria', 'loja')},
            'situacoes': [(k, v[0]) for k, v in SITUACOES.items()], 'saldos': [(k, v[0]) for k, v in SALDOS.items()],
            'parametros': sem_pagina.urlencode(), 'voltar': self.request.GET.urlencode(),
            'categorias': categorias if is_dev else categorias.filter(loja=self.request.user.perfil.loja_id),
            'lojas': Loja.objects.filter(ativo=True).order_by('nome') if is_dev else [],
            'lojas_ligadas': set(Loja.objects.filter(modulos__modulo=self.modulo_requerido, modulos__ativo=True).values_list('pk', flat=True)),
            'total_ativados': self.produtos().filter(virtual_ativo=True).count(),
            'total_negativo': self.produtos().aggregate(t=Sum('virtual_devido'))['t'] or 0,
        })
        return contexto


class EstoqueVirtualSalvarView(EstoqueVirtualMixin, View):
    """Altera um SKU e volta para a mesma lista filtrada."""
    http_method_names = ['post']

    def post(self, request, public_id):
        with transaction.atomic():
            produto = get_object_or_404(self.produtos().select_for_update(), public_id=public_id)
            ativo = request.POST.get('ativo') == 'on'
            if produto.virtual_devido and not ativo:         # negativo é pedido sem tratamento
                messages.error(request, f'SKU {produto.sku} não foi desativado: há {produto.virtual_devido} un. negativas. '
                                        'Zere com entrada de estoque ou balanço.')
            else:
                estado = 'ativado' if ativo else 'desativado'
                if produto.virtual_ativo != ativo:
                    produto.virtual_ativo = ativo
                    produto.save(update_fields=['virtual_ativo', 'atualizado_em'])
                    LogAuditoria.objects.create(
                        loja=produto.loja, autor=request.user, evento=EventoAuditoriaEnum.ESTOQUE_VIRTUAL, ip_origem=ip_cliente(request),
                        detalhes=f"Estoque virtual do SKU '{produto.sku}' {estado}.")
                messages.success(request, f'SKU {produto.sku}: estoque virtual {estado}.')
        filtros = QueryDict(request.POST.get('voltar', '')[:1000]).urlencode()
        return redirect(f"{reverse('estoque_virtual_list')}{'?' + filtros if filtros else ''}")
