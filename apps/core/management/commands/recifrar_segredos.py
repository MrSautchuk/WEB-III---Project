# Os códigos foram gerados com auxilio de I.A.
"""Regrava os segredos do banco com a primeira chave de FIELD_ENCRYPTION_KEY.

Usar ao trocar a chave (nova na frente, antiga depois da vírgula) e, uma vez, por quem usava o projeto sem chave
válida: antes, o sistema cifrava com uma chave derivada da SECRET_KEY. Nunca mostra os segredos.
"""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import ContaSeguranca
from apps.core.security import EncryptedTextField, get_fernet_instance


class Command(BaseCommand):
    help = 'Regrava os segredos do banco com a chave atual.'

    def handle(self, *args, **opcoes):
        atual = get_fernet_instance()
        antiga = Fernet(base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest()))
        campos = [(m, c.name) for m in apps.get_models() for c in m._meta.local_fields if isinstance(c, EncryptedTextField)]
        campos.append((ContaSeguranca, 'mfa_segredo_cifrado'))
        feitos = perdidos = 0
        with transaction.atomic():
            for modelo, campo in campos:
                for pk, valor in modelo._base_manager.values_list('pk', campo):
                    if not valor:
                        continue
                    if valor.startswith('gAAAA'):         # veio sem decifrar: do campo comum, ou de outra chave
                        for chave in (atual, antiga):
                            try:
                                valor = chave.decrypt(valor.encode()).decode()
                                break
                            except InvalidToken:
                                continue
                        else:
                            perdidos += 1
                            continue
                    novo = atual.encrypt(valor.encode()).decode()
                    modelo._base_manager.filter(pk=pk).update(**{campo: novo})
                    feitos += 1
        self.stdout.write(f'{feitos} segredo(s) regravado(s).')
        if perdidos:
            raise CommandError(f'{perdidos} segredo(s) cifrado(s) com uma chave desconhecida: não foram alterados.')
