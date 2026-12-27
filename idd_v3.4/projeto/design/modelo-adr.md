# ADR NNN — `<Título da decisão>`

> Modelo do caderno de decisões (Doc ① §7.9). Salve como `adr-nnn-<titulo-em-kebab-case>.md`, apague estas linhas de citação que não se aplicarem e registre o ADR no índice (`readme.md`).
>
> *(Quando o contexto exigir)* **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.
> *(Em revisão)* **Revisão (v2):** `<o que mudou e por quê; o texto anterior está na Seção 6>`.
> *(Se substituído)* **Substituído pelo ADR NNN.**

## 1. Contexto

`<O problema real de arquitetura, regra de negócio ou exigência do padrão que motivou a decisão. Dados do domínio, restrições, riscos.>`

`<Se houver gatilho obrigatório da Seção 7.9 do Doc ①, cite-o (ex.: "tenancy diferente de single").>`

`<Opcional: alternativas estudadas, em poucas linhas, sem obrigação de justificar o descarte.>`

## 2. Decisão

`<A solução adotada, em uma frase, seguida dos detalhes: como ela protege a regra ou invariante, valores e parâmetros escolhidos, onde fica no sistema (apps, camadas).>`

## 3. Implementação: o que foi ajustado e como foi programado

### 3.1. O que foi ajustado

| # | Ajuste | Arquivo(s) | Situação |
| :---: | :--- | :--- | :---: |
| 1 | `<ex.: campo de tenant e gerenciador escopado>` | `apps/<app>/models.py`, `apps/<app>/migrations/00NN_*.py` | ☑ feito |
| 2 | `<ex.: setting e variável de ambiente>` | `config/settings.py`, `.env.example` | ☐ pendente |

### 3.2. Como foi programado

`<Classes, funções e fluxo. Trechos curtos de código quando ajudarem a entender.>`

**Padrão de projeto** *(quando houver; método da Seção 10.7 do Doc ①)*:

- **Problema (sinal no código):** `<ex.: if/elif por modalidade que cresce a cada regra nova>`
- **Padrão:** `<ex.: Strategy>`. **Quando não usar**, conferido: `<por que este caso justifica o padrão>`
- **Peças:**

| Papel no padrão | Peça no código |
| :--- | :--- |
| `<Contexto>` | `<apps/<app>/services.py: Cobranca>` |
| `<Estratégias>` | `<apps/<app>/politicas.py: PoliticaPadrao, PoliticaConvenio>` |

- **Tripé de cada peça:**

| Peça | O que faz | Por que (padrão) | O que acontece se mudar |
| :--- | :--- | :--- | :--- |
| `<Cobranca.valor()>` | `<…>` | `<…>` | `<…>` |

### 3.3. Como se comprova

| Teste ou *check* | O que prova |
| :--- | :--- |
| `<apps/<app>/tests/test_*.py::NomeDoTeste>` | `<ex.: política nova entra sem editar o contexto>` |

## 4. Consequência

### Ganhos reais

- `<…>`

### Custos e limitações assumidas

- `<…>`

## 5. Commit

- **Hash principal:** `<abc1234>` — `<tipo(escopo): mensagem>`
- **Complementares:** `<hash>` — `<mensagem>`
- **PR:** `<link ou N/A — motivo>`
- **Registro no Doc ④:** `#NNN`

*(Enquanto não houver commit: `Pendente — motivo`.)*

## 6. Histórico de Evolução

*(Somente quando houver revisão; apague a seção se não houver.)*

### Versão 1 — `<entrega original>`

- `<…>`

### Versão 2 — `<revisão>`

- **Motivo:** `<…>`
- **O que mudou:** `<…>`
