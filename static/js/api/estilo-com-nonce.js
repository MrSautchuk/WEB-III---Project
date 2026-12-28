/* Os códigos foram gerados com auxilio de I.A. */
// O Redoc cria os próprios blocos de estilo; sem o nonce desta resposta, a CSP os bloqueia
(() => {
    const nonce = document.currentScript.nonce;
    const criar = document.createElement.bind(document);
    document.createElement = (nome, opcoes) => {
        const elemento = criar(nome, opcoes);
        if (String(nome).toLowerCase() === 'style') { elemento.nonce = nonce; }
        return elemento;
    };
})();
