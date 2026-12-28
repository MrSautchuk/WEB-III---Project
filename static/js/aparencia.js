// Os códigos foram gerados com auxilio de I.A.
// Tela Aparência: prévia ao vivo do tema. Nada é gravado até o Aplicar, que envia só modelo, tom e as duas cores.
(function () {
    'use strict';
    const caixa = document.getElementById('ap-dados');
    if (!caixa) return;
    const D = JSON.parse(caixa.textContent), T = window.TemaCalculo, $ = id => document.getElementById('ap-' + id);
    const e = { modelo: D.atual.modelo, tom: D.atual.tom, tela: 0 };
    const nomeDoTom = Object.fromEntries(D.tons);
    let t10Visto = e.modelo === 'T10', guardada = {};

    // Os controles guardam cor, intensidade e brilho; o cálculo usa o #RRGGBB, o mesmo que o servidor recebe
    const usar = (fundos, destaques) => {
        [e.fh, e.fs] = T.paraHsl(fundos); e.fs = Math.min(e.fs, 60);
        [e.dh, e.ds, e.dl] = T.paraHsl(destaques);
        e.fundos = fundos; e.destaques = destaques;
    };
    const dosControles = () => { e.fundos = T.deHsl(e.fh, e.fs, 60); e.destaques = T.deHsl(e.dh, e.ds, Math.max(5, Math.min(95, e.dl))); };
    const cores = (modelo, tom) => {
        if (modelo !== 'T10') return D.prontos[modelo].tons[tom];
        const chave = tom + e.fundos + e.destaques;
        return guardada[chave] || (guardada[chave] = T.cores(tom, e.fundos, e.destaques));
    };
    const nome = m => m === 'T10' ? 'Outro' : D.prontos[m].nome;

    const criar = (pai, classe, texto, acao, faixas) => {
        const b = document.createElement('button'), s = document.createElement('span'), r = document.createElement('strong');
        b.type = 'button'; b.className = classe; s.className = 'ap-faixa';
        for (let i = 0; i < faixas; i++) s.append(document.createElement('i'));
        r.textContent = texto; b.append(s, r); b.addEventListener('click', acao); pai.append(b);
        return b;
    };
    const pintarFaixa = (b, lista) => b.querySelectorAll('i').forEach((x, i) => { x.style.background = lista[i]; });
    const modelos = [...Object.keys(D.prontos), 'T10'].map(m => [m, criar($('modelos'), 'ap-opcao', `${m} ${nome(m)}`, () => {
        if (m === 'T10' && !t10Visto) { t10Visto = true; e.tom = D.padrao.tom; }
        e.modelo = m; pintar();
    }, 4)]);
    const tons = D.tons.map(([id, rotulo]) => [id, criar($('tons'), 'ap-opcao', rotulo, () => { e.tom = id; pintar(); }, 2)]);
    const paletas = D.paletas.map(([rotulo, f, d]) => {
        const b = criar($('paletas'), 'ap-opcao ap-opcao-menor', rotulo, () => { usar(f, d); pintar(); }, 2);
        pintarFaixa(b, [f, d]);
        return [f, d, b];
    });

    const faixa = (n, f) => 'linear-gradient(90deg,' + Array.from({ length: n + 1 }, (_, i) => f(i / n)).join() + ')';
    function controles(c) {
        for (const k of ['fh', 'fs', 'dh', 'ds', 'dl']) $(k).value = e[k];
        $('fc').value = c.fundo; $('dc').value = c.destaque;
        const i = T.TONS.indexOf(e.tom), serve = x => T.contraste(x, c.fundo) >= 4.5 && T.contraste(x, c.superficie) >= 4.5;
        $('fh').style.background = faixa(12, x => T.deHsl(x * 359, Math.max(e.fs, 25), 70));
        $('fs').style.background = faixa(4, x => T.deHsl(e.fh, x * 60, T.BRILHO[i]));
        $('dh').style.background = faixa(12, x => T.deHsl(x * 359, Math.max(e.ds, 40), 50));
        $('ds').style.background = faixa(4, x => T.deHsl(e.dh, x * 100, Math.max(25, Math.min(75, e.dl))));
        const partes = [];
        for (let n = 0; n < 100; n++) { const x = T.deHsl(e.dh, e.ds, n + .5); partes.push(`${serve(x) ? x : n % 4 < 2 ? '#C9CED6' : '#8C95A3'} ${n}% ${n + 1}%`); }
        $('dl').style.background = 'linear-gradient(90deg,' + partes.join() + ')';
        $('aviso').textContent = c.destaque === e.destaques ? 'Este brilho passa no contraste.'
            : `${e.destaques} não passa neste tom. Será usado o brilho mais próximo que passa: ${c.destaque}.`;
        paletas.forEach(([f, d, b]) => b.setAttribute('aria-pressed', f === e.fundos && d === e.destaques));
    }

    function pintar() {
        const c = cores(e.modelo, e.tom), livre = e.modelo === 'T10', aaa = e.modelo === 'T09';
        modelos.forEach(([m, b]) => { const x = cores(m, e.tom); b.setAttribute('aria-pressed', m === e.modelo); pintarFaixa(b, [x.fundo, x.destaque, x.escrita, x.barra]); });
        tons.forEach(([id, b]) => {
            const x = cores(e.modelo, id);
            b.setAttribute('aria-pressed', id === e.tom); b.style.background = x.fundo; b.style.color = x.escrita; pintarFaixa(b, [x.barra, x.destaque]);
        });
        $('titulo').textContent = `${e.modelo} ${nome(e.modelo)}, ${nomeDoTom[e.tom]}`;
        ['fundo', 'destaque', 'escrita', 'barra'].forEach(k => { $('cor-' + k).style.background = c[k]; $('hex-' + k).textContent = c[k]; });
        $('nota').textContent = livre ? 'Você escolhe Fundos e Destaques. Escritas e Barras são calculadas.' : 'Tema pronto: para mudar as cores, use Personalizar.';
        $('livre').hidden = !livre; $('personalizar').hidden = livre;
        if (livre) controles(c);
        const previa = $('previa');
        for (const k in c) previa.style.setProperty('--p-' + k.replace(/_/g, '-'), c[k]);
        previa.querySelectorAll('[data-ap-ir]').forEach((b, i) => i === e.tela ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
        previa.querySelectorAll('[data-ap-tela]').forEach((s, i) => { s.hidden = i !== e.tela; });

        const texto = aaa ? 7 : 4.5, corpo = $('contraste'), num = v => v.toFixed(2).replace('.', ',') + ':1';
        corpo.replaceChildren(...[
            ['Escritas × Fundos', c.escrita, c.fundo, texto], ['Escritas × cartão', c.escrita, c.superficie, texto],
            ['Texto suave × cartão', c.escrita_suave, c.superficie, texto], ['Destaques × Fundos', c.destaque, c.fundo, livre || aaa ? 4.5 : 3],
            ['Link × cartão', c.link, c.superficie, 4.5], ['Texto do botão', c.sobre_botao, c.botao, 4.5],
            ['Texto do menu × Barras', c.sobre_barra, c.barra, 4.5], ['Borda do campo × cartão', c.borda_campo, c.superficie, 3],
        ].map(([rotulo, a, b, minimo]) => {
            const linha = document.createElement('tr'), razao = T.contraste(a, b), ok = razao >= minimo;
            [rotulo, `${num(razao)} ${ok ? 'passa' : 'não passa'}`, num(minimo)].forEach((v, i) => {
                const td = document.createElement('td'); td.textContent = v;
                if (i) td.className = 'text-end' + (i === 1 ? ok ? ' text-success fw-semibold' : ' text-danger fw-semibold' : '');
                linha.append(td);
            });
            return linha;
        }));
        $('campo-modelo').value = e.modelo; $('campo-tom').value = e.tom;
        $('campo-fundos').value = e.fundos; $('campo-destaques').value = e.destaques;
    }

    for (const k of ['fh', 'fs', 'dh', 'ds', 'dl']) $(k).addEventListener('input', () => { e[k] = +$(k).value; dosControles(); pintar(); });
    $('fc').addEventListener('input', () => { usar($('fc').value.toUpperCase(), e.destaques); pintar(); });
    $('dc').addEventListener('input', () => { usar(e.fundos, $('dc').value.toUpperCase()); pintar(); });
    $('personalizar').addEventListener('click', () => { const c = cores(e.modelo, e.tom); usar(c.fundo, c.destaque); t10Visto = true; e.modelo = 'T10'; pintar(); $('fh').focus(); });
    $('cancelar').addEventListener('click', () => { Object.assign(e, { modelo: D.atual.modelo, tom: D.atual.tom }); usar(D.atual.fundos, D.atual.destaques); pintar(); });
    $('previa').querySelectorAll('[data-ap-ir]').forEach((b, i) => b.addEventListener('click', () => { e.tela = i; pintar(); }));

    usar(D.atual.fundos, D.atual.destaques);
    pintar();
})();
