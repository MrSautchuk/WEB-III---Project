# Os códigos foram gerados com auxilio de I.A.
"""Validação da escolha de tema: listas fechadas e cores #RRGGBB, porque o valor vai para uma folha de estilo."""
from django import forms

from apps.core.validacao import EntradaMixin

from .models import CHOICES_MODELOS, CHOICES_TONS
from .temas import LIVRE
from .utils_tema import validar_cor_hex


class TemaForm(EntradaMixin, forms.Form):
    modelo = forms.ChoiceField(choices=CHOICES_MODELOS)
    tom = forms.ChoiceField(choices=CHOICES_TONS)
    cor_fundos = forms.CharField(max_length=7, required=False)
    cor_destaques = forms.CharField(max_length=7, required=False)

    def clean(self):
        dados = super().clean()
        if dados.get('modelo') == LIVRE:                 # nos demais modelos as cores são do próprio modelo
            for campo in ('cor_fundos', 'cor_destaques'):
                dados[campo] = validar_cor_hex(dados.get(campo), campo)
        return dados
