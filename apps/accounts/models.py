# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Modelo de dados para persistência da Matriz RBAC (Funcionalidade x Papel/Perfil).
POR QUE FAZ: Conforme especificado em agent_instructions_django.md (§17.4 e §17.5) e project_spec.md (§5 e §6),
             a Matriz de Permissões deve ser gerenciada como dado persistido e auditável.
PERMISSÕES RBAC: Exclusivo Grupos 3 (Administrador) e 4 (Desenvolvedor).
MULTI-TENANCY: Matriz com escopo global por padrão (§17.6).
"""

import logging

from apps.core.codigos import LNLNModel, restricao_lnln
from apps.core.limites import JSONLimitado
from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError, models
from django.utils import timezone

logger = logging.getLogger(__name__)



class RegraRBAC(LNLNModel):
    """
    O QUE FAZ: Representa uma entrada na matriz de autorização RBAC, mapeando um código funcional a um papel.
    POR QUE FAZ: Transforma a matriz em dado dinâmico, permitindo alternância via switches (toggles) com persistência em banco.
    """

    # Tipo do código LNLN desta entidade no tipos.json
    LNLN_CLASSE = 'regra_rbac'

    funcionalidade = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name="Código da Funcionalidade"
    )
    papel = models.CharField(
        max_length=20,
        db_index=True,
        verbose_name="Papel de Acesso"
    )
    concedido = models.BooleanField(
        default=False,
        verbose_name="Permissão Concedida"
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em"
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name="Última Atualização"
    )

    class Meta:
        verbose_name = "Regra de Permissão RBAC"
        verbose_name_plural = "Regras de Permissão RBAC"
        unique_together = ('funcionalidade', 'papel')
        ordering = ['funcionalidade', 'papel']
        constraints = [restricao_lnln('regra_rbac')]

    def __str__(self):
        status = "Concedido" if self.concedido else "Negado"
        return f"[{self.papel}] {self.funcionalidade}: {status}"


class ContaSeguranca(LNLNModel):
    """
    O QUE FAZ: Guarda os campos de conta exigidos pelo padrão (Doc ① §16.1) ao lado do usuário nativo do Django.
    POR QUE FAZ: O projeto manteve o auth.User (ADR-023); trocar o modelo de usuário obrigaria a refazer o banco.
    SEGURANÇA: Segredo da 2FA cifrado e códigos só em hash. Nunca expor em formulário, API ou log.
    """

    # Tipo do código LNLN desta entidade no tipos.json
    LNLN_CLASSE = 'conta_seguranca'

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='conta')
    deve_trocar_senha = models.BooleanField(default=False, editable=False)
    senha_temporaria_expira_em = models.DateTimeField(null=True, blank=True, editable=False)
    senha_alterada_em = models.DateTimeField(null=True, blank=True, editable=False)
    sessao_versao = models.PositiveIntegerField(default=0, editable=False)
    mfa_ativa = models.BooleanField(default=False, editable=False)
    mfa_segredo_cifrado = models.CharField(max_length=255, blank=True, default='', editable=False)
    mfa_ultimo_passo = models.BigIntegerField(default=0, editable=False)
    mfa_codigos = JSONLimitado(default=list, blank=True, editable=False)

    class Meta:
        verbose_name = "Segurança da Conta"
        verbose_name_plural = "Segurança das Contas"
        constraints = [restricao_lnln('conta_seguranca')]

    def __str__(self):
        return f"Conta de {self.usuario_id}"

    @property
    def senha_temporaria_vencida(self) -> bool:
        return bool(self.deve_trocar_senha and self.senha_temporaria_expira_em
                    and self.senha_temporaria_expira_em <= timezone.now())


TEMPO_MAXIMO = 7200                                                   # minutos
POLITICA_PADRAO = {'tempo_login_minutos': 480, 'inatividade_minutos': 60}
_CHAVE_POLITICA = 'accounts:politica'


class PoliticaAcesso(LNLNModel):
    """
    O QUE FAZ: Tempo máximo de login e de inatividade (Doc ① §16.8). Registro único, válido para todas as lojas.
    PERMISSÕES RBAC: accounts.politica_acesso, exclusiva do DEV, porque a mudança atinge o sistema inteiro.
    """

    # Tipo do código LNLN desta entidade no tipos.json
    LNLN_CLASSE = 'politica_acesso'

    tempo_login_minutos = models.PositiveIntegerField(default=480, verbose_name="Tempo máximo de login (minutos)")
    inatividade_minutos = models.PositiveIntegerField(
        default=60, verbose_name="Inatividade (minutos)", help_text="0 desliga o bloqueio por inatividade.")
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Política de Acesso"
        verbose_name_plural = "Política de Acesso"
        constraints = [
            restricao_lnln('politica_acesso'),
            models.CheckConstraint(condition=models.Q(id=1), name='politica_registro_unico'),
            models.CheckConstraint(condition=models.Q(tempo_login_minutos__range=(1, TEMPO_MAXIMO)),
                                   name='politica_tempo_login_faixa'),
            models.CheckConstraint(condition=models.Q(inatividade_minutos__lte=models.F('tempo_login_minutos')),
                                   name='politica_inatividade_ate_o_tempo'),
        ]

    def __str__(self):
        return f"{self.tempo_login_minutos} min / {self.inatividade_minutos} min"

    def save(self, *args, **kwargs):
        self.pk = 1
        self.codigo = self.codigo or PoliticaAcesso.objects.filter(pk=1).values_list('codigo', flat=True).first() or ''
        super().save(*args, **kwargs)
        try:
            cache.delete(_CHAVE_POLITICA)
        except Exception:
            logger.exception('Cache fora do ar ao limpar a política de acesso')


def politica_vigente() -> dict:
    """Valores em vigor, com cache curto. Em qualquer falha, aplica o padrão seguro."""
    try:
        valores = cache.get(_CHAVE_POLITICA)
        if valores:
            return valores
    except Exception:
        logger.exception('Cache fora do ar ao ler a política de acesso')
    try:
        valores = PoliticaAcesso.objects.filter(pk=1).values(*POLITICA_PADRAO).first() or POLITICA_PADRAO
    except DatabaseError:
        logger.exception('Falha ao ler a política de acesso; aplicado o padrão')
        return POLITICA_PADRAO
    try:
        cache.set(_CHAVE_POLITICA, valores, 60)
    except Exception:
        pass
    return valores
