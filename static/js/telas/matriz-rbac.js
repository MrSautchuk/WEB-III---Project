/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        const toggleUrl = dados.url;

        const toastEl = document.getElementById('toastRbacFeedback');
        const toastFeedback = new bootstrap.Toast(toastEl, { delay: 3500 });
        const toastTexto = document.getElementById('toastTexto');
        const toastSpinner = document.getElementById('toastSpinner');

        function exibirToast(tipo, mensagem, processando = false) {
            toastEl.className = 'toast align-items-center border-0 shadow';
            if (tipo === 'success') {
                toastEl.classList.add('bg-success', 'text-white');
            } else if (tipo === 'danger') {
                toastEl.classList.add('bg-danger', 'text-white');
            } else {
                toastEl.classList.add('bg-body', 'text-body');
            }

            if (processando) {
                toastSpinner.classList.remove('d-none');
            } else {
                toastSpinner.classList.add('d-none');
            }

            toastTexto.textContent = mensagem;
            toastFeedback.show();
        }

        // 1. ALTERNÂNCIA DINÂMICA DOS SWITCHES VIA FETCH POST
        document.querySelectorAll('.rbac-toggle').forEach(function (toggle) {
            toggle.addEventListener('change', async function (event) {
                const input = event.target;
                const funcionalidade = input.getAttribute('data-funcionalidade');
                const papel = input.getAttribute('data-papel');
                const concedido = input.checked;

                // Desabilita temporariamente enquanto processa
                input.disabled = true;
                exibirToast('info', `Atualizando ${funcionalidade} para ${papel}...`, true);

                try {
                    const response = await fetch(toggleUrl, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrftoken,
                            'X-Requested-With': 'XMLHttpRequest'
                        },
                        body: JSON.stringify({
                            funcionalidade: funcionalidade,
                            papel: papel,
                            concedido: concedido
                        })
                    });

                    const data = await response.json();

                    if (response.ok && data.sucesso) {
                        exibirToast('success', `✓ Permissão de ${papel} salva com sucesso!`);
                    } else {
                        // Reverte o estado do switch em caso de erro
                        input.checked = !concedido;
                        exibirToast('danger', `Erro: ${data.erro || 'Não foi possível salvar a alteração.'}`);
                    }
                } catch (err) {
                    input.checked = !concedido;
                    exibirToast('danger', 'Erro de comunicação ao salvar no servidor.');
                } finally {
                    // Reabilita o switch (exceto se for bloqueado nativo)
                    input.disabled = false;
                }
            });
        });

        // 2. BUSCA / FILTRO DINÂMICO EM TEMPO REAL
        const filtroInput = document.getElementById('filtroMatriz');
        const btnLimpar = document.getElementById('btnLimparFiltro');
        const btnRestaurar = document.getElementById('btnRestaurarFiltro');
        const linhas = document.querySelectorAll('.funcionalidade-linha');
        const blocosModulos = document.querySelectorAll('.modulo-bloco');
        const semResultados = document.getElementById('mensagemSemResultados');

        function aplicarFiltro() {
            const termo = filtroInput.value.trim().toLowerCase();
            let totalVisiveis = 0;

            blocosModulos.forEach(function (bloco) {
                let visiveisNoBloco = 0;
                const linhasBloco = bloco.querySelectorAll('.funcionalidade-linha');

                linhasBloco.forEach(function (linha) {
                    const nome = linha.getAttribute('data-nome') || '';
                    const codigo = linha.getAttribute('data-codigo') || '';
                    const desc = linha.getAttribute('data-descricao') || '';
                    const mod = linha.getAttribute('data-modulo') || '';

                    if (!termo || nome.includes(termo) || codigo.includes(termo) || desc.includes(termo) || mod.includes(termo)) {
                        linha.classList.remove('d-none');
                        visiveisNoBloco++;
                        totalVisiveis++;
                    } else {
                        linha.classList.add('d-none');
                    }
                });

                if (visiveisNoBloco > 0) {
                    bloco.classList.remove('d-none');
                } else {
                    bloco.classList.add('d-none');
                }
            });

            if (totalVisiveis === 0) {
                semResultados.classList.remove('d-none');
            } else {
                semResultados.classList.add('d-none');
            }
        }

        filtroInput.addEventListener('input', aplicarFiltro);

        function limparFiltro() {
            filtroInput.value = '';
            aplicarFiltro();
            filtroInput.focus();
        }

        if (btnLimpar) btnLimpar.addEventListener('click', limparFiltro);
        if (btnRestaurar) btnRestaurar.addEventListener('click', limparFiltro);

        // 3. EXPANDIR / RECOLHER TODOS OS ACORDEÕES
        const btnExpandir = document.getElementById('btnExpandirTodos');
        const btnRecolher = document.getElementById('btnRecolherTodos');

        if (btnExpandir) {
            btnExpandir.addEventListener('click', function () {
                document.querySelectorAll('.accordion .collapse').forEach(function (el) {
                    const bsCollapse = bootstrap.Collapse.getOrCreateInstance(el, { toggle: false });
                    bsCollapse.show();
                });
            });
        }

        if (btnRecolher) {
            btnRecolher.addEventListener('click', function () {
                document.querySelectorAll('.accordion .collapse').forEach(function (el) {
                    const bsCollapse = bootstrap.Collapse.getOrCreateInstance(el, { toggle: false });
                    bsCollapse.hide();
                });
            });
        }

        // Inicialização de tooltips do Bootstrap
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.forEach(function (tooltipTriggerEl) {
            new bootstrap.Tooltip(tooltipTriggerEl);
        });
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
