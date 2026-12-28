# Temas: 10 modelos × 6 tons

Referência visual do Doc ① §11.5 a §11.12. A regra está lá; aqui ficam a imagem, os valores e o cálculo.

![Os 10 modelos nos 6 tons, com as quatro cores de cada um](temas-10x6.png)

**Para ver funcionando:** abra o `exemplo-dinamico.html` no navegador, com dois cliques. Ele aplica os 10 temas nos 6 tons e mostra o contraste de cada par. **A tela de escolha de todo projeto deve seguir este exemplo** (Doc ① §11.12, item 4).

**T01 Profissional** é o padrão. O **T10** tem paleta inicial própria, um azul vivo (Fundos `#5E7FBF`, Destaques `#2F7BFF`), e começa no tom **Escuro**. É só o ponto de partida: a pessoa muda as duas cores e o tom.

## 1. As quatro cores

| Cor | Onde aparece |
| :--- | :--- |
| **Fundos** (F) | Fundo da página e base dos cartões |
| **Destaques** (D) | Botões, links, foco e itens selecionados |
| **Escritas** (E) | Texto principal |
| **Barras** (B) | Menu, barra do topo e cabeçalhos de painel |

**Barras** é automática. Do Claro ao Tom 4, é o Destaque, escurecido se preciso até o texto branco ficar legível (7:1); no Tom 5 e no Escuro, é um tom discreto do mesmo matiz. Separar Barras de Destaques evita que uma cor boa para o menu precise servir também para links.

## 2. Os seis tons

| Tom | Fundo | Texto |
| :--- | :--- | :--- |
| Claro | O claro do modelo | Escuro |
| Tom 2 | 16% rumo ao escuro | Escuro |
| **Tom 3** (padrão) | 28% rumo ao escuro, com um pouco do Destaque | Escuro |
| Tom 4 | 38% rumo ao escuro, com um pouco do Destaque | Escuro |
| Tom 5 | O escuro do modelo, 25% rumo ao claro, com um pouco do Destaque | Claro |
| Escuro | O escuro do modelo | Claro |

## 3. Contraste

A medida é a razão da WCAG 2.1, de 1:1 (invisível) a 21:1 (preto no branco).

| Par | Mínimo | T09 Acessível |
| :--- | :-: | :-: |
| Texto principal e texto suave × fundo e cartão | 4,5:1 | 7:1 |
| Link, texto de botão, texto de barra e cores de estado | 4,5:1 | 4,5:1 |
| Destaques × Fundos (T10: 4,5:1) | 3:1 | 4,5:1 |
| Borda dos campos | 3:1 | 3:1 |
| Barras × Fundos (separação) | 1,5:1 | 1,5:1 |

O sistema calcula as demais cores e ajusta só a luminosidade até atingir o mínimo; o matiz não muda. No T10, o brilho que não passa não é aceito: vale o mais próximo que passa.

## 4. T10: o que a pessoa escolhe

| Cor | No T10 |
| :--- | :--- |
| **Fundos** | A pessoa escolhe cor e intensidade; o tom define o brilho |
| **Destaques** | A pessoa escolhe; só vale o brilho que atinge 4,5:1 sobre o fundo e o cartão |
| **Escritas** e **Barras** | Calculadas a partir da escolha e do tom |

`temas.py` (servidor) e `exemplo-dinamico.html` (prévia) usam o mesmo cálculo. Ao mudar um, mude o outro e compare.

## 5. Arquivos

| Arquivo | Uso |
| :--- | :--- |
| `temas.py` | Cálculo de referência, sem dependências. Copiar para `apps/site/temas.py` |
| `catalogo.py` | Gera a página da imagem acima. Rodar de novo quando `temas.py` mudar |
| `exemplo-dinamico.html` | Referência da tela de escolha. Temas prontos e paletas vêm de `temas.py`: atualizar com `python catalogo.py --exemplo` |
| `config-6-tons-tom3.png` | Exemplo de tela de escolha, capturado em outro projeto. A numeração é a mesma deste documento |
