/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const form = document.getElementById('formBaixaEstoque') || document.querySelector('form');
        const btnAbrir = document.getElementById('btnAbrirModalBaixa');
        const inputQtd = document.getElementById('id_quantidade') || (form ? form.querySelector('[name="quantidade"]') : null);
        const selectTipo = document.getElementById('id_tipo_baixa') || (form ? form.querySelector('[name="tipo_baixa"]') : null);
        const inputJust = document.getElementById('id_justificativa') || (form ? form.querySelector('[name="justificativa"]') : null);
        const modalEl = document.getElementById('modalConfirmacaoBaixa');
        const modal = modalEl ? new bootstrap.Modal(modalEl) : null;
        const estoqueAtual = Number(dados.estoque);

        if (btnAbrir) {
            btnAbrir.addEventListener('click', function() {
                const valQtdRaw = inputQtd ? inputQtd.value.trim() : '';
                const valQtd = parseInt(valQtdRaw, 10);
                const textTipo = selectTipo && selectTipo.selectedIndex >= 0 ? selectTipo.options[selectTipo.selectedIndex].text : '';
                const valJust = inputJust ? inputJust.value.trim() : '';

                if (!form.reportValidity()) { return; }       // as regras vêm do formulário (validacao.js)
                const novoSaldo = estoqueAtual - valQtd;

                const elResumoQtd = document.getElementById('resumoQtdBaixa');
                const elResumoNovo = document.getElementById('resumoNovoEstoqueBaixa');
                const elResumoTipo = document.getElementById('resumoTipoBaixa');
                const elResumoJust = document.getElementById('resumoJustificativaBaixa');

                if (elResumoQtd) elResumoQtd.textContent = valQtd;
                if (elResumoNovo) elResumoNovo.textContent = novoSaldo + ' un.';
                if (elResumoTipo) elResumoTipo.textContent = textTipo || 'Não informado';
                if (elResumoJust) elResumoJust.textContent = valJust || 'Sem justificativa informada';

                if (modal) modal.show();
            });
        }

        const btnConfirmar = document.getElementById('btnConfirmarBaixaFinal');
        if (btnConfirmar && form) {
            btnConfirmar.addEventListener('click', function() {
                form.submit();
            });
        }
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
