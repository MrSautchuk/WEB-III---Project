# Módulo de Site, Temas e Visibilidade Pública (`apps/site`)

## 1. Responsabilidade e Objetivo
O módulo `site` implementa o motor de temas desacoplados, geração dinâmica e sanitizada de CSS, chaveamento de visibilidade pública na rota raiz `/` e páginas institucionais com rigorosa conformidade às diretrizes WCAG 2.1 e anti-enumeração de rotas (Doc ① §11 e §17.2).

## 2. Modelos e Escopo
- **`ConfigTema`:** guarda modelo (T01 a T10), tom, as duas cores do T10 (Fundos e Destaques), os eixos de estilo e a versão do `/tema.css`.
  - Escopo: possui `loja` opcional (nulo representa o tema geral). Vale a loja do perfil da pessoa, depois o geral, depois o padrão do projeto (T10 azul no Escuro, ADR 024).
  - As demais cores são calculadas em `temas.py`, já com o contraste mínimo. Só entram valores `#RRGGBB`, contra CSS injetado.
- **Tela Aparência (`/aparencia/`):** escolha com prévia ao vivo; exige `site.tema_editar`. A prévia usa `static/js/tema-calculo.js`, que espelha `temas.py`: ao mudar um, mude o outro (há teste).
- **Claro/Escuro (`/tema/iluminacao/`):** preferência de cada pessoa, em sessão e cookie.
- **`ConfigSite`:** Controla a flag `visibilidade_publica`.
  - Escopo: possui `loja` opcional (nulo representa escopo global).

## 3. Visibilidade Pública e Chaveamento da Rota Raiz (Doc ① §11.1)
- **Rota `/`:**
  - Usuário autenticado: navega diretamente para o Dashboard principal da aplicação.
  - Usuário anônimo + Visibilidade Ativa: renderiza Landing Page com botão destacado para Login.
  - Usuário anônimo + Visibilidade Desativada: renderiza a tela de Login diretamente.
- **Política Anti-Enumeração (§17.2):** Páginas públicas controláveis (`/apresentacao/`) respondem obrigatoriamente **`HTTP 404`** para anônimos quando a visibilidade estiver desativada.

## 4. Context Processor Resiliente
- `apps.site.context_processors.tema`: injeta `tema`, `tema_versao`, `shell_template` e `menu_grupos`.
- **Garantia de tolerância a falhas:** jamais levanta exceção; caso ocorra indisponibilidade ou ausência de dados, retorna transparentemente o tema padrão do projeto.

## 5. Dependências
- `apps.core`
- `apps.accounts`
- `apps.tenancy`
