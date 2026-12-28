# Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)
# SPDX-License-Identifier: MIT
"""
Exemplo didático: o conjunto mínimo da especificação (seção 10.6) sem framework, com SQLite.

O LNLN não protege nada sozinho. Quem corrige IDOR e BOLA é o "AND dono = ?" de cada consulta.
`usuario` vem sempre da sessão, no servidor, e nunca do que a pessoa enviou.
"""
from __future__ import annotations

import sqlite3
import sys
import time
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / 'python'))
import lnln  # noqa: E402

TIPO_PEDIDO = 'Q9'                 # num projeto, vem do tipos.json
MAXIMO, JANELA = 10, 60            # 10 falhas por minuto e por usuário; ajuste ao uso real


class MuitasTentativas(Exception):
    """Num sistema web: resposta 429."""


class CodigoInvalido(Exception):
    """Erro de digitação. Num sistema web: resposta 400, com "Confira o código digitado."."""


def abrir_banco(caminho: str = ':memory:') -> sqlite3.Connection:
    bd = sqlite3.connect(caminho, isolation_level=None)
    bd.executescript((AQUI / 'esquema.sql').read_text(encoding='utf-8'))
    return bd


def criar_pedido(bd, usuario: str, descricao: str, chave: str | None = None) -> tuple[str, str]:
    """Devolve (uuid, LNLN). Insere e, se o banco recusar por repetição, tenta de novo. Nunca consulta antes."""
    for _ in range(5):
        novo_uuid, codigo = str(uuid.uuid4()), lnln.gerar(TIPO_PEDIDO, chave)
        try:
            bd.execute('INSERT INTO pedido (uuid, id_interno, dono, descricao) VALUES (?, ?, ?, ?)',
                       (novo_uuid, codigo, usuario, descricao))
        except sqlite3.IntegrityError as erro:
            if erro.sqlite_errorname != 'SQLITE_CONSTRAINT_UNIQUE':
                raise
        else:
            return novo_uuid, codigo
    raise RuntimeError('5 códigos seguidos já existiam. Verifique o gerador e o banco.')


# ---------------------------------------------------------------- rotas: UUID e dono
def ver(bd, usuario: str, uuid_pedido: str) -> str | None:
    linha = bd.execute('SELECT descricao FROM pedido WHERE uuid = ? AND dono = ?', (uuid_pedido, usuario)).fetchone()
    return linha[0] if linha else None


def alterar(bd, usuario: str, uuid_pedido: str, descricao: str) -> bool:
    return bd.execute('UPDATE pedido SET descricao = ? WHERE uuid = ? AND dono = ?',
                      (descricao, uuid_pedido, usuario)).rowcount == 1


def excluir(bd, usuario: str, uuid_pedido: str) -> bool:
    return bd.execute('DELETE FROM pedido WHERE uuid = ? AND dono = ?', (uuid_pedido, usuario)).rowcount == 1


def ver_ERRADO(bd, usuario: str, uuid_pedido: str) -> str | None:
    """NÃO COPIE. Falta o dono: qualquer pessoa que tenha o UUID vê o pedido. O teste mostra a falha."""
    linha = bd.execute('SELECT descricao FROM pedido WHERE uuid = ?', (uuid_pedido,)).fetchone()
    return linha[0] if linha else None


# ---------------------------------------------------------------- busca: LNLN e dono
def buscar(bd, usuario: str, digitado: str, origem: str) -> str | None:
    """
    UUID do pedido, para abrir a página, ou None. Código inexistente ou de outra pessoa dão a MESMA
    resposta; só o registro interno os distingue. Erro de digitação levanta CodigoInvalido, sem consultar os pedidos.
    """
    agora = time.time()
    falhas = bd.execute('SELECT COUNT(*) FROM evento WHERE usuario = ? AND quando > ?', (usuario, agora - JANELA)).fetchone()[0]
    if falhas >= MAXIMO:
        raise MuitasTentativas
    r = lnln.validar(digitado)
    if not r:
        evento = r.erro
    else:
        linha = bd.execute('SELECT uuid FROM pedido WHERE id_interno = ? AND dono = ?', (r.canonico, usuario)).fetchone()
        if linha:
            return linha[0]
        existe = bd.execute('SELECT 1 FROM pedido WHERE id_interno = ?', (r.canonico,)).fetchone()
        evento = 'SEM_PERMISSAO' if existe else 'INEXISTENTE'
    bd.execute('INSERT INTO evento VALUES (?, ?, ?, ?, ?)', (agora, usuario, origem, 'busca de pedido', evento))   # sem o código
    if not r:
        raise CodigoInvalido
    return None
