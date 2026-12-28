# Os códigos foram gerados com auxilio de I.A.
"""Cria o código LNLN nas demais tabelas com ID e dá um a cada registro existente (ADR-026)."""
from django.db import migrations, models

from apps.core.codigos import preencher_codigos

MODELOS = [('regrarbac', 'regra_rbac'), ('contaseguranca', 'conta_seguranca'), ('politicaacesso', 'politica_acesso')]


def preencher(apps, schema_editor):
    for modelo, classe in MODELOS:
        preencher_codigos(apps.get_model('accounts', modelo), classe)


class Migration(migrations.Migration):

    dependencies = [('accounts', '0003_limites_de_entrada')]

    operations = [
        *(migrations.AddField(modelo, 'codigo', models.CharField(editable=False, max_length=16, null=True, verbose_name='Código'))
          for modelo, _ in MODELOS),
        migrations.RunPython(preencher, migrations.RunPython.noop),
    ]
