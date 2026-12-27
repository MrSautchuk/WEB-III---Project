# Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)
# SPDX-License-Identifier: MIT
"""
Registro de tipos do LNLN 1.0.2: decide e guarda qual tipo (par LN) identifica cada classe/objeto.

É rígido ao distribuir tipos e tolerante ao ler códigos:
- um tipo sorteado (A1 a Z5) nunca é dado a duas classes. Se o sorteado já tem dono, o motor avisa e
  sorteia o próximo;
- os reservados (Z6 a Z9) só entram por escolha do programador e podem servir a várias classes;
- classes que dividem um tipo gravam os códigos também na tabela única (../sql/lnln.sql), para que um
  código nunca represente duas coisas;
- sem o arquivo do registro, o motor para e pergunta: recuperar, refazer pelos códigos ou criar um novo.

O tipo é sorteado a partir da chave do projeto (LNLN_CHAVE, no .env) e do nome da classe. Depois de
atribuído, vale o que está no arquivo: trocar ou perder a chave não muda nenhum tipo existente.

O registro também guarda como mostrar os códigos na tela: o campo "hifen" vale para o projeto todo ou, dentro
de uma classe, só para ela. No banco, o código é sempre gravado sem hífen.

Linha de comando (a opção --env lê a chave de um arquivo .env):
    python registro.py chave                                      cria uma chave para o .env
    python registro.py novo tipos.json                            começa o registro de um projeto novo
    python registro.py registrar tipos.json pedido cliente --env .env
    python registro.py registrar tipos.json sistema --reservado Z9     escolha deliberada, sem sorteio
    python registro.py hifen tipos.json nao                       exibição geral: sim ou nao
    python registro.py hifen tipos.json sim pedido                só para a classe: sim, nao ou geral
    python registro.py refazer tipos.json codigos.csv             registro perdido: linhas "classe,código"
    python registro.py conferir tipos.json                        sai com erro se houver conflito
    python registro.py listar tipos.json

Sem dependências: somente a biblioteca padrão. Especificação: ../../LNLN.md, seção 5.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import logging
import os
import re
import sys
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path

import lnln

__all__ = ['Registro', 'RegistroAusente', 'RegistroInvalido', 'conferir', 'sortear_tipo']

log = logging.getLogger('lnln')

ESPERA_TRAVA = 10.0        # segundos
NOME_CLASSE = re.compile(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*')     # pedido, vendas.pedido
OBRIGATORIOS, OPCIONAIS = {'classe', 'tipo'}, {'reservado', 'compartilhado', 'anteriores', 'hifen'}


class RegistroInvalido(ValueError):
    def __init__(self, problemas: list[tuple[str, str]]):
        self.problemas = problemas
        super().__init__('; '.join(f'{erro}: {detalhe}' for erro, detalhe in problemas))


class RegistroAusente(FileNotFoundError):
    """O arquivo não existe. Só o programador sabe se ele se perdeu ou se o projeto está começando."""

    def __init__(self, caminho: Path):
        super().__init__(f'Registro não encontrado: {caminho}. Recupere-o do git ou de um backup. Se ele não existe mais, '
                         'refaça-o pelos códigos já gravados (refazer). Se o projeto está começando agora, crie um (novo).')


def _item_bem_formado(item: object) -> bool:
    if not isinstance(item, dict) or not OBRIGATORIOS <= set(item) <= OBRIGATORIOS | OPCIONAIS:
        return False
    if not isinstance(item['classe'], str) or not isinstance(item['tipo'], str) or not isinstance(item.get('hifen', True), bool):
        return False
    if item.get('reservado', True) is not True or item.get('compartilhado', True) is not True:
        return False
    if 'anteriores' not in item:
        return True
    antes = item['anteriores']                                # lista não vazia, sem repetir nem incluir o tipo atual
    return isinstance(antes, list) and bool(antes) and all(isinstance(t, str) for t in antes) and len({item['tipo'], *antes}) == len(antes) + 1


def _tipos_do_item(item: dict) -> list[str]:
    return [item['tipo'], *item.get('anteriores', [])]


def conferir(registro: object) -> list[tuple[str, str]]:
    """Todos os problemas do registro, na ordem em que aparecem. Lista vazia = registro íntegro."""
    if (not isinstance(registro, dict) or not set(registro) <= {'versao', 'hifen', 'tipos'} or registro.get('versao') != lnln.VERSAO
            or not isinstance(registro.get('hifen', True), bool) or not isinstance(registro.get('tipos'), list)):
        return [('ESTRUTURA_INVALIDA', f'esperado {{"versao": "{lnln.VERSAO}", "tipos": [...]}} e, se quiser, "hifen": true ou false')]
    problemas, por_classe, donos = [], {}, {}
    for i, item in enumerate(registro['tipos'], 1):
        if not _item_bem_formado(item):
            problemas.append(('ESTRUTURA_INVALIDA', f'item {i}'))
            continue
        classe, tipo, compartilha = item['classe'], item['tipo'], 'compartilhado' in item
        if not NOME_CLASSE.fullmatch(classe):
            problemas.append(('CLASSE_INVALIDA', classe))
        if classe in por_classe:
            problemas.append(('CLASSE_DUPLICADA', f'{classe} aparece com {por_classe[classe]} e {tipo}'))
        por_classe.setdefault(classe, tipo)
        if (tipo in lnln.TIPOS_RESERVADOS) != ('reservado' in item) and re.fullmatch('[A-Z][1-9]', tipo):
            falta = 'sem a marca "reservado": true' if tipo in lnln.TIPOS_RESERVADOS else 'marcado como reservado, mas ele é um tipo comum'
            problemas.append(('TIPO_RESERVADO', f'{classe} usa {tipo} {falta}'))
        for t in _tipos_do_item(item):
            if not re.fullmatch('[A-Z][1-9]', t):
                problemas.append(('TIPO_INVALIDO', f'{classe} usa {t!r}'))
            dono, dono_compartilha = donos.setdefault(t, (classe, compartilha))
            if dono != classe and t not in lnln.TIPOS_RESERVADOS and not (compartilha and dono_compartilha):
                problemas.append(('TIPO_DUPLICADO', f'{t} pertence a {dono} e a {classe}'))
    return problemas


def sortear_tipo(classe: str, usados: Iterable[str], chave: str | None = None,
                 ao_colidir: Callable[[str], None] | None = None) -> str:
    """
    Tipo para uma classe nova: HMAC da chave sobre o nome da classe, módulo 230 (A1–Z5). Se o tipo já for
    de outra classe, chama ao_colidir(tipo) e repete com a tentativa seguinte até achar um livre.
    Nunca devolve um tipo reservado.
    """
    if not NOME_CLASSE.fullmatch(classe):
        raise ValueError(f'Nome de classe inválido: {classe!r}. Use minúsculas sem acento (ex.: pedido, vendas.pedido).')
    usados, segredo, sorteaveis = set(usados), lnln.ler_chave(chave), lnln.tipos_sorteaveis()
    if usados.issuperset(sorteaveis):
        raise ValueError(f'Registro cheio: os {len(sorteaveis)} tipos sorteáveis já têm dono. '
                         'Para continuar, escolha um reservado (Z6 a Z9), que aceita várias classes.')
    tentativa = 0
    while (tipo := sorteaveis[lnln.derivar(segredo, 'tipo', classe, str(tentativa)) % len(sorteaveis)]) in usados:
        if ao_colidir:
            ao_colidir(tipo)
        tentativa += 1
    return tipo


class Registro:
    """Registro aberto de um arquivo JSON. Recusa abrir ou gravar um registro com conflito."""

    def __init__(self, caminho: str | Path, chave: str | None = None):
        self.caminho, self._chave = Path(caminho), chave
        self._ler()

    @classmethod
    def criar(cls, caminho: str | Path, chave: str | None = None) -> Registro:
        """Registro vazio de um projeto que está começando. Recusa se o arquivo já existir."""
        return cls._estrear(caminho, chave, [])

    @classmethod
    def refazer(cls, caminho: str | Path, codigos: Iterable[tuple[str, str]], atuais: Mapping[str, str] | None = None,
                compartilhar: bool = False, chave: str | None = None) -> Registro:
        """
        Refaz um registro perdido a partir dos códigos já gravados: pares (classe, código). Basta um código, ou
        só os 2 primeiros caracteres, de cada tipo que aparece em cada tabela. Não usa a chave.

        Duas situações dependem do programador; sem a decisão, nada é gravado:
        - classe com mais de um tipo: `atuais` diz qual segue em uso, e os outros continuam ocupados por ela;
        - tipo sorteável em mais de uma classe: com `compartilhar`, elas passam a usar a tabela única.
        """
        atuais, por_classe, classes_do_tipo = dict(atuais or {}), {}, {}
        for classe, valor in codigos:
            codigo = lnln.normalizar(valor)
            if len(codigo) != 2 and not (r := lnln.validar(codigo)):
                raise ValueError(f'Código inválido em {classe}: {valor!r} ({r.erro}).')
            por_classe.setdefault(classe, {})[codigo[:2]] = None
            classes_do_tipo.setdefault(codigo[:2], {})[classe] = None
        duvidas = [f'{c} tem os tipos {", ".join(t)}: escolha o atual' for c, t in por_classe.items() if len(t) > 1 and c not in atuais]
        duvidas += [f'{t} não é um tipo de {c}' for c, t in atuais.items() if t not in por_classe.get(c, {})]
        repetidos = {t: c for t, c in classes_do_tipo.items() if len(c) > 1 and t not in lnln.TIPOS_RESERVADOS}
        if not compartilhar:
            duvidas += [f'{t} está em {", ".join(c)}: confirme o compartilhamento' for t, c in repetidos.items()]
        if duvidas:
            raise ValueError('Falta decidir. ' + '; '.join(duvidas) + '.')
        dividem = {c for classes in repetidos.values() for c in classes}
        itens = []
        for classe, tipos in por_classe.items():
            tipo = atuais.get(classe) or next(iter(tipos))
            anteriores = [t for t in tipos if t != tipo]
            itens.append({'classe': classe, 'tipo': tipo} | ({'reservado': True} if tipo in lnln.TIPOS_RESERVADOS else {})
                         | ({'compartilhado': True} if classe in dividem else {}) | ({'anteriores': anteriores} if anteriores else {}))
        return cls._estrear(caminho, chave, itens)

    @classmethod
    def _estrear(cls, caminho: str | Path, chave: str | None, itens: list[dict]) -> Registro:
        self = cls.__new__(cls)
        self.caminho, self._chave = Path(caminho), chave
        with self._trava():
            if self.caminho.exists():
                raise FileExistsError(f'{self.caminho} já existe. Nada foi alterado.')
            self._gravar(itens, True)
        return self

    def _ler(self) -> None:
        try:
            dados = json.loads(self.caminho.read_text(encoding='utf-8'))
        except FileNotFoundError:
            raise RegistroAusente(self.caminho) from None
        self._aceitar(dados)

    @contextlib.contextmanager
    def _trava(self) -> Iterator[None]:
        """Só um processo por vez distribui tipos: sem isso, a segunda gravação apagaria a primeira."""
        trava, limite = self.caminho.with_name(self.caminho.name + '.trava'), time.monotonic() + ESPERA_TRAVA
        while True:
            try:
                os.close(os.open(trava, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except FileExistsError:
                if time.monotonic() > limite:
                    raise TimeoutError(f'Outro processo está registrando tipos. Se não houver nenhum, apague {trava}.') from None
                time.sleep(0.05)
        try:
            yield
        finally:
            trava.unlink()

    def _aceitar(self, dados: dict) -> None:
        if problemas := conferir(dados):
            raise RegistroInvalido(problemas)
        self._itens: dict[str, dict] = {i['classe']: i for i in dados['tipos']}
        self._hifen_geral: bool = dados.get('hifen', True)

    def _gravar(self, itens: Iterable[dict], hifen_geral: bool) -> None:
        dados = {'versao': lnln.VERSAO, 'hifen': hifen_geral, 'tipos': list(itens)}
        self._aceitar(dados)                                  # nada com conflito chega ao arquivo
        linhas = ',\n'.join('    ' + json.dumps(i, ensure_ascii=False) for i in dados['tipos'])
        lista = f'[\n{linhas}\n  ]' if linhas else '[]'
        provisorio = self.caminho.with_name(self.caminho.name + '.novo')
        provisorio.write_text(f'{{\n  "versao": "{lnln.VERSAO}",\n  "hifen": {json.dumps(hifen_geral)},\n  "tipos": {lista}\n}}\n',
                              encoding='utf-8')
        os.replace(provisorio, self.caminho)

    # ------------------------------------------------------------ tipos
    @property
    def tipos(self) -> dict[str, str]:
        """Tipo atual de cada classe."""
        return {c: i['tipo'] for c, i in self._itens.items()}

    def tipo(self, classe: str) -> str:
        """Tipo atual de uma classe registrada; KeyError se ela não estiver no registro."""
        return self._itens[classe]['tipo']

    def anteriores(self, classe: str) -> list[str]:
        """Tipos que a classe já teve. Os códigos deles continuam válidos, e nenhuma outra classe os recebe."""
        return list(self._itens[classe].get('anteriores', []))

    def classes(self, valor: str) -> list[str]:
        """Classes que usam ou já usaram o tipo deste código. É uma indicação, e não prova: confirme na busca."""
        tipo = lnln.extrair_tipo(valor)
        return [c for c, i in self._itens.items() if tipo in _tipos_do_item(i)]

    def usa_tabela_unica(self, classe: str) -> bool:
        """Verdadeiro se os códigos novos da classe também devem ser gravados na tabela única (lnln_emitido)."""
        item = self._itens[classe]
        return 'reservado' in item or 'compartilhado' in item

    def registrar(self, classe: str, reservado: str | None = None) -> str:
        """
        Atribui e grava o tipo de uma classe nova. Classe já registrada mantém o tipo que tem.

        Sem `reservado`, o tipo é sorteado; se o sorteado já tiver dono, avisa (logger 'lnln') e sorteia o
        próximo. Com `reservado` ('Z6' a 'Z9'), usa esse tipo, que pode já servir a outras classes.
        """
        if reservado is not None and reservado not in lnln.TIPOS_RESERVADOS:
            raise ValueError(f'{reservado} não é um tipo reservado. Só {", ".join(lnln.TIPOS_RESERVADOS)} podem ser escolhidos.')
        with self._trava():
            self._ler()                                       # outro processo pode ter gravado desde a abertura
            if classe in self._itens:
                if reservado not in (None, atual := self.tipo(classe)):
                    raise ValueError(f'{classe} já tem o tipo {atual}, que não pode mudar.')
                return atual
            if reservado and (outras := self.classes(reservado)):
                log.warning('Aviso: %s também é o tipo de %s. A tabela única impede códigos iguais entre elas.',
                            reservado, ', '.join(outras))
            donos = {t: c for c, i in self._itens.items() for t in _tipos_do_item(i)}
            tipo = reservado or sortear_tipo(classe, donos, self._chave, lambda t: log.warning(
                'Aviso: %s já pertence a %s. Sorteando o próximo tipo para %s.', t, donos[t], classe))
            novo = {'classe': classe, 'tipo': tipo} | ({'reservado': True} if reservado else {})
            self._gravar([*self._itens.values(), novo], self._hifen_geral)
        return tipo

    # ------------------------------------------------------------ códigos
    def gerar(self, classe: str) -> str:
        return lnln.gerar(self.tipo(classe), self._chave)

    def emitir(self, classe: str, gravar: Callable[[str, bool], bool], tentativas: int = 5) -> str:
        """
        Gera e grava um código, sorteando outro se o banco recusar. gravar(codigo, na_tabela_unica) deve, numa só
        transação, inserir na tabela da classe e, se na_tabela_unica, também em lnln_emitido; devolve False
        (com a transação desfeita) quando a restrição de unicidade recusar.
        """
        for _ in range(tentativas):
            if gravar(codigo := self.gerar(classe), self.usa_tabela_unica(classe)):
                return codigo
        raise RuntimeError(f'{tentativas} códigos seguidos de {classe} já existiam. Verifique o gerador e o banco.')

    def validar(self, valor: str | None, classe: str | None = None) -> lnln.ResultadoValidacao:
        """Valida a estrutura. Se o tipo não for da classe (ou, sem classe, de nenhuma), só avisa."""
        itens = self._itens.values() if classe is None else [self._itens[classe]]
        return lnln.validar(valor, [t for i in itens for t in _tipos_do_item(i)])

    # ------------------------------------------------------------ exibição
    def definir_hifen(self, hifen: bool | None, classe: str | None = None) -> None:
        """
        Exibição com ou sem hífen: sem `classe`, muda o padrão geral; com `classe`, só o dela (None volta a
        seguir o geral). Pode mudar a qualquer momento, porque não altera nenhum código gravado.
        """
        if classe is None and hifen is None:
            raise ValueError('O padrão geral precisa ser com ou sem hífen.')
        with self._trava():
            self._ler()
            itens = dict(self._itens)
            if classe is not None:
                sem = {k: v for k, v in itens[classe].items() if k != 'hifen'}      # KeyError se não registrada
                itens[classe] = sem if hifen is None else sem | {'hifen': hifen}
            self._gravar(itens.values(), hifen if classe is None else self._hifen_geral)

    def mostra_hifen(self, classe: str | None = None) -> bool:
        """O que vale para a classe: a configuração dela ou, se não houver, a geral."""
        return self._itens.get(classe, {}).get('hifen', self._hifen_geral)

    def exibir(self, valor: str, classe: str | None = None) -> str:
        """
        Código como deve aparecer na tela. Sem `classe`, ela é deduzida do tipo; num tipo com várias
        classes não há como deduzir, e vale a configuração geral.
        """
        if classe is None and len(possiveis := self.classes(valor)) == 1:
            classe = possiveis[0]
        return lnln.formatar(valor, self.mostra_hifen(classe))


def _chave_do_env(caminho: str | None) -> str | None:
    if caminho is None:
        return None
    for linha in Path(caminho).read_text(encoding='utf-8').splitlines():
        nome, _, valor = linha.removeprefix('export ').partition('=')
        if nome.strip() == lnln.VARIAVEL_CHAVE:
            return valor.strip().strip('\'"')
    return ''


def _par_atual(texto: str) -> tuple[str, str]:
    classe, igual, tipo = texto.partition('=')
    if not igual:
        raise argparse.ArgumentTypeError('use classe=tipo, por exemplo pedido=Q9')
    return classe, tipo


def _ler_codigos(origem: str) -> list[tuple[str, str]]:
    with contextlib.nullcontext(sys.stdin) if origem == '-' else open(origem, encoding='utf-8', newline='') as f:
        linhas = [[campo.strip() for campo in linha] for linha in csv.reader(f) if linha]
    if ruim := next((i for i, linha in enumerate(linhas, 1) if len(linha) != 2), None):
        raise ValueError(f'{origem}, linha {ruim}: esperado "classe,código".')
    if not linhas:
        raise ValueError(f'{origem} está vazio: não há códigos para refazer o registro.')
    return [(classe, codigo) for classe, codigo in linhas]


def _descrever(registro: Registro, classe: str) -> str:
    notas = ['reservado'] if registro.tipo(classe) in lnln.TIPOS_RESERVADOS else []
    notas += ['tabela única'] if registro.usa_tabela_unica(classe) else []
    notas += [f'antes: {", ".join(antes)}'] if (antes := registro.anteriores(classe)) else []
    return ' '.join([registro.tipo(classe), classe, *([f'({"; ".join(notas)})'] if notas else []),
                     'com hífen' if registro.mostra_hifen(classe) else 'sem hífen'])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Registro de tipos do LNLN.')
    sub = ap.add_subparsers(dest='acao', required=True)
    sub.add_parser('chave', help='mostra uma chave nova para o .env')
    sub.add_parser('novo', help='cria o registro vazio de um projeto que está começando').add_argument('arquivo')
    reg = sub.add_parser('registrar', help='atribui tipos a classes novas')
    reg.add_argument('arquivo')
    reg.add_argument('classes', nargs='+')
    reg.add_argument('--env', help='arquivo .env com LNLN_CHAVE')
    reg.add_argument('--reservado', choices=lnln.TIPOS_RESERVADOS, help='usa este tipo reservado, sem sorteio (uma classe por vez)')
    ref = sub.add_parser('refazer', help='refaz um registro perdido a partir dos códigos já gravados')
    ref.add_argument('arquivo')
    ref.add_argument('codigos', help='CSV sem cabeçalho, com "classe,código" ou "classe,tipo" por linha; - lê da entrada padrão')
    ref.add_argument('--atual', type=_par_atual, action='append', default=[], metavar='CLASSE=TIPO', help='tipo que segue em uso, se a classe tiver mais de um')
    ref.add_argument('--compartilhar', action='store_true', help='aceita um tipo sorteado em várias classes, que passam a usar a tabela única')
    hif = sub.add_parser('hifen', help='exibição com ou sem hífen, geral ou por classe')
    hif.add_argument('arquivo')
    hif.add_argument('valor', choices=('sim', 'nao', 'geral'), help='geral: a classe volta a seguir o padrão do projeto')
    hif.add_argument('classes', nargs='*', help='sem classes, muda o padrão geral')
    for nome, ajuda in (('conferir', 'procura conflitos'), ('listar', 'mostra os tipos')):
        sub.add_parser(nome, help=ajuda).add_argument('arquivo')
    args = ap.parse_args(argv)
    try:
        if args.acao == 'chave':
            print(f'{lnln.VARIAVEL_CHAVE}={lnln.nova_chave()}')
            return 0
        if args.acao == 'novo':
            Registro.criar(args.arquivo)
            print(f'Registro novo: {args.arquivo}. Versione este arquivo junto com o código.')
            return 0
        if args.acao == 'refazer':
            registro = Registro.refazer(args.arquivo, _ler_codigos(args.codigos), dict(args.atual), args.compartilhar)
        else:
            registro = Registro(args.arquivo, _chave_do_env(getattr(args, 'env', None)))
        if args.acao == 'registrar':
            if args.reservado and len(args.classes) > 1:
                raise ValueError('Com --reservado, informe uma classe por vez.')
            for classe in args.classes:
                registro.registrar(classe, args.reservado)
        if args.acao == 'hifen':
            for classe in args.classes or [None]:
                registro.definir_hifen({'sim': True, 'nao': False, 'geral': None}[args.valor], classe)
        if args.acao == 'conferir':
            unica = [c for c in registro.tipos if registro.usa_tabela_unica(c)]
            sorteados = {t for i in registro.tipos for t in (registro.tipo(i), *registro.anteriores(i))} - set(lnln.TIPOS_RESERVADOS)
            print(f'Registro íntegro: {len(sorteados)} de 230 tipos sorteáveis em uso; '
                  f'classes que usam a tabela única: {", ".join(unica) or "nenhuma"}.')
        else:
            for classe in registro.tipos:
                print(_descrever(registro, classe))
        return 0
    except KeyError as erro:
        print(f'Erro: classe não registrada: {erro}', file=sys.stderr)
        return 1
    except (ValueError, OSError) as erro:
        print(f'Erro: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
