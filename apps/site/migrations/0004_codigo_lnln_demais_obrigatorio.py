# Os códigos foram gerados com auxilio de I.A.
"""Código LNLN único e conferido pelo banco. Separada da anterior: dados e estrutura em transações diferentes."""
from django.db import migrations, models

from apps.core.codigos import restricao_lnln

MODELOS = [('configtema', 'config_tema'), ('configsite', 'config_site')]


class Migration(migrations.Migration):

    dependencies = [('site', '0003_codigo_lnln_demais')]

    operations = [
        *(migrations.AlterField(modelo, 'codigo', models.CharField(
            blank=True, editable=False, max_length=16, unique=True, verbose_name='Código')) for modelo, _ in MODELOS),
        *(migrations.AddConstraint(modelo, restricao_lnln(classe)) for modelo, classe in MODELOS),
    ]
