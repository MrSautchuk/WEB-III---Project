# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Tema padrão deste projeto, eixos de estilo de cada modelo e geração do /tema.css (Doc ① §11.5 a §11.12).
POR QUE FAZ: As cores vêm do cálculo em temas.py, já com o contraste ajustado; aqui elas viram variáveis de CSS.
PERMISSÕES RBAC: site.tema_editar, conferida nas telas.
MULTI-TENANCY: Agnóstico; recebe os valores já escolhidos para a loja.
"""
from functools import lru_cache

from django.core.exceptions import ValidationError

from . import temas

# Tema padrão do projeto (ADR-024): azul do FOKUS no T10, tom Escuro
MODELO_PADRAO, TOM_PADRAO = temas.LIVRE, 'escuro'
FUNDOS_PADRAO, DESTAQUES_PADRAO = '#5E7FBF', '#2F7BFF'

TONS_ESCUROS = ('tom5', 'escuro')
NOMES = {**{m: v[0] for m, v in temas.MODELOS.items()}, temas.LIVRE: 'Outro'}
VERSAO_CSS = '2'          # aumentar quando o formato do /tema.css mudar, para renovar o cache dos navegadores

EIXOS = ('raio', 'sombra', 'densidade', 'movimento', 'tipografia', 'icones')
_profissional = ('suave', 'suave', 'confortavel', 'discreto', 'sans', 'contorno')
EIXOS_MODELO = {
    'T01': _profissional,
    'T02': ('suave', 'nenhuma', 'confortavel', 'discreto', 'serifa-titulos', 'contorno'),
    'T03': ('reto', 'nenhuma', 'compacta', 'nenhum', 'sans', 'contorno'),
    'T04': ('arredondado', 'marcada', 'confortavel', 'expressivo', 'arredondada', 'preenchido'),
    'T05': ('arredondado', 'suave', 'confortavel', 'discreto', 'arredondada', 'preenchido'),
    'T06': ('reto', 'nenhuma', 'ampla', 'discreto', 'serifa-titulos', 'contorno'),
    'T07': ('arredondado', 'difusa', 'ampla', 'discreto', 'sans', 'contorno'),
    'T08': ('suave', 'suave', 'confortavel', 'discreto', 'sans', 'contorno'),
    'T09': ('suave', 'nenhuma', 'ampla', 'nenhum', 'sans', 'contorno'),
    'T10': _profissional,
}


def validar_cor_hex(cor, nome_campo='Cor'):
    """Só aceita #RRGGBB: o valor vai para uma folha de estilo (proteção contra CSS injetado)."""
    cor = cor.strip() if isinstance(cor, str) else ''
    if not temas.HEX.fullmatch(cor):
        raise ValidationError({nome_campo: 'Use o formato #RRGGBB.'})
    return cor.upper()


@lru_cache(maxsize=512)
def cores(modelo, tom, livres=None):
    return temas.cores(modelo, tom, livres)


def tom_escuro(tom):
    return tom in TONS_ESCUROS


def _bloco(seletor, modelo, tom, livres):
    c = cores(modelo, tom, livres)
    linhas = [f'  color-scheme: {"dark" if tom_escuro(tom) else "light"};']
    linhas += [f'  --tema-{nome.replace("_", "-")}: {valor};' for nome, valor in c.items()]
    linhas.append('  --tema-destaque-rgb: ' + ', '.join(str(v) for v in temas.rgb(c['destaque'])) + ';')
    return f'{seletor} {{\n' + '\n'.join(linhas) + '\n}\n'


def gerar_css_tema(modelo, tom, cor_fundos=None, cor_destaques=None):
    """Tom da loja em :root; Claro e Escuro do mesmo modelo para quem preferir um deles (data-tom)."""
    livres = None
    if modelo == temas.LIVRE:
        livres = validar_cor_hex(cor_fundos, 'cor_fundos'), validar_cor_hex(cor_destaques, 'cor_destaques')
    return ('/* Gerado pelo sistema a partir do tema escolhido em Aparência */\n' + _bloco(':root', modelo, tom, livres)
            + _bloco(':root[data-tom="claro"]', modelo, 'claro', livres)
            + _bloco(':root[data-tom="escuro"]', modelo, 'escuro', livres))


@lru_cache(maxsize=1)
def dados_da_escolha():
    """Temas prontos e paletas para a prévia da tela Aparência. O T10 é calculado no navegador."""
    return {
        'tons': list(temas.TONS.items()),
        'prontos': {m: {'nome': NOMES[m], 'tons': {t: cores(m, t) for t in temas.TONS}} for m in temas.MODELOS},
        'paletas': [[nome, f, d] for nome, f, d in temas.PALETAS.values()],
        'padrao': {'modelo': MODELO_PADRAO, 'tom': TOM_PADRAO, 'fundos': FUNDOS_PADRAO, 'destaques': DESTAQUES_PADRAO},
    }
