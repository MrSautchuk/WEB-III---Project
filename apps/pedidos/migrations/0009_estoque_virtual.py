# Os códigos foram gerados com auxilio de I.A.

import django.db.models.deletion
from django.db import migrations, models

from apps.core.codigos import restricao_lnln


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0015_estoque_virtual_restricoes'),
        ('pedidos', '0008_codigo_lnln_obrigatorio'),
    ]

    operations = [
        migrations.AlterField(
            model_name='pedidovenda',
            name='status',
            field=models.CharField(choices=[('PAGO', 'Pago / Aprovado'), ('CANCELADO', 'Cancelado'), ('RETIDO', 'Retido — aguardando decisão'), ('ENVIADO', 'Enviado / Em Trânsito'), ('ENTREGUE', 'Entregue')], default='PAGO', max_length=20, verbose_name='Status no Hub'),
        ),
        migrations.CreateModel(
            name='BaixaItemPedido',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(blank=True, editable=False, max_length=16, unique=True, verbose_name='Código')),
                ('quantidade_real', models.PositiveIntegerField(default=0, verbose_name='Do Estoque Real')),
                ('quantidade_virtual', models.PositiveIntegerField(default=0, verbose_name='No Estoque Virtual')),
                ('quantidade_retida', models.PositiveIntegerField(default=0, verbose_name='Retida')),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='baixas', to='pedidos.itempedidovenda', verbose_name='Item do Pedido')),
                ('produto', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='baixas_pedido', to='catalogo.produto', verbose_name='Produto (SKU)')),
            ],
            options={
                'verbose_name': 'Baixa do Item do Pedido',
                'verbose_name_plural': 'Baixas dos Itens dos Pedidos',
                'ordering': ['pk'],
                'constraints': [restricao_lnln('baixa_item_pedido')],
            },
        ),
    ]
