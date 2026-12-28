# Os códigos foram gerados com auxilio de I.A.
"""Limites de entrada e de gravação (agent_instructions_django.md, Seção 15.4)."""
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.checks import Error, Tags, register
from django.core.exceptions import SuspiciousOperation, ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils.deconstruct import deconstructible

KIB = 1024
TETO_PADRAO = 5 * KIB * KIB          # acima disso, só com ADR citado em ENTRADA_LIMITES_ADR
JSON_PADRAO = 64 * KIB
JSON_PEDIDO = 256 * KIB              # aviso de venda e pedido com muitos itens
PROFUNDIDADE = 20
ENDERECO_MAXIMO = 4 * KIB            # filtros e parâmetros na barra de endereço
ITENS_POR_LOTE = 100
QUANTIDADE_MAXIMA = 1_000_000


def _profundidade(valor):
    maior, pilha = 0, [(valor, 1)]
    while pilha:
        atual, nivel = pilha.pop()
        if isinstance(atual, (dict, list)):
            maior = max(maior, nivel)
            pilha.extend((filho, nivel + 1) for filho in (atual.values() if isinstance(atual, dict) else atual))
    return maior


def _texto(valor):
    return json.dumps(valor, ensure_ascii=False, default=str)


@deconstructible
class TamanhoMaximoJSON:
    """Teto do JSON gravado: bytes serializados e profundidade de aninhamento."""

    def __init__(self, max_bytes=JSON_PADRAO, profundidade=PROFUNDIDADE):
        self.max_bytes, self.profundidade = max_bytes, profundidade

    def __call__(self, valor):
        if _profundidade(valor) > self.profundidade:
            raise ValidationError('O conteúdo tem aninhamento demais.', code='json_profundo')
        if len(_texto(valor).encode()) > self.max_bytes:
            raise ValidationError('O conteúdo passa do limite permitido.', code='json_acima_do_limite')

    def __eq__(self, outro):
        return isinstance(outro, TamanhoMaximoJSON) and vars(self) == vars(outro)


class JSONLimitado(models.JSONField):
    """JSON gravado pelo próprio sistema (logs e pedidos). Acima do teto grava um resumo, em vez de falhar a operação."""

    def __init__(self, *args, max_bytes=JSON_PADRAO, **kwargs):
        self.max_bytes = max_bytes
        kwargs['validators'] = [TamanhoMaximoJSON(max_bytes)]
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        nome, caminho, args, kwargs = super().deconstruct()
        kwargs.pop('validators', None)
        return nome, caminho, args, {**kwargs, 'max_bytes': self.max_bytes}

    def pre_save(self, instancia, add):
        valor = super().pre_save(instancia, add)
        try:
            TamanhoMaximoJSON(self.max_bytes)(valor)
        except ValidationError:
            texto = _texto(valor)
            valor = {'_resumido': True, '_bytes': len(texto.encode()), 'inicio': texto[:2000]}
            setattr(instancia, self.attname, valor)
        return valor


class TextoDeSistema(models.TextField):
    """Texto gravado pelo próprio sistema (erros e auditoria). Acima do teto é cortado, em vez de falhar a operação."""

    def __init__(self, *args, max_length=10_000, **kwargs):
        kwargs['validators'] = [MaxLengthValidator(max_length)]
        super().__init__(*args, max_length=max_length, **kwargs)

    def deconstruct(self):
        nome, caminho, args, kwargs = super().deconstruct()
        kwargs.pop('validators', None)
        return nome, caminho, args, kwargs

    def pre_save(self, instancia, add):
        valor = super().pre_save(instancia, add)
        if isinstance(valor, str) and len(valor) > self.max_length:
            valor = valor[:self.max_length - 1] + '…'
            setattr(instancia, self.attname, valor)
        return valor


def texto_longo(max_chars=10_000, **kwargs):
    """TextField limitado na tela (maxlength) e no model. O do Django não aplica max_length sozinho."""
    return models.TextField(max_length=max_chars, validators=[MaxLengthValidator(max_chars)], **kwargs)


def ler_json(request, max_bytes=JSON_PADRAO):
    """Corpo da requisição como dicionário, ou None se vazio, malformado, grande ou aninhado demais."""
    if len(request.body) > max_bytes:
        return None
    try:
        dados = json.loads(request.body)
    except (ValueError, RecursionError):
        return None
    return dados if isinstance(dados, dict) and _profundidade(dados) <= PROFUNDIDADE else None


def numero(valor, minimo, maximo) -> Decimal:
    """Número recebido fora de um form. ValueError quando não é número ou sai da faixa."""
    try:
        n = Decimal(str(valor).strip())
    except InvalidOperation:
        raise ValueError('Número inválido.') from None
    if not n.is_finite() or not minimo <= n <= maximo:
        raise ValueError('Número fora da faixa permitida.')
    return n


class LimiteEnderecoMiddleware:
    """Recusa com 400 endereço longo demais ou com caractere nulo, que derruba consultas no PostgreSQL."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        consulta = request.META.get('QUERY_STRING', '')
        if len(consulta) + len(request.path) > ENDERECO_MAXIMO:
            raise SuspiciousOperation('Endereço longo demais.')
        if '\x00' in request.path or '%00' in consulta or '\x00' in consulta:
            raise SuspiciousOperation('Caractere nulo no endereço.')
        return self.get_response(request)


@register(Tags.security)
def checar_limites_de_entrada(app_configs, **kwargs):
    erros, adr = [], getattr(settings, 'ENTRADA_LIMITES_ADR', '')
    for nome in ('DATA_UPLOAD_MAX_MEMORY_SIZE', 'DATA_UPLOAD_MAX_NUMBER_FIELDS', 'DATA_UPLOAD_MAX_NUMBER_FILES'):
        valor = getattr(settings, nome, None)
        if valor is None:
            erros.append(Error(f'{nome} ausente ou None (sem limite).', id='core.E002'))
        elif nome.endswith('_SIZE') and valor > TETO_PADRAO and not adr:
            erros.append(Error(f'{nome} = {valor} acima do teto padrão de 5 MiB.', id='core.E002',
                               hint='Ajuste o valor ou registre a decisão em projeto/design/ e cite-a em ENTRADA_LIMITES_ADR.'))
    return erros
