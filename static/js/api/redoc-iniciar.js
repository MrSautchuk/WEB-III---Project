/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const { url } = document.currentScript.dataset;
    const opcoes = JSON.parse(document.getElementById('redoc-opcoes').textContent);
    window.Redoc.init(url, opcoes, document.getElementById('redoc-container'));
})();
