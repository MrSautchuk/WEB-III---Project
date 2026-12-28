# Os códigos foram gerados com auxilio de I.A.
"""Validação Front × Back (agent_instructions_django.md, Seções 15.2, 15.3 e 15.8).

A regra é escrita uma vez, no campo ou no model. O EntradaMixin a repete no HTML e normaliza o texto recebido.
"""
import re
import unicodedata
from decimal import Decimal

from django import forms
from django.contrib.auth.password_validation import MinimumLengthValidator, get_default_password_validators
from django.core.exceptions import FieldDoesNotExist
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinLengthValidator, MinValueValidator

INVISIVEIS = dict.fromkeys(map(ord, '\u200b\u200c\u200d\u2060\ufeff'))
MAIOR_INTEIRO_DO_NAVEGADOR = 2 ** 53 - 1
SLUG = r'[A-Za-z0-9_\-]+'
LOGIN = r'[\p{L}\p{N}_.@+\-]+'                 # o mesmo conjunto do UnicodeUsernameValidator do Django


def normalizar_texto(valor: str, varias_linhas: bool = False) -> str:
    """Unicode NFC, sem caractere de controle nem invisível e sem espaço sobrando."""
    valor = unicodedata.normalize('NFC', valor).translate(INVISIVEIS)
    if not varias_linhas:
        valor = re.sub(r'\s+', ' ', valor)
    return ''.join(c for c in valor if c in '\r\n\t' or unicodedata.category(c) != 'Cc').strip()


def faixa(form, minimo, maximo, *nomes):
    """Limites de um campo numérico, aplicados no Back e repetidos no HTML."""
    for nome in nomes:
        if minimo is not None:
            form.fields[nome].validators.append(MinValueValidator(minimo))
        if maximo is not None:
            form.fields[nome].validators.append(MaxValueValidator(maximo))


def regras_de_nova_senha(form):
    minimo = next((v.min_length for v in get_default_password_validators() if isinstance(v, MinimumLengthValidator)), None)
    if minimo:
        form.fields['new_password1'].widget.attrs['minlength'] = minimo
    form.fields['new_password2'].widget.attrs.update({
        'data-igual-a': 'new_password1', 'data-mensagem': 'As duas senhas precisam ser iguais.'})


def _limite(validadores, classe, escolher):
    valores = [v.limit_value() if callable(v.limit_value) else v.limit_value for v in validadores if type(v) is classe]
    return escolher(valores) if valores else None


def regras_do_campo(form, nome) -> dict:
    """Atributos HTML que repetem as regras do campo e do model."""
    campo = form.fields[nome]
    validadores = list(campo.validators)
    if modelo := getattr(getattr(form, '_meta', None), 'model', None):
        try:
            validadores += getattr(modelo._meta.get_field(nome), 'validators', [])
        except FieldDoesNotExist:
            pass
    regras = {}
    if isinstance(campo.widget, forms.NumberInput):
        minimo, maximo = _limite(validadores, MinValueValidator, max), _limite(validadores, MaxValueValidator, min)
        if getattr(campo, 'max_digits', None) is not None:
            casas = campo.decimal_places or 0
            teto = (Decimal(10) ** campo.max_digits - 1).scaleb(-casas)
            maximo = teto if maximo is None else min(maximo, teto)
        for atributo, valor in (('min', minimo), ('max', maximo)):
            if valor is not None and abs(valor) <= MAIOR_INTEIRO_DO_NAVEGADOR:
                regras[atributo] = str(valor)
    elif isinstance(campo.widget, (forms.TextInput, forms.Textarea)):
        for atributo, valor in (('minlength', _limite(validadores, MinLengthValidator, max)),
                                ('maxlength', _limite(validadores, MaxLengthValidator, min))):
            if valor is not None:
                regras[atributo] = str(valor)
        if isinstance(campo, forms.SlugField):
            regras.update(pattern=SLUG, title='Use só letras sem acento, números, hífen ou sublinhado.')
    return regras


class CampoComRegras(forms.BoundField):
    def build_widget_attrs(self, attrs, widget=None):
        attrs = super().build_widget_attrs(attrs, widget)
        widget = widget or self.field.widget
        if not widget.is_hidden:
            attrs.update(regras_do_campo(self.form, self.name))
            if self.errors:
                attrs['class'] = f"{widget.attrs.get('class', '')} is-invalid".strip()
        return attrs


class EntradaMixin:
    """Obrigatório em todo formulário do projeto; apps/core/test_validacao.py confere."""
    bound_field_class = CampoComRegras

    def full_clean(self):
        if self.is_bound:
            dados = self.data.copy()
            for nome, campo in self.fields.items():
                chave = self.add_prefix(nome)
                if (not isinstance(campo, forms.CharField) or not campo.strip or campo.disabled
                        or isinstance(campo.widget, forms.PasswordInput) or not isinstance(dados.get(chave), str)):
                    continue
                valor = normalizar_texto(dados[chave], isinstance(campo.widget, forms.Textarea))
                if isinstance(campo, forms.EmailField) and '@' in valor:
                    usuario, _, dominio = valor.rpartition('@')
                    valor = f'{usuario}@{dominio.lower()}'
                dados[chave] = valor
            self.data = dados
        super().full_clean()
