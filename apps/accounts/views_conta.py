# Os códigos foram gerados com auxilio de I.A.
"""
Telas de conta: login, 2FA, troca e recuperação de senha, retomada e política de acesso
(agent_instructions_django.md, Seções 16.2 a 16.8). A ordem das etapas é garantida pelo SessaoSeguraMiddleware.
"""
import json
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash, views as auth_views
from django.contrib.auth.decorators import login_not_required, login_required
from django.http import HttpRequest
from django.shortcuts import redirect, render, resolve_url
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.ratelimit import bloqueio_restante, limpar_falhas, registrar_falha, resposta_429
from apps.core.rede import rede_cliente
from apps.marketplaces.enums import EventoAuditoriaEnum

from . import mfa, qr, totp
from .forms import (
    CodigoForm, ConfirmarIdentidadeForm, EntrarForm, PoliticaAcessoForm, RecuperarSenhaForm, TrocarSenhaForm,
)
from .models import PoliticaAcesso
from .rbac import FUNC_ACCOUNTS_POLITICA_ACESSO, require_funcionalidade
from .servicos import (
    auditar, avisar, concluir_troca, conta_de, encerrar_sessoes, recuperacao_por_email_ativa,
)

EMISSOR = 'FOKUS Hub'
LIMITE_2FA = (5, 15 * 60)
LIMITE_SENHA_ATUAL = (10, 60 * 60)
LIMITE_RETOMAR = (5, 15 * 60)
JANELA_TROCA_DISPOSITIVO = 10 * 60


def _destino(request: HttpRequest) -> str:
    destino = request.POST.get('next') or request.GET.get('next') or ''
    if url_has_allowed_host_and_scheme(destino, {request.get_host()}, require_https=request.is_secure()):
        return destino
    return resolve_url(settings.LOGIN_REDIRECT_URL)


def _pagina(request, modelo, contexto, status=200):
    return render(request, f'accounts/{modelo}.html', contexto, status=status)


# ---------- Login ----------

class EntrarView(auth_views.LoginView):
    form_class = EntrarForm
    template_name = 'registration/login.html'

    def form_valid(self, form):
        resposta = super().form_valid(form)
        # Desmarcado: some ao fechar o navegador. Os limites do servidor valem nos dois casos
        self.request.session.set_expiry(settings.SESSION_COOKIE_AGE if self.request.POST.get('remember_me') else 0)
        return resposta


@method_decorator(login_not_required, name='dispatch')        # sair com a sessão já expirada não pede login
class SairView(auth_views.LogoutView):
    def post(self, request, *args, **kwargs):
        resposta = super().post(request, *args, **kwargs)
        resposta['Clear-Site-Data'] = '"cache", "cookies", "storage"'
        return resposta


# ---------- 2FA ----------

def _guardar_na_sessao(request, chave, valor):
    request.session[chave] = mfa.cifrar(json.dumps(valor))


def _ler_da_sessao(request, chave):
    guardado = request.session.get(chave)
    return json.loads(mfa.decifrar(guardado)) if guardado else None


def _pode_trocar_dispositivo(request) -> bool:
    return bool(request.session.get('mfa_ok')) and time.time() < request.session.get('mfa_troca_ate', 0)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def mfa_cadastrar(request):
    conta, usuario = conta_de(request.user), str(request.user.pk)
    if conta.mfa_ativa and not _pode_trocar_dispositivo(request):
        return redirect('accounts:seguranca' if request.session.get('mfa_ok') else 'accounts:mfa_verificar')
    espera = bloqueio_restante(request, 'mfa_cadastro', usuario, *LIMITE_2FA)
    if espera:
        return resposta_429(request, espera)
    segredo = _ler_da_sessao(request, 'mfa_pendente')
    if not segredo:
        segredo = totp.novo_segredo()
        _guardar_na_sessao(request, 'mfa_pendente', segredo)
    form = CodigoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        passo = totp.verificar(segredo, form.cleaned_data['codigo'])
        if passo is not None:
            conta.mfa_ativa = True
            conta.mfa_segredo_cifrado = mfa.cifrar(segredo)
            conta.mfa_ultimo_passo = passo
            conta.save(update_fields=['mfa_ativa', 'mfa_segredo_cifrado', 'mfa_ultimo_passo'])
            codigos = mfa.gerar_codigos(conta)
            versao = encerrar_sessoes(request.user)
            request.session.cycle_key()
            for chave in ('mfa_pendente', 'mfa_troca_ate'):
                request.session.pop(chave, None)
            request.session.update({'mfa_ok': True, 'sessao_versao': versao})
            _guardar_na_sessao(request, 'mfa_codigos_novos', codigos)
            limpar_falhas('mfa_cadastro', usuario, LIMITE_2FA[1])
            auditar(request, EventoAuditoriaEnum.MFA_ATIVADA, 'Dispositivo da 2FA cadastrado.', request.user)
            avisar(request.user, 'Verificação em duas etapas ativada',
                   'Um dispositivo foi cadastrado na sua verificação em duas etapas.',
                   'Se não foi você, avise o responsável pela sua loja imediatamente.')
            return redirect('accounts:mfa_codigos')
        registrar_falha(request, 'mfa_cadastro', usuario, *LIMITE_2FA)
        form.add_error('codigo', 'Código incorreto. Confira o horário do celular e tente o próximo código.')
    endereco = totp.uri(segredo, request.user.get_username(), EMISSOR)
    return _pagina(request, 'mfa_cadastrar', {
        'form': form, 'chave': ' '.join(segredo[i:i + 4] for i in range(0, len(segredo), 4)),
        'uri': endereco, 'qr': qr.data_uri(endereco),
    }, 400 if form.errors else 200)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def mfa_verificar(request):
    conta, usuario = conta_de(request.user), str(request.user.pk)
    if request.session.get('mfa_ok'):
        return redirect(settings.LOGIN_REDIRECT_URL)
    if not conta.mfa_ativa:
        return redirect('accounts:mfa_cadastrar')
    espera = bloqueio_restante(request, 'mfa', usuario, *LIMITE_2FA)
    if espera:
        return resposta_429(request, espera)
    form = CodigoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if _conferir_codigo(request, conta, form.cleaned_data['codigo']):
            request.session.cycle_key()
            request.session['mfa_ok'] = True
            return redirect(settings.LOGIN_REDIRECT_URL)
        form.add_error('codigo', 'Código incorreto ou já usado. Aguarde o próximo e tente de novo.')
    return _pagina(request, 'mfa_verificar', {'form': form}, 400 if form.errors else 200)


def _conferir_codigo(request, conta, codigo) -> bool:
    usuario = str(request.user.pk)
    tipo = mfa.conferir(conta, codigo)
    if not tipo:
        bloqueou = registrar_falha(request, 'mfa', usuario, *LIMITE_2FA)
        auditar(request, EventoAuditoriaEnum.MFA_FALHOU,
                'Código recusado; verificação bloqueada por 15 minutos.' if bloqueou else 'Código recusado.', request.user)
        return False
    limpar_falhas('mfa', usuario, LIMITE_2FA[1])
    if tipo == 'recuperacao':
        auditar(request, EventoAuditoriaEnum.MFA_RECUPERACAO, 'Código de recuperação usado.', request.user)
        avisar(request.user, 'Código de recuperação usado', 'Um código de recuperação foi usado para entrar na sua conta.',
               'Se não foi você, avise o responsável pela sua loja imediatamente.')
        messages.warning(request, 'Você usou um código de recuperação. Gere novos códigos quando restarem poucos.')
    return True


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def mfa_codigos(request):
    """GET mostra os códigos recém-gerados uma única vez."""
    if not request.session.get('mfa_ok'):
        return redirect('accounts:mfa_verificar')
    codigos = _ler_da_sessao(request, 'mfa_codigos_novos')
    if not codigos:
        return redirect('accounts:seguranca')
    del request.session['mfa_codigos_novos']
    return _pagina(request, 'mfa_codigos', {'codigos': codigos})


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def mfa_confirmar(request, acao):
    """Senha e código antes de trocar o dispositivo ou gerar novos códigos."""
    conta, usuario = conta_de(request.user), str(request.user.pk)
    if not conta.mfa_ativa:
        request.session.pop('mfa_ok', None)
        return redirect('accounts:mfa_cadastrar')
    espera = bloqueio_restante(request, 'mfa_troca', usuario, *LIMITE_2FA)
    if espera:
        return resposta_429(request, espera)
    form = ConfirmarIdentidadeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if (request.user.check_password(form.cleaned_data['senha'])
                and mfa.conferir(conta, form.cleaned_data['codigo'])):
            limpar_falhas('mfa_troca', usuario, LIMITE_2FA[1])
            if acao == 'dispositivo':
                request.session['mfa_troca_ate'] = int(time.time()) + JANELA_TROCA_DISPOSITIVO
                return redirect('accounts:mfa_cadastrar')
            conta.refresh_from_db()
            _guardar_na_sessao(request, 'mfa_codigos_novos', mfa.gerar_codigos(conta))
            auditar(request, EventoAuditoriaEnum.MFA_RECUPERACAO, 'Novos códigos de recuperação gerados.', request.user)
            return redirect('accounts:mfa_codigos')
        registrar_falha(request, 'mfa_troca', usuario, *LIMITE_2FA)
        auditar(request, EventoAuditoriaEnum.MFA_FALHOU, 'Confirmação recusada ao alterar a 2FA.', request.user)
        form.add_error(None, 'Senha ou código incorreto.')
    return _pagina(request, 'mfa_confirmar', {'form': form, 'acao': acao}, 400 if form.errors else 200)


# ---------- Senha ----------

@sensitive_post_parameters()
@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def senha_trocar(request):
    usuario, conta = str(request.user.pk), conta_de(request.user)
    espera = bloqueio_restante(request, 'senha_atual', usuario, *LIMITE_SENHA_ATUAL)
    if espera:
        return resposta_429(request, espera)
    form = TrocarSenhaForm(request.user, request.POST or None)
    obrigatoria = conta.deve_trocar_senha
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            versao = concluir_troca(request, request.user)
            update_session_auth_hash(request, request.user)
            request.session['sessao_versao'] = versao
            limpar_falhas('senha_atual', usuario, LIMITE_SENHA_ATUAL[1])
            messages.success(request, 'Senha alterada. As outras sessões foram encerradas.')
            return redirect(settings.LOGIN_REDIRECT_URL if obrigatoria else 'accounts:seguranca')
        if 'old_password' in form.errors:
            registrar_falha(request, 'senha_atual', usuario, *LIMITE_SENHA_ATUAL)
    return _pagina(request, 'senha_trocar', {'form': form, 'obrigatoria': obrigatoria}, 400 if form.errors else 200)


@sensitive_post_parameters()
@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def retomar(request):
    """Sessão bloqueada por inatividade: só a senha a reabre, sem renovar o tempo máximo de login."""
    destino = _destino(request)
    if request.method == 'GET':
        return _pagina(request, 'retomar', {'next': destino})
    conta = str(request.user.pk)
    if bloqueio_restante(request, 'retomar', conta, *LIMITE_RETOMAR):
        logout(request)
        return redirect('login')
    if request.user.check_password(request.POST.get('senha', '')):
        limpar_falhas('retomar', conta, LIMITE_RETOMAR[1])
        request.session.cycle_key()
        request.session['ultima_atividade'] = int(time.time())
        return redirect(destino)
    if registrar_falha(request, 'retomar', conta, *LIMITE_RETOMAR):
        logout(request)
        return redirect('login')
    return _pagina(request, 'retomar', {'next': destino, 'erro': 'Senha incorreta.'}, 400)


# ---------- Recuperação por e-mail (Modo A) ----------

@method_decorator([login_not_required, never_cache], name='dispatch')
class RecuperarSenhaView(auth_views.PasswordResetView):
    form_class = RecuperarSenhaForm
    template_name = 'accounts/recuperar_senha.html'
    LIMITE_REDE = (20, 60 * 60)
    LIMITE_EMAIL = (3, 60 * 60)

    def dispatch(self, request, *args, **kwargs):
        if not recuperacao_por_email_ativa():       # instruções do Modo B, sem formulário
            return _pagina(request, 'recuperar_sem_email', {})
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        rede = rede_cliente(request)
        espera = bloqueio_restante(request, 'recuperar_rede', rede, *self.LIMITE_REDE)
        if espera:
            return resposta_429(request, espera)
        registrar_falha(request, 'recuperar_rede', rede, *self.LIMITE_REDE)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        """A resposta é a mesma, exista ou não a conta, e mesmo acima do limite por e-mail."""
        email = form.cleaned_data['email'].strip().lower()
        if not bloqueio_restante(self.request, 'recuperar_email', email, *self.LIMITE_EMAIL):
            registrar_falha(self.request, 'recuperar_email', email, *self.LIMITE_EMAIL)
            local = settings.SITE_DOMINIO.split(':')[0] in ('localhost', '127.0.0.1')
            form.save(domain_override=settings.SITE_DOMINIO, use_https=not local, request=self.request)
        return redirect('password_reset_done')


@method_decorator([login_not_required, never_cache], name='dispatch')
class RedefinirPeloLinkView(auth_views.PasswordResetConfirmView):
    template_name = 'accounts/redefinir_pelo_link.html'
    post_reset_login = False

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for campo in form.fields.values():
            campo.widget.attrs.update({'class': 'form-control'})
        return form

    def form_valid(self, form):
        resposta = super().form_valid(form)
        concluir_troca(self.request, self.user, por_email=True)
        return resposta


# ---------- Segurança da conta e do acesso ----------

@never_cache
@login_required
@require_http_methods(['GET'])
def seguranca(request):
    conta = conta_de(request.user)
    return _pagina(request, 'seguranca', {'conta': conta, 'codigos_restantes': len(conta.mfa_codigos)})


@login_required
@require_POST
def sessoes_encerrar(request):
    request.session['sessao_versao'] = encerrar_sessoes(request.user)
    auditar(request, EventoAuditoriaEnum.SESSOES_ENCERRADAS, 'Sessões em outros dispositivos encerradas.', request.user)
    messages.success(request, 'As sessões em outros dispositivos foram encerradas.')
    return redirect('accounts:seguranca')


@never_cache
@login_required
@require_funcionalidade(FUNC_ACCOUNTS_POLITICA_ACESSO)
@require_http_methods(['GET', 'POST'])
def politica_acesso(request):
    atual = PoliticaAcesso.objects.filter(pk=1).first() or PoliticaAcesso()
    antes = str(atual)
    form = PoliticaAcessoForm(request.POST or None, instance=atual)
    if request.method == 'POST' and form.is_valid():
        nova = form.save()
        auditar(request, EventoAuditoriaEnum.POLITICA_ACESSO, f'Tempo de login / inatividade: {antes} → {nova}.')
        messages.success(request, 'Política de acesso atualizada para todas as lojas.')
        return redirect('accounts:politica_acesso')
    return _pagina(request, 'politica_acesso', {'form': form}, 400 if form.errors else 200)
