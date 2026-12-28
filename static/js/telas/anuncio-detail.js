/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const iniciar = () => {
        const itensComposicao = JSON.parse(document.getElementById('dados-composicao').textContent);

        const modalExclusao = document.getElementById('modalConfirmarExclusaoComposicao');
        if (modalExclusao) {
            modalExclusao.addEventListener('show.bs.modal', function(event) {
                const button = event.relatedTarget;
                if (!button) return;

                const itemId = button.getAttribute('data-id');
                const itemNome = button.getAttribute('data-nome');
                const itemSku = button.getAttribute('data-sku');
                const itemQtd = button.getAttribute('data-quantidade');
                const deleteUrl = button.getAttribute('data-delete-url');

                // Atualiza o action do formulário
                const form = document.getElementById('formExcluirComposicao');
                form.action = deleteUrl;

                // Preenche dados do item a ser removido
                document.getElementById('modalPreviewItemNome').textContent = itemNome;
                document.getElementById('modalPreviewItemSku').textContent = itemSku;
                document.getElementById('modalPreviewItemQtd').textContent = itemQtd + 'x';

                // Filtra os itens que permanecerão intactos
                const itensRestantes = itensComposicao.filter(function(it) {
                    return it.id !== itemId;
                });

                const alertaUltimo = document.getElementById('alertaUltimoComponente');
                const secaoRestantes = document.getElementById('secaoItensRestantes');
                const tbody = document.getElementById('tabelaItensRestantesCorpo');

                tbody.innerHTML = '';

                if (itensRestantes.length === 0) {
                    alertaUltimo.classList.remove('d-none');
                    secaoRestantes.classList.add('d-none');
                } else {
                    alertaUltimo.classList.add('d-none');
                    secaoRestantes.classList.remove('d-none');

                    itensRestantes.forEach(function(it) {
                        const tr = document.createElement('tr');
                        [[it.nome, 'fw-semibold text-dark'], [it.sku, 'text-center font-monospace text-muted'],
                         [`${it.estoque} un.`, 'text-center', 'badge bg-light text-dark border'],
                         [`${it.quantidade}x`, 'text-center', 'badge bg-primary']].forEach(([texto, classe, selo]) => {
                            const celula = tr.insertCell();
                            celula.className = classe;
                            const alvo = selo ? celula.appendChild(document.createElement('span')) : celula;
                            if (selo) { alvo.className = selo; }
                            alvo.textContent = texto;       // nunca innerHTML: o nome vem do cadastro
                        });
                        tbody.appendChild(tr);
                    });
                }
            });
        }
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
