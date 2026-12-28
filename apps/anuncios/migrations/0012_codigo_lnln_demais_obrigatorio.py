# Os códigos foram gerados com auxilio de I.A.
"""Código LNLN único e conferido pelo banco. Separada da anterior: dados e estrutura em transações diferentes."""
import uuid

from django.db import migrations, models

from apps.core.codigos import restricao_lnln

MODELOS = [('historicosincronizacaoanuncio', 'historico_anuncio')]


class Migration(migrations.Migration):

    dependencies = [('anuncios', '0011_codigo_lnln_demais')]

    operations = [
        *(migrations.AlterField(modelo, 'codigo', models.CharField(
            blank=True, editable=False, max_length=16, unique=True, verbose_name='Código')) for modelo, _ in MODELOS),
        migrations.AlterField('historicosincronizacaoanuncio', 'public_id', models.UUIDField(
            default=uuid.uuid4, editable=False, unique=True, verbose_name='ID Público (UUIDv4)')),
        *(migrations.AddConstraint(modelo, restricao_lnln(classe)) for modelo, classe in MODELOS),
    ]
