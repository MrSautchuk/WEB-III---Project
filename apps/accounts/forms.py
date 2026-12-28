# Os códigos foram gerados com auxilio de I.A.
from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator

from apps.core.validacao import EntradaMixin, faixa, regras_de_nova_senha

from .models import TEMPO_MAXIMO, PoliticaAcesso
from .servicos import conta_de, enviar_email

SENHA = {'class': 'form-control'}
SENHA_MAXIMA = 128          # calcular o Argon2id de um texto enorme derrubaria o servidor


def limitar_senhas(form):
    for campo in form.fields.values():
        if isinstance(campo.widget, forms.PasswordInput):
            campo.max_length = SENHA_MAXIMA
            campo.validators.append(MaxLengthValidator(SENHA_MAXIMA))
            campo.widget.attrs['maxlength'] = SENHA_MAXIMA


class EntrarForm(EntradaMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        limitar_senhas(self)

    def confirm_login_allowed(self, user):
        """Só chega aqui com a senha certa: por isso pode dizer que a temporária venceu."""
        super().confirm_login_allowed(user)
        if conta_de(user).senha_temporaria_vencida:
            raise ValidationError('Sua senha temporária venceu. Peça uma nova redefinição ao responsável pela sua loja.',
                                  code='senha_temporaria_vencida')


class TrocarSenhaForm(EntradaMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.update(SENHA)
        limitar_senhas(self)
        regras_de_nova_senha(self)
        self.fields['new_password1'].widget.attrs.update({
            'data-diferente-de': 'old_password', 'data-mensagem': 'A nova senha precisa ser diferente da atual.'})

    def clean(self):
        dados = super().clean()
        nova = dados.get('new_password1')
        if nova and nova == dados.get('old_password'):
            self.add_error('new_password1', 'A nova senha precisa ser diferente da atual.')
        return dados


class RedefinirPeloLinkForm(EntradaMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.update(SENHA)
        limitar_senhas(self)
        regras_de_nova_senha(self)


class CodigoForm(EntradaMixin, forms.Form):
    codigo = forms.CharField(label='Código', max_length=20, widget=forms.TextInput(
        attrs={'class': 'form-control', 'autocomplete': 'one-time-code', 'autofocus': True, 'spellcheck': 'false'}))


class ConfirmarIdentidadeForm(CodigoForm):
    senha = forms.CharField(label='Senha atual', max_length=128, strip=False, widget=forms.PasswordInput(
        attrs={**SENHA, 'autocomplete': 'current-password'}))
    field_order = ['senha', 'codigo']


class RecuperarSenhaForm(EntradaMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update(SENHA)

    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email,
                  html_email_template_name=None):
        enviar_email(to_email, 'Redefinir a sua senha', 'emails/recuperar_senha', context)


class PoliticaAcessoForm(EntradaMixin, forms.ModelForm):
    class Meta:
        model = PoliticaAcesso
        fields = ['tempo_login_minutos', 'inatividade_minutos']
        widgets = {
            'tempo_login_minutos': forms.NumberInput(attrs={'class': 'form-control'}),
            'inatividade_minutos': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        faixa(self, 1, TEMPO_MAXIMO, 'tempo_login_minutos')
        faixa(self, 0, TEMPO_MAXIMO, 'inatividade_minutos')
        self.fields['inatividade_minutos'].widget.attrs.update({
            'data-nao-maior-que': 'tempo_login_minutos', 'data-mensagem': 'Não pode ser maior que o tempo máximo de login.'})

    def clean(self):
        dados = super().clean()
        tempo, inatividade = dados.get('tempo_login_minutos'), dados.get('inatividade_minutos')
        if tempo and inatividade is not None and inatividade > tempo:
            self.add_error('inatividade_minutos', 'Não pode ser maior que o tempo máximo de login.')
        return dados
