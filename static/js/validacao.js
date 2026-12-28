/* Os códigos foram gerados com auxilio de I.A. */
/* Validação no navegador: orienta a pessoa antes do envio. As regras vêm nos atributos gerados pelo formulário
   (apps/core/validacao.py), e o servidor valida tudo de novo. Sem este arquivo, valem os avisos do próprio navegador. */
(() => {
    const numero = valor => Number(valor).toLocaleString('pt-BR', { maximumFractionDigits: 4 });
    const doForm = (campo, nome) => campo.form?.elements.namedItem(nome);
    const enviaForm = alvo => alvo.closest?.('button, input[type="submit"]');

    // Regras entre campos, declaradas em data-* no próprio formulário
    function conferirRegras(form) {
        for (const campo of form.elements) {
            const d = campo.dataset;
            if (!d || !(d.igualA || d.diferenteDe || d.naoMaiorQue || d.exigidoSe || d.dispensadoSe)) { continue; }
            const outro = nome => doForm(campo, nome)?.value ?? '';
            const condicao = texto => { const [nome, valor] = texto.split('='); return outro(nome) === valor; };
            const errado = (d.igualA && campo.value !== outro(d.igualA))
                || (d.diferenteDe && campo.value && campo.value === outro(d.diferenteDe))
                || (d.naoMaiorQue && campo.value && outro(d.naoMaiorQue) && Number(campo.value) > Number(outro(d.naoMaiorQue)))
                || (d.exigidoSe && condicao(d.exigidoSe) && !campo.value.trim())
                || (d.dispensadoSe && !condicao(d.dispensadoSe) && !campo.value.trim());
            campo.setCustomValidity(errado ? d.mensagem || 'Confira este campo.' : '');
        }
    }

    function mensagem(campo) {
        const v = campo.validity;
        if (v.valueMissing) { return campo.tagName === 'SELECT' ? 'Escolha uma opção.' : 'Preencha este campo.'; }
        if (v.badInput) { return 'Digite só números.'; }
        if (v.typeMismatch) {
            return campo.type === 'email' ? 'Digite um e-mail válido, como nome@empresa.com.br.' : 'Digite um endereço completo, começando com https://';
        }
        if (v.tooShort) { return `Use pelo menos ${campo.minLength} caracteres.`; }
        if (v.tooLong) { return `Use no máximo ${campo.maxLength} caracteres.`; }
        if (v.rangeUnderflow) { return `O menor valor aceito é ${numero(campo.min)}.`; }
        if (v.rangeOverflow) { return `O maior valor aceito é ${numero(campo.max)}.`; }
        if (v.stepMismatch) {
            const casas = (campo.step.split('.')[1] || '').length;
            return casas ? `Use no máximo ${casas} casas decimais.` : 'Use um número inteiro.';
        }
        if (v.patternMismatch) { return campo.title || 'O formato não é o esperado.'; }
        return campo.validationMessage;
    }

    const avisos = new WeakMap();

    function limpar(campo) {
        avisos.get(campo)?.remove();
        avisos.delete(campo);
        campo.classList.remove('is-invalid');
        campo.removeAttribute('aria-invalid');
    }

    function avisar(campo) {
        const texto = mensagem(campo);
        const aviso = avisos.get(campo) || document.createElement('div');
        aviso.className = 'text-danger small mt-1';
        aviso.setAttribute('role', 'alert');
        if (campo.getClientRects().length) {
            aviso.textContent = texto;
            (campo.closest('.input-group') || campo).after(aviso);
        } else {                                       // campo fora da vista: o aviso vai para o alto do formulário
            aviso.textContent = `${campo.labels?.[0]?.textContent.trim() || campo.name}: ${texto}`;
            campo.form?.prepend(aviso);
        }
        avisos.set(campo, aviso);
        campo.classList.add('is-invalid');
        campo.setAttribute('aria-invalid', 'true');
    }

    // O clique vem antes da conferência do navegador, inclusive quando o envio é pela tecla Enter
    document.addEventListener('click', evento => {
        const botao = enviaForm(evento.target);
        if (botao?.form && botao.type === 'submit') { conferirRegras(botao.form); }
    }, true);

    let focando = false;
    document.addEventListener('invalid', evento => {
        evento.preventDefault();                       // troca o balão do navegador pelo aviso na página
        avisar(evento.target);
        if (!focando) {
            focando = true;
            evento.target.focus();
            queueMicrotask(() => { focando = false; });
        }
    }, true);

    const reavaliar = evento => {
        const campo = evento.target;
        if (!campo.form || !campo.validity) { return; }
        conferirRegras(campo.form);
        for (const outro of campo.form.elements) {
            if (outro.classList?.contains('is-invalid') && (outro === campo || avisos.has(outro)) && outro.validity.valid) { limpar(outro); }
        }
    };
    document.addEventListener('input', reavaliar);
    document.addEventListener('change', reavaliar);

    // Erro que voltou do servidor: leva a pessoa ao primeiro campo
    const irAoErro = () => document.querySelector('form [aria-invalid="true"]:not([type="hidden"])')?.focus();
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', irAoErro); } else { irAoErro(); }
})();
