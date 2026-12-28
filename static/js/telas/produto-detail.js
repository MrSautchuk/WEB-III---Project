/* Os códigos foram gerados com auxilio de I.A. */
(() => {
    const iniciar = () => {
        const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
        const tooltipList = [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));

        const selectAll = document.getElementById('selectAllAnuncios');
        if (selectAll) {
            selectAll.addEventListener('change', function() {
                document.querySelectorAll('.check-anuncio').forEach(cb => cb.checked = selectAll.checked);
            });
        }
    };
    // Na navegação sem recarregar, a página já está pronta quando este arquivo chega
    if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', iniciar); } else { iniciar(); }
})();
