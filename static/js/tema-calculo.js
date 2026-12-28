// Os códigos foram gerados com auxilio de I.A.
// Cálculo do T10 para a prévia da tela Aparência. Espelha apps/site/temas.py: um teste compara os dois.
// Só serve à prévia: ao aplicar, o servidor recalcula tudo.
(function (raiz) {
    'use strict';
    const TONS = ['claro', 'tom2', 'tom3', 'tom4', 'tom5', 'escuro'];
    const BRILHO = [97, 86, 74, 65, 30, 8];
    // cartão, alternativa, borda, campo
    const AJUSTES = [[1, .04, .12, 1], [.45, .05, .15, 0], [.2, .06, .18, .28], [.16, .06, .18, .28], [.09, .14, .2, .12], [.07, .12, .18, .1]];
    const SEMANTICAS = { sucesso: ['#1A8F63', '#34D399'], perigo: ['#C93B38', '#F87171'], alerta: ['#B86E0B', '#FBBF24'], info: ['#0369A1', '#38BDF8'] };
    const BRANCO = [255, 255, 255], PRETO = [0, 0, 0], TINTA_ESCURA = [17, 24, 39];

    const rgb = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16));
    const hex = c => '#' + c.map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase();
    const misturar = (a, b, p) => a.map((v, i) => Math.max(0, Math.min(255, Math.floor(v + (b[i] - v) * p + .5))));
    const brilho = c => {
        const [r, g, b] = c.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
        return .2126 * r + .7152 * g + .0722 * b;
    };
    const contraste = (a, b) => {
        const x = brilho(a), y = brilho(b);
        return Math.floor((Math.max(x, y) + .05) / (Math.min(x, y) + .05) * 100 + 1e-9) / 100;
    };
    const deHsl = (h, s, l) => {
        s /= 100; l /= 100;
        const a = s * Math.min(l, 1 - l);
        return [0, 8, 4].map(n => { const k = (n + h / 30) % 12; return Math.floor(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))) + .5); });
    };
    const paraHsl = x => {
        const [r, g, b] = rgb(x).map(v => v / 255), M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m, l = (M + m) / 2;
        const h = !d ? 0 : M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4;
        return [Math.round(h * 60) % 360, d ? Math.round(d / (1 - Math.abs(2 * l - 1)) * 100) : 0, Math.round(l * 200) / 2];
    };
    const passa = (c, pares) => pares.every(([fundo, minimo]) => contraste(c, fundo) >= minimo);
    const maisProxima = (h, s, l, serve) => {
        for (let p = 0; p <= 200; p++) for (const x of [l - p / 2, l + p / 2]) {
            if (x >= 0 && x <= 100) { const c = deHsl(h, s, x); if (serve(c)) return c; }
        }
        return null;
    };
    const ajustar = (cor, ...pares) => {
        if (passa(cor, pares)) return cor;
        const pior = pares.map(p => p[0]).reduce((a, b) => contraste(cor, b) < contraste(cor, a) ? b : a);
        const ordem = contraste(PRETO, pior) >= contraste(BRANCO, pior) ? [PRETO, BRANCO] : [BRANCO, PRETO];
        for (const alvo of ordem) for (let i = 1; i <= 100; i++) { const c = misturar(cor, alvo, i / 100); if (passa(c, pares)) return c; }
        return ordem[0];
    };
    const suavizar = (texto, ...pares) => {
        for (const p of [.35, .3, .25, .2, .15, .1, .05]) { const c = misturar(texto, pares[0][0], p); if (passa(c, pares)) return c; }
        return texto;
    };
    const textoSobre = c => contraste(BRANCO, c) >= contraste(TINTA_ESCURA, c) ? BRANCO : TINTA_ESCURA;

    // Todas as cores do T10. `fundos` e `destaques` em #RRGGBB
    function cores(tom, fundos, destaques) {
        const t = TONS.indexOf(tom), escuro = t > 3, extremo = escuro ? BRANCO : PRETO, [pSup, pAlt, pBorda, pCampo] = AJUSTES[t];
        const [fh, fsBruto] = paraHsl(fundos), fs = Math.min(fsBruto, 60), [dh, ds, dl] = paraHsl(destaques);
        let luz = BRILHO[t], fundo, cartao, folga;
        do {
            fundo = deHsl(fh, fs, luz); cartao = misturar(fundo, BRANCO, pSup);
            folga = Math.min(contraste(extremo, fundo), contraste(extremo, cartao));
            luz += escuro ? -1 : 1;
        } while (folga < 6 && luz > 0 && luz < 100);
        const le = minimo => c => contraste(c, fundo) >= minimo && contraste(c, cartao) >= minimo;
        const destaque = maisProxima(dh, ds, dl, le(4.5));
        const escrita = maisProxima(dh, Math.min(ds, 35), escuro ? 94 : 12, le(Math.min(7, folga))) || extremo;
        const barra = maisProxima(dh, escuro ? Math.min(ds, 75) * .5 : ds, t === 4 ? 14 : t === 5 ? 20 : Math.min(dl, 40),
            c => contraste(BRANCO, c) >= (escuro ? 4.5 : 7) && contraste(c, fundo) >= 1.5);
        const alt = misturar(fundo, escuro ? BRANCO : PRETO, pAlt), borda = misturar(fundo, escuro ? BRANCO : PRETO, pBorda);
        const campo = misturar(escuro ? fundo : cartao, BRANCO, pCampo), areas = [[fundo, 4.5], [cartao, 4.5], [alt, 4.5]];
        const tinta = misturar(destaque, cartao, .9);
        let sobreBotao = textoSobre(destaque);
        if (contraste(sobreBotao, destaque) < 4.5) sobreBotao = BRANCO;
        const botao = ajustar(destaque, [sobreBotao, 5]), sobreBarra = textoSobre(barra);
        const r = {
            fundo, destaque, escrita, barra, superficie: cartao, superficie_alt: alt, borda, campo,
            borda_campo: ajustar(borda, [cartao, 3.2], [campo, 3.2]), escrita_suave: suavizar(escrita, ...areas),
            link: ajustar(destaque, [tinta, 4.5], ...areas), tinta, botao, sobre_botao: sobreBotao,
            botao_hover: misturar(botao, sobreBotao === BRANCO ? PRETO : BRANCO, .12),
            sobre_barra: sobreBarra, sobre_barra_suave: suavizar(sobreBarra, [barra, 5]),
        };
        for (const [nome, par] of Object.entries(SEMANTICAS)) r[nome] = ajustar(rgb(par[escuro ? 1 : 0]), ...areas);
        for (const nome in r) r[nome] = hex(r[nome]);
        return r;
    }

    const api = { TONS, BRILHO, cores, contraste: (a, b) => contraste(rgb(a), rgb(b)), paraHsl, deHsl: (h, s, l) => hex(deHsl(h, s, l)) };
    if (typeof module !== 'undefined' && module.exports) module.exports = api; else raiz.TemaCalculo = api;
})(typeof window === 'undefined' ? this : window);
