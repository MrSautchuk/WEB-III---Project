# Os códigos foram gerados com auxilio de I.A.
"""QR code (ISO/IEC 18004) só com a biblioteca padrão: modo byte, correção M, versões 1 a 10 (até 213 bytes).

Uso na 2FA: `qr.data_uri(totp.uri(segredo, conta, emissor))` em <img>. Texto maior que o limite devolve '';
a tela mostra sempre a chave em texto. O segredo não sai do servidor para nenhum outro lugar.
"""
import base64

# versão: (bytes de dados, correção por bloco, [(blocos, bytes de dados por bloco)], centros de alinhamento)
VERSOES = {
    1: (16, 10, [(1, 16)], []), 2: (28, 16, [(1, 28)], [6, 18]), 3: (44, 26, [(1, 44)], [6, 22]),
    4: (64, 18, [(2, 32)], [6, 26]), 5: (86, 24, [(2, 43)], [6, 30]), 6: (108, 16, [(4, 27)], [6, 34]),
    7: (124, 18, [(4, 31)], [6, 22, 38]), 8: (154, 22, [(2, 38), (2, 39)], [6, 24, 42]),
    9: (182, 22, [(3, 36), (2, 37)], [6, 26, 46]), 10: (216, 26, [(4, 43), (1, 44)], [6, 28, 50]),
}
MASCARAS = (
    lambda i, j: (i + j) % 2 == 0, lambda i, j: i % 2 == 0, lambda i, j: j % 3 == 0, lambda i, j: (i + j) % 3 == 0,
    lambda i, j: (i // 2 + j // 3) % 2 == 0, lambda i, j: i * j % 2 + i * j % 3 == 0,
    lambda i, j: (i * j % 2 + i * j % 3) % 2 == 0, lambda i, j: ((i + j) % 2 + i * j % 3) % 2 == 0,
)


def _tabelas():
    exp, log, x = [0] * 512, [0] * 256, 1
    for i in range(255):
        exp[i] = exp[i + 255] = x
        log[x] = i
        x = x << 1 ^ (0x11D if x & 0x80 else 0)
    return exp, log


EXP, LOG = _tabelas()


def _vezes(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def _correcao(dados, tamanho):
    """Resto de Reed-Solomon em GF(256)."""
    gerador = [1]
    for i in range(tamanho):
        proximo = gerador + [0]
        for j, termo in enumerate(gerador):
            proximo[j + 1] ^= _vezes(termo, EXP[i])
        gerador = proximo
    resto = [0] * tamanho
    for byte in dados:
        fator = byte ^ resto[0]
        resto = [r ^ _vezes(g, fator) for r, g in zip(resto[1:] + [0], gerador[1:], strict=True)]
    return resto


def _bch(valor, bits, polinomio):
    resto = valor << bits
    for i in range(resto.bit_length() - 1, bits - 1, -1):
        if resto >> i & 1:
            resto ^= polinomio << (i - bits)
    return valor << bits | resto


def _fluxo(dados, versao):
    """Bytes de dados e correção, já intercalados."""
    total, por_bloco, grupos, _ = VERSOES[versao]
    tamanho = 8 if versao < 10 else 16
    bits = f'0100{len(dados):0{tamanho}b}' + ''.join(f'{b:08b}' for b in dados)
    bits += '0' * min(4, total * 8 - len(bits))
    bits += '0' * (-len(bits) % 8)
    palavras = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    palavras += [(0xEC, 0x11)[i % 2] for i in range(total - len(palavras))]
    blocos, inicio = [], 0
    for quantos, tam in grupos:
        for _ in range(quantos):
            blocos.append(palavras[inicio:inicio + tam])
            inicio += tam
    correcoes = [_correcao(b, por_bloco) for b in blocos]
    saida = [b[i] for i in range(max(map(len, blocos))) for b in blocos if i < len(b)]
    return saida + [c[i] for i in range(por_bloco) for c in correcoes]


def _penalidade(m):
    n, pontos = len(m), 0
    for linhas in (m, list(zip(*m, strict=True))):
        for linha in linhas:
            corrida, anterior = 0, None
            for v in [*linha, None]:
                if v == anterior:
                    corrida += 1
                    continue
                if corrida >= 5:
                    pontos += corrida - 2
                corrida, anterior = 1, v
            texto = ''.join(map(str, linha))
            pontos += 40 * sum(texto.startswith(('10111010000', '00001011101'), i) for i in range(n - 10))
    pontos += 3 * sum(m[i][j] == m[i][j + 1] == m[i + 1][j] == m[i + 1][j + 1] for i in range(n - 1) for j in range(n - 1))
    escuros = sum(map(sum, m)) * 100 / (n * n)
    return pontos + int(abs(escuros - 50) // 5) * 10


def matriz(texto: str) -> list[list[int]]:
    """Linhas de 0 (claro) e 1 (escuro), sem a margem. Vazia se o texto não couber."""
    dados = texto.encode()
    versao = next((v for v, d in VERSOES.items() if 4 + (8 if v < 10 else 16) + len(dados) * 8 <= d[0] * 8), 0)
    if not versao:
        return []
    n, centros = 17 + 4 * versao, VERSOES[versao][3]
    m, fixo = [[0] * n for _ in range(n)], [[False] * n for _ in range(n)]

    def por(i, j, v):
        if 0 <= i < n and 0 <= j < n:
            m[i][j], fixo[i][j] = int(v), True

    for i in range(n):                                       # temporização
        por(6, i, i % 2 == 0)
        por(i, 6, i % 2 == 0)
    for li, co in ((3, 3), (3, n - 4), (n - 4, 3)):          # localizadores, com a borda clara
        for a in range(-4, 5):
            for b in range(-4, 5):
                por(li + a, co + b, max(abs(a), abs(b)) not in (2, 4))
    for li in centros:                                       # alinhamento
        for co in centros:
            if (li, co) not in ((6, 6), (6, n - 7), (n - 7, 6)):
                for a in range(-2, 3):
                    for b in range(-2, 3):
                        por(li + a, co + b, max(abs(a), abs(b)) != 1)
    if versao >= 7:
        info = _bch(versao, 12, 0x1F25)
        for k in range(18):
            por(k // 3, n - 11 + k % 3, info >> k & 1)
            por(n - 11 + k % 3, k // 3, info >> k & 1)

    def formato(mascara):
        info = _bch(mascara, 10, 0x537) ^ 0x5412             # correção M = 00
        for k in range(15):
            v = info >> k & 1
            por(*((k, 8) if k < 6 else (k + 1, 8) if k < 8 else (8, 7) if k == 8 else (8, 14 - k)), v)
            por(*((8, n - 1 - k) if k < 8 else (n - 15 + k, 8)), v)
        por(n - 8, 8, 1)

    formato(0)                                               # reserva a área antes de distribuir os dados
    bits = ''.join(f'{b:08b}' for b in _fluxo(dados, versao))
    k, sobe = 0, True
    for direita in [*range(n - 1, 6, -2), 5, 3, 1]:
        for i in range(n - 1, -1, -1) if sobe else range(n):
            for j in (direita, direita - 1):
                if not fixo[i][j]:
                    m[i][j] = int(bits[k]) if k < len(bits) else 0
                    k += 1
        sobe = not sobe

    opcoes = []
    for numero, regra in enumerate(MASCARAS):
        formato(numero)
        opcoes.append([[v if fixo[i][j] else v ^ regra(i, j) for j, v in enumerate(linha)] for i, linha in enumerate(m)])
    return min(opcoes, key=_penalidade)


def svg(texto: str) -> str:
    m = matriz(texto)
    if not m:
        return ''
    lado = len(m) + 8                                        # margem clara de 4 módulos, exigida pela norma
    pontos = ''.join(f'M{j + 4} {i + 4}h1v1h-1z' for i, linha in enumerate(m) for j, v in enumerate(linha) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lado} {lado}" shape-rendering="crispEdges">'
            f'<path fill="#fff" d="M0 0h{lado}v{lado}H0z"/><path d="{pontos}"/></svg>')


def data_uri(texto: str) -> str:
    """Para <img src>: compatível com a CSP (img-src data:), sem script e sem estilo embutido."""
    imagem = svg(texto)
    return 'data:image/svg+xml;base64,' + base64.b64encode(imagem.encode()).decode() if imagem else ''
