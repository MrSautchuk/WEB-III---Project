# Os códigos foram gerados com auxilio de I.A.
"""Cria o código LNLN e dá um a cada registro existente (ADR-026)."""
from django.db import migrations, models

from apps.core.codigos import preencher_codigos

MODELOS = [('contamarketplace', 'conta_marketplace'), ('logauditoria', 'log_auditoria'), ('webhookeventlog', 'evento_webhook')]


def preencher(apps, schema_editor):
    for modelo, classe in MODELOS:
        preencher_codigos(apps.get_model('marketplaces', modelo), classe)


class Migration(migrations.Migration):

    dependencies = [('marketplaces', '0014_evento_tema_alterado')]

    operations = [
        *(migrations.AddField(modelo, 'codigo', models.CharField(editable=False, max_length=16, null=True, verbose_name='Código'))
          for modelo, _ in MODELOS),
        migrations.RunPython(preencher, migrations.RunPython.noop),
    ]
