# Os códigos foram gerados com auxilio de I.A.
"""Páginas e destinos de erro (agent_instructions_django.md, Seções 17.2 e 20)."""
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.core.checks import Error, register
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import NoReverseMatch, reverse
from django.utils.cache import add_never_cache_headers

CODIGOS_API = {400: 'requisicao_invalida', 401: 'nao_autenticado', 403: 'sem_permissao',
               404: 'nao_encontrado', 429: 'limite_excedido', 500: 'erro_interno'}
PADRAO = 'pagina:site:raiz'


def quer_json(request) -> bool:
    return (request.path.startswith('/api/')
            or ('/webhook' in request.path and not request.path.startswith('/logs/'))
            or 'application/json' in request.headers.get('Accept', ''))


def responder_erro(request, status, contexto=None, template=None):
    if quer_json(request):
        resposta = JsonResponse({'erro': CODIGOS_API[status]}, status=status)
    else:
        usuario = getattr(request, 'user', None)
        publico = 'autenticado' if usuario is not None and usuario.is_authenticated else 'anonimo'
        acao, rota = settings.ERROS_DESTINO.get(publico, {}).get(status, PADRAO).split(':', 1)
        destino = reverse(rota)
        if status == 401:
            destino += '?' + urlencode({'next': request.get_full_path()})
        if acao == 'redirecionar':
            return redirect(destino)
        resposta = render(request, template or f'{status}.html', {'acao_url': destino, **(contexto or {})}, status=status)
    if status == 401:
        resposta['WWW-Authenticate'] = 'Session'          # esquema sem janela de senha do navegador
    add_never_cache_headers(resposta)
    return resposta


def _pagina_autonoma(request, status):
    """400 e 500 não usam banco, sessão nem dados da requisição: qualquer um deles pode ser a causa do erro."""
    if quer_json(request):
        resposta = JsonResponse({'erro': CODIGOS_API[status]}, status=status)
    else:
        resposta = HttpResponse(render_to_string(f'{status}.html'), status=status)
    add_never_cache_headers(resposta)
    return resposta


def erro_400(request, exception=None):
    return _pagina_autonoma(request, 400)


def erro_403(request, exception=None):
    return responder_erro(request, 403, {'exception': str(exception or '')})


def erro_404(request, exception=None):
    return responder_erro(request, 404)


def erro_500(request):
    return _pagina_autonoma(request, 500)


def falha_csrf(request, reason=''):
    return responder_erro(request, 403, template='403_csrf.html')


class LoginObrigatorioMiddleware(LoginRequiredMiddleware):
    """Toda rota exige login, salvo @login_not_required. Quem pede JSON recebe 401; a página vai ao login."""

    def handle_no_permission(self, request, view_func):
        return responder_erro(request, 401)


@register()
def checar_destinos_de_erro(app_configs, **kwargs):
    erros = []
    for publico, destinos in settings.ERROS_DESTINO.items():
        for status, valor in destinos.items():
            acao, _, rota = valor.partition(':')
            try:
                valido = acao in ('pagina', 'redirecionar') and bool(reverse(rota))
            except NoReverseMatch:
                valido = False
            if not valido:
                erros.append(Error(f'ERROS_DESTINO inválido em {publico}/{status}: {valor}', id='core.E001'))
    return erros
