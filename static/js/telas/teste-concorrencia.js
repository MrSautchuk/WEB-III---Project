/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;

        // =========================================================================
        // EXECUÇÃO DO TESTE A: ESTOQUE (3 REQUISIÇÕES)
        // =========================================================================
        const formEstoque = document.getElementById('formTesteEstoque');
        const btnExecutarEstoque = document.getElementById('btnExecutarEstoque');
        const placeholderEstoque = document.getElementById('placeholderEstoque');
        const loadingEstoque = document.getElementById('loadingEstoque');
        const dadosResultadoEstoque = document.getElementById('dadosResultadoEstoque');
        const badgeStatusEstoque = document.getElementById('badgeStatusEstoque');

        if (formEstoque) {
            formEstoque.addEventListener('submit', async function(e) {
                e.preventDefault();

                const produtoId = document.getElementById('selectProduto').value;
                const qtd1 = parseInt(document.getElementById('inputQtd1').value, 10);
                const qtd2 = parseInt(document.getElementById('inputQtd2').value, 10);
                const qtd3 = parseInt(document.getElementById('inputQtd3').value, 10);

                if (isNaN(qtd1) || isNaN(qtd2) || isNaN(qtd3) || qtd1 <= 0 || qtd2 <= 0 || qtd3 <= 0) {
                    alert('É obrigatório preencher as três requisições com quantidades maiores que zero.');
                    return;
                }

                // Estado de carregamento
                btnExecutarEstoque.disabled = true;
                placeholderEstoque.classList.add('d-none');
                dadosResultadoEstoque.classList.add('d-none');
                loadingEstoque.classList.remove('d-none');
                badgeStatusEstoque.className = 'badge bg-warning text-dark';
                badgeStatusEstoque.textContent = 'Processando 3 Requisições...';

                try {
                    const response = await fetch(dados.url, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrftoken,
                        },
                        body: JSON.stringify({
                            acao: 'teste_estoque',
                            produto_id: produtoId,
                            qtd1: qtd1,
                            qtd2: qtd2,
                            qtd3: qtd3
                        })
                    });

                    const data = await response.json();

                    if (!response.ok || !data.sucesso) {
                        throw new Error(data.erro || 'Falha na execução do teste.');
                    }

                    // Preenchimento dos resultados gerais
                    document.getElementById('resEstoqueProdutoNome').textContent = data.produto.nome;
                    document.getElementById('resEstoqueProdutoSku').textContent = 'SKU: ' + data.produto.sku;
                    document.getElementById('resEstoqueSaldoInicial').textContent = data.saldo_inicial + ' un.';
                    document.getElementById('resEstoqueSaldoFinal').textContent = data.saldo_final + ' un.';
                    document.getElementById('resEstoqueTempoTotalBloqueio').textContent = data.tempo_total_bloqueio_tabela_ms + ' ms';

                    // Thread 1
                    document.getElementById('resEstoqueT1Status').textContent = data.thread1.status;
                    document.getElementById('resEstoqueT1Qtd').textContent = '-' + data.thread1.qtd_deduzida + ' un.';
                    document.getElementById('resEstoqueT1Espera').textContent = data.thread1.espera_trava_ms + ' ms';
                    document.getElementById('resEstoqueT1Retencao').textContent = data.thread1.retencao_escrita_ms + ' ms';
                    document.getElementById('resEstoqueT1Duracao').textContent = data.thread1.duracao_total_ms + ' ms';

                    // Thread 2
                    document.getElementById('resEstoqueT2Status').textContent = data.thread2.status;
                    document.getElementById('resEstoqueT2Qtd').textContent = '-' + data.thread2.qtd_deduzida + ' un.';
                    document.getElementById('resEstoqueT2Espera').textContent = data.thread2.espera_trava_ms + ' ms';
                    document.getElementById('resEstoqueT2Retencao').textContent = data.thread2.retencao_escrita_ms + ' ms';
                    document.getElementById('resEstoqueT2Duracao').textContent = data.thread2.duracao_total_ms + ' ms';

                    // Thread 3
                    document.getElementById('resEstoqueT3Status').textContent = data.thread3.status;
                    document.getElementById('resEstoqueT3Qtd').textContent = '-' + data.thread3.qtd_deduzida + ' un.';
                    document.getElementById('resEstoqueT3Espera').textContent = data.thread3.espera_trava_ms + ' ms';
                    document.getElementById('resEstoqueT3Retencao').textContent = data.thread3.retencao_escrita_ms + ' ms';
                    document.getElementById('resEstoqueT3Duracao').textContent = data.thread3.duracao_total_ms + ' ms';

                    // Progressão de saldos
                    if (data.progressao_saldos) {
                        document.getElementById('progEtapa1').textContent = 
                            `Saldo: ${data.saldo_inicial} - ${data.progressao_saldos.etapa1.qtd_acumulada} = ${data.progressao_saldos.etapa1.saldo_resultante} un.`;
                        document.getElementById('progEtapa2').textContent = 
                            `Saldo: ${data.saldo_inicial} - ${data.progressao_saldos.etapa2.qtd_acumulada} = ${data.progressao_saldos.etapa2.saldo_resultante} un.`;
                        document.getElementById('progEtapa3').textContent = 
                            `Saldo: ${data.saldo_inicial} - ${data.progressao_saldos.etapa3.qtd_acumulada} = ${data.progressao_saldos.etapa3.saldo_resultante} un.`;
                    }

                    // Fórmula da Prova
                    document.getElementById('txtProvaEstoqueFormula').innerHTML = 
                        `Saldo Inicial (${data.saldo_inicial}) - (Req1: ${data.qtd1} + Req2: ${data.qtd2} + Req3: ${data.qtd3} = ${data.total_deduzido} un.) = <strong>Saldo Final (${data.saldo_final} un.)</strong>`;

                    // Atualiza o select com o novo saldo para execuções subsequentes
                    const optionSelected = document.getElementById('selectProduto').querySelector(`option[value="${produtoId}"]`);
                    if (optionSelected) {
                        optionSelected.textContent = `${data.produto.nome} (SKU: ${data.produto.sku}) — Saldo Atual: ${data.saldo_final} un.`;
                    }

                    badgeStatusEstoque.className = 'badge bg-success';
                    badgeStatusEstoque.textContent = 'Concluído com Sucesso';
                    dadosResultadoEstoque.classList.remove('d-none');

                } catch (err) {
                    alert('Erro ao executar o teste de estoque: ' + err.message);
                    badgeStatusEstoque.className = 'badge bg-danger';
                    badgeStatusEstoque.textContent = 'Erro na Execução';
                    placeholderEstoque.classList.remove('d-none');
                } finally {
                    loadingEstoque.classList.add('d-none');
                    btnExecutarEstoque.disabled = false;
                }
            });
        }

        // =========================================================================
        // EXECUÇÃO DO TESTE B: OAUTH & DOUBLE-CHECKED LOCKING (3 REQUISIÇÕES)
        // =========================================================================
        const formOAuth = document.getElementById('formTesteOAuth');
        const btnExecutarOAuth = document.getElementById('btnExecutarOAuth');
        const placeholderOAuth = document.getElementById('placeholderOAuth');
        const loadingOAuth = document.getElementById('loadingOAuth');
        const dadosResultadoOAuth = document.getElementById('dadosResultadoOAuth');
        const badgeStatusOAuth = document.getElementById('badgeStatusOAuth');

        if (formOAuth) {
            formOAuth.addEventListener('submit', async function(e) {
                e.preventDefault();

                const contaId = document.getElementById('selectConta').value;

                // Estado de carregamento
                btnExecutarOAuth.disabled = true;
                placeholderOAuth.classList.add('d-none');
                dadosResultadoOAuth.classList.add('d-none');
                loadingOAuth.classList.remove('d-none');
                badgeStatusOAuth.className = 'badge bg-warning text-dark';
                badgeStatusOAuth.textContent = 'Executando 3 Requisições OAuth...';

                try {
                    const response = await fetch(dados.url, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrftoken,
                        },
                        body: JSON.stringify({
                            acao: 'teste_oauth',
                            conta_id: contaId
                        })
                    });

                    const data = await response.json();

                    if (!response.ok || !data.sucesso) {
                        throw new Error(data.erro || 'Falha na execução do teste OAuth.');
                    }

                    // Preenchimento dos resultados
                    document.getElementById('resOAuthContaApelido').textContent = data.conta.apelido;
                    document.getElementById('resOAuthContaCanal').textContent = data.conta.canal;
                    document.getElementById('resOAuthNovaExpiracao').textContent = data.nova_expiracao || 'Atualizado';
                    document.getElementById('resOAuthTempoTotalBloqueio').textContent = data.tempo_total_bloqueio_tabela_ms + ' ms';

                    // Thread 1
                    document.getElementById('resOAuthT1Status').textContent = data.thread1.status;
                    document.getElementById('resOAuthT1Chamadas').textContent = data.thread1.chamadas_api_externa + ' chamada (Endpoint Remoto)';
                    document.getElementById('resOAuthT1Espera').textContent = data.thread1.espera_trava_ms + ' ms';
                    document.getElementById('resOAuthT1Retencao').textContent = data.thread1.retencao_escrita_ms + ' ms';
                    document.getElementById('resOAuthT1Duracao').textContent = data.thread1.duracao_total_ms + ' ms';

                    // Thread 2
                    document.getElementById('resOAuthT2Status').textContent = data.thread2.status;
                    document.getElementById('resOAuthT2Chamadas').textContent = data.thread2.chamadas_api_externa + ' chamadas (Zero)';
                    document.getElementById('resOAuthT2Espera').textContent = data.thread2.espera_trava_ms + ' ms';
                    document.getElementById('resOAuthT2Retencao').textContent = data.thread2.retencao_escrita_ms + ' ms';
                    document.getElementById('resOAuthT2Reaproveitado').textContent = data.thread2.reaproveitado ? 'Sim (True)' : 'Não';

                    // Thread 3
                    document.getElementById('resOAuthT3Status').textContent = data.thread3.status;
                    document.getElementById('resOAuthT3Chamadas').textContent = data.thread3.chamadas_api_externa + ' chamadas (Zero)';
                    document.getElementById('resOAuthT3Espera').textContent = data.thread3.espera_trava_ms + ' ms';
                    document.getElementById('resOAuthT3Retencao').textContent = data.thread3.retencao_escrita_ms + ' ms';
                    document.getElementById('resOAuthT3Reaproveitado').textContent = data.thread3.reaproveitado ? 'Sim (True)' : 'Não';

                    // Prova
                    document.getElementById('txtProvaOAuthChamadas').innerHTML = 
                        `Total de Chamadas à API Externa do Marketplace: <strong>${data.total_chamadas_api} única chamada</strong> (Thread 1: 1 chamada | Thread 2: 0 chamadas | Thread 3: 0 chamadas)`;

                    badgeStatusOAuth.className = 'badge bg-success';
                    badgeStatusOAuth.textContent = 'Double-Checked Locking Validado (3 Reqs)';
                    dadosResultadoOAuth.classList.remove('d-none');

                } catch (err) {
                    alert('Erro ao executar o teste OAuth: ' + err.message);
                    badgeStatusOAuth.className = 'badge bg-danger';
                    badgeStatusOAuth.textContent = 'Erro na Execução';
                    placeholderOAuth.classList.remove('d-none');
                } finally {
                    loadingOAuth.classList.add('d-none');
                    btnExecutarOAuth.disabled = false;
                }
            });
        }
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
