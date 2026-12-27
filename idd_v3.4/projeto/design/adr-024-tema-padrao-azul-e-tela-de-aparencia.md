# ADR 024 — Tema padrão azul no tom Escuro e escolha pela tela Aparência

> **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.

## 1. Contexto

O menu, o topo e o painel do FOKUS usavam azuis fixos, e só os botões seguiam o tema da loja: uma tela azul podia mostrar um botão verde. O menu aplicava o tema direto, sem prévia. Além disso, o tema era lido pela função geral de loja, que, com `TENANCY_MODE=single`, devolve a primeira loja a qualquer pessoa.

## 2. Decisão

1. **Tema padrão deste projeto:** T10 no tom Escuro, com Fundos `#5E7FBF` e Destaques `#2F7BFF`, o azul da identidade do FOKUS. Escritas e Barras são calculadas.
2. **Tudo segue o tema:** menu, topo, painel, tabelas, formulários e botões. As cores fixas do FOKUS deixam de existir, menos no logotipo, na página de apresentação e na tela de login.
3. **Loja do tema:** a do perfil da pessoa. Loja sem escolha usa o tema geral e, sem ele, o padrão acima. O `DEV` sem loja cuida do tema geral.
4. **Tema já escolhido é preservado**, inclusive na troca de lugar entre T01 e T05. O azul não substitui a escolha de nenhuma loja.
5. **Claro/Escuro é preferência de cada pessoa** e não altera o tema da loja. Aplicar um tema limpa a preferência de quem aplicou, para que ela veja o resultado.
6. **"Salvar" continua verde**, porque a cor indica confirmação (Doc ② §4.4). Não há quinta cor escolhida.

## 3. Alternativa Descartada

- **Usar o T07 SoftClean, o tema pronto mais próximo:** o Destaque é ciano, e o fundo é mais claro que o do FOKUS.
- **Manter as cores fixas do menu e do topo:** a tela continuaria com duas identidades ao mesmo tempo.
- **Aplicar o azul a todas as lojas:** apagaria escolhas já feitas.

## 4. Implementação

| Peça | Arquivo |
| :--- | :--- |
| Cálculo das cores | `apps/site/temas.py` |
| Padrão do projeto, eixos e `/tema.css` | `apps/site/utils_tema.py` |
| Escolha por loja | `apps/site/models.py` (`ConfigTema`) |
| Tela Aparência e preferência pessoal | `apps/site/views.py`, `templates/site/aparencia.html` |
| Prévia ao vivo | `static/js/tema-calculo.js`, `static/js/aparencia.js` |
| Troca de T01 e T05 nos dados | `apps/site/migrations/0002_tema_quatro_cores.py` |

Comprova-se em `apps/site/tests.py`.

## 5. Consequência

- **Ganho:** uma só identidade em todas as telas, com contraste conferido, e nenhuma loja vê ou altera o tema de outra.
- **Custo:** o cálculo do T10 existe em Python e em JavaScript. Um teste compara os dois quando há `node`.

**Commit:** `f545e40`.
