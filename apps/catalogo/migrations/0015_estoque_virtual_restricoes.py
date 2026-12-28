# Os códigos foram gerados com auxilio de I.A.
"""Restrições do estoque virtual. Separada da anterior: dados e estrutura em transações diferentes."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [('catalogo', '0014_estoque_virtual')]

    operations = [
        migrations.AddConstraint(
            model_name='produto',
            constraint=models.CheckConstraint(condition=models.Q(('estoque__gte', 0)), name='produto_estoque_real_nao_negativo', violation_error_message='O estoque real não pode ficar negativo (RN-05).'),
        ),
        migrations.AddConstraint(
            model_name='produto',
            constraint=models.CheckConstraint(condition=models.Q(('virtual_devido', 0), ('estoque', 0), _connector='OR'), name='produto_virtual_devido_so_sem_saldo_real', violation_error_message='A entrada de estoque abate primeiro o negativo do estoque virtual (RN-05).'),
        ),
    ]
