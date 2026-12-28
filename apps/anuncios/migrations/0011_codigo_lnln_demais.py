# Os códigos foram gerados com auxilio de I.A.
"""Cria o código LNLN nas demais tabelas com ID e dá um a cada registro existente (ADR-026)."""
import uuid

from django.db import migrations, models

from apps.core.codigos import preencher_codigos

MODELOS = [('historicosincronizacaoanuncio', 'historico_anuncio')]


def preencher(apps, schema_editor):
    for modelo, classe in MODELOS:
        preencher_codigos(apps.get_model('anuncios', modelo), classe)
    modelo = apps.get_model('anuncios', 'historicosincronizacaoanuncio')
    for pk in list(modelo.objects.values_list('pk', flat=True)):
        modelo.objects.filter(pk=pk).update(public_id=uuid.uuid4())


class Migration(migrations.Migration):

    dependencies = [('anuncios', '0010_codigo_lnln_obrigatorio')]

    operations = [
        *(migrations.AddField(modelo, 'codigo', models.CharField(editable=False, max_length=16, null=True, verbose_name='Código'))
          for modelo, _ in MODELOS),
        migrations.AddField('historicosincronizacaoanuncio', 'public_id', models.UUIDField(editable=False, null=True)),
        migrations.RunPython(preencher, migrations.RunPython.noop),
    ]
