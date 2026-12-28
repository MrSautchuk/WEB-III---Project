# LNLN: identificador interno legível por pessoas

```
Versão: 1.0.2                                            26 de dezembro de 2026
Categoria: informativo, para estudo e uso interno
Estado: versão final
Autor: Oscar Neris (https://github.com/osnrjr)
Repositório: https://github.com/osnrjr/lnln
Licença: CC BY 4.0 (texto e figuras); MIT (código e vetores de teste); seção 17
```

> **Cópia local, reduzida ao uso com Python e Django.** O texto é o da versão 1.0.2, com estas mudanças: o nome do
> arquivo; os links do que não foi copiado, que levam ao [repositório original](https://github.com/osnrjr/lnln); e, em 27/12/2026, a resposta
> a código inválido (seção 10.5 e teste 4 da seção 14.2). O formato e o cálculo não mudaram. Veja o [`readme.md`](readme.md).

Traduzido para o inglês em [`LNLN.en.md`](https://github.com/osnrjr/lnln/blob/bb1b4c1/LNLN.en.md). Se os dois textos divergirem, vale este, em português.

## Resumo

Este documento tem fim **didático**. Ele usa um problema comum, o número sequencial exposto em telas,
links e APIs, para explicar IDOR e BOLA, e propõe um identificador que fica no **meio-termo** entre dois
extremos: o número sequencial, totalmente previsível, e o UUID, vasto demais para uma pessoa ler e ditar.

O **LNLN** tem 16 caracteres (19 com hífens), contra 32 de um UUID (36 com hífens), em quatro grupos de
quatro que alternam letra e número: `LNLN-LNLN-LNLN-LNLN` (exemplo: `Q9N5-S3F4-V6F3-Z3K5`). O primeiro grupo diz **o que** o código
identifica (`Q9`) e traz um **verificador** contra erros de digitação (`N5`). Os outros três são sorteados.

> **O LNLN não elimina IDOR nem BOLA.** A causa das duas falhas é a falta de autorização, e nenhum
> identificador a corrige, nem o UUID. O que um identificador sorteado faz é tirar do atacante a lista
> pronta: em vez de somar 1, ele precisa procurar num espaço grande. Essa procura fica **visível** e pode
> ser **contida**, desde que o sistema tenha o mínimo de observabilidade e de limite de requisições.

O LNLN é um **ID interno**: o código pelo qual as pessoas se referem a um registro. Não é endereço de página, login
nem permissão. A seção 1.4 diz onde usá-lo, e a seção 10 explica autenticação e autorização e traz o conjunto mínimo
exigido de quem o adota.

O tipo de cada classe e a parte sorteada de cada código partem de uma **chave própria do projeto**,
guardada no `.env`. Ela existe só para que projetos diferentes não repitam os mesmos tipos, e **não é
uma chave de segurança**. Um **registro de tipos** guarda o que já foi distribuído e impede que um tipo
sorteado pertença a duas classes.

## Sumário

1. [Propósito](#1-propósito)
2. [Por que 1.0.2](#2-por-que-102)
3. [Convenções](#3-convenções)
4. [Formato](#4-formato)
5. [Chave do projeto e registro de tipos](#5-chave-do-projeto-e-registro-de-tipos)
6. [Geração do identificador](#6-geração-do-identificador)
7. [Verificador](#7-verificador)
8. [Validação e detecção de erros](#8-validação-e-detecção-de-erros)
9. [Unicidade e colisões](#9-unicidade-e-colisões)
10. [IDOR e BOLA: o que o identificador faz e o que não faz](#10-idor-e-bola-o-que-o-identificador-faz-e-o-que-não-faz)
11. [Armazenamento, exibição e entrada](#11-armazenamento-exibição-e-entrada)
12. [Comparação com formatos conhecidos](#12-comparação-com-formatos-conhecidos)
13. [Versionamento](#13-versionamento)
14. [Implementações](#14-implementações)
15. [Referências](#15-referências)
16. [Uso de inteligência artificial](#16-uso-de-inteligência-artificial)
17. [Autor e licença](#17-autor-e-licença)

[Apêndice A: provas](#apêndice-a-provas) · [Apêndice B: adoção em um projeto](#apêndice-b-adoção-em-um-projeto) ·
[Apêndice C: o conjunto padrão de testes](#apêndice-c-o-conjunto-padrão-de-testes) · [Apêndice D: vetores de teste](#apêndice-d-vetores-de-teste)

---

## 1. Propósito

### 1.1 O problema que serve de aula

Um número sequencial é curto, mas entrega o próximo: quem recebe o pedido `1042` tenta o `1043`. Também
mostra quantos registros existem. Se o sistema não conferir a permissão, basta somar 1 para ler os dados
de outra pessoa, e um programa simples percorre a tabela inteira.

O número sequencial não é a falha. Com a autorização correta, o pedido `1043` é negado e nada vaza. O
problema é que ele **não deixa margem para erro**: uma única rota esquecida expõe tudo, na ordem, e cada
acesso parece uma consulta normal.

Um UUID tira a previsibilidade, mas tem 32 caracteres (36 com hífens), não diz o que identifica e não acusa
erro de digitação. É excelente entre máquinas e ruim ao telefone.

### 1.2 O meio-termo

| | Sequencial | **LNLN** | UUID v4 | UUID v7 |
| :-- | :-: | :-: | :-: | :-: |
| Caracteres exibidos | poucos | **16** (19 com hífens) | 32 (36 com hífens) | 32 (36 com hífens) |
| Bytes no banco | 4 ou 8 | **16** (8 como inteiro, opcional) | 16 | 16 |
| Parte sorteada | nenhuma | **47 bits** | 122 bits | até 74 bits |
| Descobrir um registro por tentativa | imediato | trabalhoso e visível | inviável | inviável |
| Leitura por pessoas | fácil | **média** | difícil | difícil |
| Mostra a quantidade de registros | sim | não | não | não |
| Mostra quando foi criado | a ordem | não | não | sim |
| Diz o que o código identifica | não | **sim** | não | não |
| Acusa erro de digitação | não | **sim** | não | não |
| **Elimina IDOR e BOLA** | **não** | **não** | **não** | **não** |

A última linha é a mais importante. O UUID também não corrige a falta de autorização: o que ele oferece é
um espaço de busca tão grande que procurar às cegas deixa de ser prático. O LNLN usa o mesmo princípio num
espaço **menor**, e por isso depende mais de limite de requisições e de observação. É o preço da leitura.

A leitura é **média**, e não fácil: 16 caracteres ainda são mais do que o número de um pedido. O que ajuda
é a divisão em quatro grupos curtos, a alternância fixa de letra e número, que resolve confusões como `O` e
`0`, e o verificador, que acusa o engano na hora.

### 1.3 Por que estudar e adotar

O LNLN é recomendado como **material de estudo** e como **ponto de partida minimamente aceitável** para
sistemas que hoje mostram números sequenciais:

- **ensina com um caso concreto:** previsibilidade, espaço de busca, autenticação e autorização aparecem
  num código que se lê em poucos minutos;
- **muda pouco no sistema:** a chave primária continua a mesma, e as pessoas passam a ver o LNLN no lugar do
  número (seção 11.2);
- **reduz o estrago de um esquecimento:** uma rota sem autorização continua sendo uma falha grave, mas
  deixa de ser uma lista aberta;
- **dá um sinal para observar:** quem procura códigos erra muito, e o erro aparece (seção 10.5);
- **continua utilizável por pessoas**, o que evita que alguém volte ao número sequencial por comodidade.

"Minimamente aceitável" vale para o conjunto da seção 10.6, e **não** para a troca do identificador
sozinha. Trocar o número pelo LNLN e parar aí deixa a falha onde estava, só mais difícil de achar.

### 1.4 Onde usar: ID interno, para pessoas

Cada identificador tem um lugar, conforme quem o lê:

| Identificador | Quem usa | Onde aparece |
| :-- | :-- | :-- |
| Chave sequencial | o banco | **em nenhum lugar** fora dele |
| UUID v4 | os programas | rotas, links internos e APIs: `/pedidos/<uuid>/` |
| **LNLN** | **as pessoas** | telas, recibos, atendimento e campo de busca |

Exemplo: o cliente dita `Q9N5-S3F4-V6F3-Z3K5` ao telefone, o atendente digita o código na busca, o sistema confere a
permissão do atendente e abre a página do pedido, cujo endereço leva o UUID.

- Rotas, links e APIs **DEVEM** identificar o registro por UUID v4. O LNLN **NÃO DEVE** aparecer no caminho nem nos
  parâmetros do endereço. Ninguém precisa ler um endereço, então ali vale mais o espaço de busca maior.
- A busca por LNLN **DEVE** enviá-lo no corpo da requisição, para que ele não fique em históricos e registros de acesso.
  O motivo é privacidade: não deixar à vista quem procurou o quê. Isso não protege o acesso ao registro.
- **Interno não quer dizer secreto.** O código circula em papel, mensagem e conversa. Por isso, todo campo que o recebe é
  uma entrada a proteger, com o conjunto da seção 10.6.

### 1.5 Objetivos e limites

**Objetivos**

- conscientizar sobre IDOR e BOLA e mostrar onde fica a correção de verdade;
- **ser lido, ditado e digitado por pessoas**: é o ganho principal, com grupos curtos, letra e número alternados e aviso de
  erro de digitação;
- não ser dedutível a partir de outro código, ao contrário do número sequencial;
- tornar a busca por tentativa trabalhosa e perceptível;
- evitar colisões recorrentes em bancos internos;
- não depender de linguagem, framework, banco ou projeto.

**Fora do objetivo**

- eliminar IDOR e BOLA (seção 10);
- servir de login, sessão, senha, token ou prova de posse;
- definir o sistema de permissões do projeto: este documento só exige que ele exista;
- substituir o UUID em rotas e APIs (seção 1.4);
- economizar espaço no banco: o LNLN é uma coluna a mais, ao lado do UUID (seção 11.1);
- ordenar por data: use um campo de data de criação;
- identificar bilhões de registros por tipo.

---

## 2. Por que 1.0.2

As versões 1.0.0 e 1.0.1 foram etapas internas de construção e não foram publicadas. A 1.0.2 é o
**ponto de partida** do padrão.

| Versão | O que estabeleceu |
| :-- | :-- |
| 1.0.0 | Código de 14 caracteres com tipo e verificador embutidos, de 2 números cada. |
| 1.0.1 | Mesmo cálculo, com a notação L (letra) e N (número) e a comparação com outros formatos. |
| **1.0.2** | 16 caracteres em quatro grupos iguais; tipo e verificador no primeiro; chave por projeto e registro de tipos. |

![Da construção à 1.0.2](imagens/02-evolucao.svg)

*Figura 1: o que mudou no desenho e no resultado.*

Cada escolha da 1.0.2 tem um motivo:

- **Par de letra e número, em vez de dois números.** São 234 combinações contra 81. Isso quase
  triplica os tipos e reduz a aceitação de códigos inventados de 1 em 81 para 1 em 234.
- **16 caracteres, em vez de 14.** Com 14, os novos pares deixariam só 0,7 trilhão de códigos por
  tipo (234⁵). Com 16, são 164,2 trilhões (234⁶).
- **Letra e número sempre alternados.** Trocar dois vizinhos quebra o formato, sem cálculo. Também
  nunca há duas letras seguidas, o que impede formar palavras.
- **Tipo e verificador no primeiro grupo.** O tipo é lido de imediato e permite filtrar pelo começo
  do código. Os outros três grupos ficam inteiramente sorteados, então os 4 últimos caracteres são
  uma boa referência curta. O IBAN usa a mesma ideia: país e 2 verificadores nos 4 primeiros
  caracteres.
- **Verificador de 2 caracteres, em vez de 4.** Com 4, sobrariam 0,7 trilhão de códigos por tipo. O
  ganho só apareceria onde não há consulta ao banco.
- **Chave por projeto.** Sem ela, todo projeto daria os mesmos tipos às mesmas classes (seção 5).

O custo são 2 caracteres a mais para digitar. Além disso, como os grupos são iguais, a posição não
percebe dois grupos trocados de lugar: esse erro fica só para o verificador.

---

## 3. Convenções

As palavras **DEVE**, **NÃO DEVE**, **DEVERIA**, **NÃO DEVERIA**, **RECOMENDADO** e **PODE**, em
negrito e maiúsculas, seguem o BCP 14 ([RFC 2119], [RFC 8174]).

| Termo | Definição |
| :-- | :-- |
| **L** | Letra maiúscula de `A` a `Z` (26 símbolos). |
| **N** | Número de `1` a `9` (9 símbolos). O `0` não existe, para não ser confundido com `O`. |
| **Par LN** | Uma letra seguida de um número: 234 combinações, de `A1` a `Z9`. |
| **Índice do par** | `9 × (letra − 1) + (número − 1)`, com A = 1: de 0 (`A1`) a 233 (`Z9`). Exemplo: em `Q9`, `Q` é a 17ª letra, e o índice é `9 × 16 + 8 = 152`. |
| **Classe** | O que o sistema identifica: uma entidade, um objeto, um modelo, uma tabela. |
| **Tipo** | O par LN que representa a classe (posições 1 e 2). |
| **Tipo sorteável** | Um dos 230 pares de `A1` a `Z5`, distribuídos por sorteio. |
| **Tipo reservado** | `Z6`, `Z7`, `Z8` ou `Z9`: fora do sorteio, usado quando o programador escolhe. Pode servir a várias classes. |
| **Verificador** | O par LN calculado a partir dos outros 14 caracteres (posições 3 e 4). |
| **Sorteados** | Os 12 caracteres restantes (posições 5 a 16). |
| **Dados** | O tipo e os sorteados, nessa ordem: 14 caracteres. |
| **Forma canônica** | Os 16 caracteres maiúsculos, sem hífen. |
| **Registro de tipos** | A tabela do projeto que liga cada classe ao tipo que ela recebeu. |
| **`‖`** | Junta dois textos, um depois do outro: `"A" ‖ "1"` dá `"A1"`. Não é o "ou" lógico. |
| **Chave do projeto** | 32 bytes sorteados uma vez por projeto, na variável `LNLN_CHAVE`. Não é uma chave de segurança. |

---

## 4. Formato

![Anatomia do LNLN](imagens/01-anatomia.svg)

*Figura 2: anatomia do identificador.*

| Posição | 1–2 | 3–4 | 5–16 |
| :-- | :-: | :-: | :-: |
| Papel | tipo | verificador | sorteados |
| Exemplo | `Q9` | `N5` | `S3F4V6F3Z3K5` |

Posição ímpar é sempre letra e posição par é sempre número. As confusões comuns (`O` e `0`, `I` e
`1`, `S` e `5`, `B` e `8`, `Z` e `2`) se resolvem pela posição.

A mesma regra em ABNF ([RFC 5234]), uma notação formal para descrever formatos. Nela, `6par` quer dizer seis pares seguidos, e
`%x41-5A` é a faixa de `A` a `Z` na tabela ASCII. Quem preferir pode ir direto à expressão regular, logo abaixo:

```abnf
canonico  = tipo verif 6par
exibicao  = tipo verif 3( "-" 2par )
tipo      = par            ; "Z6" a "Z9" são reservados (seção 5.5)
verif     = par            ; calculado; nunca "Z9"
par       = L N
L         = %x41-5A        ; A–Z
N         = %x31-39        ; 1–9
```

Expressão regular da forma canônica:

```
^([A-Z][1-9]){8}$
```

![Os 234 pares](imagens/03-pares-ln.svg)

*Figura 3: os pares de letra e número, com os quatro tipos reservados.*

---

## 5. Chave do projeto e registro de tipos

### 5.1 Para que serve a chave

O tipo é derivado do nome da classe. Sem algo próprio do projeto nessa conta, `pedido` receberia o
mesmo tipo em todo sistema que adotasse este documento. A chave é essa diferença: cada projeto passa a
ter os seus próprios tipos.

A geração dos códigos também passa pela chave (seção 6), mas isso não os torna mais imprevisíveis: a
imprevisibilidade vem só dos bytes sorteados pelo sistema operacional.

![Da chave ao código](imagens/04-chave-e-registro.svg)

*Figura 4: como a chave chega ao tipo e ao código. As duas linhas de tipos foram geradas com as
chaves públicas de teste.*

**A chave não é uma chave de segurança.** Ela não autentica, não autoriza, não assina e não cifra nada.
Nenhuma garantia deste documento depende de mantê-la em segredo:

| Garantia | De onde vem |
| :-- | :-- |
| Cada projeto tem a sua própria distribuição de tipos | **da chave** |
| Um tipo sorteado não pertence a duas classes | do registro de tipos (seção 5.4) |
| O próximo código é imprevisível | de 16 bytes sorteados pelo sistema operacional a cada código (seção 6) |
| Um código não representa duas coisas | das restrições de unicidade no banco (seção 9) |
| Só vê o registro quem pode | da autorização do sistema (seção 10) |

Quem conhecer a chave consegue calcular que tipo um nome de classe tende a receber. Não consegue prever
códigos, e o tipo já aparece em todo código emitido.

### 5.2 Regras da chave

- O projeto **DEVE** definir `LNLN_CHAVE` com 32 bytes de um gerador criptograficamente seguro,
  escritos como 64 dígitos hexadecimais, em maiúsculas ou minúsculas: `^[0-9A-Fa-f]{64}$`. Uma chave com
  espaço ou com qualquer outro caractere **DEVE** ser recusada.
- Cada projeto **DEVE** ter a sua chave e **NÃO DEVE** copiá-la de outro.
- Sem chave válida, o sorteio e a geração **DEVEM** falhar. **NÃO DEVE** existir valor padrão, porque
  ele faria todos os projetos repetirem os mesmos tipos.
- A chave **DEVERIA** ficar só no `.env`, fora do repositório. O motivo não é sigilo: versionada, ela
  seria copiada junto com o código para o projeto seguinte. O `.env.example` traz só o nome, sem valor.
- A chave **NÃO DEVE** ser a mesma de nenhuma função de segurança, como a chave secreta do framework, e
  **NÃO DEVE** ser usada para assinar, cifrar ou autenticar.
- A chave **NÃO DEVE** aparecer em mensagens de erro. Ela não é secreta, mas isso evita espalhá-la em registros e
  protege quem, por engano, tiver posto ali um segredo de verdade.
- Validar um código **NÃO DEVE** exigir a chave. Um navegador ou outro sistema confere o código sem ela.
- A chave de teste publicada nos vetores **NÃO DEVE** ser usada em nenhum sistema.

**Troca, perda ou divulgação da chave.** Nada do que já foi distribuído muda, porque a chave só participa
do sorteio. A validade de um código se confere nele mesmo (seção 8.1):

| | Efeito |
| :-- | :-- |
| Tipos já registrados | nenhum: valem os do registro |
| Códigos já emitidos | nenhum: continuam válidos |
| Classes novas | são sorteadas com a chave nova, sem repetir nenhum tipo do registro |
| Códigos novos | são gerados com a chave nova, nos mesmos tipos |
| Colisão entre códigos novos e antigos | continua barrada pela restrição `UNIQUE` (seção 9.1) |

Quem precisa de cópia de segurança é o **registro**, e não a chave. A seção 5.7 trata da perda dele.

### 5.3 Sorteio do tipo

`HMAC` é o HMAC-SHA256 ([RFC 2104]) com os 32 bytes da chave. O texto é codificado em UTF-8 e o
resultado é lido como um inteiro de 256 bits, com o byte mais significativo primeiro. O Apêndice D.1 mostra a conta com números.

```
entrada: chave, classe, registro
se a classe já está no registro: devolva o tipo que ela tem e termine
para t = 0, 1, 2, …
    n    ← HMAC(chave, "LNLN-1.0.2|tipo|" ‖ classe ‖ "|" ‖ t)
    tipo ← par de índice (n mod 230)
    se o tipo está livre no registro: grave classe → tipo e termine
    se já tem dono: avise e siga para o próximo t
```

- `t` é escrito em decimal. O índice vai de 0 a 229, de `A1` a `Z5`, então um tipo reservado nunca é
  sorteado.
- O nome da classe **DEVE** seguir `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$`, como `pedido` ou
  `vendas.pedido`.
- Quando os 230 acabam, o motor **DEVE** falhar. **NÃO DEVE** recorrer aos reservados por conta própria:
  a decisão é do programador (seção 5.5).
- A primeira tentativa (`t = 0`) depende só da chave e do nome. A ordem de cadastro influi quando esse tipo
  já está ocupado: com 18 classes, a chance de isso ter ocorrido com alguma delas é de cerca de 50%.
- Duas pessoas que registram classes diferentes em ramificações separadas podem sortear o mesmo tipo, porque
  uma não vê o registro da outra. Quando acontece, a conferência da seção 5.6 acusa.

### 5.4 O registro: o que já foi distribuído

O registro é a tabela dos tipos em uso. É ele que **impede** a colisão. O aviso da seção 5.3 apenas
informa que houve um desvio.

Por padrão, é um arquivo JSON do projeto, versionado junto com o código:

```json
{
  "versao": "1.0.2",
  "hifen": true,
  "tipos": [
    {"classe": "pedido", "tipo": "Q9", "hifen": false},
    {"classe": "cliente", "tipo": "A2"},
    {"classe": "sistema", "tipo": "Z9", "reservado": true}
  ]
}
```

- Depois de gravado, o registro é a **única fonte** do tipo. O sistema **NÃO DEVE** recalcular o tipo
  a partir da chave para interpretar um código.
- Uma classe **DEVE** ter um só tipo **atual**, o que ela usa para gerar. Os que ela já teve, por uma perda do
  registro (seção 5.7), ficam no campo `anteriores` e continuam ocupados.
- Um tipo sorteável **DEVE** pertencer a uma só classe. A única exceção é o registro refeito em que ele já
  aparecia em várias: todas recebem a marca `"compartilhado": true` (seção 5.7). Os reservados podem servir a
  várias classes.
- O campo `hifen` é opcional e trata só da exibição (seção 11.4). É a única parte do registro que pode
  mudar depois de gravada.
- O registro só cresce. Um tipo **NÃO DEVE** ser alterado, removido nem reaproveitado, nem depois que
  a classe deixa de existir. A única exceção é o cadastro que conflitou com o de outra ramificação e ainda não
  emitiu nenhum código (seção 5.6).
- Distribuir um tipo **DEVE** ser uma operação exclusiva: travar, reler o registro, escolher, gravar e
  liberar. Sem a trava, dois cadastros simultâneos poderiam apagar um ao outro. Cada implementação escolhe
  como garantir isso.
- O tipo descreve a classe, e não o estado: `pedido`, e não `pedido_pago`.
- Registrar uma classe é uma etapa de desenvolvimento. O sistema em execução só lê o registro.
- Todos os ambientes do projeto usam o mesmo registro. A chave **PODE** ser diferente em cada um.
- Um projeto que já distribuiu tipos por outro meio **DEVE** incluí-los no registro antes de sortear o
  primeiro tipo novo.

**Registro no banco.** Um projeto **PODE** guardar o registro numa tabela, com restrição de unicidade no
tipo atual de cada classe e nos tipos sorteados. O modelo `lnln_tipo` está em
[`lnln.sql`](https://github.com/osnrjr/lnln/blob/bb1b4c1/referencia/sql/lnln.sql). As implementações deste projeto trabalham com o arquivo; com a
tabela, a gravação fica por conta de quem a adota.

### 5.5 Tipos reservados

Dos 234 pares, **230 são sorteáveis** (`A1` a `Z5`) e **4 são reservados**: `Z6`, `Z7`, `Z8` e `Z9`.
O uso dos reservados **não é proibido**: eles só não entram no sorteio. São a folga do projeto para o
caso de os 230 se esgotarem, e o programador **PODE** usá-los antes disso, se quiser.

| | Sorteáveis, `A1` a `Z5` | Reservados, `Z6` a `Z9` |
| :-- | :-- | :-- |
| Como o tipo é distribuído | sorteio pela chave do projeto | registro direto, por escolha do programador |
| Como o ID é gerado dentro do tipo | **sorteio pela chave do projeto** | **sorteio pela chave do projeto** |
| Classes por tipo | uma só | **uma ou várias** |
| Marca no registro | nenhuma | `"reservado": true` |
| Onde o código é gravado | na tabela da classe | na tabela da classe **e na tabela única** (seção 9.2) |

- A marca **DEVE** estar presente. Sem ela, a conferência recusa o registro, para que um reservado não
  entre por engano numa edição manual.
- Ao dar um reservado que já serve a outra classe, o motor **DEVERIA** avisar, mas **NÃO DEVE** impedir.
- Depois de atribuído, o tipo da classe não muda, como em qualquer outra.
- Só a escolha do tipo dispensa a chave. Definido o tipo, cada ID **DEVE** ser sorteado com a `LNLN_CHAVE`,
  no espaço de 234⁶ códigos daquele tipo, como na seção 6. Sem a chave, é possível registrar a classe num
  reservado, mas **NÃO DEVE** ser possível gerar códigos para ela.
- A validação é a mesma de qualquer outro tipo.
- Classes que usam o mesmo reservado dividem o mesmo espaço de códigos. Por isso, todo código de um
  reservado **DEVE** ir também para a tabela única, **desde o primeiro**, mesmo que ele ainda tenha uma só
  classe. Quando a segunda chegar, os códigos da primeira já estarão lá.

### 5.6 Conferência obrigatória

O motor **DEVE** conferir o registro inteiro ao abri-lo e antes de gravá-lo, e **DEVE** recusar um
registro com qualquer problema:

| Erro | O que aconteceu |
| :-- | :-- |
| `TIPO_DUPLICADO` | O mesmo tipo sorteável, atual ou anterior, pertence a duas classes que não têm, todas, a marca `"compartilhado": true` (seção 5.7). |
| `CLASSE_DUPLICADA` | A mesma classe aparece mais de uma vez. |
| `TIPO_RESERVADO` | Uma classe usa `Z6` a `Z9` sem a marca, ou a marca está num tipo comum. |
| `TIPO_INVALIDO` | O tipo não é um par LN. |
| `CLASSE_INVALIDA` | O nome da classe foge da regra da seção 5.3. |
| `ESTRUTURA_INVALIDA` | O arquivo ou um item foge da estrutura abaixo. |

**Estrutura do registro.** Um campo que não esteja na tabela é recusado:

| Onde | Campo | Obrigatório | Valor aceito |
| :-- | :-- | :-: | :-- |
| Raiz | `versao` | sim | `"1.0.2"` |
| Raiz | `tipos` | sim | lista de itens, que pode ser vazia |
| Raiz | `hifen` | não | `true` ou `false` |
| Item | `classe` | sim | texto, com a regra da seção 5.3 |
| Item | `tipo` | sim | texto, com um par LN |
| Item | `hifen` | não | `true` ou `false` |
| Item | `reservado` | não | só `true`; se não for o caso, o campo não aparece |
| Item | `compartilhado` | não | só `true`; se não for o caso, o campo não aparece |
| Item | `anteriores` | não | lista de textos com ao menos um tipo, sem repetição e sem o tipo atual |

**Ordem dos erros.** Os erros são informados na ordem dos itens:

- Um erro na raiz dá só `ESTRUTURA_INVALIDA`, e os itens não são conferidos. Um item com a estrutura errada dá
  esse erro e não é comparado com os outros.
- Em cada item, a ordem é `CLASSE_INVALIDA`, `CLASSE_DUPLICADA`, `TIPO_RESERVADO` e, para o tipo atual e cada
  anterior, `TIPO_INVALIDO` e `TIPO_DUPLICADO`.
- `TIPO_RESERVADO` olha só o tipo atual, e apenas se ele for um par LN.
- `TIPO_DUPLICADO` compara classes de nomes diferentes. A mesma classe repetida com o mesmo tipo dá só
  `CLASSE_DUPLICADA`.

A conferência **DEVERIA** rodar também nos testes automáticos do projeto. É ali que aparece o conflito
entre duas ramificações que registraram classes diferentes com o mesmo tipo. Nesse caso, a classe que
ainda não emitiu nenhum código é retirada do arquivo, à mão, e registrada de novo. Se as duas já emitiram, nenhuma
**DEVE** ser retirada: o tipo passa a ser compartilhado (seções 5.7 e 9.2).

O motor **DEVE** oferecer, em qualquer linguagem, estas sete operações sobre o registro:

| Operação | O que faz |
| :-- | :-- |
| Criar a chave | mostra uma chave nova para o `.env` (seção 5.2) |
| Começar | cria o registro vazio; recusa se o arquivo já existir |
| Registrar | dá um tipo a cada classe nova, por sorteio ou por escolha de um reservado (seções 5.3 e 5.5) |
| Definir a exibição | com ou sem hífen, no geral ou por classe (seção 11.4) |
| Listar | mostra a classe, o tipo e as marcas |
| Conferir | falha se houver algum erro da tabela acima |
| Refazer | recompõe um registro perdido pelos códigos gravados (seção 5.7) |

O arquivo é o mesmo em todas as linguagens. Um projeto **PODE** começar o registro com uma implementação e continuar com outra.

### 5.7 Registro perdido

Sem o arquivo, o motor não tem como saber se o projeto está começando ou se o registro sumiu. Por isso,
**DEVE** parar e pedir a decisão, e **NÃO DEVE** começar um registro novo por conta própria. As saídas,
nesta ordem:

1. **Recuperar** o registro do repositório ou de um backup. Ele volta inteiro, e nada mais é preciso.
2. **Refazer** pelos códigos já gravados, se o registro não existir mais em lugar nenhum. Os 2 primeiros
   caracteres dos códigos de cada tabela são os tipos da classe. A chave não é necessária.
3. **Criar um novo**, se não houver nem registro nem códigos. Sem códigos gravados, não há com o que colidir.

A operação Refazer recebe pares de classe e código. No lugar do código, bastam os 2 primeiros caracteres, e um de
cada tipo encontrado na tabela é suficiente. Ela **DEVE** recusar um código inválido e **NÃO DEVE** gravar por cima de
um registro que já existe. Um tipo reservado recebe a marca `reservado`, mesmo que esteja em várias classes; a marca
`compartilhado` é só para os sorteáveis.

Ao refazer, o motor aponta o que depende do programador e **NÃO DEVE** gravar nada enquanto restar dúvida:

| O que a tabela da classe mostra | Resultado |
| :-- | :-- |
| Um só tipo | volta para o registro |
| Mais de um tipo, por uma perda anterior | o programador diz qual segue em uso; os outros ficam em `anteriores` |
| Um tipo sorteável que também está em outra classe | o programador confirma; as classes recebem a marca `compartilhado` e passam a usar a tabela única |
| Nenhum código | a classe é registrada de novo, por sorteio |

Refazer é **RECOMENDADO**, e não uma condição para o sistema funcionar. Os códigos antigos continuam
válidos, únicos e encontráveis sem o registro. O que para é a distribuição de tipos novos e a geração de
códigos.

### 5.8 O grau de rigor e os seus motivos

As regras deste documento são rígidas ao **distribuir** e tolerantes ao **ler**:

| Momento | Regra | Motivo |
| :-- | :-- | :-- |
| Distribuir um tipo novo | rígida: um tipo sorteado nunca se repete | É barato garantir: acontece uma vez por classe. Um erro aqui acompanha todos os códigos seguintes. |
| Gravar um código | rígida: estrutura válida e código único | É a última barreira. Um código errado ou repetido no banco não tem conserto simples. |
| Ler, digitar e buscar | tolerante: a estrutura decide, e o tipo só avisa | Recusar pelo tipo bloquearia códigos reais depois de uma perda do registro, sem ganho de segurança. |
| Registro ausente | parar e perguntar | Seguir em silêncio poderia repetir tipos. Travar tudo impediria até a leitura do que já existe. |

**Por que o tipo não invalida.** O tipo é uma indicação da classe, e não uma prova. Se um registro se
perder e `pedido`, que era `Q9`, receber `B3`, os dois tipos passam a conviver na mesma tabela, e todos os
códigos continuam corretos. Uma regra rígida recusaria os antigos, que existem e são legítimos.

**Por que isso não enfraquece a segurança.** O tipo está escrito no próprio código, e o cálculo do
verificador é público. Quem quisesse passar por essa conferência só precisaria usar um código do tipo
certo. Quem protege o registro é a autorização, e a dificuldade de adivinhar um código é a mesma
(seção 10). O que se perde é conformidade: um código de cliente digitado na tela de pedidos deixa de ser
recusado de imediato, recebe um aviso e não é encontrado na busca.

**Por que não uma tabela única para tudo.** Ela garantiria a unicidade mesmo sem o registro, mas cobraria
uma gravação a mais por registro e guardaria cada código duas vezes. Com tipos diferentes, dois códigos nunca são iguais. A tabela única só faz falta onde o tipo se
repete.

---

## 6. Geração do identificador

```
entrada: chave, tipo (lido do registro, seja sorteado ou reservado)
acaso     ← 16 bytes do gerador seguro do sistema operacional
n         ← HMAC(chave, "LNLN-1.0.2|id|" ‖ tipo ‖ "|" ‖ acaso em hexadecimal minúsculo) mod 234⁶
sorteados ← n em base 234, com 6 algarismos, do mais para o menos significativo;
            cada algarismo é o par LN de mesmo índice
código    ← tipo ‖ verificador(tipo ‖ sorteados) ‖ sorteados
```

- O tipo **DEVE** ser um par LN em maiúsculas (`^[A-Z][1-9]$`). Um tipo em minúsculas ou malformado **DEVE** ser
  recusado, e não corrigido.
- O acaso **DEVE** vir de um gerador criptograficamente seguro, oferecido pelo sistema
  operacional, e **NÃO DEVE** ser guardado.
- Nos sorteados, `Z9` é um par comum.
- O código **NÃO DEVE** ser derivado de dados pessoais, da data nem da chave primária.
- Depois de emitido, o código **NÃO DEVE** mudar nem ser reaproveitado.

---

## 7. Verificador

### 7.1 Cálculo

Cada letra vale a sua ordem no alfabeto (`A` = 1 … `Z` = 26) e cada número vale ele mesmo. Os 14
caracteres de dados são multiplicados pelos pesos abaixo, na ordem das posições 1, 2 e 5 a 16:

```
PESOS = (46, 63, 167, 195, 57, 178, 204, 198, 104, 17, 225, 218, 118, 202)

r           ← (Σ PESOS[i] × valor(dados[i])) mod 233
verificador ← par de índice r
```

![Cálculo do verificador](imagens/05-calculo-verificador.svg)

*Figura 5: o cálculo do exemplo.*

O módulo é 233 por ser o **maior número primo** que cabe nos 234 pares. Os restos vão de 0 (`A1`) a
232 (`Z8`), então `Z9` nunca é emitido como verificador. Isso não tem relação com os tipos reservados:
`Z6`, `Z7` e `Z8` são verificadores comuns.

### 7.2 Os pesos são os mesmos em todos os projetos

Os pesos e o módulo **NÃO DEVEM** ser alterados nem derivados da chave. Assim, qualquer implementação
valida qualquer código, inclusive no navegador e em restrições do banco.

Escondê-los também não traria segurança. A conta é linear. Com 13 códigos do mesmo tipo,
desde que independentes entre si, descobrem-se os 12 pesos dos sorteados e a parcela fixa daquele tipo, o que já
basta para montar códigos válidos dele. Com 14, de tipos variados, descobrem-se todos os pesos.

Os pesos foram escolhidos entre 2.000 candidatos sorteados com semente fixa. Ficou o conjunto que
deixa passar menos erros que a matemática não elimina. O procedimento está em
[`escolher_pesos.py`](https://github.com/osnrjr/lnln/blob/bb1b4c1/ferramentas/escolher_pesos.py).

### 7.3 Conferência com uma única soma

Para restrições no banco, o mesmo teste cabe numa conta. Com os pesos 224 e 232 nas posições 3 e 4:

```
(Σ peso[i] × valor(caractere[i]) + 10) mod 233 = 0,   e o par das posições 3 e 4 não é "Z9"
```

O `+ 10` vem do índice do par verificador, que é subtraído da soma. Com letra L e número N:

```
−[9 × (L − 1) + (N − 1)] = −9L − N + 10 ≡ 224L + 232N + 10 (mod 233)
```

Num banco, é comum usar o código ASCII do caractere no lugar do valor. A conta é a mesma, e a constante passa de 10 para 25.

---

## 8. Validação e detecção de erros

### 8.1 Ordem

O validador **DEVE** normalizar a entrada (seção 11.3), aplicar as etapas nesta ordem e informar o
primeiro erro:

| # | Etapa | Erro |
| :-: | :-- | :-- |
| 1 | Tem 16 caracteres | `TAMANHO_INVALIDO` |
| 2 | Letras e números estão nas posições certas | `FORMATO_INVALIDO` |
| 3 | O verificador confere | `VERIFICADOR_INVALIDO` |

Passadas as três etapas, o código é **válido**. Se a tela espera uma classe e o registro está disponível, o
validador **DEVERIA** comparar o tipo e, se for outro, devolver o aviso `TIPO_DIFERENTE`. O aviso **NÃO
DEVE** invalidar o código nem impedir a busca (motivos na seção 5.8). Os tipos anteriores da classe contam
como dela.

O tipo esperado **PODE** ser um só ou uma lista. A comparação só acontece com um código válido; num inválido, vale o erro
da etapa. Com a lista vazia, o aviso é sempre `TIPO_DIFERENTE`. Um tipo esperado em minúsculas ou malformado é engano do
programa, e não de quem digitou: o validador **DEVE** recusá-lo.

O verificador é recalculado a partir dos outros 14 caracteres do próprio código, com pesos iguais em todos
os projetos. Por isso, nenhuma etapa consulta o banco nem exige a chave, e todas podem rodar enquanto a
pessoa digita. Validar no navegador **NÃO DEVE** dispensar a validação no servidor.

**Válido não quer dizer existente, nem permitido.** São três perguntas diferentes:

| Pergunta | Quem responde |
| :-- | :-- |
| O código está bem formado e sem erro de digitação? | o próprio código, pelas etapas acima |
| Ele existe, e é desta classe? | a busca na tabela da classe |
| Quem pede pode vê-lo? | a autorização do sistema (seção 10) |

O inverso é garantido: **todo código existente é válido**, mesmo que tenha sido gerado com uma chave
anterior. A restrição `CHECK` só deixa entrar no banco um código válido, e a `UNIQUE` não deixa entrar o
mesmo código duas vezes. Nenhuma das duas usa a chave.

### 8.2 O que cada barreira pega

![Duas barreiras](imagens/06-camadas.svg)

*Figura 6: a posição barra boa parte dos erros sem cálculo; o verificador fica com o resto.*

São detectados **sempre**, por prova (Apêndice A):

- qualquer erro em um único caractere;
- quaisquer dois caracteres trocados de lugar, vizinhos ou não;
- um caractere pulado e outro digitado a mais em outro ponto.

Dois caracteres errados passam em 0,08% dos casos. Dois grupos trocados de lugar passam em 0,43%.

### 8.3 Comparação com verificadores conhecidos

![Verificadores conhecidos](imagens/07-verificadores-mercado.svg)

*Figura 7: erros que passam despercebidos quando o formato não ajuda.*

Na tabela, o erro troca letra por letra ou número por número, e só o verificador pode acusá-lo. Por isso, os dois
caracteres errados do LNLN aparecem com 0,32%, e não com os 0,08% da seção 8.2, que contam qualquer erro de digitação: ali,
a posição barra o restante.

| Verificador | 1 caractere errado | 2 vizinhos trocados | 2 caracteres errados | Código inventado |
| :-- | --: | --: | --: | --: |
| Luhn, cartões | 0% | 2,2% | 11,1% | 10,0% |
| EAN-13, código de barras | 0% | 11,1% | 11,1% | 10,0% |
| Crockford, módulo 37 | 0% | 0% | 2,8% | 2,7% |
| IBAN brasileiro, módulo 97 | 0% | 0% | 0,93% | 1,03% |
| CPF, módulo 11 | 0,18% | 0,15% | 0,32% | 1,0% |
| **LNLN, módulo 233** | **0%** | **0%** | **0,32%** | **0,43%** |

Os valores são exatos, por contagem de todos os casos, exceto os do CPF, que são simulados. No CPF, um
resto menor que 2 vira 0, e por isso alguns erros simples passam. No IBAN, o prefixo `BR` é fixo e ficou fora dos
erros.

O verificador é um filtro contra engano, e não uma proteção. Todo código aceito **DEVE** ainda ser
buscado no banco, com autorização.

---

## 9. Unicidade e colisões

### 9.1 Regra

A unicidade **DEVE** ser garantida pelo banco, com uma restrição `UNIQUE`. O sistema **DEVE** inserir
e, se a restrição recusar, gerar outro código e tentar de novo. O limite **RECOMENDADO** é de 5
tentativas. O sistema **NÃO DEVE** consultar antes para inserir depois: duas requisições simultâneas
passariam pela consulta.

Se já houver uma transação aberta, cada tentativa **DEVE** ficar num ponto de salvamento (`SAVEPOINT`), e a recusa
desfaz só até ele. Em alguns bancos, como o PostgreSQL, uma inserção recusada invalida a transação inteira: sem o ponto, a
nova tentativa falharia, e desfazer tudo apagaria o que o sistema já tinha feito.

### 9.2 Um código, uma coisa só: a tabela única

Um código **NÃO DEVE** representar duas coisas. A restrição `UNIQUE` vale dentro de uma tabela, e cada
classe costuma ter a sua. Ela compara os 16 caracteres, e o tipo faz parte deles:

| Situação | O código pode se repetir? |
| :-- | :-- |
| Mesma tabela, mesmo tipo | não: a `UNIQUE` recusa |
| Mesma tabela, com a classe tendo mudado de tipo | não: o começo é diferente, e a `UNIQUE` cobre os dois |
| Tabelas diferentes, tipos diferentes | não: o começo é diferente |
| Tabelas diferentes, **mesmo tipo** | **sim**, se nada mais for feito |

O último caso existe nos reservados usados por várias classes e nos tipos marcados como `compartilhado`.
Com 1 milhão de registros em cada uma de duas tabelas, a chance de haver algum código igual entre elas é de
0,6%; com 100 mil, 0,006%. É pouco, mas não é zero, e o efeito seria um código que leva a dois registros.

Para esses tipos, o projeto **DEVE** manter uma **tabela única** de códigos emitidos, com o código como
chave primária e a classe a que ele pertence. O modelo `lnln_emitido` está em
[`lnln.sql`](https://github.com/osnrjr/lnln/blob/bb1b4c1/referencia/sql/lnln.sql). A gravação segue estes passos:

```
1. gere o código
2. na mesma transação: insira na tabela única e, depois, na tabela da classe
3. se alguma inserção for recusada por repetição do código: desfaça só as duas e volte ao passo 1
```

- As duas gravações **DEVEM** ficar na mesma transação. Assim, nenhum código fica só em uma delas.
- A tabela da classe **DEVERIA** ter chave estrangeira para a tabela única, para que a etapa não seja
  pulada. As duas colunas **DEVEM** ter a mesma forma, texto ou inteiro (seção 11.1): entre formas diferentes, a
  chave estrangeira não funciona e os códigos não podem ser comparados.
- O banco não varre a tabela: a chave primária é um índice ordenado, e a busca vai direto ao ponto onde o
  código estaria. Ele compara só os caracteres, seja qual for a classe.
- A tabela única também responde de que classe é um código cujo tipo se repete.
- Se o tipo passou a ser dividido quando já havia códigos, todos os existentes **DEVEM** entrar na tabela
  única antes de gerar novos. Um código que já estiver repetido aparece nessa hora, e o projeto escolhe
  qual dos dois registros recebe outro.
- As classes com tipo só delas **NÃO** precisam da tabela única.

### 9.3 Com que frequência acontece

Cada tipo tem 234⁶ = **164.170.508.913.216** códigos.

| Registros do mesmo tipo | Chance de já ter havido alguma colisão | Novas tentativas esperadas, no total |
| --: | --: | --: |
| 100 mil | 0,003% | 0,00003 |
| 1 milhão | 0,30% | 0,003 |
| 10 milhões | 26,3% | 0,3 |
| 15,1 milhões | 50% | 0,7 |
| 100 milhões | ≈ 100% | 30 |

Mesmo com 100 milhões de registros, são cerca de 30 novas tentativas em toda a vida do sistema.

### 9.4 Comparação

![Chance de colisão](imagens/08-colisoes.svg)

*Figura 8: quantos códigos cada formato emite antes de a colisão se tornar provável.*

| Formato | Registros para 50% de chance de alguma colisão |
| :-- | :-- |
| Localizador de 6 letras ou números (36⁶) | 55 mil |
| **LNLN, por tipo** | **15,1 milhões** |
| UUID v7, gerados no mesmo milissegundo, com 74 bits sorteados | 162 bilhões |
| ULID, gerados no mesmo milissegundo | 1,3 trilhão |
| UUID v4 | 2,7 × 10¹⁸ |
| NanoID de 21 caracteres | 1,1 × 10¹⁹ |

A fórmula é a do paradoxo do aniversário, conferida por simulação num espaço menor: em 1.000 rodadas
no ponto de 50%, houve colisão em 50,9%.

---

## 10. IDOR e BOLA: o que o identificador faz e o que não faz

### 10.1 O que são

IDOR (*Insecure Direct Object Reference*, referência direta insegura a um objeto) e BOLA (*Broken Object
Level Authorization*, falha de autorização por objeto, o primeiro item do [OWASP API Security Top 10])
descrevem o mesmo problema: o sistema entrega ou altera um registro só porque alguém informou o
identificador dele.

São necessários três ingredientes, segundo a [OWASP][OWASP IDOR]:

1. um **objeto**, como um pedido ou um documento;
2. uma **referência** a ele, seja número, UUID, LNLN ou nome de arquivo;
3. a **falta de checagem** de quem pode acessá-lo.

O LNLN mexe só no segundo. **A falha está no terceiro**, e só ali ela é corrigida.

### 10.2 Autenticação não é autorização

| | Autenticação | Autorização |
| :-- | :-- | :-- |
| Pergunta | **Quem é você?** | **Você pode fazer isto, com este registro?** |
| Exemplo | login com senha, código no celular | Ana pode ver o pedido de Ana, e não o de Bruno |
| Quando ocorre | na entrada; depois, a sessão a comprova | **em todo acesso, a cada registro** |
| Resposta HTTP usual quando falha | `401` | `403`, ou `404` para não revelar que o registro existe |
| Quem fornece | o sistema de login | as regras do sistema |
| O LNLN faz? | **não** | **não** |

Num hospital, a recepção confere o documento de quem entra: é autenticação. Isso não dá à pessoa o direito
de abrir o prontuário de qualquer paciente: isso é autorização. O número do prontuário apenas diz **qual**
pasta. O LNLN é esse número.

IDOR quase sempre acontece com a pessoa **autenticada**. Ana entrou com a própria senha, tudo certo, e o
sistema esqueceu de perguntar se o pedido era dela. Por isso, "a página exige login" não responde à questão.

### 10.3 A mesma falha, com qualquer identificador

A consulta abaixo é vulnerável com número sequencial, com LNLN e com UUID:

```sql
-- ERRADO: entrega o registro a quem souber o código
SELECT * FROM pedido WHERE codigo = :codigo;
```

A correção não está no código do pedido. Está na segunda condição:

```sql
-- CERTO: só encontra o que pertence a quem pede
SELECT * FROM pedido WHERE codigo = :codigo AND cliente_id = :cliente_da_sessao;
```

- `:cliente_da_sessao` **DEVE** vir da sessão, no servidor. Se vier da URL, do formulário ou do corpo da
  requisição, o atacante o escolhe, e a falha continua.
- A regra vale para **toda** operação que recebe um código: ver, alterar, excluir, exportar, baixar anexo e
  executar ação administrativa.
- Quando a permissão não é de dono, mas de equipe, empresa ou cargo, muda a condição, e não a exigência.

### 10.4 O que o identificador acrescenta: espaço de busca

Sem poder deduzir o próximo código, resta ao atacante tentar ao acaso:

![Palpites até acertar](imagens/09-tentativas.svg)

*Figura 9: palpites necessários com 1 milhão de registros, em escala logarítmica.*

A tabela mostra o tempo médio até acertar **algum** registro existente, conforme a velocidade que o sistema
permite:

| Registros do tipo | Palpites, em média | 10 por segundo | 1.000 por segundo | 100 mil por segundo |
| --: | --: | --: | --: | --: |
| 10 mil | 16,4 bilhões | 52 anos | 190 dias | 1,9 dia |
| 100 mil | 1,64 bilhão | 5,2 anos | 19 dias | 4,6 horas |
| 1 milhão | 164 milhões | 190 dias | **1,9 dia** | **27 minutos** |

A conta supõe um atacante que conhece o formato, o tipo e o cálculo do verificador. O verificador, sendo
público, **não conta** como barreira. Quanto mais registros, mais fácil acertar algum.

O tempo é uma média, e não um prazo garantido: a chance de acertar é de 10% em cerca de um décimo dele e de 50% em
cerca de 70%.

Leia a tabela da esquerda para a direita: **o mesmo código que resiste por anos cai em horas quando nada
limita as tentativas.** O LNLN, sozinho, não basta nem para dificultar. O que ele faz é tornar o ataque
volumoso o bastante para ser percebido e barrado.

### 10.5 Limite e observação: o que torna a busca visível

Com número sequencial, ler mil registros alheios exige cerca de mil requisições, todas com resposta normal.
Com LNLN, chegar a **um** exige, em média, 164 milhões de erros numa tabela de 1 milhão. O contraste só tem
valor se alguém contar os erros.

**Limite mínimo.** Telas e APIs que recebem códigos **DEVEM** limitar as tentativas por usuário e por
origem. Como ordem de grandeza, a 10 erros por minuto, uma única origem levaria 31 anos para acertar um
registro entre 1 milhão. Com mil origens ao mesmo tempo seriam 11 dias. O limite por origem, sozinho, não
contém um ataque distribuído, e por isso **DEVE** vir acompanhado de um alerta pelo total de falhas.

**Observação mínima.** O sistema **DEVE** registrar, com data, usuário, origem e rota:

| Evento | O que costuma indicar |
| :-- | :-- |
| Código com `VERIFICADOR_INVALIDO` | engano de digitação; em grande volume, também é busca |
| Código **válido, mas inexistente** | **busca por tentativa**, quando se repete: um engano comum raramente passa pelo verificador |
| Código existente, **sem permissão** | código que vazou ou foi repassado, ou alguém testando a autorização |

É aqui que o verificador ajuda: ele separa quem errou uma letra de quem está gerando códigos. Um caso
isolado não prova nada, porque o registro pode ter sido excluído. A repetição é o sinal.

O registro interno distingue os três eventos. A **resposta a quem pede** segue duas regras:

- **Inexistente e sem permissão:** a resposta **DEVE** ser a mesma. Se forem diferentes, a própria resposta confirma quais
  códigos existem.
- **Inválido:** o sistema **DEVERIA** avisar do erro de digitação, na tela ou pelo servidor. O aviso não revela nada, porque o
  cálculo é público e não usa a chave. Sem ele, quem errou uma letra pode concluir que o registro não existe.

O aviso **NÃO DEVE** consultar o banco nem indicar se existe código parecido, e o código inválido continua contando no limite de
tentativas. A sugestão de códigos da seção 11.3 é um recurso à parte: se for usada, **DEVE** oferecer só registros que a pessoa já
pode ver.

**O que nada disso percebe.** Quem já tem um código alheio, visto num recibo, num e-mail ou num link,
acerta na primeira tentativa. Não há volume para notar. Só a autorização barra esse caso.

### 10.6 O conjunto mínimo aceitável

Um sistema segue este documento quando cumpre os cinco itens, em **toda** entrada que recebe um identificador:
rota com UUID, busca por LNLN, formulário, API e importação. O primeiro é o que corrige IDOR e BOLA; os
demais reduzem o dano e dão aviso.

| # | Item | Papel |
| :-: | :-- | :-- |
| 1 | Autorização conferida no servidor, em todo acesso a registro | **corrige a falha** |
| 2 | Teste automático que tenta abrir o registro de outra pessoa | impede que a falha volte |
| 3 | Nenhum número sequencial exposto: UUID v4 nas rotas e LNLN para pessoas (seção 1.4) | tira a lista pronta |
| 4 | Limite de tentativas | torna a busca lenta |
| 5 | Registro e alerta de códigos inexistentes e acessos negados | torna a busca visível |

Quem só puder fazer um **DEVE** fazer o primeiro. O item 3 sem o item 1 **NÃO DEVE** ser apresentado como
proteção.

**O teste do item 2** cabe em qualquer linguagem e em qualquer framework:

```
1. crie Ana e Bruno
2. crie um pedido de Bruno e guarde o UUID e o LNLN
3. entre no sistema como Ana
4. com o UUID, tente ver, alterar e excluir o pedido de Bruno; com o LNLN, tente encontrá-lo na busca
5. o teste passa se as quatro respostas forem de recusa e o pedido continuar igual
6. entre como Bruno: o pedido deve abrir pelo UUID e aparecer na busca pelo LNLN
```

O passo 4 usa os identificadores **verdadeiros**, de propósito: o teste supõe que eles já vazaram. O passo 6 confirma
que a recusa veio da permissão, e não de uma rota quebrada.

### 10.7 Outras regras

- Um código **NÃO DEVE** conceder acesso por si só. A [RFC 9562] diz o mesmo dos UUIDs: eles não devem ser
  usados como credencial, em que a simples posse dá acesso.
- Na busca por LNLN, a classe **DEVE** vir da tela ou da tabela única, e **NÃO DEVE** ser deduzida do tipo do código.
  Uma busca genérica que escolhesse a tabela pelo tipo poderia abrir a tabela errada e conferir a permissão
  errada.
- Links que dão acesso sem login **DEVEM** usar um token próprio, longo e com validade.
- O código mostra o tipo a quem conhece o registro. Se nem isso puder aparecer, use um UUID.

---

## 11. Armazenamento, exibição e entrada

### 11.1 Armazenamento

O padrão é o texto, em `CHAR(16)`. O mesmo código **PODE** ser guardado como inteiro, se houver motivo. A forma vale para a
coluna toda, com tamanho fixo em todos os registros dela:

| Forma | Coluna | O que fica no banco | Tamanho do dado | Quando usar |
| :-- | :-- | :-- | --: | :-- |
| Texto canônico | `CHAR(16)` ASCII | `Q9N5S3F4V6F3Z3K5` | 16 bytes | **Padrão**: legível no banco, sem conversão e fácil de buscar pelo começo. |
| Inteiro compacto | `BIGINT` | `25069123430590216` | 8 bytes | Opcional: em tabelas muito grandes, quando for preciso reduzir o custo da coluna. |

O texto gasta um byte por caractere. O inteiro cabe na metade porque cada par de letra e número vira um só valor, de 0 a
233, e porque o verificador não é guardado. A conversão não perde nada. Cada banco pode acrescentar um pequeno custo próprio.

- As duas formas **DEVEM** ter as restrições `UNIQUE`, que garante a unicidade, e `CHECK`, que garante a
  estrutura. Validações da aplicação não cobrem importações nem gravações diretas.
- No texto, o `CHECK` confere as posições e a soma da seção 7.3. No inteiro, que não guarda o verificador, confere só a
  faixa: de 0 a 234⁷ − 1 ou, para um tipo, de `índice × 234⁶` a `(índice + 1) × 234⁶ − 1`.
- A coluna de texto **DEVE** diferenciar maiúsculas de minúsculas, com uma ordenação binária ou ASCII. Alguns bancos não
  diferenciam por padrão, e a expressão regular da seção 4 aceitaria minúsculas.
- Incluir o tipo no `CHECK` é **RECOMENDADO**: impede que uma importação grave o código de uma classe na
  tabela de outra. Se a classe tiver códigos de mais de um tipo, retire essa parte.
- Se a ferramenta do projeto criar `VARCHAR(16)`, o resultado é equivalente, desde que a restrição `CHECK` exista, porque é ela que
  garante os 16 caracteres exatos, e que a coluna diferencie maiúsculas de minúsculas.
- A gravação é **sempre sem hífen**. A forma com hífens **NÃO DEVE** ser armazenada, seja qual for a
  configuração de exibição.
- O LNLN **soma** 16 bytes por registro (8 como inteiro), além do índice, porque convive com o UUID. É o custo de ter um código
  que as pessoas conseguem ler.

O inteiro compacto guarda o tipo e os sorteados. O verificador é recalculado na leitura:

```
inteiro = índice(tipo) × 234⁶ + (sorteados lidos em base 234)
```

O maior valor cabe em 56 bits, e o `BIGINT` tem 64. Use um inteiro exato de 64 bits: o valor pode passar
de 2⁵³, limite a partir do qual o ponto flutuante arredonda. O risco é real em linguagens que guardam todo número em ponto
flutuante e em muitos leitores de JSON. Nesses casos, transmita o inteiro como texto.

As restrições prontas estão em [`lnln.sql`](https://github.com/osnrjr/lnln/blob/bb1b4c1/referencia/sql/lnln.sql).

### 11.2 Relação com a chave primária

O LNLN é uma coluna própria, ao lado da chave primária, e não a substitui:

| Chave primária atual | O que fazer |
| :-- | :-- |
| UUID v4 | Mantê-la, inclusive nas rotas, e acrescentar o LNLN para as pessoas. |
| Sequencial | Mantê-la só para os relacionamentos. Acrescentar um UUID v4 para as rotas e o LNLN para as pessoas. |

A chave primária sequencial **NÃO DEVE** aparecer em telas, links ou APIs. Se aparecer, o LNLN perde a função.

### 11.3 Exibição e entrada

- Exiba o código em fonte monoespaçada, com botão de copiar, com ou sem hífen conforme a seção 11.4.
- Como referência curta entre pessoas, use os **4 últimos** caracteres. O começo se repete entre
  registros do mesmo tipo.
- Antes de validar, a entrada **DEVE** ser normalizada em dois passos, nesta ordem: retirar tudo o que não for letra ou
  número do ASCII (`A`–`Z`, `a`–`z` e `0`–`9`) e passar o que restou para maiúsculas. Assim, minúsculas, espaços, hífens e
  qualquer símbolo digitado por engano não atrapalham.
- A ordem importa: em algumas linguagens, a conversão para maiúsculas transforma `ſ` em `S` e `ß` em `SS`.
- O `0` é mantido para ser recusado como erro, e não descartado em silêncio. Uma entrada nula vale como texto vazio.
- O sistema **PODE** sugerir códigos válidos a um caractere de distância, conferindo-os no banco, mas
  **NÃO DEVE** corrigir sozinho. A sugestão troca um único caractere por outro da mesma classe, letra por letra ou número
  por número, na ordem das posições e do alfabeto. Só há sugestão quando o erro é `VERIFICADOR_INVALIDO`; nos outros casos,
  a lista é vazia.

### 11.4 Definição de implantação: visualização com ou sem hífen

O hífen aparece em três momentos, e só um deles é configurável:

| Momento | Regra | Configurável |
| :-- | :-- | :-: |
| **Entrada** (o que a pessoa digita ou cola) | aceita com e sem hífen | não |
| **Gravação** (o que vai para o banco) | sempre sem hífen | não |
| **Visualização** (o que a página mostra) | com hífen por padrão; pode ser trocada para sem hífen | **sim** |

Cada implantação escolhe a visualização. A implementação **DEVE** prever dois campos para isso:

| Campo | Onde fica no registro | Valores | Se faltar |
| :-- | :-- | :-- | :-- |
| **Geral** | `hifen`, na raiz | `true` ou `false` | `true`: com hífen |
| **Individual** | `hifen`, na classe | `true` ou `false` | segue o geral |

O individual prevalece sobre o geral, nos dois sentidos: com o geral sem hífen, uma classe pode mostrar
hífens, e vice-versa. No exemplo da seção 5.4, o projeto mostra hífens, menos em
`pedido`:

| Classe | Geral | Individual | Na tela | No banco |
| :-- | :-: | :-: | :-- | :-- |
| `pedido` | com | sem | `Q9N5S3F4V6F3Z3K5` | `Q9N5S3F4V6F3Z3K5` |
| `cliente` | com | não definido | `A2C1-Z2D6-Q6H8-Z5Q8` | `A2C1Z2D6Q6H8Z5Q8` |

- A configuração **DEVE** afetar só a visualização. Gravação, busca, comparação e unicidade usam sempre a
  forma canônica, sem hífen.
- A entrada **DEVE** aceitar as duas formas, qualquer que seja a visualização escolhida.
- A configuração **PODE** mudar a qualquer momento. Nenhum código gravado é alterado.
- Se a tela não informar a classe, o motor a procura pelo tipo do código, entre os atuais e os anteriores. Se só uma
  classe tiver esse tipo, vale a configuração dela. Se nenhuma ou mais de uma tiver, vale a geral.
- Num tipo de várias classes, reservado ou compartilhado, cada classe tem a sua configuração, e a tela **DEVE** informar
  a classe.
- **RECOMENDADO**: com hífen onde pessoas leem, ditam ou digitam; sem hífen onde o espaço é curto ou o
  código é copiado para outro sistema.

Com o registro no banco, o campo individual é a coluna `hifen` de `lnln_tipo`, em que `NULL` segue o
geral. O geral fica na configuração do projeto.

---

## 12. Comparação com formatos conhecidos

![Capacidade dos formatos](imagens/10-espaco-amostral.svg)

*Figura 10: capacidade, tamanho do texto e espaço no banco.*

| Formato | Composição | Caracteres, sem hífen (com) | Bytes | Ordena por data | Tipo | Verificador |
| :-- | :-- | --: | --: | :-: | :-: | :-: |
| Sequencial | contador | poucos | 4 ou 8 | sim | não | não |
| **LNLN** | tipo + 47 bits sorteados + verificador | **16** (19) | **16** ou 8 | não | **sim** | **sim** |
| TSID | 42 bits de tempo + 22 de nó ou sorteio | 13 | 8 | sim | não | não |
| Snowflake | 41 bits de tempo + 10 de nó + 12 de sequência | até 19 | 8 | sim | não | não |
| NanoID | 126 bits sorteados | 21 | 21 | não | não | não |
| ULID | 48 bits de tempo + 80 sorteados | 26 | 16 | sim | não | não |
| KSUID | 32 bits de tempo + 128 sorteados | 27 | 20 | sim | não | não |
| UUID v7 ([RFC 9562]) | 48 bits de tempo + até 74 sorteados (menos, se parte deles virar contador) | 32 (36) | 16 | sim | não | não |
| UUID v4 ([RFC 9562]) | 122 bits sorteados | 32 (36) | 16 | não | não | não |

A coluna "Bytes" considera a forma usual de guardar cada um: binária em UUID, ULID e KSUID, inteira em Sequencial, TSID e
Snowflake, e texto no NanoID. No LNLN, são 16 em texto ou 8 como inteiro.

**Use o LNLN** como ID interno, em bancos com até dezenas de milhões de registros por tipo, quando pessoas
leem, ditam ou digitam o código.

**Use outro formato** quando:

- ninguém precisar ler, ditar ou digitar o código: o UUID v4 tem um espaço de busca muito maior e já vem
  pronto em quase toda linguagem;
- não for possível limitar tentativas nem observar erros: UUID v4;
- houver bilhões de registros por tipo, ou geração em muitos bancos que depois serão unidos: UUID v7
  ou v4;
- a ordem de criação precisar estar no próprio código: UUID v7, ULID ou Snowflake;
- o código tiver de ser impossível de adivinhar sozinho, sem autorização: um token com pelo menos 128
  bits sorteados.

---

## 13. Versionamento

- Esta é a versão final da 1.0.2. O formato, os pesos, o módulo, as mensagens do HMAC e os quatro tipos reservados
  estão congelados.
- Uma mudança que altere códigos emitidos, ou a forma de validá-los, **DEVE** receber uma nova versão
  principal e produzir códigos distinguíveis dos atuais.
- Códigos de 14 caracteres emitidos durante a construção não são LNLN 1.0.2. O tamanho os distingue. O
  sistema que os emitiu **PODE** continuar a aceitá-los com o validador antigo.

---

## 14. Implementações

### 14.1 Requisitos

Uma implementação **DEVE** cumprir todos os requisitos desta tabela, em qualquer linguagem. A regra completa está na seção indicada;
a tabela só a resume, para servir de conferência.

| Parte | Requisito | Seção |
| :-- | :-- | :-: |
| **Validação** | **V1** Retira o que não é letra ou número do ASCII e só então passa para maiúsculas; mantém o `0`. | 11.3 |
| | **V2** Aplica as três etapas na ordem e informa o primeiro erro, com o nome definido. | 8.1 |
| | **V3** Valida sem a chave e sem consultar o banco. | 5.2 e 8.1 |
| | **V4** Trata tipo diferente do esperado como aviso, e nunca como erro. | 5.8 e 8.1 |
| | **V5** Exibe com ou sem hífen; grava e compara sempre sem. | 11.4 |
| | **V6** Se oferecer a forma compacta, usa inteiros exatos de 64 bits. | 11.1 |
| **Geração** | **G1** Falha sem chave válida, sem valor padrão, e não mostra a chave na mensagem de erro. | 5.2 |
| | **G2** Tira o acaso do gerador criptograficamente seguro do sistema e não o guarda. | 6 |
| | **G3** Calcula o HMAC e o resto por 234⁶ sem arredondar. | 6 |
| | **G4** Confere o registro inteiro antes de usar o tipo e informa quando a classe exige a tabela única. | 5.6 e 9.2 |
| | **G5** Insere e, só se a unicidade recusar, sorteia outro código. Outros erros do banco não são tratados como colisão. | 9.1 |
| **Registro** | **R1** Sorteia o tipo pela chave e pelo nome da classe. Se já tem dono, avisa e segue para o próximo; esgotados os 230, falha. | 5.3 |
| | **R2** Usa um tipo reservado só por escolha do programador e avisa quando ele já serve a outra classe. | 5.5 |
| | **R3** Trava, relê, confere e só então grava. Nenhum registro com conflito chega ao arquivo. | 5.4 e 5.6 |
| | **R4** Sem o arquivo, para e orienta. Não começa outro por conta própria. | 5.7 |
| | **R5** Refaz o registro pelos códigos, sem a chave, e não grava enquanto houver dúvida. | 5.7 |
| | **R6** Oferece as sete operações do registro. | 5.6 |

- Um sistema **PODE** levar para o navegador ou para o aplicativo só a parte de validação. Isso é uso parcial do motor, e não uma
  implementação completa.
- Toda implementação **DEVE** reproduzir todos os vetores do Apêndice D. O teste **DEVERIA** lê-los do [`vetores-teste.json`](vetores-teste.json), que
  traz os mesmos casos, em vez de copiá-los.
- Os vetores **não** provam **V3**, **G1**, **G2**, **G5** nem **R2** a **R6**. Um gerador previsível, por exemplo, passa em todos eles.
  Esses requisitos pedem os outros testes da seção 14.2 ou leitura do código.
- **G3** não exige inteiros grandes: o resto pode ser calculado byte a byte, com `r ← (r × 256 + byte) mod 234⁶`. O maior valor
  intermediário é cerca de 4,2 × 10¹⁶, que cabe em 64 bits, mas passa de 2⁵³, o limite exato do ponto flutuante de 64 bits.
- Um motor correto não dispensa o conjunto mínimo da seção 10.6, que é do sistema que o usa.

### 14.2 Testes de referência

Os testes abaixo valem para qualquer implementação. Cada grupo prova o que o anterior não alcança, e só o conjunto cobre os 17
requisitos da seção 14.1:

| Requisito | 1. Vetores | 2. Entradas | 3. Registro | 4. Próprios |
| :-- | :-: | :-: | :-: | :-: |
| V1 Normalização | ● | ● | | |
| V2 Ordem e nome dos erros | ● | ● | | |
| V3 Validação sem chave e sem banco | | | | leitura |
| V4 Tipo diferente é só aviso | ● | ● | | |
| V5 Exibição | ● | ● | ● | |
| V6 Forma compacta | ● | ● | | |
| G1 Chave obrigatória e nunca exibida | | ● | | ● |
| G2 Acaso seguro | | | | leitura |
| G3 HMAC e conta exata | ● | ● | | |
| G4 Registro conferido antes do uso | ● | ● | ● | ● |
| G5 Colisão | | | | ● |
| R1 Sorteio do tipo | ● | ● | ● | |
| R2 Reservado só por escolha | | | ● | ● |
| R3 Trava, conferência e gravação | | | ● | ● |
| R4 Registro ausente | | | ● | |
| R5 Refazer | | | ● | |
| R6 Sete operações | | | ● | ● |

`●`: o grupo prova o requisito, no todo ou em parte. "Leitura": nenhum teste mostra; confere-se no código.

**Conjunto padrão.** O [`entradas-teste.json`](https://github.com/osnrjr/lnln/blob/bb1b4c1/entradas-teste.json) traz os grupos 2 e 3 prontos, com as respostas esperadas, e está descrito
no Apêndice C. Usá-lo é
**RECOMENDADO**. Outro conjunto serve se cobrir as mesmas situações: o que importa é a cobertura, e não a quantidade. As respostas vêm de uma
das implementações; se divergirem deste documento, vale este documento.

**1. Vetores.** Todos os casos do Apêndice D. É obrigatório (seção 14.1).
Com vários códigos válidos, o teste **DEVE** também trocar cada caractere por todos os outros do alfabeto e pelo `0`, e inverter cada par
de posições com caracteres diferentes. Nenhum código alterado pode passar (seção 8.2).

**2. Entradas variadas.** Os vetores são poucos e conhecidos. Por isso, uma implementação **DEVERIA** receber também milhares de entradas
sorteadas e dar a resposta esperada em todas, inclusive ao recusar. A semente do sorteio **DEVERIA** ser fixa, para que
uma falha possa ser repetida. As entradas cobrem:

| O que se testa | Entradas | Requisito |
| :-- | :-- | :-: |
| Normalizar, validar, exibir e extrair o tipo | códigos certos; com um caractere trocado, a mais ou a menos; em minúsculas e com espaços; cortados em qualquer ponto; vazios e nulos; texto ao acaso com quebra de linha, acento, emoji e letras parecidas de outros alfabetos (`ı`, `ſ`, `Ａ`) | V1, V2 e V5 |
| Validar com tipo esperado | o tipo certo, outro tipo, uma lista, uma lista vazia e um tipo malformado | V4 |
| Forma compacta | ida e volta, e os limites: −1, 0, 1, 234⁷ − 1 e 234⁷ | V6 |
| Gerar | chave e sorteio informados, para que o resultado se repita; chave ausente, curta ou não hexadecimal; sorteio de tamanho errado; tipo inválido | G1 e G3 |
| Sortear o tipo | nomes válidos e inválidos, com nenhum, alguns e todos os 230 tipos ocupados | R1 |
| Conferir o registro | registros certos e com cada erro da seção 5.6, sozinho e combinado | G4 |

**3. Registro em arquivo.** Uma sequência com todas as operações da seção 5.6, incluindo as que devem ser recusadas: começar por cima de um
registro, trocar o tipo de uma classe, abrir um arquivo ausente ou com conflito e refazer com dúvidas. Uma recusa não altera o arquivo. Prova R1 a R6,
além da exibição (V5) e da conferência (G4), exceto o que está no grupo 4.
Duas implementações com a mesma chave e os mesmos passos chegam aos mesmos tipos.

**4. Testes próprios.** Comparar respostas não alcança estes pontos. Cada implementação **DEVE** testá-los ou, nos dois últimos, conferi-los
na leitura do código:

| O que se confere | Requisito |
| :-- | :-: |
| A chave não aparece em nenhuma mensagem de erro. | G1 |
| Gerar por classe informa quando a tabela única é necessária. | G4 |
| Escolher um tipo reservado já usado por outra classe produz um aviso. | R2 |
| Criar a chave dá 64 dígitos hexadecimais. | R6 |
| Se a unicidade recusar, sorteia outro código, com limite de tentativas; qualquer outro erro do banco segue adiante na primeira vez. | G5 |
| Dois processos registram classes ao mesmo tempo, e nenhum registro se perde. Nada com conflito chega ao arquivo. | R3 |
| A validação não usa a chave nem o banco. | V3 |
| O acaso vem do gerador criptograficamente seguro do sistema. | G2 |

**5. Dois usuários.** Uma implementação publicada **DEVERIA** trazer um exemplo do conjunto mínimo (seção 10.6) com Ana e Bruno. Os testes
supõem que Ana já conhece os identificadores verdadeiros do pedido de Bruno:

| # | Teste | O que ensina |
| :-: | :-- | :-- |
| 1 | Ana não vê, não altera, não exclui nem encontra na busca o pedido de Bruno. | A autorização está em toda consulta. |
| 2 | Bruno consegue tudo isso. | A recusa veio da permissão, e não de um defeito. |
| 3 | Numa consulta errada de propósito, sem o dono, Ana vê o pedido. | É assim que o IDOR acontece, mesmo com UUID. |
| 4 | Código de outra pessoa e código inexistente dão a mesma resposta; o inválido recebe o aviso de digitação; o registro interno distingue os três. | Não revelar o que existe, ajudar quem errou e, ainda assim, observar. |
| 5 | Depois do limite de falhas, Ana é barrada, e Bruno, na mesma rede, não. | Limitar por usuário, sem punir quem está ao lado. |
| 6 | Código repetido pede outro sorteio; código inválido, não. | Colisão não é qualquer erro do banco. |

**O teste também precisa ser testado.** Retire o dono da consulta certa, numa cópia: se o teste 1 continuar passando, ele não prova nada.

### 14.3 Arquivos deste projeto

**Este documento basta para construir e conferir uma implementação.** Ele traz as regras, os requisitos e os vetores obrigatórios. Os arquivos
abaixo o acompanham para facilitar o trabalho e não acrescentam nenhuma regra:

| Arquivo | Conteúdo |
| :-- | :-- |
| [`vetores-teste.json`](vetores-teste.json) | Os vetores do Apêndice D, para serem lidos por programa. |
| [`entradas-teste.json`](https://github.com/osnrjr/lnln/blob/bb1b4c1/entradas-teste.json) | Conjunto padrão de entradas variadas e passos do registro, com as respostas esperadas. |
| [`referencia/`](https://github.com/osnrjr/lnln/tree/bb1b4c1/referencia) | Implementações de referência, restrições para bancos e exemplo do conjunto mínimo com dois usuários. |
| [`ferramentas/`](https://github.com/osnrjr/lnln/tree/bb1b4c1/ferramentas) | Escolha dos pesos, vetores, análise e figuras. |

As linguagens disponíveis, os comandos e as versões testadas estão no [`README.md`](https://github.com/osnrjr/lnln/blob/bb1b4c1/README.md). O roteiro para construir uma implementação nova
está no [`IMPLEMENTAR.md`](https://github.com/osnrjr/lnln/blob/bb1b4c1/IMPLEMENTAR.md).

### 14.4 Situação das implementações

Esta seção é informativa e descreve a situação em dezembro de 2026.

| Item | Resultado |
| :-- | :-- |
| Implementações completas | dez, cada uma numa linguagem de programação |
| Requisitos da seção 14.1 | os 17 cumpridos em todas: 15 provados por teste e 2 (V3 e G2) conferidos na leitura do código |
| Vetores do Apêndice D | reproduzidos em todas |
| Conjunto padrão do Apêndice C | 80.195 entradas e 18 passos do registro em cada uma, sem diferença |
| Exemplo com dois usuários | os seis testes passam em todas |
| Restrições no banco | conferidas em quatro bancos relacionais |

---

## 15. Referências

- [RFC 2119] e [RFC 8174]: palavras-chave para níveis de exigência (BCP 14).
- [RFC 2104]: HMAC. SHA-256: FIPS 180-4.
- [RFC 5234] (ABNF): notação para descrever formatos de texto.
- [RFC 9562]: UUID. A seção de segurança recomenda não supor que UUIDs sejam difíceis de adivinhar.
- [RFC 9110]: semântica do HTTP, com os códigos `401`, `403` e `404`.
- ISO 13616: IBAN. ISO/IEC 7064: sistemas de caracteres verificadores. ISO/IEC 7812: cartões (Luhn).
- [OWASP API Security Top 10], edição de 2023, API1: *Broken Object Level Authorization*.
- [OWASP IDOR]: guia de prevenção, que trata o identificador complexo como camada adicional e a checagem de
  acesso como indispensável.
- [Crockford Base32](https://www.crockford.com/base32.html), [ULID](https://github.com/ulid/spec),
  [KSUID](https://github.com/segmentio/ksuid), [NanoID](https://github.com/ai/nanoid).

[RFC 2104]: https://www.rfc-editor.org/rfc/rfc2104
[RFC 2119]: https://www.rfc-editor.org/rfc/rfc2119
[RFC 5234]: https://www.rfc-editor.org/rfc/rfc5234
[RFC 8174]: https://www.rfc-editor.org/rfc/rfc8174
[RFC 9110]: https://www.rfc-editor.org/rfc/rfc9110
[RFC 9562]: https://www.rfc-editor.org/rfc/rfc9562
[OWASP IDOR]: https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html
[OWASP API Security Top 10]: https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/

---

## 16. Uso de inteligência artificial

O texto, as figuras e o código deste projeto foram produzidos com auxílio de modelos de inteligência artificial:

| Fornecedor | Modelos |
| :-- | :-- |
| Anthropic | Claude Opus 5.5 e Claude Opus 5.6 |
| Google | Gemini 3.8 Flash, Gemini 4 Neon e Gemini 4 Carbon |

O autor definiu os objetivos, tomou as decisões e responde pelo conteúdo. As implementações foram conferidas pelos testes da seção 14.2. Quem adotar
o LNLN deve rodar os testes e revisar o código antes de usá-lo.

---

## 17. Autor e licença

Copyright (c) 2026 **Oscar Neris** (<https://github.com/osnrjr>).

| Parte deste documento | Licença |
| :-- | :-- |
| Texto e figuras | Creative Commons Atribuição 4.0 Internacional (CC BY 4.0) |
| Trechos de código e vetores de teste (Apêndice D) | MIT |

**CC BY 4.0.** Permite copiar, traduzir e adaptar, inclusive para fins comerciais. É preciso citar o autor, indicar a licença e informar se houve
mudança. Texto completo: <https://creativecommons.org/licenses/by/4.0/legalcode.pt>.

**MIT.** Permite usar em qualquer sistema, inclusive comercial, desde que o aviso abaixo acompanhe as cópias:

```
MIT License

Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Para citar: Neris, O. (2026). *LNLN: identificador interno legível por pessoas*, versão 1.0.2.

---

## Apêndice A: provas

Um código válido satisfaz `Σ wᵢ·vᵢ + 10 ≡ 0 (mod 233)` sobre as 16 posições, com os pesos da seção 7.1
e com 224 e 232 nas posições 3 e 4. Isso vem de escrever o resto como `9(letra − 1) + (número − 1)`:
os pesos do verificador são −9 ≡ 224 e −1 ≡ 232. Os 16 pesos são diferentes entre si e estão entre 1 e 232.

**A.1 Um caractere errado.** Se a classe muda, a posição acusa. Se não muda, a soma varia em
`w·(v′ − v)`, com `0 < |v′ − v| ≤ 25`. Como 233 é primo e não divide nenhum dos dois fatores, a soma
deixa de ser zero. ∎

**A.2 Dois caracteres diferentes trocados de lugar.** Se um é letra e o outro é número, a posição acusa. Se são
da mesma classe, a soma varia em `(wᵢ − wⱼ)·(vⱼ − vᵢ)`. Os dois fatores são diferentes de zero e menores
que 233 em módulo: os pesos são diferentes e estão entre 1 e 232, e os valores são diferentes e estão entre 1 e 26. Como
233 é primo, o produto não é múltiplo dele. ∎

**A.3 Um caractere pulado e outro inserido em outro ponto.** Entre os dois pontos, ao menos um
caractere anda uma casa. Como as classes se alternam, ele cai numa posição da outra classe e o formato
acusa. ∎

**A.4 Por que dois erros não podem ser eliminados.** Tome uma posição de letra e uma de número, com
pesos quaisquer. Há 26 × 9 = 234 combinações de valores para apenas 233 restos, então duas delas dão o
mesmo resto. Os pesos só podem diminuir esses casos, e foram escolhidos para isso. ∎

---

## Apêndice B: adoção em um projeto

Este projeto não traz chave nem registro: os dois pertencem a quem o adota. Os comandos estão no [`README.md`](https://github.com/osnrjr/lnln/blob/bb1b4c1/README.md).

1. Escolha uma implementação que cumpra a seção 14.1 e copie-a para o projeto.
2. Crie a chave e grave-a no `.env`. No `.env.example`, deixe só `LNLN_CHAVE=`.
3. Comece o registro do projeto, `tipos.json`, e versione o arquivo junto com o código.
4. Registre as classes.
5. Inclua a conferência do registro nos testes automáticos.
6. Acrescente a coluna, com `UNIQUE` e `CHECK`, e gere os códigos dos registros que já existem.
7. Se usar tipos reservados, crie também a tabela única (seção 9.2).
8. Retire a chave sequencial de onde ela aparece: LNLN nas telas e nos recibos, UUID v4 em rotas, links e APIs
   (seção 1.4).
9. Cumpra o conjunto mínimo da seção 10.6. Comece pela autorização e pelo teste com dois usuários: sem eles, os
   passos anteriores só trocam o identificador.

Exemplo de busca:

```http
POST /api/pedidos/busca HTTP/1.1
Authorization: Bearer …
Content-Type: application/json

{"codigo": "Q9N5-S3F4-V6F3-Z3K5"}
```

1. Normalizar e validar a estrutura. A classe vem da busca escolhida: `pedidos`.
2. Buscar em `pedido` pelo código **e** pelo cliente ou empresa de quem pede.
3. Verificar a permissão sobre o registro encontrado e devolver o UUID, que leva à página do pedido.
4. Em qualquer falha, responder `404` com o mesmo corpo.

---

## Apêndice C: o conjunto padrão de testes

Este apêndice é informativo. Descreve o [`entradas-teste.json`](https://github.com/osnrjr/lnln/blob/bb1b4c1/entradas-teste.json) da versão 1.0.2, citado na seção 14.2. As quantidades são
as desse arquivo: o que se exige é a cobertura, e não o número.

São **80.195 entradas** e **18 passos** do registro, com a resposta esperada de cada um. Foram sorteados com uma semente fixa.

### C.1 Textos

As operações de texto usam a mesma lista de 9.002 entradas:

| Entrada | Quantas | Exemplo |
| :-- | --: | :-- |
| Nada e texto vazio | 2 | nulo, `""` |
| Códigos certos | 1.500 | `Q9N5S3F4V6F3Z3K5` |
| Um caractere trocado, por letra, número ou caractere estranho | 1.500 | `Q9N5S3F4V6F3Z3K6` |
| Começo em minúsculas e um espaço no meio | 1.500 | `q9n5s 3F4V6F3Z3K5` |
| Um caractere a mais | 1.500 | `Q9N5-S3F4V6F3Z3K5` |
| Código cortado, de 0 a 16 caracteres | 1.500 | `Q9N5S3F` |
| Texto ao acaso, de 0 a 23 caracteres | 1.500 | `aZ_ 3ß1` |

Caracteres estranhos: `0`, espaço, `-`, `_`, `.`, quebra de linha, tabulação, `ſ`, `ß`, `ı`, `İ`, `é`, `Ç`, `１` e `Ａ` de largura
dupla e um emoji.

Na validação, as respostas esperadas são:

| Resposta | Textos | Requisito |
| :-- | --: | :-: |
| Válido | 3.851 | V1 e V2 |
| `TAMANHO_INVALIDO` | 4.030 | V2 |
| `FORMATO_INVALIDO` | 606 | V2 |
| `VERIFICADOR_INVALIDO` | 515 | V2 |
| **Total** | **9.002** | |

### C.2 Operações do motor

| Operação | Entradas | Casos | Requisito |
| :-- | :-- | --: | :-: |
| Normalizar | os 9.002 textos | 9.002 | V1 |
| Formatar | os textos, com e sem hífen | 18.004 | V5 |
| Validar | os textos | 9.002 | V1 e V2 |
| Validar com tipo esperado | 1.500 textos × 6 tipos esperados: um certo, uma lista, minúsculo, vazio, reservado e lista vazia | 9.000 | V4 |
| Extrair o tipo | os textos | 9.002 | V1 |
| Extrair os dados | os textos | 9.002 | V2 |
| Converter para inteiro | os textos | 9.002 | V6 |
| Converter de inteiro | 1.500 ao acaso e os limites: −1, 0, 1, 234⁷ − 1 e 234⁷ | 1.505 | V6 |
| Sugerir correção | os 1.500 primeiros textos depois dos códigos certos | 1.500 | — |
| Gerar | 1.500 combinações de tipo, chave e sorteio; e 7 especiais: tipo `Q0`, tipo minúsculo, chave vazia, chave não hexadecimal, sorteio de 15 bytes, chave em maiúsculas e chave com espaço | 1.507 | G1 e G3 |
| Sortear o tipo | 211 nomes de classe × 3 chaves, com 0 a 230 tipos ocupados; inclui nomes inválidos, nome de 200 letras e registro cheio | 633 | R1 |
| Conferir o registro | 3.000 registros ao acaso e os 35 dos vetores | 3.035 | G4 |
| Listar os tipos sorteáveis | — | 1 | R1 |
| **Total** | | **80.195** | |

Os registros ao acaso misturam: classe repetida, vazia ou em maiúscula; tipo repetido, reservado, malformado ou que não é texto; marcas
`reservado` e `compartilhado` certas e erradas; `anteriores` vazio, repetido ou de outro tipo; `hifen` inválido; campo desconhecido e
versão errada.

### C.3 Passos do registro

São dados um depois do outro. Os passos 16 a 18 usam outros arquivos da mesma pasta. Em cada passo, comparam-se o código de saída, o texto
mostrado e **todos os arquivos**, byte a byte. As mensagens de erro podem ter outra redação.

| # | Passo | Deve | Requisito |
| :-: | :-- | :-- | :-: |
| 1 | começar um registro | aceitar | R6 |
| 2 | começar outro por cima | recusar | R4 |
| 3 | registrar 120 classes | aceitar, desviando dos tipos ocupados | R1 |
| 4 | registrar uma classe que já existe | manter o tipo | R1 |
| 5 | registrar um nome inválido | recusar | R1 |
| 6 | registrar uma classe com o reservado `Z9` | aceitar | R2 |
| 7 | registrar outra classe com o mesmo `Z9` | aceitar | R2 |
| 8 | trocar o tipo de uma classe para `Z8` | recusar | R2 |
| 9 | tirar o hífen no geral | aceitar | V5 e R6 |
| 10 | pôr hífen em duas classes | aceitar | V5 e R6 |
| 11 | uma delas volta a seguir o geral | aceitar | V5 e R6 |
| 12 | mudar o hífen de uma classe que não existe | recusar | R6 |
| 13 | listar | mostrar tudo | R6 |
| 14 | conferir | aceitar | G4 |
| 15 | conferir um arquivo que não existe | recusar | R4 |
| 16 | refazer com dúvidas | recusar sem gravar | R5 |
| 17 | refazer com as decisões tomadas | aceitar | R5 |
| 18 | conferir um registro com conflito | recusar | R3 e G4 |

---

## Apêndice D: vetores de teste

São os casos obrigatórios da seção 14.1. O [`vetores-teste.json`](vetores-teste.json) traz os mesmos casos, para serem lidos por programa. Se
os dois divergirem, vale este documento.

<!-- daqui até o fim, texto gerado por ferramentas/gerar_vetores.py -->

### D.1 Um cálculo passo a passo

A chave de teste é pública. Nunca a use num sistema:

```
chave = 3a1911daf5efc677b4d4a0f934e7adcb80b2f83a7ab253158423c2655e256d37
```

**O tipo da classe `pedido`**, com o registro vazio (seção 5.3):

```
mensagem = LNLN-1.0.2|tipo|pedido|0
HMAC     = 255d4a689e4be20457924601e18b8f59f940610d471efc7faee0ca1739ab6a24
índice   = HMAC mod 230 = 152
tipo     = Q9
```

**Um código desse tipo**, com um acaso fixo, só para o teste (seções 6 e 7):

```
acaso       = 000102030405060708090a0b0c0d0e0f
mensagem    = LNLN-1.0.2|id|Q9|000102030405060708090a0b0c0d0e0f
HMAC        = a0a7ddd2b5c0fb164c7e8895532d2b44cd650f340a5a80bed1dad538545bf148
n           = HMAC mod 234⁶ = 115206075781384
algarismos  = 164, 48, 194, 47, 227, 94
sorteados   = S3F4V6F3Z3K5
soma        = Σ PESOS[i] × valor(dados[i]) = 21324
r           = soma mod 233 = 121
verificador = N5
código      = Q9N5S3F4V6F3Z3K5   (na tela: Q9N5-S3F4-V6F3-Z3K5)
```

### D.2 Sorteio do tipo

Com a chave de teste. "Ocupados" são os tipos que já estão no registro:

| Classe | Ocupados | Tipo |
| :-- | :-- | :-- |
| `pedido` | — | `Q9` |
| `cliente` | Q9 | `A2` |
| `produto` | Q9, A2 | `E5` |
| `pagamento` | Q9, A2, E5 | `P9` |
| `vendas.nota_fiscal` | Q9, A2, E5, P9 | `I1` |
| `reserva` | Q9, A2, E5, P9, I1 | `B6` |
| `chamado` | Q9, A2, E5, P9, I1, B6 | `I8` |
| `voucher` | Q9, A2, E5, P9, I1, B6, I8 | `M4` |
| `pedido` | Q9 | `B9` |

Com outra chave e o registro vazio, os tipos mudam. Chave `d99557f27965992438257d21984b53b558217446e4d6fd87fa1e6f8f73d369a7`:

| Classe | Tipo |
| :-- | :-- |
| `pedido` | `B3` |
| `cliente` | `H3` |
| `produto` | `J8` |
| `pagamento` | `M1` |

### D.3 Geração

| Tipo | Acaso | Código |
| :-- | :-- | :-- |
| `Q9` | `000102030405060708090a0b0c0d0e0f` | `Q9N5S3F4V6F3Z3K5` |
| `E5` | `469121adbee6af9d9284b55bbd87702b` | `E5N9N9W7J1L2Z2U8` |
| `E5` | `dbf063629925f54a2553149e182cda6d` | `E5Y8K9U6G4G5M2K4` |
| `Q9` | `86a86bb989d4b587c34d018b4beba19e` | `Q9F1B1E3R2A6P5L7` |
| `E5` | `2d5a3dbc478675ca14ef8a60c77b0771` | `E5E4A1W7Q6R9D8L6` |
| `P9` | `5dbc9582bcd6c7200c9fbe15bd6169cf` | `P9T2G5O8L4L7I3N9` |
| `Q9` | `98d695b01b050b2f9e3cfc9b88e34993` | `Q9F5D3U8T4Z2I3Z4` |
| `M4` | `5c7ffce55d384480801f62d6759cd638` | `M4L9F7C1R5C5U7B3` |
| `E5` | `7ac7a37de283009f8c8d7a693b9f52a1` | `E5L3J1I3L5J8L3E1` |
| `M4` | `075298abc5cf881177ac163f2ca07d9c` | `M4C9C6G7L8O1D2I1` |
| `Z9` | `000102030405060708090a0b0c0d0e0f` | `Z9N2C5K9F6A3T1K6` |

### D.4 Códigos válidos

| Código | Soma | Resto | Forma compacta |
| :-- | :-- | :-- | :-- |
| `Q9N5S3F4V6F3Z3K5` | 21324 | 121 | 25069123430590216 |
| `U9Z8B2Z8U5V4O3J2` | 18406 | 232 | 30871769464448722 |
| `D8A1P3N5L2L8M3M2` | 15378 | 0 | 5678278296618673 |
| `A1O3A1A1A1A1A1A1` | 1992 | 128 | 0 |
| `Z6V7A1A1A1A1A1A1` | 3457 | 195 | 37759217050039680 |
| `Z9D7Z9Z9Z9Z9Z9Z9` | 33585 | 33 | 38415899085692543 |
| `V7Z2R6D7B4X7X7H5` | 19798 | 226 | 32124198517474585 |
| `H9U4F8L3J4K5O4D1` | 13697 | 183 | 11692892369786733 |
| `K7O2B8J5X1I8U5J3` | 18068 | 127 | 15771851694912071 |
| `L9X4D6C2I2W2A9P4` | 13025 | 210 | 17588753034011310 |
| `P6Y6A7M6P7L2I5J8` | 16298 | 221 | 22988421358999288 |
| `D9C9C9O8A9H3K4G6` | 13540 | 26 | 5764607848902065 |
| `B8C5Z9Y3X2M7E1K3` | 18662 | 22 | 2790853351346828 |
| `Q5E4G6O5R1B6M5D2` | 14252 | 39 | 24339020467776796 |
| `A7F3X2D4Z9P9U4P1` | 22415 | 47 | 1131045334601265 |
| `M4L3Q4T3F7U2K9P6` | 18508 | 101 | 18326578600338044 |
| `J7I6D9G8S5L2I9V3` | 18484 | 77 | 14307574717277903 |
| `Z3X9Z4Q8T7F6P3N9` | 22816 | 215 | 37427121533788631 |
| `S3W6K5W9V9S9F3S4` | 20241 | 203 | 26990532465367467 |
| `K7W9T4T3W7B9Q9G8` | 21409 | 206 | 15882965669075137 |
| `D6F8N7V6P5K3F5D7` | 16362 | 52 | 5340334480540755 |
| `I4M4Z5B2L4J6Y2D8` | 18984 | 111 | 12473482054418692 |
| `F9M1L3K5O9G8B3Y5` | 15719 | 108 | 8772180445822702 |
| `E7H6S9O1M1C1X5T6` | 19873 | 68 | 7014809707987478 |
| `V5O5D3N5U8S8J6C6` | 17372 | 130 | 31705619327872799 |
| `D5M1X2D4R4L4A6N8` | 16418 | 108 | 5235307068551398 |
| `T3J4J5F4R3X6P1G5` | 17326 | 84 | 28461278540735176 |
| `I9K9C5F1J7I3M3V6` | 14777 | 98 | 13149211585908254 |
| `Q1D4R2S5W4H6K5G7` | 18437 | 30 | 23749097406284544 |
| `H9A4A6T9H2S1C9H1` | 12818 | 3 | 11660151559894875 |
| `V8G4A4B7N8Z4V7X8` | 21959 | 57 | 32179571071727956 |
| `P5C8H5M9V4U6D9E5` | 17733 | 25 | 22867057088504266 |
| `O5J5H8J5P7Q3H6H6` | 17094 | 85 | 21391533658008140 |
| `G3L2I3D6F8C4W3L8` | 15944 | 100 | 9245562279118414 |
| `X5I5L2O6J3I7U5H1` | 16386 | 76 | 34710529552375311 |
| `M2V8D2A3H7Z1V4K4` | 16040 | 196 | 17914236698834985 |
| `R3H3L1Z5T2S8P6S5` | 20336 | 65 | 25516574440699378 |
| `E9V3I3X6I5A6R2W7` | 16967 | 191 | 7276056158299236 |
| `J1X5R1T1D1M5D7E9` | 12327 | 211 | 13405666525427870 |
| `R3B7P2S5M2U6F8H1` | 15626 | 15 | 25542343331253747 |
| `S7O9D1T5V2H5O7W8` | 19240 | 134 | 27600115375019041 |

### D.5 Códigos inválidos

| Entrada | Erro | Motivo |
| :-- | :-- | :-- |
| — | `TAMANHO_INVALIDO` | vazio |
| `Q9N5-S3F4-V6F3-Z3K` | `TAMANHO_INVALIDO` | 15 caracteres |
| `Q9N5-S3F4-V6F3-Z3K5X` | `TAMANHO_INVALIDO` | 17 caracteres |
| `K12W-F22M-T5R-Q7L` | `TAMANHO_INVALIDO` | 14 caracteres (formato das versões de construção) |
| `Q9N5-S3F4-V6F3-Z3K0` | `FORMATO_INVALIDO` | o número 0 não pertence ao alfabeto |
| `Q9N5-SSF4-V6F3-Z3K5` | `FORMATO_INVALIDO` | letra S no lugar de um número |
| `9QN5S3F4V6F3Z3K5` | `FORMATO_INVALIDO` | vizinhos trocados: letra e número fora de posição |
| `Q9N53F4V6F3Z3K5K` | `FORMATO_INVALIDO` | uma letra pulada: o resto desloca uma posição |
| `Q9N5S3F4V6F3M3K5` | `VERIFICADOR_INVALIDO` | uma letra errada |
| `Q9N5S3F4F6V3Z3K5` | `VERIFICADOR_INVALIDO` | duas letras trocadas de lugar |
| `Q9N5-V6F3-S3F4-Z3K5` | `VERIFICADOR_INVALIDO` | grupos 2 e 3 trocados de lugar |
| `M9N5S3F4V6F3Z3K5` | `VERIFICADOR_INVALIDO` | tipo alterado sem recalcular o verificador |
| `Q9Z9S3F4V6F3Z3K5` | `VERIFICADOR_INVALIDO` | o par Z9 nunca é emitido como verificador |
| `Q9N5ſ3F4V6F3Z3K5` | `TAMANHO_INVALIDO` | ſ (U+017F) não é a letra S: é removido, e não convertido |
| `Q9N5ß3F4V6F3Z3K5` | `TAMANHO_INVALIDO` | ß (U+00DF) não vira SS: é removido |

### D.6 Normalização e tipo esperado

| Entrada, entre aspas | Código |
| :-- | :-- |
| `" q9n5 s3f4-v6f3-z3k5 "` | `Q9N5S3F4V6F3Z3K5` |

| Entrada | Tipo esperado | Aviso |
| :-- | :-- | :-- |
| `Q9N5S3F4V6F3Z3K5` | `"Q9"` | — |
| `Q9N5S3F4V6F3Z3K5` | `["A2", "Q9"]` | — |
| `Q9N5S3F4V6F3Z3K5` | `"A2"` | `TIPO_DIFERENTE` |
| `Q9N5S3F4V6F3Z3K5` | `[]` | `TIPO_DIFERENTE` |

### D.7 Conferência do registro

| Registro | Erros |
| :-- | :-- |
| `{"versao": "1.0.2", "tipos": []}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}, {"classe": "cliente", "tipo": "A2"}]}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}, {"classe": "cliente", "tipo": "Q9"}]}` | `TIPO_DUPLICADO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}, {"classe": "pedido", "tipo": "A2"}]}` | `CLASSE_DUPLICADA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}, {"classe": "pedido", "tipo": "Q9"}]}` | `CLASSE_DUPLICADA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}, {"classe": "sistema", "tipo": "Z9", "reservado": true}]}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Z6"}, {"classe": "cliente", "tipo": "Z9"}]}` | `TIPO_RESERVADO`<br>`TIPO_RESERVADO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "reservado": true}]}` | `TIPO_RESERVADO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "reservado": false}]}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "Z9", "reservado": true}, {"classe": "dois", "tipo": "Z9", "reservado": true}]}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "Z9", "reservado": true}, {"classe": "um", "tipo": "Z8", "reservado": true}]}` | `CLASSE_DUPLICADA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "A0"}, {"classe": "cliente", "tipo": "1A"}]}` | `TIPO_INVALIDO`<br>`TIPO_INVALIDO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "Pedido", "tipo": "Q9"}, {"classe": "", "tipo": "A2"}]}` | `CLASSE_INVALIDA`<br>`CLASSE_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido"}]}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "hifen": false}, {"classe": "cliente", "tipo": "A2"}], "hifen": true}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "hifen": "nao"}]}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}], "hifen": null}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}], "outro": 1}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "anteriores": ["B3", "Z9"]}, {"classe": "cliente", "tipo": "A2"}]}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "anteriores": ["B3"]}, {"classe": "cliente", "tipo": "B3"}]}` | `TIPO_DUPLICADO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "anteriores": ["Q9"]}]}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "anteriores": []}]}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "anteriores": ["b3"]}]}` | `TIPO_INVALIDO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "B3", "compartilhado": true}, {"classe": "dois", "tipo": "B3", "compartilhado": true}]}` | nenhum |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "B3", "compartilhado": true}, {"classe": "dois", "tipo": "B3"}]}` | `TIPO_DUPLICADO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "B3", "compartilhado": true}, {"classe": "dois", "tipo": "B3", "compartilhado": true}, {"classe": "tres", "tipo": "B3"}]}` | `TIPO_DUPLICADO` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "B3", "compartilhado": false}]}` | `ESTRUTURA_INVALIDA` |
| `{"versao": "1.0.1", "tipos": []}` | `ESTRUTURA_INVALIDA` |

### D.8 Exibição

| Registro | Entrada | Classe informada | Como aparece |
| :-- | :-- | :-- | :-- |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}]}` | `Q9N5S3F4V6F3Z3K5` | — | `Q9N5-S3F4-V6F3-Z3K5` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9"}], "hifen": false}` | `Q9N5-S3F4-V6F3-Z3K5` | — | `Q9N5S3F4V6F3Z3K5` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "hifen": true}], "hifen": false}` | `Q9N5S3F4V6F3Z3K5` | — | `Q9N5-S3F4-V6F3-Z3K5` |
| `{"versao": "1.0.2", "tipos": [{"classe": "pedido", "tipo": "Q9", "hifen": false}], "hifen": true}` | `Q9N5S3F4V6F3Z3K5` | `pedido` | `Q9N5S3F4V6F3Z3K5` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "Z9", "reservado": true, "hifen": false}, {"classe": "dois", "tipo": "Z9", "reservado": true}]}` | `Z9H7S3F4V6F3Z3K5` | `um` | `Z9H7S3F4V6F3Z3K5` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "Z9", "reservado": true, "hifen": false}, {"classe": "dois", "tipo": "Z9", "reservado": true}]}` | `Z9H7S3F4V6F3Z3K5` | `dois` | `Z9H7-S3F4-V6F3-Z3K5` |
| `{"versao": "1.0.2", "tipos": [{"classe": "um", "tipo": "Z9", "reservado": true, "hifen": false}, {"classe": "dois", "tipo": "Z9", "reservado": true}]}` | `Z9H7S3F4V6F3Z3K5` | — | `Z9H7-S3F4-V6F3-Z3K5` |
