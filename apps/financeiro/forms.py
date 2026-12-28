# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Formulários de configuração de parâmetros fiscais de loja e tarifas por canal de marketplace.
POR QUE FAZ: Desacopla a gestão de taxas e comissões do Django Admin para a interface padrão do Hub.
PERMISSÕES RBAC: DEV e ADMIN (edição); restrito pelo isolamento multi-tenant.
MULTI-TENANCY: Usuários comuns operam apenas os parâmetros de sua própria loja.
"""

from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError

from apps.core.escolhas import EscolhaPorUUID
from apps.core.validacao import EntradaMixin, faixa
from apps.tenancy.models import Loja
from apps.tenancy.permissions import usuario_is_dev
from .models import ConfiguracaoTaxasLoja, ParametroCanalMarketplace, MARKETPLACE_CHOICES


class ConfiguracaoTaxasLojaForm(EntradaMixin, forms.ModelForm):
    """
    Formulário para parametrização fiscal, custos fixos e margens de segurança de uma Loja (Tenant).
    Permite configurar alíquota de imposto, custo padrão de embalagem, margem mínima e custos fixos.
    """
    class Meta:
        model = ConfiguracaoTaxasLoja
        fields = [
            'aliquota_imposto',
            'custo_embalagem_padrao',
            'margem_minima_seguranca',
            'custos_fixos_mensais',
        ]
        widgets = {
            'aliquota_imposto': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.0001',
                'min': '0',
                'max': '1',
                'placeholder': '0.0400 (4%)'
            }),
            'custo_embalagem_padrao': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.01',
                'min': '0',
                'placeholder': '2.50'
            }),
            'margem_minima_seguranca': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.0001',
                'min': '0',
                'max': '1',
                'placeholder': '0.1500 (15%)'
            }),
            'custos_fixos_mensais': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.01',
                'min': '0',
                'placeholder': '0.00'
            }),
        }
        labels = {
            'aliquota_imposto': 'Alíquota de Imposto (ex: 0.04 = 4%)',
            'custo_embalagem_padrao': 'Custo de Embalagem Padrão (R$)',
            'margem_minima_seguranca': 'Margem Líquida Mínima de Segurança (ex: 0.15 = 15%)',
            'custos_fixos_mensais': 'Custos Fixos Mensais (R$)',
        }
        help_texts = {
            'aliquota_imposto': 'Percentual incidente sobre faturamento bruto (ex: Simples Nacional 4% = 0.04).',
            'custo_embalagem_padrao': 'Custo padrão debitado de produtos sem embalagem específica.',
            'margem_minima_seguranca': 'Piso mínimo de rentabilidade desejada (ex: 15% = 0.15).',
            'custos_fixos_mensais': 'Soma mensal de aluguel, salários, softwares e despesas operacionais fixas.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        faixa(self, 0, 1, 'aliquota_imposto', 'margem_minima_seguranca')
        faixa(self, 0, None, 'custo_embalagem_padrao', 'custos_fixos_mensais')


class TaxasDoCanalForm(EntradaMixin, forms.Form):
    """Taxas de um canal na tela de configurações, que mostra todos os canais no mesmo formulário."""
    CAMPOS = {'comissao': 'comissao_padrao', 'frete_piso': 'frete_gratis_piso',
              'frete_acima': 'taxa_frete_acima_limite', 'taxa_fixa': 'taxa_fixa_abaixo_limite'}

    comissao = forms.DecimalField(label='Comissão (ex: 0.16 = 16%)', max_digits=5, decimal_places=4, min_value=0, max_value=1)
    frete_piso = forms.DecimalField(label='Piso Frete Grátis (R$)', max_digits=10, decimal_places=2, min_value=0)
    frete_acima = forms.DecimalField(label='Frete Acima do Piso (R$)', max_digits=10, decimal_places=2, min_value=0)
    taxa_fixa = forms.DecimalField(label='Taxa Fixa Abaixo Piso (R$)', max_digits=10, decimal_places=2, min_value=0)

    def __init__(self, *args, parametro, **kwargs):
        self.parametro = parametro
        super().__init__(*args, prefix=f'canal_{parametro.marketplace}',
                         initial={campo: getattr(parametro, destino) for campo, destino in self.CAMPOS.items()}, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs['class'] = 'form-control form-control-sm font-monospace'

    def add_prefix(self, field_name):
        return f'{self.prefix}_{field_name}'

    def save(self):
        for campo, destino in self.CAMPOS.items():
            setattr(self.parametro, destino, self.cleaned_data[campo])
        self.parametro.save()


class ParametroCanalMarketplaceForm(EntradaMixin, forms.ModelForm):
    """
    Formulário para definição e edição de tarifas e comissões por canal de marketplace.
    """
    loja = EscolhaPorUUID(
        label="Loja (Tenant)",
        queryset=Loja.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = ParametroCanalMarketplace
        fields = [
            'loja',
            'marketplace',
            'comissao_padrao',
            'frete_gratis_piso',
            'taxa_frete_acima_limite',
            'taxa_fixa_abaixo_limite',
        ]
        widgets = {
            'marketplace': forms.Select(attrs={'class': 'form-select'}),
            'comissao_padrao': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.0001',
                'min': '0',
                'max': '1',
                'placeholder': '0.1600'
            }),
            'frete_gratis_piso': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.01',
                'min': '0',
                'placeholder': '79.00'
            }),
            'taxa_frete_acima_limite': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.01',
                'min': '0',
                'placeholder': '18.00'
            }),
            'taxa_fixa_abaixo_limite': forms.NumberInput(attrs={
                'class': 'form-control font-monospace',
                'step': '0.01',
                'min': '0',
                'placeholder': '6.00'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        faixa(self, 0, 1, 'comissao_padrao')
        faixa(self, 0, None, 'frete_gratis_piso', 'taxa_frete_acima_limite', 'taxa_fixa_abaixo_limite')

        is_dev = usuario_is_dev(self.user)
        if is_dev:
            self.fields['loja'].queryset = Loja.objects.filter(ativo=True).order_by('nome')
            self.fields['loja'].required = True
        else:
            # Para operador de loja, a loja é fixada automaticamente
            perfil = getattr(self.user, 'perfil', None) if self.user else None
            loja_usuario = perfil.loja if perfil else None
            if loja_usuario:
                self.fields['loja'].queryset = Loja.objects.filter(pk=loja_usuario.pk)
                self.fields['loja'].initial = loja_usuario
                self.fields['loja'].widget = forms.HiddenInput()
                self.fields['loja'].required = False
            else:
                self.fields['loja'].widget = forms.HiddenInput()
                self.fields['loja'].required = False

        if self.instance and self.instance.pk:
            # Na edição de parâmetro existente, marketplace e loja não devem ser alterados
            self.fields['marketplace'].disabled = True
            if 'loja' in self.fields:
                self.fields['loja'].disabled = True

    def clean(self):
        cleaned_data = super().clean()
        is_dev = usuario_is_dev(self.user)

        if not is_dev:
            perfil = getattr(self.user, 'perfil', None) if self.user else None
            if perfil and perfil.loja:
                cleaned_data['loja'] = perfil.loja
            else:
                raise ValidationError("Usuário não possui loja associada para configurar parâmetros.")

        # Valida duplicidade ao criar
        if not self.instance.pk:
            loja = cleaned_data.get('loja')
            marketplace = cleaned_data.get('marketplace')
            if loja and marketplace:
                if ParametroCanalMarketplace.objects.filter(loja=loja, marketplace=marketplace).exists():
                    raise ValidationError(f"A loja '{loja.nome}' já possui parâmetros configurados para este marketplace.")

        return cleaned_data
