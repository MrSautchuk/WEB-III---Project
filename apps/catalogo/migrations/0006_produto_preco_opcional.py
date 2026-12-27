# Os códigos foram gerados com auxilio de I.A.

from decimal import Decimal

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    """Permite preço vazio, que significa "a definir" (RN-06)."""

    dependencies = [
        ('catalogo', '0005_alter_anunciomarketplace_public_id_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='produto',
            name='preco',
            field=models.DecimalField(
                blank=True, null=True, decimal_places=2, max_digits=10,
                help_text='Deixe vazio enquanto o preço não estiver definido. Obrigatório para ativar o produto.',
                validators=[django.core.validators.MinValueValidator(
                    Decimal('0.01'), message='O preço de venda deve ser maior que zero (RN-06).'
                )],
                verbose_name='Preço de Venda (R$)',
            ),
        ),
    ]
