# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Views do módulo de Site, Apresentação, Endpoint /tema.css e Alternância de Temas (T01 a T10).
POR QUE FAZ:
  - Serve o CSS dinâmico /tema.css sanitizado contra CSS injection.
  - Na rota raiz '/', entrega a página de apresentação (Landing Page) como porta de entrada principal.
  - Oferece a página de apresentação em /apresentacao/ respeitando a política anti-enumeração (§17.2).
  - Oferece a tela Aparência: 10 modelos, 6 tons e prévia ao vivo.
"""

from django.http import HttpResponse, Http404, JsonResponse
from django.shortcuts import render, redirect
from django.views import View
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_GET
from django.contrib import messages
from django.conf import settings

from .models import ConfigTema, ConfigSite
from .forms import TemaForm
from .utils_tema import dados_da_escolha
from apps.core.tenancy import get_tenant
from apps.tenancy.permissions import usuario_is_dev
from apps.accounts.rbac import RBACFuncionalidadeRequiredMixin, FUNC_SITE_TEMA_EDITAR
from apps.accounts.servicos import auditar
from apps.marketplaces.enums import EventoAuditoriaEnum


@login_not_required
@require_GET
def tema_css_view(request):
    """
    Endpoint público que serve o CSS gerado do tema ativo.
    Garante sanitização estrita de hexadecimais contra CSS injection.
    """
    config_tema = ConfigTema.get_tema_ativo(ConfigTema.loja_do_usuario(request))

    response = HttpResponse(config_tema.css(), content_type='text/css; charset=utf-8')
    response['Cache-Control'] = 'public, max-age=31536000, immutable'
    return response


@method_decorator(login_not_required, name='dispatch')
class RaizView(View):
    """
    Controla o fluxo de entrada na raiz '/':
      - Usuário autenticado: acessa diretamente o Dashboard principal (tenancy/home.html).
      - Se visibilidade pública ativa: exibe a Landing Page (site/landing.html).
      - Se visibilidade pública desativada: exibe Login.
    """
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            try:
                from apps.tenancy.views import DashboardHomeView
                return DashboardHomeView.as_view()(request, *args, **kwargs)
            except Exception:
                return redirect('produto_list')

        if ConfigSite.is_visibilidade_publica_ativa():
            return render(request, 'site/landing.html', {'visibilidade_ativa': True})

        from apps.accounts.views_conta import EntrarView
        return EntrarView.as_view()(request, *args, **kwargs)


@method_decorator(login_not_required, name='dispatch')
class LandingPageView(View):
    """
    Página institucional e informativa dos recursos do Hub Central de Marketplaces.
    Acessível em /apresentacao/. Responde 404 estrito se desativada (Doc ① §17.2).
    """
    def get(self, request, *args, **kwargs):
        if not ConfigSite.is_visibilidade_publica_ativa():
            raise Http404("Página desativada.")
        return render(request, 'site/landing.html', {
            'visibilidade_ativa': True
        })


class IluminacaoView(View):
    """Preferência de cada pessoa: Claro, Escuro ou o tom da loja. Não altera o tema de mais ninguém."""

    def post(self, request):
        escolha = request.POST.get('iluminacao', '')
        if escolha not in ('light', 'dark', 'loja'):
            return JsonResponse({'success': False, 'error': 'Opção inválida.'}, status=400)
        resposta = JsonResponse({'success': True, 'iluminacao': escolha})
        if escolha == 'loja':
            request.session.pop('hub_iluminacao', None)
            resposta.delete_cookie('hub_iluminacao')
        else:
            request.session['hub_iluminacao'] = escolha
            resposta.set_cookie('hub_iluminacao', escolha, max_age=31536000, samesite='Lax')
        return resposta


class AparenciaView(LoginRequiredMixin, RBACFuncionalidadeRequiredMixin, View):
    """
    O QUE FAZ: Tela de escolha do tema com prévia ao vivo (Doc ① §11.12). Nada muda até o Aplicar.
    PERMISSÕES RBAC: site.tema_editar.
    MULTI-TENANCY: grava só o tema da própria loja; o geral (sem loja) é só do DEV.
    """
    funcionalidade_requerida = FUNC_SITE_TEMA_EDITAR

    def dispatch(self, request, *args, **kwargs):
        self.loja = ConfigTema.loja_do_usuario(request)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return self.mostrar(request)

    def mostrar(self, request, status=200):
        atual = ConfigTema.get_tema_ativo(self.loja)
        dados = {**dados_da_escolha(), 'atual': {'modelo': atual.modelo, 'tom': atual.tom, 'fundos': atual.cor_fundos,
                                                 'destaques': atual.cor_destaques}}
        return render(request, 'site/aparencia.html', {'dados': dados, 'atual': atual, 'loja_do_tema': self.loja}, status=status)

    def post(self, request):
        if not self.loja and not usuario_is_dev(request.user):
            raise PermissionDenied('Seu usuário não está ligado a uma loja.')
        antes = ConfigTema.get_tema_ativo(self.loja).resumo()
        config = ConfigTema.objects.filter(loja=self.loja).first() or ConfigTema(loja=self.loja)
        if request.POST.get('acao') == 'restaurar':
            config.restaurar_padrao()
        else:
            form = TemaForm(request.POST)
            if not form.is_valid():
                messages.error(request, 'Tema não aplicado: escolha um modelo, um tom e cores no formato #RRGGBB.')
                return self.mostrar(request, status=400)
            config.aplicar(**form.cleaned_data)
        config.save()
        auditar(request, EventoAuditoriaEnum.TEMA_ALTERADO,
                f'Tema {"da loja " + self.loja.nome if self.loja else "geral"}: de {antes} para {config.resumo()}.')
        messages.success(request, f'Tema aplicado: {config.resumo()}.')
        resposta = redirect('site:aparencia')
        request.session.pop('hub_iluminacao', None)      # senão a preferência Claro/Escuro esconderia o tom aplicado
        resposta.delete_cookie('hub_iluminacao')
        return resposta
