# Os códigos foram gerados com auxilio de I.A.
"""
Rotas para o app accounts (Matriz RBAC e governança de acessos).
"""

from django.urls import path
from . import views, views_conta as conta

app_name = 'accounts'

urlpatterns = [
    path('matriz/', views.MatrizRBACView.as_view(), name='matriz'),
    path('matriz/toggle/', views.MatrizRBACToggleView.as_view(), name='matriz_toggle'),
    path('seguranca/', conta.seguranca, name='seguranca'),
    path('seguranca/senha/', conta.senha_trocar, name='senha_trocar'),
    path('seguranca/sessoes/encerrar/', conta.sessoes_encerrar, name='sessoes_encerrar'),
    path('seguranca/acesso/', conta.politica_acesso, name='politica_acesso'),
    path('retomar/', conta.retomar, name='retomar'),
    path('2fa/', conta.mfa_verificar, name='mfa_verificar'),
    path('2fa/cadastrar/', conta.mfa_cadastrar, name='mfa_cadastrar'),
    path('2fa/codigos/', conta.mfa_codigos, name='mfa_codigos'),
    path('2fa/codigos/novos/', conta.mfa_confirmar, {'acao': 'codigos'}, name='mfa_codigos_novos'),
    path('2fa/dispositivo/', conta.mfa_confirmar, {'acao': 'dispositivo'}, name='mfa_trocar'),
]
