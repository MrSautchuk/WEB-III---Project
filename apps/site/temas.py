# Os códigos foram gerados com auxilio de I.A.
"""Cálculo dos temas (Doc ① §11.6 e §11.7): 10 modelos, 6 tons e 4 cores (Fundos, Destaques, Escritas e Barras).

Sem dependências. No projeto, copie para apps/site/temas.py. Uso:
    cores('T01', 'tom3')                                  # todas as cores, prontas para o /tema.css
    cores('T10', 'escuro', ('#5E7FBF', '#2F7BFF'))        # T10: só Fundos e Destaques; o resto é calculado
    reprovados('T10', 'escuro', (...))                    # vazio em qualquer escolha; use nos testes
"""
import colorsys
import math
import re

HEX = re.compile(r'#[0-9A-Fa-f]{6}')
TONS = {'claro': 'Claro', 'tom2': 'Tom 2', 'tom3': 'Tom 3', 'tom4': 'Tom 4', 'tom5': 'Tom 5', 'escuro': 'Escuro'}
MODELO_PADRAO, TOM_PADRAO, LIVRE, ACESSIVEL = 'T01', 'tom3', 'T10', 'T09'
LIVRE_INICIAL, LIVRE_TOM = ('#5E7FBF', '#2F7BFF'), 'escuro'     # ponto de partida do T10: (Fundos, Destaques) e tom

# modelo: (nome, claro, escuro); cada extremo é (Fundos, Destaques, Escritas)
MODELOS = {
    'T01': ('Profissional', ('#F8FAF8', '#1B4D3E', '#1A202C'), ('#121816', '#3FA37F', '#E6ECE9')),
    'T02': ('Sofisticado', ('#FAF8FB', '#6B21A8', '#2E1065'), ('#17131D', '#A855F7', '#F3E8FF')),
    'T03': ('Sóbrio', ('#F8FAFC', '#334155', '#0F172A'), ('#0F172A', '#94A3B8', '#F8FAFC')),
    'T04': ('Animado', ('#FFF5F8', '#BE185D', '#4C0519'), ('#1E1216', '#F43F5E', '#FFE4E6')),
    'T05': ('Alegre', ('#FCF9F5', '#D96B0A', '#292524'), ('#1A1715', '#EA8A28', '#F5F5F4')),
    'T06': ('Luxuoso', ('#FAF8F5', '#8A6A1F', '#292524'), ('#1A1713', '#D4A437', '#FEF9C3')),
    'T07': ('SoftClean', ('#F0F7FF', '#0284C7', '#0C4A6E'), ('#0C1824', '#38BDF8', '#E0F2FE')),
    'T08': ('Noturno', ('#F5F6FC', '#4338CA', '#1E1B4B'), ('#101426', '#818CF8', '#EEF2FF')),
    'T09': ('Acessível', ('#FFFFFF', '#0047AB', '#000000'), ('#0A0A0A', '#4DA3FF', '#FFFFFF')),
}
# T10: brilho de Fundos em cada tom; a pessoa escolhe só o matiz e a intensidade
BRILHO = {'claro': 97, 'tom2': 86, 'tom3': 74, 'tom4': 65, 'tom5': 30, 'escuro': 8}
# sugestões para o T10: (nome, Fundos, Destaques)
PALETAS = {
    'P01': ('Oceano', '#ADBCCD', '#0B5FA5'),
    'P02': ('Floresta', '#B7C3B7', '#1F6B3A'),
    'P03': ('Terracota', '#C9BCB0', '#B4502B'),
    'P04': ('Lavanda', '#B7ADCD', '#6D3FC4'),
    'P05': ('Grafite', '#BCBCBE', '#3F3F46'),
    'P06': ('Areia', '#C8C0B2', '#9A6B1F'),
    'P07': ('Cereja', '#CDADB0', '#B3123A'),
    'P08': ('Menta', '#B1C8C2', '#0F766E'),
    'P09': ('Céu', '#ADBECD', '#0369A1'),
    'P10': ('Pôr do sol', '#CDBEAD', '#C2410C'),
    'P11': ('Ameixa', '#C3B7C3', '#7A2E7E'),
    'P12': ('Esmeralda noturna', '#B3C6C1', '#34D399'),
    'P13': ('Índigo noturno', '#B1B7C9', '#8AB4FF'),
    'P14': ('Bordô e creme', '#CDBEAD', '#7B1E3A'),
    'P15': ('Rosa chá', '#CDADB3', '#BE185D'),
    'P16': ('Turquesa', '#ADCCCA', '#0E7490'),
    'P17': ('Oliva', '#C2C4B6', '#5B6B1F'),
    'P18': ('Cobalto', '#ADB5CD', '#1D4ED8'),
    'P19': ('Névoa', '#B6BBC3', '#4B6584'),
    'P20': ('Alto contraste', '#BDBDBD', '#0033A0'),
}
# tom: (rumo ao outro extremo, matiz do Destaque, superfície, superfície alternativa, borda, campo)
AJUSTES = {
    'claro': (0, 0, 1, .04, .12, 1), 'tom2': (.16, 0, .45, .05, .15, 0), 'tom3': (.28, .05, .20, .06, .18, .28),
    'tom4': (.38, .07, .16, .06, .18, .28), 'tom5': (.25, .08, .09, .14, .20, .12), 'escuro': (0, 0, .07, .12, .18, .10),
}
SEMANTICAS = {'sucesso': ('#1A8F63', '#34D399'), 'perigo': ('#C93B38', '#F87171'),
              'alerta': ('#B86E0B', '#FBBF24'), 'info': ('#0369A1', '#38BDF8')}


def rgb(cor):
    if not isinstance(cor, str) or not HEX.fullmatch(cor):
        raise ValueError('Cor deve estar no formato #RRGGBB.')
    return tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))


def _hex(canais):
    return '#' + ''.join(f'{max(0, min(255, math.floor(c + .5))):02X}' for c in canais)


def misturar(cor, alvo, parte):
    return _hex(a + (b - a) * parte for a, b in zip(rgb(cor), rgb(alvo)))


def brilho(cor):
    """Luminância relativa da WCAG 2.1, de 0 (preto) a 1 (branco)."""
    r, g, b = (c / 255 / 12.92 if c / 255 <= .03928 else ((c / 255 + .055) / 1.055) ** 2.4 for c in rgb(cor))
    return .2126 * r + .7152 * g + .0722 * b


def contraste(a, b):
    """Razão da WCAG 2.1, de 1 a 21, truncada: 4,499 não passa por 4,5."""
    escuro, claro = sorted((brilho(a), brilho(b)))
    return math.floor((claro + .05) / (escuro + .05) * 100 + 1e-9) / 100


def texto_sobre(cor):
    return max(('#FFFFFF', '#111827'), key=lambda t: contraste(t, cor))


def ajustar(cor, *pares):
    """Muda só a luminosidade de `cor` até atingir o mínimo em cada par (fundo, mínimo)."""
    def passa(c):
        return all(contraste(c, fundo) >= minimo for fundo, minimo in pares)
    if passa(cor):
        return cor
    pior = min((f for f, _ in pares), key=lambda f: contraste(cor, f))
    ordem = ('#000000', '#FFFFFF') if contraste('#000000', pior) >= contraste('#FFFFFF', pior) else ('#FFFFFF', '#000000')
    for alvo in ordem:
        for passo in range(1, 101):
            c = misturar(cor, alvo, passo / 100)
            if passa(c):
                return c
    return ordem[0]


def suavizar(texto, *pares):
    """Aproxima o texto do fundo só enquanto todos os pares (fundo, mínimo) passarem."""
    for parte in (.35, .30, .25, .20, .15, .10, .05):
        c = misturar(texto, pares[0][0], parte)
        if all(contraste(c, fundo) >= minimo for fundo, minimo in pares):
            return c
    return texto


def _hsl(cor):
    """Matiz (0 a 359), saturação e luminosidade (0 a 100)."""
    r, g, b = (c / 255 for c in rgb(cor))
    alto, baixo = max(r, g, b), min(r, g, b)
    d, luz = alto - baixo, (alto + baixo) / 2
    h = 0 if not d else ((g - b) / d + 6) % 6 if alto == r else (b - r) / d + 2 if alto == g else (r - g) / d + 4
    return math.floor(h * 60 + .5) % 360, math.floor(d / (1 - abs(2 * luz - 1)) * 100 + .5) if d else 0, math.floor(luz * 200 + .5) / 2


def _de_hsl(h, s, luz):
    s, luz = s / 100, luz / 100
    a = s * min(luz, 1 - luz)
    k = [(n + h / 30) % 12 for n in (0, 8, 4)]
    return _hex(255 * (luz - a * max(-1, min(x - 3, 9 - x, 1))) for x in k)


def _mais_proxima(h, s, luz, serve):
    """Mesma cor, no brilho aceito mais próximo do pedido."""
    for passo in range(201):
        for x in (luz - passo / 2, luz + passo / 2):
            if 0 <= x <= 100 and serve(_de_hsl(h, s, x)):
                return _de_hsl(h, s, x)
    return None


def _livre(tom, livres):
    """T10: (Fundos, Destaques, Escritas, Barras). A pessoa escolhe as duas primeiras; as outras acompanham."""
    (fh, fs, _), (dh, ds, dl) = (_hsl(c) for c in livres or LIVRE_INICIAL)
    fs, luz = min(fs, 60), BRILHO[tom]
    escuro = tom in ('tom5', 'escuro')
    extremo = '#FFFFFF' if escuro else '#000000'
    while True:                       # fundo muito vivo cede um pouco, para sobrar contraste
        fundo = _de_hsl(fh, fs, luz)
        cartao = misturar(fundo, '#FFFFFF', AJUSTES[tom][2])
        folga = min(contraste(extremo, fundo), contraste(extremo, cartao))
        luz += -1 if escuro else 1
        if folga >= 6 or not 0 < luz < 100:
            break

    def le(minimo):
        return lambda c: contraste(c, fundo) >= minimo and contraste(c, cartao) >= minimo
    destaque = _mais_proxima(dh, ds, dl, le(4.5))
    escrita = _mais_proxima(dh, min(ds, 35), 94 if escuro else 12, le(min(7, folga))) or extremo
    barra = _mais_proxima(dh, min(ds, 75) * .5 if escuro else ds, {'tom5': 14, 'escuro': 20}.get(tom, min(dl, 40)),
                          lambda c: contraste('#FFFFFF', c) >= (4.5 if escuro else 7) and contraste(c, fundo) >= 1.5)
    return fundo, destaque, escrita, barra


def _principais(modelo, tom, livres):
    if modelo == LIVRE:
        return _livre(tom, livres)[:3]
    (fc, dc, ec), (fe, de, ee) = MODELOS[modelo][1:]
    if tom in ('claro', 'escuro'):
        return (fc, dc, ec) if tom == 'claro' else (fe, de, ee)
    rumo, matiz, sup = AJUSTES[tom][:3]
    aaa = modelo == ACESSIVEL
    if tom == 'tom5':
        fundo = misturar(misturar(fe, fc, rumo), dc, .06 if aaa else matiz)
        return fundo, ajustar(de, (fundo, 4.8 if aaa else 3.5)), ajustar(ee, (misturar(fundo, '#FFFFFF', sup), 7.5 if aaa else 8))
    fundo = misturar(misturar(fc, fe, rumo), dc, matiz / 2 if aaa else matiz)
    minimo = 7.5 if aaa else 7 if tom == 'tom2' else 8
    return fundo, ajustar(dc, (fundo, 4.7 if aaa else 3.3)), ajustar(ec, (fundo, minimo))


def barra_automatica(modelo, tom, livres=None):
    """4ª cor: o Destaque, escurecido se preciso; no Tom 5 e no Escuro, um tom discreto do mesmo matiz."""
    if modelo == LIVRE:
        return _livre(tom, livres)[3]
    base = MODELOS[modelo][1][1]
    if tom not in ('tom5', 'escuro'):
        return ajustar(base, ('#FFFFFF', 7))
    fundo = _principais(modelo, tom, livres)[0]
    matiz, _, saturacao = colorsys.rgb_to_hls(*(c / 255 for c in rgb(base)))
    saturacao = min(saturacao, .75) * (.85 if modelo == ACESSIVEL else .45)
    inicio = colorsys.rgb_to_hls(*(c / 255 for c in rgb(fundo)))[1]
    acima = [inicio + .06 + i / 100 for i in range(40) if inicio + .06 + i / 100 <= .36]
    abaixo = [inicio - .06 - i / 100 for i in range(40) if inicio - .06 - i / 100 >= .02]
    for luz in (abaixo + acima if tom == 'tom5' else acima + abaixo):
        c = _hex(v * 255 for v in colorsys.hls_to_rgb(matiz, luz, saturacao))
        if contraste(c, fundo) >= 1.6 and contraste('#FFFFFF', c) >= 4.5:
            return c
    return '#000000'


def cores(modelo=MODELO_PADRAO, tom=TOM_PADRAO, livres=None):
    """Todas as cores do tema. `livres` = (Fundos, Destaques) e só vale no T10."""
    if (modelo not in MODELOS and modelo != LIVRE) or tom not in TONS:
        raise ValueError('Modelo ou tom desconhecido.')
    fundo, destaque, escrita = _principais(modelo, tom, livres)
    texto_claro = tom in ('tom5', 'escuro')
    _, _, p_sup, p_alt, p_borda, p_campo = AJUSTES[tom]
    superficie = misturar(fundo, '#FFFFFF', p_sup)
    alternativa = misturar(fundo, '#FFFFFF' if texto_claro else '#000000', p_alt)
    borda = misturar(fundo, '#FFFFFF' if texto_claro else '#000000', p_borda)
    campo = misturar(fundo if texto_claro else superficie, '#FFFFFF', p_campo)
    areas = [(fundo, 4.5), (superficie, 4.5), (alternativa, 4.5)]
    suaves = [(fundo, 7), (superficie, 7), (alternativa, 4.5)] if modelo == ACESSIVEL else areas
    tinta = misturar(destaque, superficie, .9)
    sobre_botao = texto_sobre(destaque)
    if contraste(sobre_botao, destaque) < 4.5:
        sobre_botao = '#FFFFFF'
    botao = ajustar(destaque, (sobre_botao, 5))
    hover = misturar(botao, '#000000' if sobre_botao == '#FFFFFF' else '#FFFFFF', .12)
    barra = barra_automatica(modelo, tom, livres)
    sobre_barra = texto_sobre(barra)
    r = {
        'fundo': fundo, 'destaque': destaque, 'escrita': escrita, 'barra': barra,
        'superficie': superficie, 'superficie_alt': alternativa, 'borda': borda,
        'campo': campo, 'borda_campo': ajustar(borda, (superficie, 3.2), (campo, 3.2)),
        'escrita_suave': suavizar(escrita, *suaves),
        'link': ajustar(destaque, (tinta, 4.5), *areas), 'tinta': tinta,
        'botao': botao, 'sobre_botao': sobre_botao, 'botao_hover': hover,
        'sobre_barra': sobre_barra, 'sobre_barra_suave': suavizar(sobre_barra, (barra, 5)),
    }
    for nome, (no_claro, no_escuro) in SEMANTICAS.items():
        r[nome] = ajustar(no_escuro if texto_claro else no_claro, *areas)
    return r


def reprovados(modelo, tom, livres=None):
    """Pares abaixo do mínimo: (par, razão, mínimo). Deve ser vazio em todo modelo, tom e escolha."""
    c, aaa = cores(modelo, tom, livres), modelo == ACESSIVEL
    texto = 7 if aaa else 4.5
    pares = [('Escritas × Fundos', 'escrita', 'fundo', texto), ('Escritas × cartão', 'escrita', 'superficie', texto),
             ('Texto suave × cartão', 'escrita_suave', 'superficie', texto),
             ('Destaques × Fundos', 'destaque', 'fundo', 4.5 if aaa or modelo == LIVRE else 3),
             ('Link × cartão', 'link', 'superficie', 4.5), ('Texto do botão', 'sobre_botao', 'botao', 4.5),
             ('Texto × Barras', 'sobre_barra', 'barra', 4.5), ('Barras × Fundos', 'barra', 'fundo', 1.5),
             ('Borda do campo', 'borda_campo', 'superficie', 3)]
    pares += [(f'{n} × cartão', n, 'superficie', 4.5) for n in SEMANTICAS]
    return [(n, contraste(c[a], c[b]), m) for n, a, b, m in pares if contraste(c[a], c[b]) < m]
