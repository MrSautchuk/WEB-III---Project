# Os códigos foram gerados com auxilio de I.A.

# Início do bloco de docstring que documenta o arquivo de rotas com exemplos práticos da documentação oficial
"""
URL configuration for hub project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# Fim do bloco de documentação inicial das URLs

# Importa o módulo do painel administrativo integrado do Django
from django.conf import settings
from django.contrib import admin
from django.contrib.auth.decorators import login_not_required

# Importa as funções 'path' (mapeamento de rota) e 'include' (delegação para URLs de outros módulos)
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.views.generic import RedirectView

from apps.accounts import views_conta
from apps.core.relatorios import relatorio_csp

# Importa as visualizações baseadas em classe (CBVs) focadas em testes de carga, concorrência e integridade do app core
from apps.core.views_codigo import buscar_por_codigo
from apps.core.views_testes import (
    # Painel central para execução e monitoramento de testes manuais e de estresse
    TestesDashboardView,
    # Validador de concorrência em atualizações simultâneas de estoque (mitigação de race conditions)
    ConcorrenciaEstoqueView,
    # Validador de concorrência para renovação e troca de tokens OAuth de múltiplos canais
    ConcorrenciaOAuthView,
    # Ponto consolidado de testes de concorrência e locks transacionais da plataforma
    ConcorrenciaTestesView,
)

# Importa views do Swagger / OpenAPI 3.0 (US-29)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerSplitView,
)

# Lista de padrões de roteamento avaliada sequencialmente a cada requisição HTTP recebida
urlpatterns = [
    # Documentação Interativa da API (Swagger / OpenAPI 3.0) (US-29)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerSplitView.as_view(url_name='schema', template_name='api/swagger.html'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema', template_name='api/redoc.html'), name='redoc'),

    # Mapeia a rota do console administrativo nativo do Django para auditoria e gestão direta do banco
    path('seguranca/relatorios/csp/', relatorio_csp, name='relatorio_csp'),
    path('codigos/buscar/', buscar_por_codigo, name='buscar_codigo'),
    path(f'{settings.ADMIN_URL}/password_change/', RedirectView.as_view(pattern_name='accounts:senha_trocar')),
    path(f'{settings.ADMIN_URL}/', admin.site.urls),
    
    # Mapeia as rotas padrão de autenticação do Django (login, logout, recuperação e reset de senha)
    path('auth/login/', views_conta.EntrarView.as_view(), name='login'),
    path('auth/logout/', views_conta.SairView.as_view(), name='logout'),
    path('auth/password_change/', RedirectView.as_view(pattern_name='accounts:senha_trocar'), name='password_change'),
    path('auth/password_reset/', views_conta.RecuperarSenhaView.as_view(), name='password_reset'),
    path('auth/password_reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='accounts/recuperar_enviado.html'), name='password_reset_done'),
    path('auth/reset/<uidb64>/<token>/', views_conta.RedefinirPeloLinkView.as_view(), name='password_reset_confirm'),
    path('auth/reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='accounts/redefinir_concluido.html'), name='password_reset_complete'),

    # Conecta o app site (rota raiz '/', '/tema.css' e apresentação/landing)
    path('', include('apps.site.urls')),

    # Conecta o app accounts (Matriz RBAC e governança de identidades)
    path('accounts/', include('apps.accounts.urls', namespace='accounts')),

    # Conecta as rotas do módulo tenancy diretamente na raiz (contexto de lojistas, onboarding, seleção de empresa)
    path('', include('apps.tenancy.urls')),
    
    # Registra novamente as rotas de tenancy sob o namespace 'core' para retrocompatibilidade com reverse URLs legadas
    path('', include(('apps.tenancy.urls', 'core'), namespace='core')),
    
    # Conecta as rotas do conector de marketplaces (conexões de contas, callbacks OAuth, webhooks dos canais)
    path('', include('apps.marketplaces.urls')),
    
    # Conecta as rotas de catálogo de produtos, marcas, categorias e atributos globais
    path('', include('apps.catalogo.urls')),
    
    # Conecta as rotas do módulo de anúncios com o prefixo '/anuncios/' (publicações e precificação por canal)
    path('anuncios/', include('apps.anuncios.urls')),
    
    # Conecta as rotas do ciclo de pedidos, despacho, esteira de faturamento e pós-venda na raiz
    path('', include('apps.pedidos.urls')),
    
    # Conecta as rotas de gestão financeira, comissionamento de marketplaces e conciliação de repasses
    path('', include('apps.financeiro.urls')),
    
    # Expõe a suíte de endpoints com prefixo '/mockar-dados/' para geração de dados e simulações em homologação
    path('mockar-dados/', include('apps.mockar_dados.urls')),
    
    # Rota para acessar o painel gráfico de testes e validações de ambiente
    path('testes/', TestesDashboardView.as_view(), name='testes_dashboard'),
    
    # Rota que executa testes de simulação de concorrência e condições de corrida na baixa de estoque
    path('testes/concorrencia/estoque/', ConcorrenciaEstoqueView.as_view(), name='teste_concorrencia_estoque'),
    
    # Rota que valida requisições concorrentes disparadas para refresh de tokens OAuth (evitando invalidação acidental)
    path('testes/concorrencia/oauth/', ConcorrenciaOAuthView.as_view(), name='teste_concorrencia_oauth'),
    
    # Rota agregadora para os cenários consolidados de estresse e concorrência
    path('testes/concorrencia/', ConcorrenciaTestesView.as_view(), name='testes_concorrencia'),
]

# Entrega resiliente de arquivos estáticos nativos (Django Admin e Hub) em ambiente de desenvolvimento local
from django.contrib.staticfiles.urls import staticfiles_urlpatterns

urlpatterns += staticfiles_urlpatterns()

if not settings.DEBUG:
    # Garante que durante testes locais ou em desenvolvimento com DEBUG=False no .env,
    # os arquivos CSS/JS do Django Admin e da aplicação não retornem HTTP 404.
    from django.contrib.staticfiles.views import serve as static_serve
    from django.urls import re_path
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', login_not_required(static_serve), {'insecure': True}),
    ]

# Páginas de erro (Doc ① §20)
handler400 = 'apps.core.erros.erro_400'
handler403 = 'apps.core.erros.erro_403'
handler404 = 'apps.core.erros.erro_404'
handler500 = 'apps.core.erros.erro_500'
