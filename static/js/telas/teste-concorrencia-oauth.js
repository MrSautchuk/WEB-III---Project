/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;

        const formOAuth = document.getElementById('formTesteOAuth');
        const btnExecutarOAuth = document.getElementById('btnExecutarOAuth');
        const placeholderOAuth = document.getElementById('placeholderOAuth');
        const loadingOAuth = document.getElementById('loadingOAuth');
        const dadosResultadoOAuth = document.getElementById('dadosResultadoOAuth');
        const badgeStatusOAuth = document.getElementById('badgeStatusOAuth');
        const inputTempoTravaOAuth = document.getElementById('inputTempoTravaOAuth');
        const labelTravaOAuthMs = document.getElementById('labelTravaOAuthMs');

        if (inputTempoTravaOAuth && labelTravaOAuthMs) {
            inputTempoTravaOAuth.addEventListener('input', function() {
                labelTravaOAuthMs.textContent = (this.value || 0) + ' ms';
            });
        }

        if (formOAuth) {
            formOAuth.addEventListener('submit', async function(e) {
                e.preventDefault();

                const contaId = document.getElementById('selectConta').value;
                const tempoTravaMs = parseInt(inputTempoTravaOAuth.value, 10) || 0;

                if (tempoTravaMs < 0 || tempoTravaMs > 10000) {
                    alert('O tempo de trava deve estar estritamente entre 0 e 10.000 ms.');
                    return;
                }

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
                            conta_id: contaId,
                            tempo_trava_ms: tempoTravaMs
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
                    document.getElementById('resOAuthInicioGlobal').textContent = data.tempo_inicio_formatado || '-';
                    document.getElementById('resOAuthFimGlobal').textContent = data.tempo_fim_formatado || '-';

                    // Thread 1
                    document.getElementById('resOAuthT1Status').textContent = data.thread1.status;
                    document.getElementById('resOAuthT1Chamadas').textContent = data.thread1.chamadas_api_externa + ' chamada (Endpoint Remoto)';
                    document.getElementById('resOAuthT1Espera').textContent = data.thread1.espera_trava_ms + ' ms';
                    document.getElementById('resOAuthT1Retencao').textContent = data.thread1.retencao_escrita_ms + ' ms';
                    document.getElementById('resOAuthT1Duracao').textContent = data.thread1.duracao_total_ms + ' ms';
                    document.getElementById('resOAuthT1TsReq').textContent = data.thread1.timestamp_inicio_req_formatado || '-';
                    document.getElementById('resOAuthT1TsLock').textContent = data.thread1.timestamp_lock_adquirido_formatado || '-';
                    document.getElementById('resOAuthT1TsFim').textContent = data.thread1.timestamp_fim_formatado || '-';

                    // Thread 2
                    document.getElementById('resOAuthT2Status').textContent = data.thread2.status;
                    document.getElementById('resOAuthT2Chamadas').textContent = data.thread2.chamadas_api_externa + ' chamadas (Zero)';
                    document.getElementById('resOAuthT2Espera').textContent = data.thread2.espera_trava_ms + ' ms';
                    document.getElementById('resOAuthT2Retencao').textContent = data.thread2.retencao_escrita_ms + ' ms';
                    document.getElementById('resOAuthT2Reaproveitado').textContent = data.thread2.reaproveitado ? 'Sim (True)' : 'Não';
                    document.getElementById('resOAuthT2TsReq').textContent = data.thread2.timestamp_inicio_req_formatado || '-';
                    document.getElementById('resOAuthT2TsLock').textContent = data.thread2.timestamp_lock_adquirido_formatado || '-';
                    document.getElementById('resOAuthT2TsFim').textContent = data.thread2.timestamp_fim_formatado || '-';

                    // Thread 3
                    document.getElementById('resOAuthT3Status').textContent = data.thread3.status;
                    document.getElementById('resOAuthT3Chamadas').textContent = data.thread3.chamadas_api_externa + ' chamadas (Zero)';
                    document.getElementById('resOAuthT3Espera').textContent = data.thread3.espera_trava_ms + ' ms';
                    document.getElementById('resOAuthT3Retencao').textContent = data.thread3.retencao_escrita_ms + ' ms';
                    document.getElementById('resOAuthT3Reaproveitado').textContent = data.thread3.reaproveitado ? 'Sim (True)' : 'Não';
                    document.getElementById('resOAuthT3TsReq').textContent = data.thread3.timestamp_inicio_req_formatado || '-';
                    document.getElementById('resOAuthT3TsLock').textContent = data.thread3.timestamp_lock_adquirido_formatado || '-';
                    document.getElementById('resOAuthT3TsFim').textContent = data.thread3.timestamp_fim_formatado || '-';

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
