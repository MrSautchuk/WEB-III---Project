/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const iniciar = () => {
        const form = document.getElementById('formAjusteEstoque') || document.querySelector('form');
        const btnAbrir = document.getElementById('btnAbrirModalAjuste');
        const inputNovo = document.getElementById('id_novo_estoque') || (form ? form.querySelector('[name="novo_estoque"]') : null);
        const selectTipo = document.getElementById('id_tipo_ajuste') || (form ? form.querySelector('[name="tipo_ajuste"]') : null);
        const inputJust = document.getElementById('id_justificativa') || (form ? form.querySelector('[name="justificativa"]') : null);
        const modalEl = document.getElementById('modalConfirmacaoAjuste');
        const modal = modalEl ? new bootstrap.Modal(modalEl) : null;

        if (btnAbrir) {
            btnAbrir.addEventListener('click', function() {
                const valNovoRaw = inputNovo ? inputNovo.value.trim() : '';
                const valNovoNum = parseInt(valNovoRaw, 10);
                const textTipo = selectTipo && selectTipo.selectedIndex >= 0 ? selectTipo.options[selectTipo.selectedIndex].text : '';
                const valJust = inputJust ? inputJust.value.trim() : '';

                if (valNovoRaw === '' || isNaN(valNovoNum) || valNovoNum < 0) {
                    alert('Por favor, informe o novo saldo de estoque.');
                    if (inputNovo) inputNovo.focus();
                    return;
                }

                const elResumoNovo = document.getElementById('resumoNovoEstoque');
                const elResumoTipo = document.getElementById('resumoTipoAjuste');
                const elResumoJust = document.getElementById('resumoJustificativa');

                if (elResumoNovo) elResumoNovo.textContent = valNovoNum;
                if (elResumoTipo) elResumoTipo.textContent = textTipo || 'Não informado';
                if (elResumoJust) elResumoJust.textContent = valJust || 'Sem justificativa informada';

                if (modal) modal.show();
            });
        }

        const btnConfirmar = document.getElementById('btnConfirmarAjusteFinal');
        if (btnConfirmar && form) {
            btnConfirmar.addEventListener('click', function() {
                form.submit();
            });
        }
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
