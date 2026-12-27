# Os códigos foram gerados com auxilio de I.A.
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'
    verbose_name = 'Contas, Autenticação e RBAC'

    def ready(self):
        from . import mfa, signals  # noqa: F401  (registra o check da 2FA e os sinais)
        from .pepper import validar_configuracao
        validar_configuracao()      # sem pepper, o sistema não inicia
