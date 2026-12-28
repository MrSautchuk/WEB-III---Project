# Os códigos foram gerados com auxilio de I.A.

from decimal import Decimal

from django.db import migrations


def zero_para_vazio(apps, schema_editor):
    """Preço zero ou negativo vira vazio; produto ativo sem preço volta para rascunho (RN-06)."""
    Produto = apps.get_model('catalogo', 'Produto')
    produtos = Produto.objects.using(schema_editor.connection.alias)
    produtos.filter(preco__lte=0).update(preco=None)
    produtos.filter(preco__isnull=True, status='ATIVO').update(status='RASCUNHO')


def vazio_para_zero(apps, schema_editor):
    """Restaura o zero para o campo voltar a ser obrigatório. O status anterior não é recuperado."""
    Produto = apps.get_model('catalogo', 'Produto')
    Produto.objects.using(schema_editor.connection.alias).filter(preco__isnull=True).update(preco=Decimal('0.00'))


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0006_produto_preco_opcional'),
    ]

    operations = [
        migrations.RunPython(zero_para_vazio, vazio_para_zero),
    ]
