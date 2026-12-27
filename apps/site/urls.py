# Os códigos foram gerados com auxilio de I.A.

from django.urls import path
from . import views

app_name = 'site'

urlpatterns = [
    # Rota raiz dinâmica comutada por visibilidade pública e login (Doc ① §11.1)
    path('', views.RaizView.as_view(), name='raiz'),

    # Rota pública para a folha de estilos do tema dinâmico (Doc ① §11.12 item 6)
    path('tema.css', views.tema_css_view, name='tema_css'),

    # Rota pública institucional / landing page (Doc ① §11.1)
    path('apresentacao/', views.LandingPageView.as_view(), name='landing'),

    # Tela de escolha do tema da loja, com prévia ao vivo (Doc ① §11.12)
    path('aparencia/', views.AparenciaView.as_view(), name='aparencia'),

    # Preferência de cada pessoa: Claro, Escuro ou o tom da loja
    path('tema/iluminacao/', views.IluminacaoView.as_view(), name='iluminacao'),
]
