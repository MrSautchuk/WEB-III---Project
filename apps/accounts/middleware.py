# Os códigos foram gerados com auxilio de I.A.
"""Expiração do login, 2FA e troca obrigatória (agent_instructions_django.md, Seções 16.2, 16.5, 16.6 e 16.8)."""
import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.cache import add_never_cache_headers

from .mfa import mfa_exigida
from .models import politica_vigente
from .pepper import PepperIndisponivel
from .servicos import conta_de

LIVRES_SEMPRE = ('logout', 'site:tema_css', 'relatorio_csp')
LIVRES_2FA = LIVRES_SEMPRE + ('accounts:mfa_cadastrar', 'accounts:mfa_verificar', 'accounts:mfa_codigos')
LIVRES_TROCA = LIVRES_2FA + ('accounts:senha_trocar',)
LIVRES_RETOMAR = LIVRES_SEMPRE + ('accounts:retomar',)
GRANULARIDADE = 60      # segundos entre gravações de ultima_atividade


def _api(request) -> bool:
    return request.path.startswith('/api/')


def _livre(request, nomes) -> bool:
    return request.path.startswith(settings.STATIC_URL) or request.path in {reverse(n) for n in nomes}


def _barrar(request, codigo, status, destino):
    """Resposta de quem foi barrado: JSON na API, redirecionamento na tela. Nunca fica em cache."""
    resposta = JsonResponse({'erro': codigo}, status=status) if _api(request) else redirect(destino)
    add_never_cache_headers(resposta)       # aqui a sessão já pode ter saído, e o cabeçalho geral não a veria
    return resposta


class SessaoSeguraMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if not user.is_authenticated:
            return self.get_response(request)
        s, agora, p, conta = request.session, int(time.time()), politica_vigente(), conta_de(user)

        inativa = p['inatividade_minutos'] and agora - s.get('ultima_atividade', 0) > p['inatividade_minutos'] * 60
        retomavel = s.get('mfa_ok') and user.has_usable_password()
        vencida = conta.senha_temporaria_vencida
        expirou = (
            s.get('sessao_versao') != conta.sessao_versao or not user.is_active or vencida
            or agora - s.get('login_em', 0) > p['tempo_login_minutos'] * 60
            or (inativa and not retomavel)
        )
        if expirou:                                    # falha fechada: sessão sem marcas também expira
            logout(request)
            if not _api(request):
                messages.info(request, 'Sua senha temporária venceu. Peça uma nova redefinição.' if vencida
                              else 'Sua sessão expirou. Entre novamente.')
            return _barrar(request, 'sessao_expirada', 401,
                           f"{reverse('login')}?{urlencode({'next': request.get_full_path()})}")
        if inativa:                                    # bloqueada: só a senha retoma
            if _livre(request, LIVRES_RETOMAR):
                return self.get_response(request)
            return _barrar(request, 'sessao_bloqueada', 401,
                           f"{reverse('accounts:retomar')}?{urlencode({'next': request.get_full_path()})}")
        automatica = request.headers.get('X-Consulta-Automatica') == '1'
        if not automatica and agora - s.get('ultima_atividade', 0) >= GRANULARIDADE:
            s['ultima_atividade'] = agora

        etapa = None
        if not s.get('mfa_ok'):
            if mfa_exigida():
                etapa = ('accounts:mfa_verificar' if conta.mfa_ativa else 'accounts:mfa_cadastrar', LIVRES_2FA)
            else:
                s['mfa_ok'] = True                     # 2FA desligada no desenvolvimento local
        if etapa is None and conta.deve_trocar_senha:
            etapa = ('accounts:senha_trocar', LIVRES_TROCA)
        if etapa and not _livre(request, etapa[1]):    # nega por padrão enquanto houver etapa pendente
            return _barrar(request, 'etapa_pendente', 403, etapa[0])
        return self.get_response(request)

    def process_exception(self, request, excecao):
        if isinstance(excecao, PepperIndisponivel):    # não conta como senha errada
            return render(request, '503.html', status=503)
        return None
