# IDD: Instruções de Desenvolvimento e Documentação de Projeto em Django

**Versão do padrão:** 3.4

Esta pasta reúne toda a documentação, separada do código. A versão está no nome da pasta (`idd_v3.4`).

| Pasta | O que guarda | Quem altera |
| :--- | :--- | :--- |
| [`padrao/`](padrao/) | **Instruções de desenvolvimento**, iguais em todos os projetos | Só uma versão nova do padrão |
| [`projeto/`](projeto/) | **Documentação de projeto**, só deste sistema | O projeto, a cada alteração |

## Por onde começar

1. [`projeto/makesystemagent.md`](projeto/makesystemagent.md): **primeira leitura de todo agente, sempre**. Ponto de partida da sessão e registro obrigatório de cada alteração (Doc ④).
2. [`padrao/agent_instructions_django.md`](padrao/agent_instructions_django.md): padrão global (Doc ①). As regras desta pasta estão na Seção 0.4.
3. [`padrao/cabeçalho de segurança.md`](<padrao/cabeçalho de segurança.md>): cabeçalhos HTTP, CSP e CORS (Anexo ①-A).
4. [`projeto/project_spec.md`](projeto/project_spec.md): o que este sistema faz (Doc ②).
5. `projeto/regras_de_negocio.md`: requisitos e regras de negócio, criado em cada projeto.
6. [`projeto/design/readme.md`](projeto/design/readme.md): índice das decisões (ADR).

Para consulta: [`padrao/dev_environment_guidelines.txt`](padrao/dev_environment_guidelines.txt) (ambiente, Doc ③), [`padrao/lnln/`](padrao/lnln/readme.md) (código que as pessoas leem), [`padrao/totp_2fa/`](padrao/totp_2fa/readme.md) (verificação em duas etapas, RFC 6238) e [`padrao/temas/`](padrao/temas/) (referências visuais).
