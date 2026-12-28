/* Os códigos foram gerados com auxilio de I.A. */
document.addEventListener('alpine:init', () => {
    // Gaveta de filtros: abre e fecha sem ir ao servidor
    window.Alpine.data('gavetaFiltros', () => ({
        abertos: false,
        alternar() {
            this.abertos = !this.abertos;
        },
        get rotulo() {
            return this.abertos ? 'Ocultar Filtros' : 'Filtros Avançados';
        },
    }));
});
