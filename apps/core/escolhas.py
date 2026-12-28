# Os códigos foram gerados com auxilio de I.A.
"""Filtros e campos de escolha pelo UUID. O número interno do banco não sai para a tela (Doc ① §10.4)."""
import uuid

from django import forms


def ler_uuid(valor):
    """UUID recebido de fora, ou None quando não é um UUID."""
    try:
        return uuid.UUID(str(valor).strip())
    except ValueError:
        return None


def filtrar_por_uuid(queryset, valor, relacao=''):
    """Filtra pelo UUID do registro ou da relação ('loja', 'conta__loja'). Valor inválido não mostra nada."""
    codigo = ler_uuid(valor)
    if codigo is None:
        return queryset.none()
    return queryset.filter(**{f'{relacao}__public_id' if relacao else 'public_id': codigo})


class EscolhaPorUUID(forms.ModelChoiceField):
    """ModelChoiceField que mostra e recebe o UUID.

    O ModelForm preenche o valor inicial com o número interno (int); ele é convertido aqui, antes de chegar à tela.
    O que vem do navegador é sempre texto, então o número interno digitado por alguém é recusado.
    """

    def __init__(self, *args, **kwargs):
        kwargs['to_field_name'] = 'public_id'
        super().__init__(*args, **kwargs)

    def _do_banco(self, valor):
        if isinstance(valor, int):
            return self.queryset.model._default_manager.filter(pk=valor).values_list('public_id', flat=True).first()
        return valor

    def prepare_value(self, value):
        return super().prepare_value(self._do_banco(value))

    def to_python(self, value):
        return super().to_python(self._do_banco(value))
