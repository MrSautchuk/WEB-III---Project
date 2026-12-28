# Os códigos foram gerados com auxilio de I.A.

from django.db import migrations, models

from apps.core.codigos import registro


def ligar_em_todas_as_lojas(apps, schema_editor):
    """O módulo vem ligado; quem decide por SKU é o ADMIN da loja. O modelo histórico não gera o LNLN sozinho."""
    Modulo = apps.get_model('tenancy', 'ModuloLoja')
    usados = set(Modulo.objects.values_list('codigo', flat=True))
    for loja in apps.get_model('tenancy', 'Loja').objects.exclude(modulos__modulo='estoque_virtual'):
        while (codigo := registro().gerar('modulo_loja')) in usados:
            pass
        usados.add(codigo)
        Modulo.objects.create(loja=loja, modulo='estoque_virtual', ativo=True, codigo=codigo)


class Migration(migrations.Migration):

    dependencies = [
        ('tenancy', '0008_codigo_lnln_demais_obrigatorio'),
    ]

    operations = [
        migrations.AlterField(
            model_name='moduloloja',
            name='modulo',
            field=models.CharField(choices=[('catalogo', 'Gestão de Catálogo e Produtos'), ('pedidos', 'Vendas e Pedidos Multicanal'), ('marketplaces', 'Hub de Conectores de Marketplaces'), ('financeiro', 'Motor de Inteligência Financeira'), ('estoque_virtual', 'Estoque Virtual (venda sem saldo real)')], max_length=30, verbose_name='Módulo do Sistema'),
        ),
        migrations.RunPython(ligar_em_todas_as_lojas, migrations.RunPython.noop),
    ]
