# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Modelos de Configuração de Tema e Visibilidade do Site (Doc ① §11.1 e §11.12).
POR QUE FAZ: Persiste tokens visuais do produto, layouts e flag de controle de páginas públicas com escopo multi-tenant e validação WCAG.
PERMISSÕES RBAC: Gerenciado por perfis com 'site.tema_editar' e 'site.visibilidade_publica'.
MULTI-TENANCY: FK opcional para Loja; nulo indica configuração global padrão do sistema.
"""

import hashlib
from django.db import models
from django.core.exceptions import ValidationError
from apps.core.codigos import LNLNModel, restricao_lnln
from apps.tenancy.models import Loja
from . import temas
from .utils_tema import (
    DESTAQUES_PADRAO, EIXOS, EIXOS_MODELO, FUNDOS_PADRAO, MODELO_PADRAO, NOMES, TOM_PADRAO, VERSAO_CSS,
    gerar_css_tema, tom_escuro, validar_cor_hex,
)

CHOICES_MODELOS = [(m, f'{m} — {nome}') for m, nome in NOMES.items()]
CHOICES_TONS = list(temas.TONS.items())

CHOICES_RAIO = [
    ('reto', 'Reto (0)'),
    ('suave', 'Suave (.375rem)'),
    ('arredondado', 'Arredondado (1rem)'),
    ('pilula', 'Pílula (2rem)'),
]

CHOICES_SOMBRA = [
    ('nenhuma', 'Nenhuma (Apenas bordas)'),
    ('suave', 'Suave'),
    ('marcada', 'Marcada'),
    ('difusa', 'Difusa'),
]

CHOICES_DENSIDADE = [
    ('compacta', 'Compacta (.75)'),
    ('confortavel', 'Confortável (1.0)'),
    ('ampla', 'Ampla (1.35)'),
]

CHOICES_MOVIMENTO = [
    ('nenhum', 'Nenhum (0s)'),
    ('discreto', 'Discreto (.15s)'),
    ('expressivo', 'Expressivo (.35s)'),
]

CHOICES_TIPOGRAFIA = [
    ('sans', 'Sans do Sistema'),
    ('arredondada', 'Arredondada'),
    ('serifa-titulos', 'Serifa nos Títulos'),
]

CHOICES_ICONES = [
    ('contorno', 'Contorno'),
    ('preenchido', 'Preenchido'),
]


class ConfigTema(LNLNModel):
    """
    Entidade de persistência do tema ativo (Doc ① §11.12).
    Guarda modelo, tom e as duas cores do T10. As demais cores são calculadas, nunca gravadas.
    """

    # Tipo do código LNLN desta entidade no tipos.json
    LNLN_CLASSE = 'config_tema'

    loja = models.ForeignKey(
        Loja, on_delete=models.CASCADE, null=True, blank=True,
        related_name='config_temas', verbose_name="Loja (Tenant)"
    )
    modelo = models.CharField(
        max_length=5, choices=CHOICES_MODELOS, default=MODELO_PADRAO,
        verbose_name="Modelo de Design"
    )
    tom = models.CharField(max_length=10, choices=CHOICES_TONS, default=TOM_PADRAO, verbose_name="Tom")
    # Só valem no T10; nos demais modelos ficam guardadas para quando a pessoa voltar a ele
    cor_fundos = models.CharField(max_length=7, default=FUNDOS_PADRAO, verbose_name="Cor de Fundos (T10)")
    cor_destaques = models.CharField(max_length=7, default=DESTAQUES_PADRAO, verbose_name="Cor de Destaques (T10)")
    raio = models.CharField(
        max_length=15, choices=CHOICES_RAIO, default='suave',
        verbose_name="Raio dos Cantos"
    )
    sombra = models.CharField(
        max_length=15, choices=CHOICES_SOMBRA, default='suave',
        verbose_name="Sombra das Superfícies"
    )
    densidade = models.CharField(
        max_length=15, choices=CHOICES_DENSIDADE, default='confortavel',
        verbose_name="Densidade e Espaçamento"
    )
    movimento = models.CharField(
        max_length=15, choices=CHOICES_MOVIMENTO, default='discreto',
        verbose_name="Movimento e Transições"
    )
    tipografia = models.CharField(
        max_length=20, choices=CHOICES_TIPOGRAFIA, default='sans',
        verbose_name="Pilha Tipográfica"
    )
    icones = models.CharField(
        max_length=15, choices=CHOICES_ICONES, default='contorno',
        verbose_name="Estilo dos Ícones"
    )
    shell_variante = models.CharField(
        max_length=30, default='topo', verbose_name="Variante de Casca Autenticada"
    )
    versao = models.CharField(
        max_length=64, blank=True, verbose_name="Hash de Versionamento do CSS"
    )
    atualizado_em = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Configuração de Tema"
        verbose_name_plural = "Configurações de Tema"
        constraints = [restricao_lnln('config_tema')]

    def __str__(self):
        escopo = self.loja.nome if self.loja else "Global (Padrão)"
        return f"Tema {self.get_modelo_display()} [{escopo}] (v:{self.versao[:8]})"

    def clean(self):
        super().clean()
        # Validação estrita de formato hexadecimal anti-injection (mantida)
        self.cor_fundos = validar_cor_hex(self.cor_fundos, "cor_fundos")
        self.cor_destaques = validar_cor_hex(self.cor_destaques, "cor_destaques")

    def save(self, *args, **kwargs):
        # Valida antes de persistir
        self.full_clean()

        self.versao = self.calcular_versao()
        super().save(*args, **kwargs)

    def calcular_versao(self):
        """Muda a cada escolha diferente; entra no endereço do /tema.css para renovar o cache."""
        valores = [VERSAO_CSS, self.modelo, self.tom, self.cor_fundos, self.cor_destaques, *(getattr(self, e) for e in EIXOS)]
        return hashlib.sha256('-'.join(valores).encode('utf-8')).hexdigest()[:16]

    def css(self):
        return gerar_css_tema(self.modelo, self.tom, self.cor_fundos, self.cor_destaques)

    @property
    def escuro(self):
        return tom_escuro(self.tom)

    def aplicar(self, modelo, tom, cor_fundos=None, cor_destaques=None):
        """Troca a escolha, com os eixos de estilo do modelo. Não salva."""
        self.modelo, self.tom = modelo, tom
        if modelo == temas.LIVRE:
            self.cor_fundos, self.cor_destaques = cor_fundos, cor_destaques
        for eixo, valor in zip(EIXOS, EIXOS_MODELO[modelo], strict=True):
            setattr(self, eixo, valor)

    def restaurar_padrao(self):
        self.aplicar(MODELO_PADRAO, TOM_PADRAO, FUNDOS_PADRAO, DESTAQUES_PADRAO)

    def resumo(self):
        cores = f' ({self.cor_fundos}, {self.cor_destaques})' if self.modelo == temas.LIVRE else ''
        return f'{self.modelo} {NOMES[self.modelo]}, {self.get_tom_display()}{cores}'

    @staticmethod
    def loja_do_usuario(request):
        """Loja do perfil da pessoa. Não usa get_tenant: ele devolve a primeira loja a quem não tem uma."""
        perfil = getattr(getattr(request, 'user', None), 'perfil', None)
        return getattr(perfil, 'loja', None)

    @classmethod
    def get_tema_ativo(cls, loja=None):
        """Tema da loja, senão o geral, senão o padrão do projeto (não salvo). Nunca o de outra loja."""
        tema = cls.objects.filter(loja=loja).first() if loja else None
        return tema or cls.objects.filter(loja__isnull=True).first() or cls()


class ConfigSite(LNLNModel):
    """
    Configuração geral do site e visibilidade pública (Doc ① §11.1).
    """

    # Tipo do código LNLN desta entidade no tipos.json
    LNLN_CLASSE = 'config_site'

    loja = models.ForeignKey(
        Loja, on_delete=models.CASCADE, null=True, blank=True,
        related_name='config_site', verbose_name="Loja (Tenant)"
    )
    visibilidade_publica = models.BooleanField(
        default=True,
        verbose_name="Visibilidade Pública Ativa",
        help_text="Se True, a rota '/' serve a Landing Page. Se False, '/' serve Login e páginas públicas respondem 404."
    )
    atualizado_em = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Configuração do Site"
        verbose_name_plural = "Configurações do Site"
        constraints = [restricao_lnln('config_site')]

    def __str__(self):
        escopo = self.loja.nome if self.loja else "Global"
        status = "Ativa" if self.visibilidade_publica else "Desativada"
        return f"Visibilidade Pública: {status} [{escopo}]"

    @classmethod
    def is_visibilidade_publica_ativa(cls, loja=None) -> bool:
        """Verifica se a visibilidade pública está ativa para o escopo informado."""
        try:
            if loja:
                cfg = cls.objects.filter(loja=loja).first()
                if cfg:
                    return cfg.visibilidade_publica
            cfg_global = cls.objects.filter(loja__isnull=True).first()
            if cfg_global:
                return cfg_global.visibilidade_publica
        except Exception:
            pass
        return True  # Padrão do ecossistema: Ativa (Doc ① §11.1)
