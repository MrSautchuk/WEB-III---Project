/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        // Dicionário de canais e endpoints vindo do backend
        const canalRegistry = JSON.parse(document.getElementById('dados-canais').textContent);
        const baseUrl = window.location.protocol + '//' + window.location.host;
        const contaUuid = dados.uuid;

        function getRadioValue(name) {
            const checked = document.querySelector('input[name="' + name + '"]:checked');
            return checked ? checked.value : 'GLOBAL';
        }

        function atualizarVisibilidadeModo() {
            const modo = getRadioValue('tipo_aplicacao');
            const secaoGlobal = document.getElementById('secaoModoGlobal');
            const secaoIndividual = document.getElementById('secaoModoIndividual');

            if (modo === 'INDIVIDUAL') {
                secaoGlobal.style.display = 'none';
                secaoIndividual.style.display = 'block';
            } else {
                secaoGlobal.style.display = 'block';
                secaoIndividual.style.display = 'none';
            }
            atualizarCamposCanal();
        }

        function atualizarCamposCanal() {
            const canalSelect = document.getElementById('id_canal');
            if (!canalSelect) return;
            const canal = canalSelect.value.toLowerCase();
            const config = canalRegistry[canal] || canalRegistry[canalSelect.value] || {};

            // Rótulo Dev
            const devLabel = document.getElementById('canalDevLabel');
            if (devLabel) {
                devLabel.innerText = (config.nome || 'Canal') + ' Developers';
            }

            // Labels dinâmicos
            const labelId = document.getElementById('labelAppId');
            if (labelId) {
                labelId.innerText = (config.label_id || 'App ID (Client ID)') + ' *';
            }
            const labelSecret = document.getElementById('labelAppSecret');
            if (labelSecret) {
                labelSecret.innerText = (config.label_secret || 'Client Secret') + ' *';
            }

            // Redirect URI esperada
            const redirectDisplay = document.getElementById('redirectUriDisplay');
            if (redirectDisplay) {
                const callbackPath = config.callback_path || ('/marketplaces/' + canal + '/callback/');
                redirectDisplay.innerText = baseUrl + callbackPath;
            }

            // Mecanismo de notificação (HTTP vs QUEUE)
            const httpConfig = document.getElementById('webhookHttpConfig');
            const queueConfig = document.getElementById('webhookQueueConfig');
            const inputUrl = document.getElementById('inputWebhookUrl');

            if (config.mecanismo_notificacao === 'QUEUE_EVENT') {
                if (httpConfig) httpConfig.style.display = 'none';
                if (queueConfig) queueConfig.style.display = 'block';
            } else {
                if (httpConfig) httpConfig.style.display = 'block';
                if (queueConfig) queueConfig.style.display = 'none';

                if (inputUrl) {
                    const uuidPart = contaUuid ? (contaUuid + '/') : '<uuid_da_conta>/';
                    inputUrl.value = baseUrl + '/api/v1/webhooks/' + (config.canal_key || canal) + '/' + uuidPart;
                }
            }
        }

        function alternarVisibilidadeSenha(inputId, btn) {
            const input = document.getElementById(inputId);
            if (!input) return;
            const icon = btn.querySelector('i');
            if (input.type === 'password') {
                input.type = 'text';
                icon.className = 'bi bi-eye-slash';
            } else {
                input.type = 'password';
                icon.className = 'bi bi-eye';
            }
        }

        function copiarWebhookUrl() {
            const input = document.getElementById('inputWebhookUrl');
            if (!input) return;
            navigator.clipboard.writeText(input.value).then(() => {
                const btnTexto = document.getElementById('btnCopiarTexto');
                const original = btnTexto.innerText;
                btnTexto.innerText = 'Copiado!';
                setTimeout(() => {
                    btnTexto.innerText = original;
                }, 2000);
            }).catch(err => {
                input.select();
                document.execCommand('copy');
                const btnTexto = document.getElementById('btnCopiarTexto');
                btnTexto.innerText = 'Copiado!';
            });
        }

        document.querySelectorAll('[data-ver-senha]').forEach(b => b.addEventListener('click', () => alternarVisibilidadeSenha(b.dataset.verSenha, b)));
        document.getElementById('btnCopiarWebhook')?.addEventListener('click', copiarWebhookUrl);

        const radios = document.querySelectorAll('input[name="tipo_aplicacao"]');
        radios.forEach(r => r.addEventListener('change', atualizarVisibilidadeModo));

        const canalSelect = document.getElementById('id_canal');
        if (canalSelect) {
            canalSelect.addEventListener('change', atualizarCamposCanal);
        }

        atualizarVisibilidadeModo();
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
