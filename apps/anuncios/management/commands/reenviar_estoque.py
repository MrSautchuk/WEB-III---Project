# Os códigos foram gerados com auxilio de I.A.
"""Tenta de novo o envio de estoque que o canal não confirmou (RN-05 / ADR-028). Agende a cada minuto."""
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.anuncios.envio_estoque import reenviar_vencidos


class Command(BaseCommand):
    help = 'Reenvia aos canais o estoque ainda não confirmado.'

    def add_arguments(self, parser):
        parser.add_argument('--continuo', action='store_true', help='Repete a cada minuto até ser interrompido (Ctrl+C).')

    def handle(self, *args, **options):
        while True:
            tentados, confirmados = reenviar_vencidos()
            if tentados or not options['continuo']:
                self.stdout.write(f'{tentados} envio(s) tentado(s), {confirmados} confirmado(s).')
            if not options['continuo']:
                return
            close_old_connections()
            try:
                time.sleep(60)
            except KeyboardInterrupt:
                return
