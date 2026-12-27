# Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)
# SPDX-License-Identifier: MIT
"""
LNLN 1.0.2: identificador interno legível por humanos (implementação de referência).

Formato canônico de 16 caracteres, exibido como LNLN-LNLN-LNLN-LNLN
(L = letra maiúscula A–Z; N = número 1–9; o 0 não existe para não ser confundido com O):

    posição:  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16
    classe:   L  N  L  N  L  N  L  N  L  N  L  N  L  N  L  N
    papel:    T  T  V  V  .  .  .  .  .  .  .  .  .  .  .  .

    T = tipo da classe/objeto, atribuído pelo registro (registro.py): A1–Z5 por sorteio;
        Z6–Z9 reservados, só por escolha do programador
    V = par verificador (resto módulo 233 da soma ponderada dos outros 14)
    . = 12 caracteres sorteados a partir da chave do projeto (variável LNLN_CHAVE, no .env)

A chave só faz projetos diferentes terem tipos diferentes. NÃO é uma chave de segurança. Validar não
exige a chave; só gerar exige. Sem dependências: somente a biblioteca padrão, sem framework nem banco.
Especificação: ../../LNLN.md
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Final

__all__ = [
    'VERSAO', 'LETRAS', 'DIGITOS', 'MASCARA', 'CLASSES', 'PESOS', 'MODULO', 'TIPOS_RESERVADOS',
    'REGEX_CANONICA', 'VARIAVEL_CHAVE', 'ChaveInvalida', 'ResultadoValidacao', 'normalizar', 'formatar',
    'valor_caractere', 'calcular_verificador', 'montar', 'extrair_dados', 'extrair_tipo', 'validar',
    'nova_chave', 'ler_chave', 'derivar', 'gerar', 'para_inteiro', 'de_inteiro', 'candidatos_correcao',
    'tipos_sorteaveis',
]

VERSAO: Final[str] = '1.0.2'
LETRAS: Final[str] = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
DIGITOS: Final[str] = '123456789'
MASCARA: Final[str] = 'LNLN-LNLN-LNLN-LNLN'
CLASSES: Final[str] = 'LN' * 8
TAMANHO: Final[int] = 16
PARES: Final[int] = 234                  # 26 letras × 9 números
POR_TIPO: Final[int] = PARES ** 6        # combinações dos 12 caracteres sorteados

# Pesos normativos dos 14 caracteres de dados, na ordem: posições 1–2 e 5–16. NUNCA mudam:
# alterar um peso invalida todos os identificadores já emitidos.
# Origem reprodutível: ../../ferramentas/escolher_pesos.py
PESOS: Final[tuple[int, ...]] = (46, 63, 167, 195, 57, 178, 204, 198, 104, 17, 225, 218, 118, 202)
MODULO: Final[int] = 233

# Os 4 últimos pares nunca saem no sorteio de tipos: só são usados quando o programador escolhe.
TIPOS_RESERVADOS: Final[tuple[str, ...]] = ('Z6', 'Z7', 'Z8', 'Z9')

REGEX_CANONICA: Final[re.Pattern[str]] = re.compile(r'^(?:[A-Z][1-9]){8}$')

# Chave do projeto: 32 bytes escritos como 64 dígitos hexadecimais.
VARIAVEL_CHAVE: Final[str] = 'LNLN_CHAVE'

TAMANHO_INVALIDO: Final[str] = 'TAMANHO_INVALIDO'
FORMATO_INVALIDO: Final[str] = 'FORMATO_INVALIDO'
TIPO_DIFERENTE: Final[str] = 'TIPO_DIFERENTE'
VERIFICADOR_INVALIDO: Final[str] = 'VERIFICADOR_INVALIDO'

_SEPARADORES = re.compile(r'[^A-Za-z0-9]')


class ChaveInvalida(ValueError):
    """Chave ausente ou malformada. A mensagem nunca mostra o valor recebido."""


@dataclass(frozen=True)
class ResultadoValidacao:
    valido: bool
    erro: str | None = None
    canonico: str = ''
    aviso: str | None = None        # TIPO_DIFERENTE: código válido, mas de um tipo que não era o esperado

    def __bool__(self) -> bool:  # permite `if validar(x): ...`
        return self.valido


def normalizar(valor: str | None) -> str:
    """
    Somente A–Z/0–9, em maiúsculas (remove hífens, espaços e qualquer outro caractere). A remoção vem antes:
    upper() transformaria caracteres de fora do ASCII em letras (ſ em S, ß em SS).
    """
    return _SEPARADORES.sub('', str(valor)).upper() if valor else ''


def formatar(valor: str | None, hifen: bool = True) -> str:
    """Forma de exibição: LNLN-LNLN-LNLN-LNLN ou, com hifen=False, os 16 caracteres seguidos. Só para mostrar."""
    c = normalizar(valor)
    return '-'.join(c[i:i + 4] for i in range(0, TAMANHO, 4)) if hifen and len(c) == TAMANHO else c


def valor_caractere(c: str) -> int:
    """A=1 … Z=26; os números 1–9 valem o próprio número."""
    if 'A' <= c <= 'Z':
        return ord(c) - 64
    if '1' <= c <= '9':
        return ord(c) - 48
    raise ValueError(f'Caractere fora do alfabeto LNLN: {c!r}')


def calcular_verificador(dados_14: str) -> str:
    """
    Par verificador dos 14 caracteres de dados (posições 1–2 e 5–16, nessa ordem):
        r = (Σ PESOS[i] · valor(dados[i])) mod 233   → 0 … 232
        letra = r div 9 (0 = A … 25 = Z);  número = r mod 9 + 1
    """
    if len(dados_14) != 14:
        raise ValueError(f'São necessários 14 caracteres de dados; recebidos {len(dados_14)}.')
    r = sum(p * valor_caractere(c) for p, c in zip(PESOS, dados_14)) % MODULO
    return _par(r)


def _par(indice: int) -> str:
    """Par LN de um índice de 0 a 233 (0 = A1 … 232 = Z8, 233 = Z9)."""
    return LETRAS[indice // 9] + DIGITOS[indice % 9]


def _pares(n: int, quantos: int) -> str:
    """Escreve n em base 234, com um par LN por algarismo, do mais para o menos significativo."""
    saida = ''
    for _ in range(quantos):
        n, resto = divmod(n, PARES)
        saida = _par(resto) + saida
    return saida


def montar(dados_14: str) -> str:
    """Insere o par verificador nas posições 3 e 4 e devolve o identificador canônico."""
    return dados_14[:2] + calcular_verificador(dados_14) + dados_14[2:]


def extrair_dados(valor: str) -> str:
    """Os 14 caracteres de dados (o identificador sem as posições 3 e 4)."""
    c = normalizar(valor)
    if len(c) != TAMANHO:
        raise ValueError('O identificador canônico tem 16 caracteres.')
    return c[:2] + c[4:]


def extrair_tipo(valor: str) -> str:
    """Tipo da entidade (posições 1 e 2)."""
    return normalizar(valor)[:2]


def _conferir_tipo(tipo: str) -> str:
    if not isinstance(tipo, str) or len(tipo) != 2 or tipo[0] not in LETRAS or tipo[1] not in DIGITOS:
        raise ValueError(f'Tipo inválido: {tipo!r}. Use uma letra A–Z e um número 1–9 (ex.: R1).')
    return tipo


def validar(valor: str | None, tipo_esperado: str | Iterable[str] | None = None) -> ResultadoValidacao:
    """
    Valida na ordem normativa (o primeiro erro encontrado é o reportado):
    1. TAMANHO_INVALIDO  2. FORMATO_INVALIDO  3. VERIFICADOR_INVALIDO

    O tipo não invalida: se tipo_esperado for informado e o código for de outro, ele continua válido e o
    resultado traz aviso = TIPO_DIFERENTE. Quem decide é a busca na tabela da classe.

    tipo_esperado aceita um tipo ('R1') ou vários (por exemplo, o registro de tipos do sistema).
    """
    c = normalizar(valor)
    if len(c) != TAMANHO:
        return ResultadoValidacao(False, TAMANHO_INVALIDO)
    if not REGEX_CANONICA.match(c):
        return ResultadoValidacao(False, FORMATO_INVALIDO)
    if c[2:4] != calcular_verificador(c[:2] + c[4:]):
        return ResultadoValidacao(False, VERIFICADOR_INVALIDO)
    aviso = None
    if tipo_esperado is not None:
        esperados = [tipo_esperado] if isinstance(tipo_esperado, str) else tipo_esperado
        aviso = None if c[:2] in {_conferir_tipo(t) for t in esperados} else TIPO_DIFERENTE
    return ResultadoValidacao(True, None, c, aviso)


def nova_chave() -> str:
    """Chave nova para o .env do projeto: 32 bytes sorteados, em 64 dígitos hexadecimais."""
    return secrets.token_hex(32)


def ler_chave(chave: str | None = None) -> bytes:
    """Os 32 bytes da chave informada ou, sem ela, da variável de ambiente LNLN_CHAVE. Não há valor padrão."""
    texto = os.environ.get(VARIAVEL_CHAVE, '') if chave is None else chave
    if not re.fullmatch(r'[0-9a-fA-F]{64}', texto):
        raise ChaveInvalida(f'Defina {VARIAVEL_CHAVE} com 64 dígitos hexadecimais (python registro.py chave).')
    return bytes.fromhex(texto)


def derivar(chave: bytes, uso: str, contexto: str, complemento: str) -> int:
    """Inteiro de 256 bits: HMAC-SHA256 da chave sobre 'LNLN-1.0.2|uso|contexto|complemento'."""
    mensagem = f'LNLN-{VERSAO}|{uso}|{contexto}|{complemento}'.encode()
    return int.from_bytes(hmac.digest(chave, mensagem, hashlib.sha256), 'big')


def gerar(tipo: str, chave: str | None = None, sorteio: bytes | None = None) -> str:
    """
    Gera um identificador válido para o tipo, a partir da chave do projeto e de 16 bytes sorteados
    pelo sistema operacional. A unicidade NÃO é garantida aqui: o armazenamento deve ter uma restrição
    de unicidade e o gravador deve tentar de novo em caso de colisão.

    `sorteio` existe para testes; em uso normal, deixe sem valor.
    """
    _conferir_tipo(tipo)
    acaso = secrets.token_bytes(16) if sorteio is None else sorteio
    if len(acaso) != 16:
        raise ValueError('O sorteio tem 16 bytes.')
    return montar(tipo + _pares(derivar(ler_chave(chave), 'id', tipo, acaso.hex()) % POR_TIPO, 6))


def para_inteiro(valor: str) -> int:
    """
    Forma compacta para o banco: tipo e sorteados em base 234, sem o verificador (que é recalculado).
    Cabe em 56 bits, portanto num BIGINT de 8 bytes. Recusa identificador inválido.
    """
    r = validar(valor)
    if not r:
        raise ValueError(f'Identificador inválido: {r.erro}.')
    dados, n = extrair_dados(r.canonico), 0
    for i in range(0, 14, 2):
        n = n * PARES + LETRAS.index(dados[i]) * 9 + DIGITOS.index(dados[i + 1])
    return n


def de_inteiro(n: int) -> str:
    """Identificador canônico a partir da forma compacta."""
    if not 0 <= n < PARES * POR_TIPO:
        raise ValueError('Inteiro fora do intervalo do LNLN.')
    return montar(_pares(n, 7))


def candidatos_correcao(valor: str) -> list[str]:
    """
    Para atendimento humano: identificadores válidos que diferem do informado em exatamente
    um caractere da mesma classe. Um código com um único erro de digitação sempre tem o original
    nesta lista, que pode ter outros candidatos: confirme no armazenamento e nunca corrija
    automaticamente.
    """
    c = normalizar(valor)
    if not REGEX_CANONICA.match(c) or validar(c):
        return []
    vizinhos = (c[:i] + ch + c[i + 1:]
                for i, classe in enumerate(CLASSES)
                for ch in (LETRAS if classe == 'L' else DIGITOS) if ch != c[i])
    return [v for v in vizinhos if validar(v)]


def tipos_sorteaveis() -> list[str]:
    """Os 230 tipos que o registro pode sortear: A1–Z5, na ordem do índice."""
    return [_par(i) for i in range(PARES - len(TIPOS_RESERVADOS))]
