/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        const slider = document.getElementById('desconto_slider');
        const inputDesc = document.getElementById('desconto_pct');
        const labelDesc = document.getElementById('label-desconto');
        const btnCalcular = document.getElementById('btn-calcular');

        slider.addEventListener('input', function() {
            inputDesc.value = this.value;
            labelDesc.textContent = this.value + '%';
        });

        inputDesc.addEventListener('input', function() {
            slider.value = this.value;
            labelDesc.textContent = this.value + '%';
        });

        btnCalcular.addEventListener('click', function() {
            const produtoId = document.getElementById('produto_id').value;
            if (!produtoId) {
                alert('Por favor, selecione um produto.');
                return;
            }

            const payload = {
                produto_id: produtoId,
                canal: document.getElementById('canal').value,
                desconto_pct: inputDesc.value,
                volume_mensal: document.getElementById('volume_mensal').value || 100
            };

            fetch(dados.url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                },
                body: JSON.stringify(payload)
            })
            .then(response => response.json())
            .then(data => {
                if (data.erro) {
                    alert(data.erro);
                    return;
                }

                document.getElementById('resultado-placeholder').classList.add('d-none');
                document.getElementById('resultado-painel').classList.remove('d-none');

                // Preenche Cenário Original
                const orig = data.cenario_original;
                document.getElementById('orig-preco').textContent = 'R$ ' + orig.preco.toFixed(2);
                document.getElementById('orig-cvu').textContent = 'R$ ' + data.cvu.toFixed(2);
                document.getElementById('orig-frete').textContent = 'R$ ' + orig.frete.toFixed(2);
                document.getElementById('orig-comissao').textContent = 'R$ ' + (orig.comissao + orig.imposto).toFixed(2);
                document.getElementById('orig-mcu').textContent = 'R$ ' + orig.mcu.toFixed(2);
                document.getElementById('orig-ml').textContent = orig.margem_liquida_pct.toFixed(1) + '%';

                // Preenche Cenário Promocional
                const promo = data.cenario_promocional;
                document.getElementById('promo-preco').textContent = 'R$ ' + promo.preco.toFixed(2);
                document.getElementById('promo-cvu').textContent = 'R$ ' + data.cvu.toFixed(2);
                document.getElementById('promo-frete').textContent = 'R$ ' + promo.frete.toFixed(2);
                document.getElementById('promo-comissao').textContent = 'R$ ' + (promo.comissao + promo.imposto).toFixed(2);
                document.getElementById('promo-mcu').textContent = 'R$ ' + promo.mcu.toFixed(2);
                document.getElementById('promo-ml').textContent = promo.margem_liquida_pct.toFixed(1) + '%';

                // Estilização do badge de margem promocional
                const elPromoMl = document.getElementById('promo-ml');
                if (promo.mcu <= 0) {
                    elPromoMl.className = 'badge bg-danger font-monospace fs-6';
                } else if (promo.margem_liquida_pct < 15) {
                    elPromoMl.className = 'badge bg-warning text-dark font-monospace fs-6';
                } else {
                    elPromoMl.className = 'badge bg-success font-monospace fs-6';
                }

                // Status Card
                const statusCard = document.getElementById('status-card');
                const badgeStatus = document.getElementById('badge-status');
                const tituloStatus = document.getElementById('titulo-status');
                const msgDiag = document.getElementById('msg-diagnostico');
                msgDiag.textContent = data.mensagem_diagnostico;
                document.getElementById('desconto-maximo').textContent = data.desconto_maximo_suportavel_pct.toFixed(1) + '%';

                if (data.status_viabilidade === 'VIAVEL') {
                    statusCard.className = 'card shadow-sm mb-4 border-start border-4 border-success';
                    badgeStatus.className = 'badge bg-success px-3 py-2 fs-6';
                    badgeStatus.textContent = 'PROMOÇÃO VIÁVEL';
                    tituloStatus.textContent = 'Campanha Aprovada para Execução';
                } else if (data.status_viabilidade === 'ALERTA_ELASTICIDADE') {
                    statusCard.className = 'card shadow-sm mb-4 border-start border-4 border-warning';
                    badgeStatus.className = 'badge bg-warning text-dark px-3 py-2 fs-6';
                    badgeStatus.textContent = 'ALERTA DE ELASTICIDADE';
                    tituloStatus.textContent = 'Risco de Margem ou Volume Excessivo';
                } else {
                    statusCard.className = 'card shadow-sm mb-4 border-start border-4 border-danger';
                    badgeStatus.className = 'badge bg-danger px-3 py-2 fs-6';
                    badgeStatus.textContent = 'PREJUÍZO DIRETO';
                    tituloStatus.textContent = 'Campanha Inviável (Margem Negativa)';
                }

                // Elasticidade
                document.getElementById('vol-base').textContent = orig.volume_base + ' un.';
                if (promo.volume_meta) {
                    document.getElementById('vol-meta').textContent = promo.volume_meta + ' un.';
                    document.getElementById('vol-delta').textContent = '+' + promo.delta_volume_pct.toFixed(1) + '%';
                } else {
                    document.getElementById('vol-meta').textContent = 'Inalcançável';
                    document.getElementById('vol-delta').textContent = 'Prejuízo';
                }
            })
            .catch(err => {
                console.error(err);
                alert('Erro ao calcular simulação promocional.');
            });
        });
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
