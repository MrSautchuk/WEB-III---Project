# Os códigos foram gerados com auxilio de I.A.

from django.db import migrations, models


def negativo_vai_para_o_virtual(apps, schema_editor):
    """O saldo que já estava negativo vira unidades devidas."""
    Produto = apps.get_model('catalogo', 'Produto')
    for pk, estoque in Produto.objects.filter(estoque__lt=0).values_list('pk', 'estoque'):
        Produto.objects.filter(pk=pk).update(estoque=0, virtual_devido=-estoque, virtual_ativo=True)


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0013_codigo_lnln_demais_obrigatorio'),
        ('tenancy', '0009_estoque_virtual'),
    ]

    operations = [
        migrations.AddField(
            model_name='produto',
            name='virtual_ativo',
            field=models.BooleanField(default=False, verbose_name='Estoque Virtual Ativo'),
        ),
        migrations.AddField(
            model_name='produto',
            name='virtual_devido',
            field=models.PositiveIntegerField(default=0, editable=False, help_text='Aparece como negativo no estoque virtual. A entrada de estoque abate primeiro daqui.', verbose_name='Unidades Vendidas sem Saldo'),
        ),
        migrations.RunPython(negativo_vai_para_o_virtual, migrations.RunPython.noop),
    ]
