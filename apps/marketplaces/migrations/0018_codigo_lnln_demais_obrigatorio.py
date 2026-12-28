# Os códigos foram gerados com auxilio de I.A.
"""Código LNLN único e conferido pelo banco. Separada da anterior: dados e estrutura em transações diferentes."""
import uuid

from django.db import migrations, models

from apps.core.codigos import restricao_lnln

MODELOS = [('logsincronizacao', 'log_sincronizacao')]


class Migration(migrations.Migration):

    dependencies = [('marketplaces', '0017_codigo_lnln_demais')]

    operations = [
        *(migrations.AlterField(modelo, 'codigo', models.CharField(
            blank=True, editable=False, max_length=16, unique=True, verbose_name='Código')) for modelo, _ in MODELOS),
        migrations.AlterField('logsincronizacao', 'public_id', models.UUIDField(
            default=uuid.uuid4, editable=False, unique=True, verbose_name='ID Público (UUIDv4)')),
        *(migrations.AddConstraint(modelo, restricao_lnln(classe)) for modelo, classe in MODELOS),
    ]
