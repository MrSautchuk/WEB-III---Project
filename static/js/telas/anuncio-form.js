/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const prefix = dados.prefixo;
        const totalFormsInput = document.getElementById('id_' + prefix + '-TOTAL_FORMS');
        const tbody = document.getElementById('composicao-tbody');
        const emptyRowTbody = document.getElementById('empty-form-row');
        const btnAdd = document.getElementById('btn-adicionar-produto');
        const badgeContainer = document.getElementById('live-composition-badge');
        const resumoTotal = document.getElementById('total-linhas-ativas');
        const contaSelect = document.getElementById('id_conta');

        const contasLojasMap = JSON.parse(document.getElementById('dados-contas-lojas')?.textContent || '{}');
        const produtosPorLojaMap = JSON.parse(document.getElementById('dados-produtos-lojas')?.textContent || '{}');

        function getSelectedLojaId() {
            if (!contaSelect) return null;
            const contaVal = contaSelect.value;
            return contasLojasMap[contaVal] || null;
        }

        function rebindProductSelect(selectElement, keepCurrentValue = true) {
            const lojaId = getSelectedLojaId();
            if (!lojaId || !produtosPorLojaMap[lojaId]) return;

            const currentVal = selectElement.value;
            const produtos = produtosPorLojaMap[lojaId];

            selectElement.innerHTML = '<option value="">Selecione um produto físico do catálogo...</option>';
            produtos.forEach(p => {
                const opt = document.createElement('option');
                opt.value = p.id;
                opt.textContent = p.label;
                selectElement.appendChild(opt);
            });

            if (keepCurrentValue && produtos.some(p => String(p.id) === String(currentVal))) {
                selectElement.value = currentVal;
            } else {
                selectElement.value = '';
            }
        }

        // Se o operador alterar a conta (em criação ou se DEV alterar), re-filtra todos os produtos
        if (contaSelect) {
            contaSelect.addEventListener('change', function() {
                tbody.querySelectorAll('.select-item-produto').forEach(sel => {
                    rebindProductSelect(sel, false);
                });
                const emptySelect = emptyRowTbody.querySelector('.select-item-produto');
                if (emptySelect) {
                    rebindProductSelect(emptySelect, false);
                }
                updateBadgeAndSummary();
            });
        }

        function updateBadgeAndSummary() {
            const rows = Array.from(tbody.querySelectorAll('.composicao-row'));
            const activeRows = rows.filter(r => !r.classList.contains('marked-for-delete'));

            let validItems = [];
            activeRows.forEach(row => {
                const select = row.querySelector('.select-item-produto');
                const qtdInput = row.querySelector('.input-item-qtd');
                const prodVal = select ? select.value : null;
                const qtdVal = qtdInput ? parseInt(qtdInput.value, 10) || 1 : 1;
                if (prodVal) {
                    validItems.push({ prod: prodVal, qtd: qtdVal });
                }
            });

            resumoTotal.textContent = validItems.length;

            if (validItems.length === 0) {
                badgeContainer.innerHTML = '<span class="badge bg-warning text-dark"><i class="bi bi-exclamation-triangle me-1"></i> Sem Vínculo Físico</span>';
            } else if (validItems.length === 1) {
                const first = validItems[0];
                if (first.qtd > 1) {
                    badgeContainer.innerHTML = '<span class="badge bg-primary text-white"><i class="bi bi-boxes me-1"></i> Kit Homogêneo (' + first.qtd + 'x)</span>';
                } else {
                    badgeContainer.innerHTML = '<span class="badge bg-info text-dark"><i class="bi bi-box me-1"></i> Item Simples (1x)</span>';
                }
            } else {
                badgeContainer.innerHTML = '<span class="badge bg-success text-white"><i class="bi bi-collection me-1"></i> Combo Multi-Produto (' + validItems.length + ' produtos)</span>';
            }
        }

        // Botão Adicionar Linha
        btnAdd.addEventListener('click', function() {
            const formIndex = parseInt(totalFormsInput.value, 10);
            let templateHtml = emptyRowTbody.innerHTML;
            templateHtml = templateHtml.replace(/__prefix__/g, formIndex);

            const tempContainer = document.createElement('tbody');
            tempContainer.innerHTML = templateHtml;
            const newRow = tempContainer.querySelector('.composicao-row');

            // Se houver loja selecionada, re-filtra o select da nova linha
            const newSelect = newRow.querySelector('.select-item-produto');
            if (newSelect && getSelectedLojaId()) {
                rebindProductSelect(newSelect, false);
            }

            tbody.appendChild(newRow);
            totalFormsInput.value = formIndex + 1;

            attachRowEvents(newRow);
            updateBadgeAndSummary();
        });

        // Eventos de Deleção e Alteração
        function attachRowEvents(row) {
            const btnDelete = row.querySelector('.btn-remover-linha');
            const deleteCheckbox = row.querySelector('input[type="checkbox"][name$="-DELETE"]');
            const selectProd = row.querySelector('.select-item-produto');
            const qtdInput = row.querySelector('.input-item-qtd');

            if (btnDelete) {
                btnDelete.addEventListener('click', function() {
                    if (deleteCheckbox) {
                        deleteCheckbox.checked = true;
                        selectProd.disabled = qtdInput.disabled = true;     // linha removida não trava o envio
                        row.classList.add('marked-for-delete');
                        row.style.display = 'none';
                    } else {
                        row.remove();
                    }
                    updateBadgeAndSummary();
                });
            }

            if (selectProd) {
                selectProd.addEventListener('change', updateBadgeAndSummary);
            }
            if (qtdInput) {
                qtdInput.addEventListener('input', updateBadgeAndSummary);
            }
        }

        // Inicializa template vazio com os produtos da loja atual
        const emptySelect = emptyRowTbody.querySelector('.select-item-produto');
        if (emptySelect && getSelectedLojaId()) {
            rebindProductSelect(emptySelect, false);
        }

        // Inicializa linhas existentes
        tbody.querySelectorAll('.composicao-row').forEach(row => {
            attachRowEvents(row);
        });

        updateBadgeAndSummary();
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
