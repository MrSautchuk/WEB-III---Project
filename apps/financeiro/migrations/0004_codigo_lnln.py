# Os códigos foram gerados com auxilio de I.A.
"""Cria o código LNLN e dá um a cada registro existente (ADR-026)."""
from django.db import migrations, models

from apps.core.codigos import preencher_codigos

MODELOS = [('configuracaotaxasloja', 'configuracao_taxas'), ('parametrocanalmarketplace', 'parametro_canal')]


def preencher(apps, schema_editor):
    for modelo, classe in MODELOS:
        preencher_codigos(apps.get_model('financeiro', modelo), classe)


class Migration(migrations.Migration):

    dependencies = [('financeiro', '0003_alter_configuracaotaxasloja_public_id_and_more')]

    operations = [
        *(migrations.AddField(modelo, 'codigo', models.CharField(editable=False, max_length=16, null=True, verbose_name='Código'))
          for modelo, _ in MODELOS),
        migrations.RunPython(preencher, migrations.RunPython.noop),
    ]
