/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;

        const formEstoque = document.getElementById('formTesteEstoque');
        const btnExecutarEstoque = document.getElementById('btnExecutarEstoque');
        const placeholderEstoque = document.getElementById('placeholderEstoque');
        const loadingEstoque = document.getElementById('loadingEstoque');
        const dadosResultadoEstoque = document.getElementById('dadosResultadoEstoque');
        const badgeStatusEstoque = document.getElementById('badgeStatusEstoque');
        const inputTempoTrava = document.getElementById('inputTempoTrava');
        const labelTravaMs = document.getElementById('labelTravaMs');
        const linkAuditoria = document.getElementById('linkAuditoriaProduto');

        if (inputTempoTrava && labelTravaMs) {
            inputTempoTrava.addEventListener('input', function() {
                labelTravaMs.textContent = (this.value || 0) + ' ms';
            });
        }

        if (formEstoque) {
            formEstoque.addEventListener('submit', async function(e) {
                e.preventDefault();

                const produtoId = document.getElementById('selectProduto').value;
                const qtd1 = parseInt(document.getElementById('inputQtd1').value, 10);
                const qtd2 = parseInt(document.getElementById('inputQtd2').value, 10);
                const qtd3 = parseInt(document.getElementById('inputQtd3').value, 10);
                const tempoTravaMs = parseInt(inputTempoTrava.value, 10) || 0;

                if (isNaN(qtd1) || isNaN(qtd2) || isNaN(qtd3) || qtd1 <= 0 || qtd2 <= 0 || qtd3 <= 0) {
                    alert('É obrigatório preencher as três requisições com quantidades maiores que zero.');
                    return;
                }

                if (tempoTravaMs < 0 || tempoTravaMs > 10000) {
                    alert('O tempo de trava deve estar estritamente entre 0 e 10.000 ms.');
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
                            produto_id: produtoId,
                            qtd1: qtd1,
                            qtd2: qtd2,
                            qtd3: qtd3,
                            tempo_trava_ms: tempoTravaMs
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
                    document.getElementById('resEstoqueInicioGlobal').textContent = data.tempo_inicio_formatado || '-';
                    document.getElementById('resEstoqueFimGlobal').textContent = data.tempo_fim_formatado || '-';

                    // Thread 1
                    document.getElementById('resEstoqueT1Status').textContent = data.thread1.status;
                    document.getElementById('resEstoqueT1Qtd').textContent = '-' + data.thread1.qtd_deduzida + ' un.';
                    document.getElementById('resEstoqueT1Espera').textContent = data.thread1.espera_trava_ms + ' ms';
                    document.getElementById('resEstoqueT1Retencao').textContent = data.thread1.retencao_escrita_ms + ' ms';
                    document.getElementById('resEstoqueT1Duracao').textContent = data.thread1.duracao_total_ms + ' ms';
                    document.getElementById('resEstoqueT1TsReq').textContent = data.thread1.timestamp_inicio_req_formatado || '-';
                    document.getElementById('resEstoqueT1TsLock').textContent = data.thread1.timestamp_lock_adquirido_formatado || '-';
                    document.getElementById('resEstoqueT1TsFim').textContent = data.thread1.timestamp_fim_formatado || '-';

                    // Thread 2
                    document.getElementById('resEstoqueT2Status').textContent = data.thread2.status;
                    document.getElementById('resEstoqueT2Qtd').textContent = '-' + data.thread2.qtd_deduzida + ' un.';
                    document.getElementById('resEstoqueT2Espera').textContent = data.thread2.espera_trava_ms + ' ms';
                    document.getElementById('resEstoqueT2Retencao').textContent = data.thread2.retencao_escrita_ms + ' ms';
                    document.getElementById('resEstoqueT2Duracao').textContent = data.thread2.duracao_total_ms + ' ms';
                    document.getElementById('resEstoqueT2TsReq').textContent = data.thread2.timestamp_inicio_req_formatado || '-';
                    document.getElementById('resEstoqueT2TsLock').textContent = data.thread2.timestamp_lock_adquirido_formatado || '-';
                    document.getElementById('resEstoqueT2TsFim').textContent = data.thread2.timestamp_fim_formatado || '-';

                    // Thread 3
                    document.getElementById('resEstoqueT3Status').textContent = data.thread3.status;
                    document.getElementById('resEstoqueT3Qtd').textContent = '-' + data.thread3.qtd_deduzida + ' un.';
                    document.getElementById('resEstoqueT3Espera').textContent = data.thread3.espera_trava_ms + ' ms';
                    document.getElementById('resEstoqueT3Retencao').textContent = data.thread3.retencao_escrita_ms + ' ms';
                    document.getElementById('resEstoqueT3Duracao').textContent = data.thread3.duracao_total_ms + ' ms';
                    document.getElementById('resEstoqueT3TsReq').textContent = data.thread3.timestamp_inicio_req_formatado || '-';
                    document.getElementById('resEstoqueT3TsLock').textContent = data.thread3.timestamp_lock_adquirido_formatado || '-';
                    document.getElementById('resEstoqueT3TsFim').textContent = data.thread3.timestamp_fim_formatado || '-';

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

                    // Link para auditoria do produto
                    if (linkAuditoria) {
                        linkAuditoria.href = `/produtos/${produtoId}/`;
                    }

                    // Atualiza o option selecionado no select com o novo saldo
                    const optionSelected = document.getElementById('selectProduto').querySelector(`option[value="${produtoId}"]`);
                    if (optionSelected) {
                        optionSelected.textContent = `${data.produto.nome} (SKU: ${data.produto.sku}) — Saldo: ${data.saldo_final} un.`;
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
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
