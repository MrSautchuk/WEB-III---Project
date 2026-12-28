/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const dados = document.currentScript.dataset;
    const iniciar = () => {
        let segundos = 3;
        const el = document.getElementById('contador');
        const timer = setInterval(function() {
          segundos--;
          if (el) el.textContent = segundos;
          if (segundos <= 0) {
            clearInterval(timer);
          }
        }, 1000);

        setTimeout(function() {
          window.location.href = dados.url;
        }, 3000);
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
