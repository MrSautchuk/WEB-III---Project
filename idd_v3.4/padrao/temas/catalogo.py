# Os códigos foram gerados com auxilio de I.A.
"""Gera o HTML do catálogo de temas (10 modelos × 6 tons). Rode de novo quando mudar temas.py:

    python catalogo.py > catalogo.html      # abra no navegador e salve a imagem como temas-10x6.png
    python catalogo.py --exemplo            # atualiza temas e paletas no exemplo-dinamico.html
"""
import json
import re
import sys
from pathlib import Path

from temas import LIVRE, LIVRE_INICIAL, LIVRE_TOM, MODELO_PADRAO, MODELOS, PALETAS, TOM_PADRAO, TONS, cores, reprovados

DESCRICAO = {
    'T01': 'Corporativo equilibrado', 'T02': 'Elegante e contido', 'T03': 'Neutro e formal', 'T04': 'Dinâmico e energético',
    'T05': 'Vivo e acolhedor', 'T06': 'Exclusivo; dourado e bronze', 'T07': 'Leve e limpo',
    'T08': 'Índigo profundo', 'T09': 'Alto contraste (7:1)', LIVRE: 'Modelo livre: aqui, com a paleta inicial',
}
NO_EXEMPLO = ('fundo', 'destaque', 'escrita', 'barra', 'superficie', 'escrita_suave', 'link', 'botao',
              'sobre_botao', 'sobre_barra', 'campo', 'borda', 'borda_campo')
CSS = '''*{box-sizing:border-box}body{margin:0;padding:20px;width:1760px;background:#f0f2f4;color:#1b2024;font:14px/1.4 "Segoe UI",Arial,sans-serif}
h1{font-size:24px;margin:0 0 4px}p{margin:0 0 14px;color:#4b555d;font-size:15px}
.l,.t{display:grid;grid-template-columns:150px repeat(6,1fr);gap:10px}.t{padding:0 11px;font-weight:700;font-size:15px;margin-bottom:8px}
.l{background:#fff;border:1px solid #d6dbe0;border-radius:10px;padding:10px;margin-bottom:8px}
.l h2{font-size:17px;margin:0}.l small{display:block;color:#4b555d;font-size:13px}.pd{display:inline-block;background:#1B4D3E;color:#fff;border-radius:9px;padding:0 8px;font-size:12px;margin-top:4px}
.m{display:flex;height:112px;border:1px solid #0003;border-radius:7px;overflow:hidden;font-size:11px}
.b{width:32px;display:flex;flex-direction:column;align-items:center;gap:7px;padding-top:8px;font-size:12px}
.c{flex:1;min-width:0;display:flex;flex-direction:column}.s{display:flex;justify-content:space-between;align-items:center;padding:3px 7px;border-bottom:1px solid;font-weight:700}
.s span{border-radius:3px;padding:1px 8px}.k{flex:1;margin:6px;border:1px solid;border-radius:4px;padding:3px 7px;display:flex;flex-direction:column;justify-content:space-between}
.k u,.k i{font-style:normal}.k div{border:1px solid;border-radius:3px;padding:0 5px}
.h{display:grid;grid-template-columns:1fr 1fr;gap:1px 6px;margin-top:4px;font:11.5px Consolas,monospace}.h i{display:inline-block;width:10px;height:10px;border:1px solid #0005;border-radius:2px;margin-right:4px}'''


def celula(modelo, tom):
    if reprovados(modelo, tom):
        raise SystemExit(f'{modelo} {tom}: contraste reprovado')
    c = cores(modelo, tom)
    quatro = ''.join(f'<span><i style="background:{c[n]}"></i>{n[0].upper()} {c[n]}</span>' for n in ('fundo', 'destaque', 'escrita', 'barra'))
    return f'''<div><div class="m" style="background:{c['fundo']};color:{c['escrita']}">
<div class="b" style="background:{c['barra']};color:{c['sobre_barra_suave']}"><b style="color:{c['sobre_barra']}">☰</b><span>⌂</span><span>✉</span><span>▤</span></div>
<div class="c"><div class="s" style="background:{c['superficie']};border-color:{c['borda']}">Painel<span style="background:{c['botao']};color:{c['sobre_botao']}">Salvar</span></div>
<div class="k" style="background:{c['superficie']};border-color:{c['borda']}"><b>Cliente Exemplo</b><i style="color:{c['escrita_suave']}">Texto suave</i><u style="color:{c['link']}">Link do sistema</u>
<div style="background:{c['campo']};border-color:{c['borda_campo']};color:{c['escrita_suave']}">Campo de texto</div></div></div></div><div class="h">{quatro}</div></div>'''


def pagina():
    titulos = ''.join(f'<span>{r}{" (padrão)" if t == TOM_PADRAO else ""}</span>' for t, r in TONS.items())
    linhas = ''
    for modelo in [*MODELOS, LIVRE]:
        nome = MODELOS[modelo][0] if modelo != LIVRE else 'Outro (livre)'
        padrao = '<span class="pd">Padrão</span>' if modelo == MODELO_PADRAO else ''
        linhas += f'<section class="l"><div><h2>{modelo}<br>{nome}</h2><small>{DESCRICAO[modelo]}</small>{padrao}</div>'
        linhas += ''.join(celula(modelo, tom) for tom in TONS) + '</section>'
    return f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Temas: 10 modelos × 6 tons</title><style>{CSS}</style>
<h1>Temas: 10 modelos × 6 tons</h1><p>Quatro cores em cada tom: <b>F</b>undos, <b>D</b>estaques, <b>E</b>scritas e <b>B</b>arras. As demais são calculadas e todas passam no contraste mínimo da WCAG 2.1.</p>
<div class="t"><span></span>{titulos}</div>{linhas}</html>'''


def atualizar_exemplo():
    arquivo = Path(__file__).with_name('exemplo-dinamico.html')
    prontos = {m: {'nome': MODELOS[m][0], 'tons': [[cores(m, t)[n] for n in NO_EXEMPLO] for t in TONS]} for m in MODELOS}
    texto = arquivo.read_text(encoding='utf-8')
    for nome, valor in (('PRONTOS', prontos), ('PALETAS', [[i, *p] for i, p in PALETAS.items()]), ('INICIAL', LIVRE_INICIAL),
                        ('TOM_LIVRE', list(TONS).index(LIVRE_TOM))):
        linha = f'const {nome}=' + json.dumps(valor, ensure_ascii=False, separators=(',', ':')) + ';'
        texto, trocas = re.subn(rf'^const {nome}=.*;$', lambda _: linha, texto, flags=re.M)
        if trocas != 1:
            raise SystemExit(f'Linha "const {nome}=" não encontrada no exemplo-dinamico.html.')
    arquivo.write_text(texto, encoding='utf-8')


if __name__ == '__main__':
    if '--exemplo' in sys.argv:
        atualizar_exemplo()
    else:
        print(pagina())
