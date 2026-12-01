
# Matriz de Requisitos Acadêmicos — ReservaFácil

## 1. Objetivo

Este documento acompanha os requisitos da disciplina de Arquitetura de Software, relacionando cada exigência às atividades do ReservaFácil.

O objetivo é identificar o que já foi desenvolvido, o que ainda está pendente e quais evidências deverão ser apresentadas na entrega final.

## 2. Arquitetura e documentação

| Requisito | Responsável | Situação |
|---|---|---|
| Definição do estilo arquitetural | Integrante 1 | Integrado à main — PR #7 |
| Justificativa e alternativas descartadas | Integrante 1 | Integrado à main — ADR-0001 / PR #7 |
| Diagrama C4 — Contexto | Integrante 5 | Integrado à main — PR #16 |
| Diagrama C4 — Contêineres | Integrante 5 | Integrado à main — PR #16 |
| Diagrama C4 — Componentes | Integrante 1 | [Versão atualizada](../diagrams/c4-componentes.md) conforme os módulos implementados |
| Diagrama de sequência | Integrante 3 | Integrado à main — PR #20 |
| Descrição dos três atributos de qualidade prioritários | Grupo | [Manutenibilidade, confiabilidade e eficiência de desempenho](atributos-qualidade.md) documentadas; desempenho não medido |
| Trade-offs arquiteturais | Grupo | Justificados nos cinco ADRs e [síntese de qualidade](atributos-qualidade.md); medições operacionais pendentes |
| Documentação de implantação | Grupo | [Guia local de instalação, execução e demonstração](implantacao.md) |

## 3. Decisões arquiteturais

| Documento | Tema planejado | Responsável | Situação |
|---|---|---|---|
| ADR-0001 | Arquitetura monolítica modular | Integrante 1 | Integrado à main — PR #7 |
| ADR-0002 | Persistência SQLite | Integrante 2 | Integrado à main — PR #13 |
| ADR-0003 | Serviço de reservas e State | Integrante 3 | Integrado à main — PRs #17 a #20 |
| ADR-0004 | Observer e observabilidade | Integrante 5 | Integrado à main — PR #16 |
| ADR-0005 | Políticas de reserva com Strategy | Integrante 4 | Documentado no PR #26 — [ADR-0005](../adrs/0005-politicas-reserva-strategy.md); implementação nos PRs #23 e #29 |

Os cinco ADRs estão presentes em `adrs/`, com contexto, decisão, alternativas, consequências e evidências de implementação.

Cada ADR deverá apresentar contexto, decisão, alternativas, consequências positivas e negativas, status e evidências relacionadas ao código.

## 4. Princípios SOLID

| Princípio | Evidência esperada | Situação |
|---|---|---|
| SRP — Responsabilidade Única | Separação coerente das responsabilidades entre classes e serviços | Documentado em [4-solid.md](4-solid.md) — rotas, serviço, repositório e políticas |
| OCP — Aberto/Fechado | Inclusão de novas políticas sem modificar o serviço principal | Documentado em [4-solid.md](4-solid.md) — Strategy e State |
| LSP — Substituição de Liskov | Implementações intercambiáveis respeitando seus contratos | Documentado em [4-solid.md](4-solid.md) — políticas, repositório e estados |
| ISP — Segregação de Interfaces | Interfaces específicas para responsabilidades distintas | Documentado em [4-solid.md](4-solid.md) — contratos `Protocol` separados |
| DIP — Inversão de Dependências | Serviços dependendo de abstrações em vez de repositórios concretos | Documentado em [4-solid.md](4-solid.md) — ServicoReservas e composição em `dependencies.py` |

**Responsabilidade:** o Integrante 4 coordena as evidências SOLID, com participação dos integrantes responsáveis pelo código.

A existência de interfaces não comprova, isoladamente, a aplicação completa dos princípios.

## 5. Padrões GoF

| Padrão | Responsável | Situação |
|---|---|---|
| State | Integrante 3 | Implementado e integrado — PRs #17 e #19; diagrama no PR #20 |
| Strategy | Integrante 4 | Implementado nos PRs #23 e #29; [diagrama de classes](../diagrams/classes-strategy-politicas.md) no PR #26 |
| Observer | Integrante 5 | Publicador, observadores e emissão de eventos implementados — PRs #9, #10 e #19; notificações internas registradas na API e verificadas em [teste de integração](../tests/test_integracao_notificacoes.py) |

Para cada padrão serão necessários:

- Problema real que motivou sua utilização.
- Código funcional.
- Testes automatizados.
- Diagrama de classes.
- Justificativa dos benefícios e custos.
- Evidências com links permanentes do GitHub.

## 6. Qualidade e testes

| Requisito | Responsável | Situação |
|---|---|---|
| Configuração Ruff | Integrante 1 | Integrada à main — PR #1 |
| Configuração Pytest | Integrante 1 | Integrada à main — PR #1 |
| GitHub Actions | Integrante 1 | Integrado à main — PR #1 |
| Testes iniciais de domínio | Integrante 1 | Integrados à main — PR #7 |
| Testes dos repositórios SQLite | Integrante 2 | Implementados e integrados à main — PR #13 |
| Testes dos endpoints de cadastro | Integrante 2 | Implementados e integrados à main — PR #13 |
| Testes de reservas e conflitos | Integrante 3 | Implementados e integrados — PRs #17, #18 e #19 |
| Testes das políticas | Integrante 4 | Unitários no PR #23; integração, troca de estratégia, concorrência e API no PR #29 |
| Testes de eventos | Integrantes 3 e 5 | Publicador, observadores e eventos do serviço testados — PRs #9, #10 e #19 |
| Testes de integração | Integrante 1, com apoio do grupo | Plano no PR #14; cadastros no #13, concorrência no #18 e API de reservas no #19; políticas Strategy nos PRs #23 e #29 |
| Evidências de Clean Code | Grupo | Documentadas em [clean-code.md](clean-code.md) |
| Documentação ISO/IEC 25010:2023 | Grupo | [Três características priorizadas e trade-offs](atributos-qualidade.md); sem certificação ISO |

O PR #13 incorporou 18 testes automatizados aprovados no GitHub Actions, contemplando persistência, cadastros, consultas, validações e isolamento do banco de dados.

## 7. Observabilidade

| Requisito | Responsável | Situação |
|---|---|---|
| Endpoint GET /health | Integrante 1 | Integrado à main — PR #1 |
| Health check detalhado | Integrante 5 | Implementado e integrado — PR #12 |
| Logs estruturados | Integrante 5 | Implementados e integrados — PR #11 |
| Justificativa do padrão transversal | Integrante 5 | Integrada à main — PR #16 |
| Testes dos mecanismos de observabilidade | Integrante 5 | Implementados — PRs #9 a #12; teste adicional de [integração das notificações](../tests/test_integracao_notificacoes.py) |

A existência do health check básico não significa que o conjunto completo de observabilidade esteja implementado.

## 8. GitHub e colaboração

| Requisito | Situação |
|---|---|
| Repositório compartilhado | Criado |
| GitHub Project | Criado |
| Issues distribuídas | Criadas |
| Branches por funcionalidade | Em utilização |
| Pull Requests | Em utilização |
| Revisão de código antes do merge | Realizada nos PRs #8, #13 e #17 a #19, entre outros |
| Proteção efetiva da branch main | A verificar |
| Evidências da participação dos cinco integrantes | A confirmar individualmente no histórico real de commits, PRs e revisões |
| Estratégia de merge consistente | Em utilização, com revisão antes da integração |
| Links permanentes para evidências | Utilizados nos ADRs e documentos SOLID/Clean Code; links para novos arquivos serão permanentes após o merge |

## 9. Evidências publicadas

**Estrutura inicial:**

- [PR #1 — Estrutura inicial](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/1)

**Arquitetura e contratos:**

- [PR #7 — Arquitetura e contratos](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/7)
- [ADR-0001 — Arquitetura monolítica modular](../adrs/0001-estrutura-geral.md)
- [Modelos de domínio](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/app/domain/modelos.py)
- [Contratos compartilhados](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/app/domain/contratos.py)

**Contexto acadêmico e matriz de requisitos:**

- [PR #8 — Contexto acadêmico e matriz de requisitos](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/8) — integrado à main.

**Persistência e cadastros:**

- [PR #13 — Persistência SQLite e cadastros](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/13) — integrado à main.
- [ADR-0002 — Persistência SQLite](../adrs/0002-persistencia-sqlite.md)
- [Testes de persistência](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/tests/test_persistencia.py)
- [Testes de API](https://github.com/MatheusCarriero/reservafacil-arquitetura/blob/main/tests/test_api_cadastros.py)

**Observer e observabilidade:**

- [PR #9 — Publicador de eventos](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/9) — integrado à main.
- [PR #10 — Observadores de log e notificação](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/10) — integrado à main.
- [PR #11 — Logs estruturados](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/11) — integrado à main.
- [PR #12 — Health check detalhado](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/12) — integrado à main.

**Reservas, padrão State e integração com Observer:**

- [PR #17 — Entidade Reserva e State](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/17) — integrado à main.
- [PR #18 — Persistência e concorrência](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/18) — integrado à main.
- [PR #19 — Serviço e API de reservas](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/19) — integrado à main.
- [PR #20 — ADR-0003 e diagramas State](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/20) — integrado à main.

**Planejamento de testes:**

- [PR #14 — Plano de testes de integração](https://github.com/MatheusCarriero/reservafacil-arquitetura/pull/14) — integrado à main.

## 10. Critérios para marcar um requisito como concluído

Um requisito só deverá ser marcado como concluído quando:

1. A implementação necessária estiver pronta.
2. Os testes correspondentes estiverem aprovados.
3. A documentação estiver atualizada.
4. As evidências utilizarem links permanentes para as linhas relevantes.
5. O Pull Request tiver sido revisado e integrado à branch principal.

A matriz deverá ser atualizada conforme o desenvolvimento do projeto avançar.
