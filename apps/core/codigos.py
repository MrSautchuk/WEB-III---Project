# Os códigos foram gerados com auxilio de I.A.
"""LNLN: o código que as pessoas leem, ditam e digitam (Doc ① §10.4; decisão do projeto no ADR-026).

O UUID continua nas rotas. O LNLN não é autorização: quem busca só encontra o que já poderia ver.
"""
import sys
import uuid
from functools import cache

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models import Q, Value
from django.db.models.functions import Length, Mod, Ord, Substr

_MOTOR = str(settings.BASE_DIR / 'libs' / 'lnln')           # cópia, sem alterações, de lnln.py e registro.py
if _MOTOR not in sys.path:
    sys.path.append(_MOTOR)
import lnln  # noqa: E402
from registro import Registro  # noqa: E402


@cache
def registro() -> Registro:
    """Tipos do projeto (tipos.json). Lido uma vez por processo; registrar classe nova exige reiniciar."""
    return Registro(settings.LNLN_REGISTRO, settings.LNLN_CHAVE)


def estrutura_lnln(campo: str) -> Q:
    """16 caracteres, letra e número alternados, e verificador certo. Vale em PostgreSQL, MySQL/MariaDB e SQLite."""
    letra = {i: Ord(Substr(campo, i, 1)) for i in range(1, 17)}
    pesos = (*lnln.PESOS[:2], 224, 232, *lnln.PESOS[2:])
    soma = Value(25)
    for i, peso in enumerate(pesos, start=1):
        soma = soma + Value(peso) * letra[i]
    regra = Q(models.lookups.Exact(Length(campo), 16)) & Q(models.lookups.Exact(Mod(soma, Value(233)), 0))
    for i in range(1, 17):
        menor, maior = (65, 90) if i % 2 else (49, 57)      # A–Z e 1–9, em código ASCII
        regra &= Q(models.lookups.GreaterThanOrEqual(letra[i], menor)) & Q(models.lookups.LessThanOrEqual(letra[i], maior))
    return regra & ~Q(models.lookups.Exact(Substr(campo, 3, 2), Value('Z9')))


def restricao_lnln(nome: str) -> models.CheckConstraint:
    """CHECK do código. Todo modelo com LNLNModel a declara em Meta.constraints."""
    return models.CheckConstraint(condition=estrutura_lnln('codigo'), name=f'{nome}_lnln')


class LNLNModel(models.Model):
    """Dá o código LNLN a toda tabela do projeto que tem ID (ADR-026). Quem herda declara LNLN_CLASSE e a restrição."""
    LNLN_CLASSE = ''                                        # nome da classe no tipos.json
    codigo = models.CharField('Código', max_length=16, unique=True, editable=False, blank=True)

    class Meta:
        abstract = True

    @property
    def codigo_exibicao(self) -> str:
        return registro().exibir(self.codigo, self.LNLN_CLASSE)

    def full_clean(self, exclude=None, **kwargs):
        """O código nasce no save(); antes disso não há o que validar."""
        super().full_clean(exclude=set(exclude or ()) | (set() if self.codigo else {'codigo'}), **kwargs)

    def save(self, *args, **kwargs):
        if self.codigo:
            return super().save(*args, **kwargs)

        def gravar(codigo: str, tabela_unica: bool) -> bool:
            if tabela_unica:
                raise RuntimeError('Tipo reservado ou compartilhado exige a tabela única, que este projeto não tem (ADR-026).')
            self.codigo = codigo
            try:
                with transaction.atomic():                  # dentro de outra transação, é um SAVEPOINT
                    super(LNLNModel, self).save(*args, **kwargs)
                return True
            except BaseException as erro:
                self.codigo = ''
                if isinstance(erro, IntegrityError) and type(self)._base_manager.filter(codigo=codigo).exists():
                    return False                            # código repetido: o motor sorteia outro
                raise                                       # a recusa foi de outra restrição

        registro().emitir(self.LNLN_CLASSE, gravar)


def preencher_codigos(modelo, classe: str) -> None:
    """Usado nas migrações: dá código às linhas que ainda não têm. O modelo é o histórico, sem save() próprio."""
    usados = set(modelo.objects.exclude(codigo=None).values_list('codigo', flat=True))
    for pk in list(modelo.objects.filter(codigo=None).values_list('pk', flat=True)):
        while (codigo := registro().gerar(classe)) in usados:
            pass
        usados.add(codigo)
        modelo.objects.filter(pk=pk).update(codigo=codigo)


def so_o_registro(request, queryset):
    """Destino da busca por código: mostra só o registro do UUID. UUID inválido não mostra nada."""
    valor = request.GET.get('registro', '').strip()
    if not valor:
        return queryset
    try:
        return queryset.filter(public_id=uuid.UUID(valor))
    except ValueError:
        return queryset.none()
